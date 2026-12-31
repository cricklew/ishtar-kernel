#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir upstream
rev=c2e03f26442ab2e4b9e14c3919a85eede2f86d84
while read -r digest file; do
    [[ "$file" == upstream/* ]] || continue
    mkdir -p "$(dirname "$file")"
    curl -fsSL "https://raw.githubusercontent.com/dkaraush/tinyasr/$rev/${file#upstream/}" -o "$file"
done < SHA256SUMS
sed -i -E 's|/home/[^/]+/projects/voice/|/example/|g' upstream/src/tinypar.rs
sed -i '1i// Modified for distribution: remove local test paths.' upstream/src/tinypar.rs
sha256sum -c SHA256SUMS
