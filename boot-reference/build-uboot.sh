#!/usr/bin/env bash
# Offline build using a clean U-Boot source tree and a reviewed, device-specific environment.
set -euo pipefail
if [ "$#" -ne 3 ]; then echo 'usage: build-uboot.sh UBOOT_SOURCE OUTPUT_DIR ENV_FILE' >&2; exit 2; fi
src=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
env_file=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
base=$(cd "$(dirname "$0")" && pwd)
[ -f "$src/Makefile" ] && [ -f "$env_file" ] || { echo 'Missing source or environment' >&2; exit 1; }
[ -z "$(ls -A "$out")" ] || { echo 'Use an empty output directory' >&2; exit 1; }
python3 -c 'import sys; sys.exit(0 if __debug__ else "Python assertions must be enabled")'
# Preserve the original fixed-width menu fields for the unmodified example only.
if [ "$(sha256sum < "$env_file" | cut -d' ' -f1)" = 5e5665b7c43ee1b958a374138db6185ad4eeb5514fd85bfc95a35891073b5561 ]; then
    python3 - "$env_file" "$out/reference.env" <<'PYENV'
from pathlib import Path
import sys
data = Path(sys.argv[1]).read_bytes()
data = data.replace(b'RAM TEST;', b'RAM TEST' + b' ' * 8 + b';')
data = data.replace(b'fi; fi; fi\n', b'fi; fi; fi' + b' ' * 144 + b'\n')
Path(sys.argv[2]).write_bytes(data)
PYENV
    env_file="$out/reference.env"
fi
[ ! -e "$src/cmd/macc-ufs-ro.c" ] || { echo 'Use a clean U-Boot tree' >&2; exit 1; }
(cd "$src" && python3 "$base/patch-readonly.py")
cp "$base/macc-ufs-ro.c" "$src/cmd/macc-ufs-ro.c"
cp "$base/uboot-reference.config" "$out/.config"
"$src/scripts/config" --file "$out/.config" --set-str ENV_DEFAULT_ENV_TEXT_FILE "$env_file"
export SOURCE_DATE_EPOCH=1798377772 KBUILD_BUILD_USER=macc KBUILD_BUILD_HOST=storage-boot-probe
make -C "$src" O="$out" ARCH=arm CROSS_COMPILE="${CROSS_COMPILE:-}" olddefconfig
for flag in UFS_QCOM SCSI EFI_PARTITION CMD_EXT4 FS_EXT4 CMD_HASH HASH_VERIFY CMD_BOOTI; do grep -q "^CONFIG_$flag=y" "$out/.config" || exit 1; done
if grep -E '^CONFIG_(EFI_CAPSULE_ON_DISK|EFI_RUNTIME_UPDATE_CAPSULE|EFI_HAVE_CAPSULE_SUPPORT|CMD_USB_MASS_STORAGE|FASTBOOT_FLASH|EFI_VARIABLE_FILE_STORE|CMD_SAVEENV|CMD_GPT|CMD_MBR|CMD_EXT4_WRITE|CMD_FAT_WRITE|CMD_SCSI|CMD_UFS|CMD_MMC|CMD_NVME|CMD_SF|CMD_NAND|CMD_DFU|DFU_SCSI|SUPPORT_UFS_RPMB|USB_STORAGE|FASTBOOT|CMD_FASTBOOT|ENV_IS_IN_[A-Z_]+)=y' "$out/.config"; then echo 'Unsafe options enabled' >&2; exit 1; fi
make -C "$src" O="$out" ARCH=arm CROSS_COMPILE="${CROSS_COMPILE:-}" -j4 u-boot-nodtb.bin
sha256sum "$out/u-boot-nodtb.bin" "$out/.config"
