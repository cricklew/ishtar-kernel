# Xiaomi 13 Ultra（ishtar）Fedora 硬件状态

单机记录 · 16 GB / 512 GB · Fedora 45 aarch64 · Plasma Mobile · Stage22 · 内核 `7.4.0-1.20261221190334git86dac30.fc45.aarch64` · SELinux Enforcing

**Adreno 740 已用于 OpenGL 渲染。** Wayland 和 GBM 均报告 Freedreno FD740。Vulkan 已枚举到 Turnip，视频编解码器仍未见可用节点。这三项需要分别验收。

以下依据设备实测报告和服务状态。已识别表示软件能看到设备或接口，未发现表示本次环境没有足够的可用证据。结论仅限此版本和配置。

## Stage22 实机核验

- **启动与回退**　正常开机进入 Android。关机后按音量加和电源，脱机进入 [U-Boot v2027.01-rc5](https://github.com/u-boot/u-boot/releases/tag/v2027.01-rc5)。第一项启动 Fedora `86dac30`，第二项保留 `e70af1e` 回退入口，第三项为 `Restart Android`。本轮未单独复测回退项。
- **回读**　据实机回读记录，`recovery_a` 前 15,790,080 字节与本机 Stage22 镜像逐字节一致。本地复核文件长度及 SHA-256 均吻合。`misc` 开头 64 字节全零，仅说明该范围的读数。
- **关机**　已在关闭蓝牙时验证正常关机。对应 [ath12k E092 修复](https://github.com/lesser-panda/ishtar-kernel/commit/86dac308f2628243a129d12d81eb614785b4b3da)，另见[上游测试记录 #9](https://github.com/lesser-panda/ishtar-packages/issues/9)。
- **服务**　SELinux 保持 Enforcing，sshd 已设为开机启动且正在运行。仅在可信网络使用密钥认证。
- **版本范围**　[Stage22 构建方法](stage22/README.md)对应 rc5，另保留 [Stage21 回退版本](boot-reference/README.md)（rc1）。下面未特别标注复测的图形及外设数据来自原 `e70af1e` 内核和 Mesa 26.3.2。

## 其他上游版本（2026-12-31）

| 组件 | 上游进展 | 本项目状态 |
|---|---|---|
| Fedora 设备包与移植参考 | [ishtar-packages · 54dc35a](https://github.com/lesser-panda/ishtar-packages/commit/54dc35af19b16481dcde760e2d45da34948850ab) 和 [fuxi · 0684649](https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3/commit/068464957e4339dff81e9a7abf3ed9dfd20ac67f) | 默认分支与本地参考源码一致 |
| 语音键盘 | [TinyASR · c2e03f2](https://github.com/dkaraush/tinyasr/commit/c2e03f26442ab2e4b9e14c3919a85eede2f86d84) 与 [Plasma Keyboard 6.8.4](https://invent.kde.org/plasma/plasma-keyboard/-/tags/v6.8.4) | TinyASR 主分支与离线包基线一致，Plasma Keyboard 6.8 系列未见更新标签 |

**升级提醒**　这套双系统菜单固定校验内核、initrd 和设备树。测试新内核前先核对加载路径、长度、哈希和回退方案，避免直接照搬上游的一次性启动步骤。

## 图形和交互

| 项目 | 状态 | 实测依据与限制 |
|---|---|---|
| DRM 与 OpenGL | 已验证 | msm、msm_dpu，card1、renderD128。挂载根分区后加载 A740 SQE 和 GMU 固件。OpenGL 4.6 / GLES 3.2，渲染器 FD740 |
| Vulkan | 已识别 | vulkaninfo 显示 Turnip Adreno 740、1.4.363。未测持续负载 |
| 视频编解码 | 未发现 | 无 /dev/video*，未验证 Iris / Venus 硬解。播放器应单独检查实际解码后端 |
| 内屏和背光 | 已验证 | DSI-1，1440×3200，当前 120 Hz、3 倍缩放，另列 90/60 Hz，亮度范围 0–4095。VRR、HDR、广色域未验证 |
| 触摸与按键 | 已验证 | ST FTM5 多点触控、电源和音量键。唤醒时偶见 DSI stale test pattern 和 FTM5 event f3 12 |
| 中文语音输入 | 原机可用 | [TinyASR 键盘移植](voice-osk/README.md) 支持按住说话。公开版测试范围见组件说明 |

## 存储、电源与外设

| 项目 | 状态 | 实测依据与限制 |
|---|---|---|
| UFS | 已验证 | 内置存储读写、Btrfs 根分区及脱机双系统启动通过，见[引导记录](DUAL-BOOT-FIELD-NOTES.md) |
| CPU 与温控 | 已识别 | qcom-cpufreq-hw，47 个 thermal zone，列出 s2idle 和 deep。未测长期待机功耗 |
| 音频 | 部分验证 | ADSP 运行，WCD938x、ALSA、PipeWire 枚举扬声器、底部麦克风、耳机和 DP 音频。耳机阻抗检测偶有告警，未逐路验收 |
| 电池与 USB-C | 部分验证 | qcom-battmgr 可读电量、电流、电压与温度。已见 USB、无线供电、UCSI、USB 网络和 DP 接口。无线充电、外接显示器待实测 |
| Wi-Fi | 部分验证 | Stage22 启动时未见 regulatory.db 加载错误。此前 2.4 GHz 可用，曾扫描到部分 5 GHz 网络。5 GHz 关联、地区码持久化及 6 GHz 仍待验证 |
| 蓝牙 | 初始化通过 | Stage22 开机加载 `qca/hmtbtfw20.tlv` 和 `qca/hmtnv20.bin`，固件 `BTFW.HAMILTON.2.0.1-00349-WOS_PATCHZ-2`，控制器报告 Bluetooth 5.4（0x0d）。`ishtar-bdaddr.service` 执行成功，实机记录确认地址稳定，控制器已上电。配对、重连和音频待测 |
| 运动与环境传感器 | 待实测 | hexagonrpcd 和 iio-sensor-proxy 查询时均为 active。上游通过 ADSP、libssc 和 SSC 代理访问传感器，仅看 IIO 节点不足以判定。旋转、光感、距离、陀螺仪和指南针需逐项验证 |

## 尚未确认可用

- 蜂窝网络未见 MPSS 启动、ModemManager 设备或 WWAN 接口，通话、短信和流量均未验证。
- 摄像头未见 video 或 media 节点。指纹、NFC、红外、振动和闪光灯未验证可用。
- 未见 CDSP 启动，尚无 NPU 推理测试结果。

## 复测与协作

提交复测时请说明机型、内存、内核和 Mesa 版本，区分枚举结果、实际操作和异常。传感器可参考[上游服务说明](https://github.com/lesser-panda/ishtar-packages/blob/main/docs/COMMANDS.md)，用 monitor-sensor 观察旋转和光线变化。请去除地址、账号、序列号、网络名称及私人日志，不要上传设备导出文件。

[返回项目和上下游链接](README.md)
