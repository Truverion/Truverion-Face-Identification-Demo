#!/usr/bin/env bash
# Sourced by run_all.sh after it changes to the project directory.
. /etc/os-release
case "${ID:-}:${VERSION_ID:-}" in
  ubuntu:22.04) helper=libimutils.so_for_ubuntu22 ;;
  *)
    echo "This launcher targets Ubuntu 22.04." >&2
    exit 1
    ;;
esac

if [[ ! -r "$ROOT/dependency/$helper" || ! -r "$ROOT/dependency/openvino/libopenvino.so" ]]; then
  echo "Add the SDK helper and OpenVINO runtime under dependency/ before launching." >&2
  exit 1
fi

mkdir -p "$ROOT/.native-libs"
ln -sfn "../dependency/$helper" "$ROOT/.native-libs/libimutils.so"
export LD_LIBRARY_PATH="$ROOT/.native-libs:$ROOT/dependency/openvino${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
