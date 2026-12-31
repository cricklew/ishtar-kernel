# Plasma Keyboard 中文离线语音输入

在中文拼音或使用 fallback 的键盘上按住麦克风说话，松开后把中文写入当前输入框。可用于翻译软件，翻译由目标应用完成。识别时请保持焦点，最长 30 秒。录音经 parecord 以 16 kHz 单声道写到用户运行时目录，识别或取消后清理。目标应用可能自行联网。

## 安装与回退

下载[完整源码和离线模型包](https://github.com/cricklew/ishtar-kernel/releases/tag/voice-osk-v1)，解压后在 voice-osk 目录运行 `bash install.sh`。适配 Fedora 45 ARM64、Plasma Keyboard 6.8.4、Qt 6.12.1。需要 Bash、Python 3.10+、支持 2024 edition 的 Rust（测试为 1.100.1）、parecord、PipeWire Pulse、gzip 和 GNU coreutils。无需 root。脚本校验文件、编译、复制系统布局到用户目录并添加登录自启。已有对应文件时停止。重新登录后检查键盘。仓库单独下载源码时可先运行 `bash fetch.sh` 获取相同依赖。

回退时先移走安装器创建的 `~/.config/autostart/tinyasr-voice-osk.desktop` 并注销。再次登录后将下列新增项移出原目录，保留备份，再重新登录。用户布局会遮盖系统更新，升级前也需复核。

- `~/.local/share/plasma/keyboard/layouts` 和 `~/.local/share/tinyasr`
- `~/.local/bin/tinyasr_cli` 和 `~/.local/bin/tinyasr-voice-osk-daemon.py`
- 日志位于 `~/.local/state/tinyasr-voice-osk`

## 来源与限制

- [cricklew 移植](https://github.com/cricklew/ishtar-kernel) 基于 [KDE Plasma Keyboard](https://invent.kde.org/plasma/plasma-keyboard) 和 [Qt Virtual Keyboard](https://code.qt.io/cgit/qt/qtvirtualkeyboard.git/)。两份 QML 保留 Qt 署名，按 GPL-3.0-only 分发。守护进程和安装脚本采用 GPL-3.0-only。Rust 兼容入口采用 Apache-2.0。
- [Telegram TinyASR 模型](https://huggingface.co/TelegramMessenger/TinyASR) 与 [Rust 引擎及模型文件](https://github.com/dkaraush/tinyasr/tree/c2e03f26442ab2e4b9e14c3919a85eede2f86d84) 按 Apache-2.0 提供，保留上游说明及 [Silero VAD](https://github.com/snakers4/silero-vad) MIT 许可。中文与 VAD 文件解压后均与原机哈希一致。
- 原机可执行文件的 Rust 源码未找到。这里重写了兼容的常驻服务入口，已在 ARM64 上编译、加载模型并处理静音 WAV。公开版尚未完成全新安装和真人听写端到端验证。
- 公开版仅预加载模型，按键才录音。回环 HTTP 服务限制 Host、Origin 和自定义请求头，未提供本机进程身份认证。仅限可信单用户环境，勿转发端口，勿在密码或敏感输入框使用。异常退出后检查运行时目录残留。
