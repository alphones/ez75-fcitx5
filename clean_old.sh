#!/bin/bash
set -euo pipefail

echo "=== Removing old libtable ez75 ==="
sudo rm -f /usr/share/fcitx5/table/ez75-ov-ori.main.dict
sudo rm -f /usr/share/fcitx5/inputmethod/ez75-ov-ori.conf

echo "=== Removing old addon ==="
sudo rm -f /usr/lib/x86_64-linux-gnu/fcitx5/ez75table.so
sudo rm -f /usr/share/fcitx5/addon/ez75table.conf
sudo rm -f /usr/share/fcitx5/inputmethod/ez75.conf

echo "=== Done ==="
