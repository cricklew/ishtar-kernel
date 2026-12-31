#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
rustc --edition 2024 -O --cfg 'feature="std"' --crate-name tinyasr --crate-type rlib upstream/src/lib.rs -o libtinyasr.rlib
rustc --edition 2024 -O --extern tinyasr=libtinyasr.rlib tinyasr_cli.rs -o tinyasr_cli
