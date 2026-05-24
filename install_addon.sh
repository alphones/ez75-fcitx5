#!/bin/bash
set -euo pipefail

cd /home/alphones/ez75-fcitx5/build
sudo make install

echo ""
echo "Restarting fcitx5..."
pkill fcitx5 2>/dev/null || true
sleep 1
fcitx5 -d 2>/dev/null || fcitx5 &

echo ""
echo "Done! Now add '輕鬆2006原味版' in fcitx5 config tool."
