# Xiaomi 13 Ultra（ishtar）双系统引导源码与构建

> **菜单版本提示**　本页构建脚本、哈希和下文的按键说明对应 Stage21。使用 [Stage22（rc5）](../HARDWARE-STATUS.md) 时，第一项为新版 Fedora，第二项为旧内核回退，**第三项**才是 `Restart Android`。请按菜单文字选择。

## Stage21 启动方式

默认启动 Android。拔掉数据线，关机后按音量加和电源，出现 MI 标志时松开。在 Recovery 菜单中用音量键选项、短按电源确认。第一项 **Boot installed Fedora** 从内置存储启动 Fedora，第二项 **Restart Android** 执行 `reset`。这三条路径在一台已解锁的 16 GB / 512 GB ishtar 上各确认一次，当时活动槽为 A、BCB 为空。详见[实机记录与恢复风险](../DUAL-BOOT-FIELD-NOTES.md)。

> 这里只构建引导程序，假定 Fedora 和启动文件已就绪。实验机的 userdata 曾被格式化，原数据已清除。解锁、分区、刷写都可能导致数据丢失或无法开机。请先验证离机备份与恢复路径，切勿重新锁定 Bootloader。本目录不提供刷写命令。所有设备输入和输出都应留在仓库外。

## 1. 从干净源码构建 U-Boot

在仓库根目录用 Bash 操作。实测环境为 Fedora 45 aarch64、GCC 16.2.1、U-Boot 2027.01-rc1。准备 GNU make、GCC、binutils、Bison、Flex、Python 3、dtc、常规 U-Boot 主机构建依赖，以及 curl、tar、gzip、sha256sum。不要使用 Python 优化模式，补丁和设备树工具依赖断言。交叉编译可设 `CROSS_COMPILE`，本次只验证了原生编译。

```bash
set -euo pipefail
cd boot-reference
work=$(mktemp -d)
echo "$work"
rev=feb8913982e4462c01fd914271f92254a25dc101
curl -fLsS "https://codeload.github.com/u-boot/u-boot/tar.gz/$rev" -o "$work/src.tar.gz"
echo "16c525906d43ce03daa9e3f5f6d12dc4b9e63b0a52ff28905c81e9c07dd15a8d  $work/src.tar.gz" | sha256sum -c -
mkdir "$work/src"
tar -xzf "$work/src.tar.gz" -C "$work/src" --strip-components=1
bash build-uboot.sh "$work/src" "$work/out" storage-boot.example.env
sha256sum "$work/out/u-boot-nodtb.bin"
```

脚本会改动指定的 U-Boot 源码副本。每次重建都用全新解压目录和空输出目录，路径避免空格。它应用 `patch-readonly.py`，加入 `macc-ufs-ro.c`，再从 `uboot-reference.config` 生成配置。为复现实测版本，构建时间固定为 `SOURCE_DATE_EPOCH=1798377772`。只有原始示例环境文件的 SHA-256 匹配时，脚本才在输出目录恢复菜单字段的 8 和 144 个填充空格。自定义环境文件保持原样。

## 2. 核对存储与菜单

- `patch-readonly.py` 限制这条 UFS/SCSI 路径的命令并阻止 SCSI 写入和擦除。这个限制只覆盖相应的 U-Boot 代码，Fedora 启动后根分区仍按读写方式挂载。
- `macc-ufs-ro.c` 检查设备数量、块大小、容量及 29–32 号分区的名称、起点和大小。几何不符应停止。C 中的十进制分区 31 对应 U-Boot 参数中的十六进制 `1f`，因此格式串为 `%x:1f`。
- `storage-boot.example.env` 在 ext4 启动分区中读取 `/macc/linux`、`/macc/initrd`、`/macc/ishtar-16gb.dtb`，核对长度和 SHA-256 后执行 `booti`。根分区标签为 `ishtar_root`，Btrfs 子卷为 `root`。
- 适配时在仓库外复制一份环境文件，逐项核对路径、十六进制字节数、哈希、加载地址、内核参数及 `booti` 的 initrd 长度。将副本作为脚本的第三个参数。不要照搬分区几何或移除检查。内核、initrd、设备树或 Android OTA 变动后需要重新验证。

