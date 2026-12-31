#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
base="$HOME/.local/share"
kbd="$base/plasma/keyboard/layouts"
bin="$HOME/.local/bin"
auto="$HOME/.config/autostart/tinyasr-voice-osk.desktop"
for cmd in rustc python3 parecord sha256sum gzip; do command -v "$cmd" >/dev/null; done
for path in "$kbd" "$base/tinyasr" "$bin/tinyasr_cli" "$bin/tinyasr-voice-osk-daemon.py" "$auto"; do
    if [[ -e "$path" || -L "$path" ]]; then echo "Refusing to overwrite $path" >&2; exit 1; fi
done
test -f /usr/share/plasma/keyboard/layouts/zh_CN/main.qml
sha256sum -c SHA256SUMS
bash build.sh
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for f in zh.tzf silero_vad.onnx; do gzip -dc "upstream/models/$f.gz" > "$tmp/$f"; done
mkdir -p "$bin" "$base/plasma/keyboard" "$base/tinyasr" "$(dirname "$auto")"
cp -R /usr/share/plasma/keyboard/layouts "$kbd"
for layout in zh_CN fallback; do install -m 600 "$layout.qml" "$kbd/$layout/main.qml"; done
install -m 600 "$tmp/zh.tzf" "$tmp/silero_vad.onnx" Apache-2.0.txt SILERO-LICENSE "$base/tinyasr/"
install -m 700 tinyasr_cli "$bin/"
install -m 700 daemon.py "$bin/tinyasr-voice-osk-daemon.py"
cat > "$auto" <<ENTRY
[Desktop Entry]
Type=Application
Name=TinyASR Voice Keyboard
Exec=/usr/bin/python3 "$bin/tinyasr-voice-osk-daemon.py"
Terminal=false
ENTRY
echo 'Installed for current user. Log out and back in.'
