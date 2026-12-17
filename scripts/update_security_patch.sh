#!/usr/bin/env bash
# Repeatable monthly security patch & prop updater for PixelOS daisy ext4 system.pixelos.img
# Usage: sudo bash scripts/update_security_patch.sh YYYY-MM-DD
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: Run with sudo: sudo bash $0 YYYY-MM-DD"
    exit 1
fi

PATCH_DATE="${1:-}"
if ! [[ "$PATCH_DATE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    echo "Usage: sudo bash $0 YYYY-MM-DD  (e.g., 2026-12-05)"
    exit 1
fi

ROOT="/home/riajul/Pictures/Google pixelOS for daisy"
IMG="$ROOT/out/system.pixelos.img"
MNT="/mnt/pixelos_patch"

mkdir -p "$MNT"
cleanup() { umount "$MNT" 2>/dev/null || true; rmdir "$MNT" 2>/dev/null || true; }
trap cleanup EXIT

mount -t ext4 -o loop,rw "$IMG" "$MNT"

for PROP in "$MNT/system/build.prop" "$MNT/system/product/etc/build.prop" "$MNT/system/system_ext/etc/build.prop"; do
    if [ -f "$PROP" ] && grep -q "ro.build.version.security_patch=" "$PROP"; then
        XATTR=$(python3 -c "import os; print(os.getxattr('$PROP', 'security.selinux').decode('latin1'))" 2>/dev/null || echo "")
        sed -i "s/^ro\.build\.version\.security_patch=.*/ro.build.version.security_patch=${PATCH_DATE}/" "$PROP"
        chmod 0644 "$PROP"
        chown 0:0 "$PROP"
        if [ -n "$XATTR" ]; then
            python3 -c "import os; os.setxattr('$PROP', 'security.selinux', b'u:object_r:system_file:s0\x00')"
        fi
        echo "Updated $PROP -> $PATCH_DATE"
    fi
done

sync
umount "$MNT"
e2fsck -fy "$IMG" || true
sha256sum "$IMG" > "${IMG}.sha256sum"
echo "Done. Checksum written to ${IMG}.sha256sum"
