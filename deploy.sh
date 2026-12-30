#!/bin/bash
set -euo pipefail

if [ "$EUID" -ne 0 ]; then
    echo "Please run with sudo."
    exit 1
fi

DIR="$(cd "$(dirname "$0")" && pwd)"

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

# Backup old files (including retired v1.0 artifacts) if they exist
BACKUP=$DIR/backup
mkdir -p "$BACKUP"
for f in \
    "$LIBDIR/ez75table.so" \
    "$PKGDATADIR/addon/ez75table.conf" \
    "$PKGDATADIR/inputmethod/ez75.conf" \
    "$TABLEDIR/ez75-main.ezdict" \
    "$TABLEDIR/ez75-zhuyin.ezdict" \
    "$TABLEDIR/ez75-lm.ezlm" \
    "$TABLEDIR/ez75-synth.ezdict" \
    "$TABLEDIR/ez75-ov-ori.main.dict" \
    "$TABLEDIR/ez75-zhuyin.dict" \
    "$TABLEDIR/DICT_NOTICE.md"; do
    if [ -f "$f" ]; then
        mv "$f" "$BACKUP/"
    fi
done

mkdir -p "$PKGDATADIR/addon" "$PKGDATADIR/inputmethod" "$TABLEDIR"

cp "$DIR/ez75table.so" "$LIBDIR/"
cp "$DIR/ez75table.conf" "$PKGDATADIR/addon/"
cp "$DIR/ez75.conf" "$PKGDATADIR/inputmethod/"
cp "$DIR/ez75-main.ezdict" "$TABLEDIR/"
[ -f "$DIR/ez75-zhuyin.ezdict" ] && cp "$DIR/ez75-zhuyin.ezdict" "$TABLEDIR/"
[ -f "$DIR/ez75-lm.ezlm" ] && cp "$DIR/ez75-lm.ezlm" "$TABLEDIR/"
[ -f "$DIR/ezphrase.txt" ] && cp "$DIR/ezphrase.txt" "$TABLEDIR/"
[ -f "$DIR/NOTICE.md" ] && cp "$DIR/NOTICE.md" "$TABLEDIR/"

# Install icons
ICONDIR=/usr/share/icons/hicolor
for sizes in 16 22 24 48 64; do
    src="$DIR/icons/hicolor/${sizes}x${sizes}/apps/fcitx-easy-large.png"
    if [ -f "$src" ]; then
        mkdir -p "$ICONDIR/${sizes}x${sizes}/apps"
        cp "$src" "$ICONDIR/${sizes}x${sizes}/apps/fcitx-easy-large.png"
    fi
done

# Update icon cache
if command -v gtk-update-icon-cache &>/dev/null; then
    gtk-update-icon-cache "$ICONDIR" &>/dev/null || true
fi

echo "Installed. Restarting fcitx5..."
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
echo "Done! Open fcitx5 config -> add '輕鬆輸入法2027'"
echo "Backups saved to: $BACKUP"
