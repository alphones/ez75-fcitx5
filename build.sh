#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p build
cd build

cmake .. -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr \
    -DFCITX_INSTALL_USE_FCITX_SYS_PATHS=On

make -j$(nproc)

echo ""
echo "Build successful. Installing..."
sudo make install

echo ""
echo "Restarting fcitx5..."
pkill fcitx5 2>/dev/null || true
sleep 1
fcitx5 -d 2>/dev/null || fcitx5 &

echo ""
echo "Done! Add '輕鬆2006原味版' in fcitx5 config tool."
