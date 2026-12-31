# Stage22 · Xiaomi 13 Ultra 原生 Fedora 双内核引导

[实机记录](../HARDWARE-STATUS.md) · [Stage21 回退源码](../boot-reference/README.md) · [Stage21 固定快照](https://github.com/cricklew/ishtar-kernel/tree/a6b778a4c0aeaa42e53d93ecd30d4f23313c3134/boot-reference)

本目录提供 U-Boot v2027.01-rc5 的增量源码、配置、双内核菜单和离线打包工具。仅在一台已解锁、活动槽 A 的 16 GB / 512 GB ishtar 上验证过原版 Stage22。保留 Android 默认启动。关机后按音量加和电源，出现 MI 标志松开，用音量键选择，短按电源确认。

| 菜单顺序 | 作用 | ext4 启动分区内路径 |
|---|---|---|
| 1 | Fedora 7.4.0，86dac30，E092 | `/macc-e092/` |
| 2 | Fedora 7.4.0，e70af1e，旧内核回退 | `/macc/` |
| 3 | Restart Android | 执行 reset |
| 4 | Board information | 显示板级信息 |

**两种回退有区别。** 第二项仍运行 rc5，只选择旧内核，需保留旧目录里的 linux、initrd 和 ishtar-16gb.dtb。本轮未单独复测第二项。若要重建原 rc1 引导器，使用独立的 Stage21 目录及原私有输入。Stage21 的第二项才是返回 Android。不要混用两个版本的配置、环境文件或构建脚本。

## 1. 只用公开源码重建 U-Boot

从仓库根目录启动 Bash。使用 Fedora 45 aarch64、GCC 16.2.1、binutils、GNU make、Python 3、Bison、Flex、dtc、U-Boot 常规主机开发依赖、curl、tar 和 sha256sum。勿启用 Python 优化模式。使用不含空格的工作路径。构建会修改解压副本，每次都要用新源码和空输出目录。

```bash
set -euo pipefail
cd stage22
work=$(mktemp -d)
echo "$work"
rev=904d52b8cc8ae5e7983fc2a328a1fde200702c93
curl -fLsS "https://codeload.github.com/u-boot/u-boot/tar.gz/$rev" -o "$work/src.tar.gz"
echo "7113571813f7f8cfb9aa923c1845299311f4fcee04816fc1af68331f49d0050d  $work/src.tar.gz" | sha256sum -c -
mkdir "$work/src"
tar -xzf "$work/src.tar.gz" --strip-components=1 -C "$work/src"
bash build-uboot.sh "$work/src" "$work/out" storage-boot.example.env
echo "27f550a918081893c401f85a2c58b04f8393b74f18a9f57665f9320fe4e317da  $work/out/u-boot-nodtb.bin" | sha256sum -c -
```

`build-uboot.sh` 固定构建时间，应用 `patch-readonly.py`，加入 `macc-ufs-ro.c`，从 `uboot-reference.config` 生成配置并检查关键选项。rc5 直接嵌入示例菜单，不需要 Stage21 的字段填充。编译出现未使用的 SCSI 写入辅助函数和链接器 execstack 警告，未作安全审计。

## 2. 用自己的输入离线打包

继续使用上述工作目录。以下文件必须由构建者在仓库外准备。运行时 FDT 来自目标设备，开源 DTB 对应 86dac30 内核，厂商基础 DTB 需匹配 SoC 版本，DTBO 表需匹配本机固件。若分两台机器操作，先按上文目录结构复制已校验的 U-Boot 文件并重新设置 work。打包需 Python 3.9 或以上。

```bash
private=/path/to/private-inputs
python3 inspect-fdt.py "$private/runtime.dtb" "$private/sm8550-xiaomi-ishtar-86dac30.dtb"
python3 adapt-uboot-dtb.py "$private/runtime.dtb" "$private/sm8550-xiaomi-ishtar-86dac30.dtb" "$work/uboot.dtb"
python3 inspect-fdt.py "$work/uboot.dtb"
```

只支持本次 16 GB 内存节点结构。人工检查板号、内存和 framebuffer；任何断言失败或布局不符都应停止。U-Boot 控制设备树与两个菜单项加载的 Linux 设备树各有用途，需分别核对。

```bash
curl -fLsS https://raw.githubusercontent.com/edk2-porting/edk2-msm/e1952621f419f8db60ed28271264e1b5184c571d/tools/mkbootimg.py -o "$work/mkbootimg.py"
echo "2a8d05d34110f66c463668f43fc812ce2e46e66459c347eaadb080271df69aa8  $work/mkbootimg.py" | sha256sum -c -
python3 package-recovery.py --uboot "$work/out/u-boot-nodtb.bin" \
  --uboot-dtb "$work/uboot.dtb" --vendor-dtb "$private/vendor.dtb" \
  --dtbo "$private/own-dtbo.img" --mkbootimg "$work/mkbootimg.py" \
  --ram-output "$work/RAM-ONLY.img" --output "$work/recovery.img"
```

**RAM-ONLY.img 仅供内存测试，禁止刷写。** 可省略 `--ram-output` 及其路径。Recovery 文件使用 Android v1 头、4096 字节页和有效 DTBO 表。打包器检查 DTBO 表、偏移和载荷，拒绝覆盖现有文件。它无法判断 AVB、硬件兼容性或设备可恢复性。

## 3. 复现结果与限制

从干净源码原生编译，用本机私有输入经 macOS Python 3.9.6 适配 DTB 并打包。以下文件均已与原 Stage22 产物逐字节比对通过。重新构建后未刷机。参考哈希只适用于相同输入与工具链，镜像哈希不覆盖整分区。

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| u-boot-nodtb.bin | 1456312 | `27f550a918081893c401f85a2c58b04f8393b74f18a9f57665f9320fe4e317da` |
| RAM-ONLY.img | 1060864 | `fe76e004745696fa491c98d8a24329ca077c7d1adba6ff389f76d4b923c6ef23` |
| recovery.img | 15790080 | `70a94f4c19cc1c1767402dd14ca6aef7cfc4479525565ab869de68daf10af7cc` |

示例检查 6 个存储设备及第 29–32 分区几何。第 31 分区在 U-Boot 参数中写成十六进制 1f。UFS/SCSI 写限制仅覆盖该引导路径，Fedora 启动后根分区可写。适配时在仓库外复制菜单，按实际布局审核 C 检查、两组路径、十六进制长度、SHA-256、booti 的 initrd 长度和根分区参数。不要删除检查或照搬分区表。此处不安装 Fedora、不提供刷写命令。错误操作可能丢失数据或导致无法开机，请先验证离机备份和恢复路径。

## 来源与许可

感谢 [U-Boot rc5](https://github.com/u-boot/u-boot/tree/904d52b8cc8ae5e7983fc2a328a1fde200702c93)、[lesser-panda 内核移植](https://github.com/lesser-panda/ishtar-kernel/commit/86dac308f2628243a129d12d81eb614785b4b3da)、[ishtar-packages](https://github.com/lesser-panda/ishtar-packages) 和 [ilovecnxx 的 fuxi 项目](https://github.com/ilovecnxx/xiaomi13-fuxi-linux-ubuntu26.10-kernel7.3)。本目录沿用 Stage21 的 U-Boot 修改许可 GPL-2.0-or-later。上游文件保留各自许可和例外，内核遵循 [GPL-2.0-only](../LICENSE)。[AOSP mkbootimg 副本](https://github.com/edk2-porting/edk2-msm/blob/e1952621f419f8db60ed28271264e1b5184c571d/tools/mkbootimg.py) 为外部 Apache-2.0 依赖。
