#!/bin/bash
set -euo pipefail

echo "=== Removing old libtable ez75 conf ==="
sudo rm -f /usr/share/fcitx5/inputmethod/ez75-ov-ori.conf

echo "=== Removing old addon ==="
sudo rm -f /usr/lib/x86_64-linux-gnu/fcitx5/ez75table.so
sudo rm -f /usr/share/fcitx5/addon/ez75table.conf
sudo rm -f /usr/share/fcitx5/inputmethod/ez75.conf

echo "=== Installing new addon ==="
cd /home/alphones/ez75-fcitx5/build
sudo make install

echo ""
echo "=== Restarting fcitx5 ==="
pkill fcitx5 2>/dev/null || true
sleep 1
fcitx5 -d 2>/dev/null || fcitx5 &

echo ""
echo "=== Done ==="
echo "Add '輕鬆2006 (addon)' in fcitx5 config tool."
echo "Also remove the old '輕鬆2006原味版' entry if it still shows up."
