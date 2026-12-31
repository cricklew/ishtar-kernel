# Xiaomi 13 Ultra · Android + Fedora

[English downloads and setup](#downloads-and-setup)

## 下载与使用

### Stage22 双系统引导离线构建包

用于在 Xiaomi 13 Ultra（ishtar）上构建 U-Boot rc5 双内核引导器。包内含 Stage22 与 Stage21 回退版的源码、工具和离线依赖。

**[直接下载 Stage22（90.16 MB）](https://github.com/cricklew/ishtar-kernel/releases/download/stage22/ishtar-stage22.tar.gz)** · [SHA-256 校验文件](https://github.com/cricklew/ishtar-kernel/releases/download/stage22/ishtar-stage22.tar.gz.sha256) · [发布说明](https://github.com/cricklew/ishtar-kernel/releases/tag/stage22)

在已准备好 U-Boot 编译依赖的 Linux 环境中解压并构建。实测环境为 Fedora 45 ARM64、GCC 16.2.1。

```bash
tar -xzf ishtar-stage22.tar.gz
cd ishtar-stage22
bash build.sh stage22
```

要重建 Stage21 回退版，在同一目录运行 `bash build.sh stage21`。构建得到 U-Boot 二进制。制作 Recovery 镜像还需使用与目标手机匹配的私有设备树输入。详见[构建与打包指南](stage22/README.md)和 [Stage21 回退说明](boot-reference/README.md)。

### TinyASR 中文离线语音输入包

用于在 Fedora Plasma Mobile 屏幕键盘上按住麦克风听写中文。包内含识别模型、源码和安装脚本。适配 Fedora 45 ARM64、Plasma Keyboard 6.8.4 和 Qt 6.12.1。

**[直接下载语音输入包（37.55 MB）](https://github.com/cricklew/ishtar-kernel/releases/download/voice-osk-v1/voice-osk-v1.tar.gz)** · [发布说明](https://github.com/cricklew/ishtar-kernel/releases/tag/voice-osk-v1)

在 Fedora 中准备 Rust、Python 3 和 parecord 等依赖后，以当前用户运行以下命令。安装后注销并重新登录。

```bash
tar -xzf voice-osk-v1.tar.gz
cd voice-osk
bash install.sh
```

遇到已有键盘布局或语音组件，安装脚本会停止以保留现有文件。完整依赖、回退步骤和测试范围见[语音输入说明](voice-osk/README.md)。

[硬件状态](HARDWARE-STATUS.md) · [双系统实机记录](DUAL-BOOT-FIELD-NOTES.md)

## Downloads and setup

### Stage22 offline dual-boot build kit

Build the U-Boot rc5 bootloader for the Xiaomi 13 Ultra (ishtar). The archive includes source, build scripts, pinned upstream dependencies, and the Stage21 fallback build. The reference build uses Fedora 45 ARM64 and GCC 16.2.1. Install the U-Boot build dependencies before starting.

[Download Stage22 (90.16 MB)](https://github.com/cricklew/ishtar-kernel/releases/download/stage22/ishtar-stage22.tar.gz) · [SHA-256 checksum](https://github.com/cricklew/ishtar-kernel/releases/download/stage22/ishtar-stage22.tar.gz.sha256)

```bash
sha256sum -c ishtar-stage22.tar.gz.sha256
tar -xzf ishtar-stage22.tar.gz
cd ishtar-stage22
bash build.sh stage22
```

The script prints the path to the built U-Boot binary. Recovery packaging requires a matching runtime FDT, kernel DTB, vendor DTB, and DTBO from your own device. Follow the README inside the archive for packaging. Keep RAM-only images for temporary boot tests.

To boot the older Fedora kernel from the Stage22 menu, choose the second entry (e70af1e) with its boot files intact. To rebuild the Stage21 bootloader itself, run `bash build.sh stage21` and follow the Stage21 packaging and recovery procedure with your original private inputs and verified backup.

[Stage22 build guide](https://github.com/cricklew/ishtar-kernel/tree/stage22/stage22) · [Stage21 fallback guide](https://github.com/cricklew/ishtar-kernel/tree/stage22/boot-reference)

### TinyASR offline Chinese voice input

Hold the microphone key on the Fedora Plasma Mobile keyboard to dictate Chinese locally. The archive includes the models, engine source, keyboard layouts, and installer. The reference environment is Fedora 45 ARM64 with Plasma Keyboard 6.8.4 and Qt 6.12.1. Install Rust (2024 edition support), Bash, Python 3.10+, parecord, PipeWire Pulse, gzip, and GNU coreutils first.

[Download TinyASR (37.55 MB)](https://github.com/cricklew/ishtar-kernel/releases/download/voice-osk-v1/voice-osk-v1.tar.gz)

```bash
tar -xzf voice-osk-v1.tar.gz
cd voice-osk
bash install.sh
```

Run the installer as your regular user, then log out and back in. The installer stops if it finds existing user keyboard layouts or voice components. ARM64 compilation, model loading, and a silent WAV test passed. Fresh-install live dictation remains to be tested.

[Dependencies and uninstall guide](https://github.com/cricklew/ishtar-kernel/blob/voice-osk-v1/voice-osk/README.md)

## 移植关系与致谢

- **内核上游** [lesser-panda/ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel) → **本分支** [cricklew/ishtar-kernel](https://github.com/cricklew/ishtar-kernel) → [后续公开 Fork](https://github.com/cricklew/ishtar-kernel/forks)。下游列表由 GitHub 动态维护。欢迎衍生项目在自己的 README 标明来源、基线提交及实机差异。
- **系统与引导参考** [ishtar-packages](https://github.com/lesser-panda/ishtar-packages)、[ilovecnxx 的 fuxi 移植](https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3)、[U-Boot](https://github.com/u-boot/u-boot)。
- **语音输入上游** [Plasma Keyboard](https://invent.kde.org/plasma/plasma-keyboard)、[TinyASR](https://github.com/dkaraush/tinyasr)、[Telegram 模型](https://huggingface.co/TelegramMessenger/TinyASR)、[Silero VAD](https://github.com/snakers4/silero-vad)。感谢各项目作者与贡献者。各组件保留独立许可。

> **[Stage22 双内核引导与构建 / U-Boot rc5](stage22/README.md)** · [Stage21 回退版本 / rc1](boot-reference/README.md) · [实机记录、踩坑与风险 / Field notes](DUAL-BOOT-FIELD-NOTES.md)
>
> This fork documents an independent Android + Fedora experiment on one Xiaomi 13 Ultra. Thanks to lesser-panda and all upstream contributors. The upstream kernel description follows.

# ishtar-kernel

Linux kernel patches and config for the **Xiaomi 13 Ultra** (codename *ishtar*, Snapdragon 8 Gen 2 / SM8550).

This repository holds a patch series on top of upstream **v7.4** and the tested kernel config. It is packaged
as `kernel-ishtar` by [ishtar-packages](https://github.com/lesser-panda/ishtar-packages), which builds Fedora RPMs
and publishes them as a dnf repository.

## Contents

| Path | What |
|---|---|
| `patches/series`, `patches/*.patch` | the patch series, applied in order with `patch -p1` |
| `config/ishtar.config` | the kernel config the patches were tested with |
| `config/source-commit` | development-tree commit the series was exported from |

## Patches

| # | Subsystem | Origin |
|---|---|---|
| 0001 | dt-bindings: board compatibles, panel, ST FTM5 touchscreen | fuxi port |
| 0002 | arm64 dts: Xiaomi 13 (fuxi) device trees | fuxi port |
| 0003 | arm64 dts: Xiaomi 13 Ultra (ishtar) | this project |
| 0004 | drm/panel: fuxi and ishtar AMOLED panels | fuxi port + this project |
| 0005 | drm/msm: DSI command mode and DP fixes | fuxi port + this project |
| 0006 | input: ST FTM5 touchscreen | fuxi port + this project |
| 0007 | net: IPA v5.5 / QRTR (modem data path) | fuxi port |
| 0008 | wifi: ath12k WCN7850 (rfkill quirk, regulatory) | fuxi port + this project |
| 0009 | ufs: SM8550 fixes | fuxi port |
| 0010 | soc/qcom: SCM, PDR, SMMU, eUSB2 repeater | fuxi port |
| 0011 | mfd: qcom-pm8008 without interrupt line | this project |
| 0012 | misc: fuxi camera power | fuxi port |
| 0013 | ASoC: qcom sc8280xp machine driver for the Xiaomi speakers/mics | fuxi port + this project |
| 0014 | power: qcom_battmgr for the Xiaomi firmware (charge limit, battery authentication, board temperature) | fuxi port + this project |

"fuxi port" is the Xiaomi 13 (fuxi) mainline port by ilovecnxx,
<https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3> (commit `0684649`); its kernel changes are
redistributed here under the kernel's GPL-2.0 with that attribution.

The series is generated from the development tree grouped by subsystem (not commit by commit) and is checked to
reproduce that tree exactly.

## Not included

No firmware. The ADSP, GPU and other signed vendor firmware stays on the phone and is used from there at runtime;
nothing proprietary is redistributed. The device tree has no Bluetooth address: each phone's own address has to be
set at runtime.

## Status

Early. Booted from RAM (`fastboot boot`) on one phone: display, touch, GPU, Wi-Fi, Bluetooth, audio, USB-C (incl.
DisplayPort), battery/charging incl. USB PD, sensors. Not yet installed to storage; no camera, modem, NFC,
fingerprint.

## License

GPL-2.0-only, as the Linux kernel (see `LICENSE`).
