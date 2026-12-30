#!/bin/bash
set -euo pipefail

if [ "$EUID" -ne 0 ]; then
    echo "Please run with sudo."
    exit 1
fi

# Detect library directory
if [ -d /usr/lib/x86_64-linux-gnu/fcitx5 ]; then
    LIBDIR=/usr/lib/x86_64-linux-gnu/fcitx5
elif [ -d /usr/lib64/fcitx5 ]; then
    LIBDIR=/usr/lib64/fcitx5
elif [ -d /usr/lib/fcitx5 ]; then
    LIBDIR=/usr/lib/fcitx5
else
    echo "Cannot find fcitx5 addon library directory."
    exit 1
fi

PKGDATADIR=/usr/share/fcitx5
TABLEDIR=$PKGDATADIR/table

rm -f "$LIBDIR/ez75table.so"
rm -f "$PKGDATADIR/addon/ez75table.conf"
rm -f "$PKGDATADIR/inputmethod/ez75.conf"
rm -f "$TABLEDIR/ez75-main.ezdict"
rm -f "$TABLEDIR/ez75-zhuyin.ezdict"
rm -f "$TABLEDIR/ez75-lm.ezlm"
rm -f "$TABLEDIR/ez75-synth.ezdict"
rm -f "$TABLEDIR/ez75-ov-ori.main.dict"
rm -f "$TABLEDIR/ez75-zhuyin.dict"
rm -f "$TABLEDIR/ezphrase.txt"
rm -f "$TABLEDIR/NOTICE.md"
rm -f "$TABLEDIR/DICT_NOTICE.md"

# Remove icons
ICONDIR=/usr/share/icons/hicolor
for sizes in 16 22 24 48 64; do
    rm -f "$ICONDIR/${sizes}x${sizes}/apps/fcitx-easy-large.png"
done

# Update icon cache
if command -v gtk-update-icon-cache &>/dev/null; then
    gtk-update-icon-cache "$ICONDIR" &>/dev/null || true
fi

echo "Uninstalled. Restarting fcitx5..."
if [ -n "${SUDO_USER:-}" ]; then
    USER_UID="$(id -u "$SUDO_USER")"
    USER_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$USER_UID}"
    USER_ENV=()
    if [ -n "${WAYLAND_DISPLAY:-}" ]; then
        USER_ENV+=("WAYLAND_DISPLAY=$WAYLAND_DISPLAY")
    fi
    if [ -n "${DISPLAY:-}" ]; then
        USER_ENV+=("DISPLAY=$DISPLAY")
    elif [ -z "${WAYLAND_DISPLAY:-}" ]; then
        USER_ENV+=("DISPLAY=:0")
    fi
    if [ -d "$USER_RUNTIME_DIR" ]; then
        USER_ENV+=("XDG_RUNTIME_DIR=$USER_RUNTIME_DIR")
        if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
            USER_ENV+=("DBUS_SESSION_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS")
        elif [ -S "$USER_RUNTIME_DIR/bus" ]; then
            USER_ENV+=("DBUS_SESSION_BUS_ADDRESS=unix:path=$USER_RUNTIME_DIR/bus")
        fi
    fi
    su "$SUDO_USER" -c "env ${USER_ENV[*]} fcitx5-remote -e 2>/dev/null; sleep 1; env ${USER_ENV[*]} fcitx5 -d 2>/dev/null" || true
else
    fcitx5-remote -e 2>/dev/null || pkill fcitx5 2>/dev/null || true
    sleep 1
    fcitx5 -d 2>/dev/null || nohup fcitx5 >/dev/null 2>&1 &
fi

echo ""
echo "Done! 輕鬆輸入法2027 has been removed."
echo "Note: Personal learning data (~/.local/share/fcitx5/table/ez75-learning.tsv) was preserved."