## 3. 离线准备设备树与打包

继续使用上面的 Bash 会话。将 `private` 改为仓库外的私有输入目录。需要同一设备的 Android 运行时 FDT、匹配的开源内核 DTB、匹配 SoC 版本的厂商基础 DTB、该机原有的 DTBO 表。U-Boot 用的 DTB 与菜单加载的 Fedora 内核 DTB 分属不同阶段，不能互换。

```bash
private=/path/to/local-inputs
python3 inspect-fdt.py "$private/runtime.dtb" "$private/sm8550-xiaomi-ishtar.dtb"
python3 adapt-uboot-dtb.py "$private/runtime.dtb" "$private/sm8550-xiaomi-ishtar.dtb" "$work/uboot.dtb"
python3 inspect-fdt.py "$work/uboot.dtb"
```

适配脚本仅支持本次 16 GB 设备树结构，检查板号、内存范围和 framebuffer，替换内存映射并移除空占位节点。断言失败或人工复核有疑问时请停止。确认匹配后再准备本次使用的 AOSP 打包工具副本。

```bash
curl -fLsS https://raw.githubusercontent.com/edk2-porting/edk2-msm/e1952621f419f8db60ed28271264e1b5184c571d/tools/mkbootimg.py -o "$work/mkbootimg.py"
echo "2a8d05d34110f66c463668f43fc812ce2e46e66459c347eaadb080271df69aa8  $work/mkbootimg.py" | sha256sum -c -
python3 package-recovery.py --uboot "$work/out/u-boot-nodtb.bin" \
  --uboot-dtb "$work/uboot.dtb" --vendor-dtb "$private/vendor.dtb" \
  --dtbo "$private/own-dtbo.img" --mkbootimg "$work/mkbootimg.py" \
  --output "$work/experimental-recovery.img"
```

打包器把 `gzip(U-Boot + U-Boot DTB)` 和厂商 DTB 依次放入 kernel 字段，在 Android v1 recovery DTBO 字段中加入有效表，检查大小、偏移和内容。它拒绝覆盖已有输出，无法判断硬件兼容性、AVB 状态和救援条件。临时启动成功不能证明 Recovery 按键路径可用。

## 4. 复现结果

用全新解压的源码和上面的示例环境原生编译，逐字节比对通过。再用原设备的私有输入重建设备树并打包，输出与实测 Stage21 文件逐字节一致。打包验证使用 macOS 上的 Python 3.9.6。工具链、压缩库和设备输入变化都可能改变结果。

| 文件 | 字节数 | 本次 SHA-256 |
| --- | ---: | --- |
| `u-boot-nodtb.bin` | 1451960 | `edca29e746145b111133978b45af4982d01ee90c46ecda25073c8a296e62e576` |
| Stage21 recovery 镜像文件 | 15790080 | `e9b64486d0f23403a427e3b7ac9edf7b2534715d2eaca76c4ff17631861c3789` |

第二行仅覆盖镜像文件，不含整分区剩余空间。原 Stage21 已通过实机回读和脱机启动验证。本次重建只做离线比对，未再次刷机。仓库不附设备树二进制、DTBO、固件、备份或镜像。

## 来源与致谢

感谢 [lesser-panda/ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel/commit/e70af1ee8aded9153d5be5f93b98d95cc8a6cd8a) 的内核移植、[ishtar-packages](https://github.com/lesser-panda/ishtar-packages) 的 Fedora 支持，以及 [ilovecnxx 的 fuxi 项目](https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3) 提供的构建参考。以上项目未对本实验作兼容性承诺。

内核保留上游 [GPL-2.0-only](../LICENSE) 及署名。本目录的 U-Boot 修改按 GPL-2.0-or-later 提供，[U-Boot 上游](https://github.com/u-boot/u-boot/tree/feb8913982e4462c01fd914271f92254a25dc101) 各文件以其原有许可和例外为准。外部依赖 `mkbootimg.py` 由 Android Open Source Project 编写，使用 [edk2-msm 保存的版本](https://github.com/edk2-porting/edk2-msm/blob/e1952621f419f8db60ed28271264e1b5184c571d/tools/mkbootimg.py)，保留 Apache-2.0 许可。
