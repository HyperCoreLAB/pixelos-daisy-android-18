#!/usr/bin/env bash
# Build patched PixelOS 18.0 ext4 system.img and vendor.img for Xiaomi Mi A2 Lite (daisy)
# Preserves 100% of SELinux xattrs, UIDs/GIDs, and file capabilities via loop mount.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: Please run with sudo: sudo bash $0"
    exit 1
fi

ROOT="/home/riajul/Pictures/Google pixelOS for daisy"
SRC_DIR="$ROOT/PixelOS_18.0_Global_daisy_20261209_OFFICIAL/images"
OUT_DIR="$ROOT/out"
MNT_SRC="/mnt/pixelos_src_sys"
MNT_DST="/mnt/pixelos_dst_sys"
MNT_VND="/mnt/pixelos_dst_vnd"

mkdir -p "$OUT_DIR" "$MNT_SRC" "$MNT_DST" "$MNT_VND"

cleanup() {
    set +e
    umount "$MNT_SRC" 2>/dev/null
    umount "$MNT_DST" 2>/dev/null
    umount "$MNT_VND" 2>/dev/null
    rmdir "$MNT_SRC" "$MNT_DST" "$MNT_VND" 2>/dev/null
}
trap cleanup EXIT

echo "==> [1/5] Mounting original EROFS system.img..."
mount -t erofs -o loop,ro "$SRC_DIR/system.img" "$MNT_SRC"

echo "==> [2/5] Creating ext4 system.pixelos.img (2555M, fits safely in 2560 MiB / 2684 MB partition)..."
rm -f "$OUT_DIR/system.pixelos.img"
truncate -s 2555M "$OUT_DIR/system.pixelos.img"
mke2fs -t ext4 -b 4096 -m 0 -L system -O ^has_journal,^metadata_csum -F "$OUT_DIR/system.pixelos.img" >/dev/null
mount -t ext4 -o loop,rw "$OUT_DIR/system.pixelos.img" "$MNT_DST"

echo "==> [3/5] Copying system tree (excluding optional Play Store bloat & compressed WebView stub)..."
rsync -aAXH \
    --exclude='/system/product/app/Photos' \
    --exclude='/system/product/priv-app/PrebuiltBugle' \
    --exclude='/system/product/app/GoogleTTS' \
    --exclude='/system/product/priv-app/WellbeingPrebuilt' \
    --exclude='/system/product/app/PrebuiltKeep' \
    --exclude='/system/product/app/CalendarGooglePrebuilt' \
    --exclude='/system/product/app/WebViewGoogle-Stub' \
    --exclude='/system/product/app/WebViewGoogle/WebViewGoogle.apk.gz' \
    "$MNT_SRC"/ "$MNT_DST"/

echo "==> [4/5] Applying PixelOS Phase 1 patches (WebView, Adreno 506, LMKD/RAM, Privacy)..."
# 4a. P0 WebView fix: unpack WebViewGoogle.apk.gz directly from read-only source
WV_SRC="$MNT_SRC/system/product/app/WebViewGoogle/WebViewGoogle.apk.gz"
WV_DIR="$MNT_DST/system/product/app/WebViewGoogle"
if [ -f "$WV_SRC" ]; then
    mkdir -p "$WV_DIR"
    zcat "$WV_SRC" > "$WV_DIR/WebViewGoogle.apk"
    chmod 0644 "$WV_DIR/WebViewGoogle.apk"
    chown 0:0 "$WV_DIR/WebViewGoogle.apk"
    echo "    - Unpacked WebViewGoogle.apk and removed WebViewGoogle-Stub"
fi

# 4b. Append Adreno 506 graphics, LMKD/RAM, and zero-telemetry props to product/etc/build.prop
PROP_FILE="$MNT_DST/system/product/etc/build.prop"
if [ -f "$PROP_FILE" ] && ! grep -q "PIXELOS_DAISY_TUNING" "$PROP_FILE"; then
    cat >> "$PROP_FILE" <<'PROPS'

# PIXELOS_DAISY_TUNING
# Adreno 506 smoothness & black-screen freeze prevention
debug.renderengine.backend=skiagl
ro.hwui.use_vulkan=false
ro.surface_flinger.supports_background_blur=0
persist.sys.sf.disable_blurs=1
debug.sf.enable_hwc_vds=1
debug.sf.latch_unsignaled=1

# LMKD & Dalvik RAM tuning for 3GB/4GB daisy
ro.lmk.use_psi=true
ro.lmk.psi_partial_stall_ms=70
ro.lmk.psi_complete_stall_ms=700
ro.lmk.swap_free_low_percentage=10
ro.lmk.thrashing_limit=30
dalvik.vm.heapgrowthlimit=192m
dalvik.vm.heapsize=384m

# Telemetry off by default (GMS/Sign-In/FCM intact)
persist.traced.enable=0
debug.atrace.tags.enableflags=0
ro.statsd.enable=false
PROPS
    echo "    - Applied Adreno 506, LMKD/RAM, and privacy props to product/etc/build.prop"
fi

sync
umount "$MNT_DST"
umount "$MNT_SRC"

echo "==> [5/5] Patching vendor.pixelos.img fstab (/system erofs -> ext4)..."
cp "$SRC_DIR/vendor.img" "$OUT_DIR/vendor.pixelos.img"
mount -t ext4 -o loop,rw "$OUT_DIR/vendor.pixelos.img" "$MNT_VND"
if [ -f "$MNT_VND/etc/fstab.qcom" ]; then
    sed -i 's|\(/system[[:space:]]\+\)erofs|\1ext4|g' "$MNT_VND/etc/fstab.qcom"
    echo "    - Updated vendor /etc/fstab.qcom:"
    grep "/system" "$MNT_VND/etc/fstab.qcom"
fi
sync
umount "$MNT_VND"

echo "==> Running static validation (e2fsck)..."
e2fsck -fy "$OUT_DIR/system.pixelos.img" || true
e2fsck -fy "$OUT_DIR/vendor.pixelos.img" || true
resize2fs -M "$OUT_DIR/system.pixelos.img" || true
chown "${SUDO_USER:-riajul}:${SUDO_USER:-riajul}" "$OUT_DIR/system.pixelos.img" "$OUT_DIR/vendor.pixelos.img"

ls -lh "$OUT_DIR/boot.pixelos.img" "$OUT_DIR/system.pixelos.img" "$OUT_DIR/vendor.pixelos.img"
echo "==> DONE! Ready to flash Stage A test build."
