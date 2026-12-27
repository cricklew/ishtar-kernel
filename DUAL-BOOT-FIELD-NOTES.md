# Xiaomi 13 Ultra Android + Fedora 双系统实机记录

> 实验记录，非通用安装教程。一次成功不代表其他设备、内存版本或系统版本可复现。解锁、分区、刷写和恢复都可能导致数据丢失或设备无法启动。操作前应备份并验证恢复途径，切勿重新锁定 Bootloader。

[查看引导源码、固定版本和离线构建方法](boot-reference/README.md)

## 致谢与来源

本项目 fork 自 [lesser-panda/ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel)，感谢作者及贡献者为 Xiaomi 13 Ultra 的 Linux 内核移植所做的工作。Fedora 软件包与设备支持来自 [lesser-panda/ishtar-packages](https://github.com/lesser-panda/ishtar-packages)。同时感谢 [ilovecnxx 的 Xiaomi 13 fuxi Linux 项目](https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3)，其 U-Boot 和设备移植经验提供了重要参考。这里记录的是独立实机实验，不代表上游项目支持此安装方式。

## 实测范围

2026 年 12 月，一台 16 GB / 512 GB ishtar，Bootloader 已解锁，Android 活动槽 A，Fedora 45，内核 7.4.0-1.20261221160845gite70af1e.fc45.aarch64。用户确认拔掉 Mac 数据线后，正常重启进入 Android，关机后按音量加和电源进入菜单，第一项进入 Fedora，第二项重启进入 Android。每条路径均为一次用户确认，尚无多次循环或跨设备验证。

本机 Android userdata 曾经缩小并经正式格式化，安装前的数据已被清除。另设 1 GiB ext4 启动分区和 127 GiB Btrfs 根分区。具体分区表和地址仅适用于该设备，不能照搬到其他手机。

## 踩过的坑

1. **临时启动成功不等于 recovery 分区能启动。** 同一个 U-Boot 镜像经 fastboot boot 可从内存启动 Fedora，但写入 recovery_a 后，按音量加启动却返回 Fastboot。不要把传输成功或 Booting OKAY 当作脱机启动验收。
2. **检查 recovery DTBO。** 引导日志显示 recovery 模式下 DTBO 魔数不匹配，接着报找不到设备树。最初 v1 镜像的 recovery DTBO 偏移为零，读到 Android 镜像头。修正版将该机原 dtbo_a 中的有效 DTBO 表打包到 recovery 镜像，设置正确大小和偏移。写入 recovery_a、完整回读校验后，脱机菜单和 Fedora 启动通过。该观察仅适用于本机固件和镜像，不能推断所有类似错误都有相同原因。
3. **Fastboot 失败后检查槽位。** 一次失败后，A 槽同时报告此前成功和当前不可启动。经检查并明确授权后重新指定 A 槽，回读确认可启动，再重启恢复 Android。切槽或重设槽位会改变启动元数据，可能造成回退或启动失败，先了解当前状态和恢复方案。
4. **设备树内存布局需匹配。** 本机 16 GB 硬件使用了按设备实际内存布局调整的 DTB。不要将其他容量机型或未经核对的 DTB 直接替换。
5. **启动文件的哈希要与菜单一致。** 早期一次失败由菜单引用旧 initrd 哈希造成。最终菜单从手机启动分区读取内核、DTB 和 initrd 并验证哈希，任何文件变动都需要重新适配和验证。自动内核更新不会自动更新这套自定义菜单。
6. **SELinux 不能靠关闭解决。** 安装后曾进行一次授权的 SELinux relabel，Fedora 随后正常启动，实测为 Enforcing。排查标签问题时保留安全策略并先核实原因。
7. **5 GHz 尚未解决。** 2.4 GHz 连接可用。无线地区数据库启动时曾加载失败，运行中重载并设置实际所在国家后可扫描到部分 5 GHz 网络，但目标网络未发现，5 GHz 关联与持久化均未通过。切勿使用错误国家码绕过当地频谱限制。
8. **分区号的进制会影响启动。** C 代码用十进制 31 检查 `ishtar_boot`，传给此版 U-Boot 的 `ext4load scsi` 时要写成十六进制 `1f`。旧源码的 `%d:31` 会把分区号指向十进制 49。实测版本使用 `%x:1f`。排查时分开核对 GPT 检查结果和传给加载命令的字符串，避免通过删除几何检查来掩盖问题。

## 维护注意事项

- 原始启动分区、recovery、GPT 与设备数据必须分别做好可验证的离机备份。设备专属固件、校准数据、密钥和私人信息不应公开。备份也不保证能通过 EDL 救砖。
- 本次方案将自定义菜单放在 recovery_a。正常启动默认 Android，Recovery 按键进入菜单。不要随意改写 misc、其他启动分区或切换槽位。Android OTA 可能覆盖 recovery 或改变启动链。
- 菜单固定校验启动文件。更新内核或 initrd 前，需要另行设计、测试启动文件及回退路径。上游项目的常规内核更新说明不能直接套用于此定制菜单。
- 测试期间 SSH 使用密钥认证，密码认证关闭，SELinux 保持 Enforcing。SSH 仅在可信局域网使用。
- OpenCode 2.6.7 与 ADB 37.0.1 在 Fedora 下验证可运行。OpenCode 账户登录和实际模型调用尚未验证。

本记录不发布设备镜像、固件、私有备份或一键刷写脚本。请参考上游许可和文档，独立评估硬件与数据风险。
