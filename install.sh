#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor"

install -d "$APPS" "$ICONS/scalable/apps"
sed "s|@ROOT@|$ROOT|g" "$ROOT/assets/pachelper.desktop" > "$APPS/pachelper.desktop"

install -m 644 "$ROOT/assets/pachelper.svg" "$ICONS/scalable/apps/pachelper.svg"
for size in 16 22 24 32 48 64 128 256; do
    install -Dm644 "$ROOT/assets/icons/pachelper-$size.png" \
        "$ICONS/${size}x${size}/apps/pachelper.png"
done

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS" >/dev/null 2>&1 || true
fi

if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 >/dev/null 2>&1 || true
fi

echo "PacHelper instalado no menu de aplicativos."
