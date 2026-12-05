#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
. /etc/os-release

if [[ "${ID:-}:${VERSION_ID:-}:$(uname -m)" != ubuntu:22.04:x86_64 ]]; then
  echo "This installer targets Ubuntu 22.04 x86-64." >&2
  exit 1
fi

missing=()
[[ -r engine/header.py ]] || missing+=(engine/header.py)
[[ -r engine/librecognition_v6.so ]] || missing+=(engine/librecognition_v6.so)
[[ -d engine/bin ]] || missing+=(engine/bin/)
[[ -r dependency/openvino/libopenvino.so ]] || missing+=(dependency/openvino/libopenvino.so)
[[ -r dependency/libimutils.so_for_ubuntu22 ]] || missing+=(dependency/libimutils.so_for_ubuntu22)
if (( ${#missing[@]} )); then
  printf 'Missing SDK path: %s\n' "${missing[@]}" >&2
  echo "Copy your Linux SDK engine/ and dependency/ folders into $ROOT." >&2
  exit 2
fi

sudo apt-get update
sudo apt-get install -y python3-venv libcurl4 libssl3 libtbb12
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

echo "Setup complete. Configure FR_LICENSE_KEY or add your authorized license.txt."
echo "Run ./run_all.sh to launch the demo and API."
