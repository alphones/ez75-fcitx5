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

# Backup old files if they exist
BACKUP=$DIR/backup
mkdir -p "$BACKUP"
[ -f $LIBDIR/ez75table.so ] && mv $LIBDIR/ez75table.so $BACKUP/
[ -f $PKGDATADIR/addon/ez75table.conf ] && mv $PKGDATADIR/addon/ez75table.conf $BACKUP/
[ -f $PKGDATADIR/inputmethod/ez75.conf ] && mv $PKGDATADIR/inputmethod/ez75.conf $BACKUP/
[ -f $TABLEDIR/ez75-ov-ori.main.dict ] && mv $TABLEDIR/ez75-ov-ori.main.dict $BACKUP/

mkdir -p $TABLEDIR

cp "$DIR/ez75table.so" $LIBDIR/
cp "$DIR/ez75table.conf" $PKGDATADIR/addon/
cp "$DIR/ez75.conf" $PKGDATADIR/inputmethod/
cp "$DIR/ez75-ov-ori.main.dict" $TABLEDIR/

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
if [ -n "$SUDO_USER" ]; then
    su "$SUDO_USER" -c "fcitx5-remote -e 2>/dev/null; sleep 1; DISPLAY=\":0\" fcitx5 -d 2>/dev/null" || true
else
    fcitx5-remote -e 2>/dev/null || pkill fcitx5 2>/dev/null || true
    sleep 1
    fcitx5 -d 2>/dev/null || nohup fcitx5 >/dev/null 2>&1 &
fi

echo ""
echo "Done! Open fcitx5 config -> add '輕鬆2006原味版'"
echo "Backups saved to: $BACKUP"
