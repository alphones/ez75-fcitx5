#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

if [ $# -ge 1 ] && [ -n "${1:-}" ]; then
    VERSION="${1#v}"
else
    VERSION="$(sed -nE 's/^[[:space:]]*project\(ez75table[[:space:]]+VERSION[[:space:]]+([^[:space:])]+).*/\1/p' "$ROOT_DIR/CMakeLists.txt" | head -n 1)"
    if [ -z "$VERSION" ]; then
        echo "Error: Failed to parse VERSION from CMakeLists.txt." >&2
        exit 1
    fi
fi

if [[ ! "$VERSION" =~ ^[0-9A-Za-z._-]+$ ]]; then
    echo "Error: Invalid version string '$VERSION'. Allowed characters: [0-9A-Za-z._-]" >&2
    exit 1
fi

CONF_VERSION="$(sed -nE 's/^Version=([^[:space:]]+)$/\1/p' "$ROOT_DIR/ez75table.conf" | head -n 1 || true)"
if [ -n "$CONF_VERSION" ] && [ "$CONF_VERSION" != "$VERSION" ]; then
    echo "Warning: ez75table.conf Version=$CONF_VERSION differs from package version $VERSION" >&2
fi

ARCH="${ARCH:-$(uname -m)}"
PKG_NAME="ez75-fcitx5-v${VERSION}-linux-${ARCH}"
OUT_DIR="$ROOT_DIR/dist"
ARCHIVE_NAME="${PKG_NAME}.tar.gz"

REQUIRED_FILES=(
    "deploy.sh"
    "uninstall.sh"
    "ez75table.so"
    "ez75table.conf"
    "ez75.conf"
    "ez75-main.ezdict"
    "ez75-zhuyin.ezdict"
    "ez75-lm.ezlm"
    "LICENSE"
    "ezphrase.txt"
    "NOTICE.md"
    "README.md"
    "docs/USER_GUIDE.md"
)

for f in "${REQUIRED_FILES[@]}"; do
    if [ ! -f "$ROOT_DIR/$f" ]; then
        echo "Error: Missing required file: $ROOT_DIR/$f" >&2
        exit 1
    fi
done

for d in "icons/hicolor" "docs/images"; do
    if [ ! -d "$ROOT_DIR/$d" ]; then
        echo "Error: Missing required directory: $ROOT_DIR/$d" >&2
        exit 1
    fi
done

if command -v nm &>/dev/null; then
    if ! nm -D "$ROOT_DIR/ez75table.so" | grep -q fcitx_addon_factory_instance; then
        echo "Error: ez75table.so is missing exported symbol fcitx_addon_factory_instance" >&2
        exit 1
    fi
fi

STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"' EXIT

PKG_DIR="$STAGE_DIR/$PKG_NAME"
mkdir -p "$PKG_DIR/docs/images"

cp "$ROOT_DIR/deploy.sh" \
   "$ROOT_DIR/uninstall.sh" \
   "$ROOT_DIR/ez75table.so" \
   "$ROOT_DIR/ez75table.conf" \
   "$ROOT_DIR/ez75.conf" \
   "$ROOT_DIR/ez75-main.ezdict" \
   "$ROOT_DIR/ez75-zhuyin.ezdict" \
   "$ROOT_DIR/ez75-lm.ezlm" \
   "$ROOT_DIR/README.md" \
   "$ROOT_DIR/LICENSE" \
   "$ROOT_DIR/ezphrase.txt" \
   "$ROOT_DIR/NOTICE.md" \
   "$PKG_DIR/"

cp "$ROOT_DIR/docs/USER_GUIDE.md" "$PKG_DIR/docs/"
cp "$ROOT_DIR/docs/images/"*.png "$PKG_DIR/docs/images/"

for sizes in 16 22 24 48 64; do
    icon_src="$ROOT_DIR/icons/hicolor/${sizes}x${sizes}/apps/fcitx-easy-large.png"
    if [ -f "$icon_src" ]; then
        mkdir -p "$PKG_DIR/icons/hicolor/${sizes}x${sizes}/apps"
        cp "$icon_src" "$PKG_DIR/icons/hicolor/${sizes}x${sizes}/apps/fcitx-easy-large.png"
    fi
done

GIT_COMMIT="$(git -C "$ROOT_DIR" rev-parse --short HEAD 2>/dev/null || echo "unknown")"
cat > "$PKG_DIR/VERSION" <<EOF
version=$VERSION
arch=$ARCH
commit=$GIT_COMMIT
EOF

chmod 755 "$PKG_DIR/deploy.sh" "$PKG_DIR/uninstall.sh" "$PKG_DIR/ez75table.so"

mkdir -p "$OUT_DIR"
tar -czf "$OUT_DIR/$ARCHIVE_NAME" -C "$STAGE_DIR" "$PKG_NAME"
(cd "$OUT_DIR" && sha256sum "$ARCHIVE_NAME" > "${ARCHIVE_NAME}.sha256")

ARCHIVE_SIZE="$(du -h "$OUT_DIR/$ARCHIVE_NAME" | cut -f1)"
ARCHIVE_SHA256="$(cut -d' ' -f1 "$OUT_DIR/${ARCHIVE_NAME}.sha256")"

echo "Created: $OUT_DIR/$ARCHIVE_NAME ($ARCHIVE_SIZE)"
echo "SHA256:  $ARCHIVE_SHA256"
echo "Checksum file: $OUT_DIR/${ARCHIVE_NAME}.sha256"
