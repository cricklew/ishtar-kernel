# ishtar 实验性双系统引导源码

本目录记录单台 Xiaomi 13 Ultra 16 GB 设备的 U-Boot 启动实验。上层安装、分区和设备备份不在此目录。此方案尚未作为通用安装器发布，适配其他机型、存储布局、系统版本或内存容量之前需要独立设计和测试。

**重要**：构建、刷写和分区均可能导致数据丢失或无法开机。先确认备份和恢复方案，不要锁定 Bootloader。此目录没有刷写命令，也没有第三方设备镜像、固件、DTBO、密钥或个人数据。设备自身备份和构建生成物应保留在仓库之外。

## 来源与许可

内核参考 [lesser-panda/ishtar-kernel](https://github.com/lesser-panda/ishtar-kernel) 的 `e70af1ee8aded9153d5be5f93b98d95cc8a6cd8a` 及 [ishtar-packages](https://github.com/lesser-panda/ishtar-packages)。U-Boot 基于 [u-boot/u-boot](https://github.com/u-boot/u-boot) 的 `feb8913982e4462c01fd914271f92254a25dc101`，构建流程参考 [fuxi 项目](https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3)。感谢各上游作者及贡献者。U-Boot 修改遵循上游 GPL-2.0-or-later 许可，仓库上游内核部分保留其原有 GPL-2.0-only 许可。Android `mkbootimg.py` 为外部依赖，遵循其原有 Apache-2.0 许可。

## 文件

- `macc-ufs-ro.c` 与 `patch-readonly.py` 是构建所用的存储几何检查和 UFS/SCSI 写入限制源码。检查值为实测布局示例，不匹配时拒绝启动。不要简单删除检查。
- `storage-boot.example.env` 是已测试菜单的参考文本，包含本次启动文件长度和哈希。这些值不是其他安装的默认值。菜单 `reset` 返回 Android 仅在本次 misc 内容为空的状态下验证过。
- `uboot-reference.config` 是参考配置，环境路径已移除，编译时替换。`build-uboot.sh` 使用该配置和源码补丁。该整理后的构建脚本尚未重新完整构建和上机验证。
- `adapt-uboot-dtb.py` 与 `inspect-fdt.py` 是原本的离线设备树检查和 16 GB 内存布局适配工具，输入必须来自目标设备及匹配的开源设备树。适配依赖特定结构，遇到断言失败应停止分析。
- `package-recovery.py` 是整理后的离线打包工具，不访问手机。使用原始构建产物和本机私有输入时，其输出与已实测 Stage21 镜像 SHA-256 完全一致。此验证只覆盖打包步骤。

## 构建概览

1. 准备独立 Linux 构建环境和干净的 U-Boot 固定版本源码。已记录的参考环境是 Fedora aarch64、GCC 16.2.1、U-Boot 2027.01-rc1。原始源码归档 SHA-256 为 `16c525906d43ce03daa9e3f5f6d12dc4b9e63b0a52ff28905c81e9c07dd15a8d`。交叉编译可设置 `CROSS_COMPILE`。
2. 审核 `macc-ufs-ro.c` 里的 UFS 设备和各分区几何，与实际设备比对。准备单独的环境文件，更新三个启动文件的路径、十六进制长度和 SHA-256，并检查根分区与参数。`storage-boot.example.env` 和 C 中的数字只描述曾测试的布局。
3. 运行 `./build-uboot.sh /path/to/clean/u-boot /path/to/output /path/to/your.env`。它会修改所给 U-Boot 源码树，输出 `u-boot-nodtb.bin`。检查生成的配置、日志和环境。源码与工具链差异可能造成不同二进制，未证明可逐字节重建已安装二进制。
4. 从目标设备和与其匹配的内核来源准备 U-Boot 用 DTB、厂商匹配 DTB 以及设备自己的 DTBO 表。厂商数据及设备导出文件只留在本机。内存布局的正确性不能仅凭文件名判断。`adapt-uboot-dtb.py` 的输入次序是 Android 运行时设备树、待适配设备树、输出路径。对结果做充分审查。
5. 准备官方 AOSP `mkbootimg.py`，运行以下离线打包命令。按自身实际文件替换占位符，输出路径必须不存在。

```sh
python3 package-recovery.py --uboot /path/to/u-boot-nodtb.bin \
  --uboot-dtb /path/to/uboot.dtb --vendor-dtb /path/to/vendor.dtb \
  --dtbo /path/to/own-dtbo.img --mkbootimg /path/to/mkbootimg.py \
  --output /path/to/experimental-recovery.img
```

打包将 `gzip(U-Boot + U-Boot DTB)` 和厂商 DTB 合成 kernel 字段，将有效 DTBO 表放入 Android v1 recovery DTBO 字段。工具验证表结构和输出偏移，但不能验证实际硬件兼容性、AVB、分区布局或设备可恢复性。先在隔离环境评估，再进行授权的真实设备验证。不要将参考配置视为通用刷机方案。

## 验证记录和限制

Stage21 在一台 16 GB / 512 GB ishtar 上回读校验成功。用户确认拔线后 Android 默认启动、Recovery 菜单进入 Fedora、菜单返回 Android 各成功一次。重新打包工具在本机私有输入下产生与 Stage21 相同的哈希，未在其他设备测试。此 fork 尚未验证从公开源码和干净工具链完整重建相同 U-Boot，亦未测试重新构建镜像的启动。内核或 initrd 更新后需要重新审查菜单及恢复路径。
