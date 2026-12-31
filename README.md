# Xiaomi 13 Ultra · Android + Fedora

[硬件状态](HARDWARE-STATUS.md) · [中文语音键盘](voice-osk/README.md) · [离线源码与模型包](https://github.com/cricklew/ishtar-kernel/releases/tag/voice-osk-v1)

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
