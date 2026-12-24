#!/usr/bin/env bash
# Package Google PixelOS Android 18 flashable ZIP for Xiaomi Mi A2 Lite (daisy)
# Produces:
#   - <=512 MiB chunked partition images (eliminates >2 GiB ZIP64 errors in TWRP/OrangeFox)
#   - Static aarch64 update-binary + bundled static busybox + installer.sh (zero /sbin/sh dependency)
#   - Whole-file AOSP OTA signature matching PixelOSRecovery_daisy.img otacerts.zip
#   - Fastboot flash scripts (Linux/macOS + Windows) & SHA256SUMS.txt
set -euo pipefail

ROOT="/home/riajul/Pictures/Google pixelOS for daisy"
OUT_DIR="$ROOT/out"
REL_DIR="$ROOT/release"
INST_DIR="$ROOT/installer"
WORK="$OUT_DIR/_repack_tmp"
BUILD_ID="${BUILD_ID:-20261224-r4}"
PREINSTALL_APK_NAME="MGC_8.9.097_A11_V25_snap.apk"
PREINSTALL_APK_SRC="${PREINSTALL_APK_SRC:-/tmp/MGC_8.9_r4.apk}"
KEY_PEM="${KEY_PEM:-/home/riajul/.gemini/antigravity/brain/50a92217-238c-4c6a-a733-5da78db5f417/scratch/keys/ota.key}"
CERT_PEM="${CERT_PEM:-/home/riajul/.gemini/antigravity/brain/50a92217-238c-4c6a-a733-5da78db5f417/scratch/keys/ota.x509.pem}"
CHUNK_BYTES=$((512 * 1048576))

rm -rf "$WORK"
mkdir -p "$WORK/META-INF/com/google/android" "$WORK/images" "$WORK/preinstall"

echo "==> [1/5] Preparing partition images & computing SHA-256..."
declare -A SRC_MAP=(
    [splash]="$OUT_DIR/splash_white_pixel.img"
    [vendor]="$OUT_DIR/vendor.pixelos.img"
    [system]="$OUT_DIR/system.pixelos.img"
    [boot]="$OUT_DIR/boot.origkern_ext4.img"
)

MANIFEST_ENTRIES=""
: > "$WORK/SHA256SUMS.txt"

for name in splash vendor system boot; do
    src="${SRC_MAP[$name]}"
    sz=$(stat -c%s "$src")
    sha=$(sha256sum "$src" | awk '{print $1}')
    echo "$sha  images/$name.img" >> "$WORK/SHA256SUMS.txt"
    split -b "$CHUNK_BYTES" -d -a 2 "$src" "$WORK/images/$name.img."
    chunks=$(ls "$WORK/images/$name.img."* | wc -l)
    MANIFEST_ENTRIES="${MANIFEST_ENTRIES}${name}:${sz}:${sha}:${chunks} "
    echo "    - $name: $((sz / 1048576)) MiB, $chunks chunk(s), sha256=${sha:0:12}..."
done

echo "==> [2/5] Staging bundled MGC 8.9 camera & building META-INF payload..."
if [ ! -f "$PREINSTALL_APK_SRC" ] && [ -f "$REL_DIR/PixelOS_daisy_PixelApps_Addon.zip" ]; then
    unzip -p "$REL_DIR/PixelOS_daisy_PixelApps_Addon.zip" "$PREINSTALL_APK_NAME" > "$WORK/preinstall/$PREINSTALL_APK_NAME"
else
    cp "$PREINSTALL_APK_SRC" "$WORK/preinstall/$PREINSTALL_APK_NAME"
fi
PREINSTALL_SHA=$(sha256sum "$WORK/preinstall/$PREINSTALL_APK_NAME" | awk '{print $1}')
echo "$PREINSTALL_SHA  preinstall/$PREINSTALL_APK_NAME" >> "$WORK/SHA256SUMS.txt"
echo "    - preinstall/$PREINSTALL_APK_NAME: $(($(stat -c%s "$WORK/preinstall/$PREINSTALL_APK_NAME") / 1048576)) MiB, sha256=${PREINSTALL_SHA:0:12}..."

cp "$INST_DIR/update-binary" "$WORK/META-INF/com/google/android/update-binary"
cp "$INST_DIR/busybox" "$WORK/META-INF/com/google/android/busybox"
chmod 0755 "$WORK/META-INF/com/google/android/update-binary" "$WORK/META-INF/com/google/android/busybox"
echo "# Dummy updater-script (installer runs via static update-binary)" > "$WORK/META-INF/com/google/android/updater-script"

python3 - "$INST_DIR/installer.sh" "$WORK/META-INF/com/google/android/installer.sh" "$BUILD_ID" "$MANIFEST_ENTRIES" "$PREINSTALL_APK_NAME" "$PREINSTALL_SHA" <<'PY'
import sys
src, dst, build_id, entries, pre_apk, pre_sha = sys.argv[1:7]
text = open(src).read()
manifest = (
    f'BUILD_ID="{build_id}"\n'
    f'IMAGES="{entries.strip()}"\n'
    f'PREINSTALL_APK="{pre_apk}"\n'
    f'PREINSTALL_SHA="{pre_sha}"'
)
assert "# @@MANIFEST@@" in text
text = text.replace("# @@MANIFEST@@  (replaced by scripts/package_rom.sh: IMAGES list + SHA-256 + sizes)", manifest)
open(dst, "w", newline="\n").write(text)
PY
chmod 0755 "$WORK/META-INF/com/google/android/installer.sh"

echo "==> [3/5] Writing fastboot helper scripts..."
cat > "$WORK/flash_fastboot.sh" <<'EOF'
#!/usr/bin/env bash
# Fastboot flasher for Google PixelOS Android 18 (Xiaomi Mi A2 Lite / daisy)
# Reassembles chunked images into current active slot (or slot a) safely.
set -euo pipefail
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
for name in splash vendor system boot; do
    cat images/"$name".img.* > "$TMP/$name.img"
done
echo "==> Flashing Google PixelOS Android 18 for daisy..."
fastboot set_active a
fastboot flash splash "$TMP/splash.img"
fastboot flash boot_a "$TMP/boot.img"
fastboot flash vendor_a "$TMP/vendor.img"
fastboot flash system_a "$TMP/system.img"
echo "==> Done! For a clean install from another ROM, run: fastboot -w"
echo "==> Rebooting..."
fastboot reboot
EOF
chmod 0755 "$WORK/flash_fastboot.sh"

cat > "$WORK/flash_fastboot.bat" <<'EOF'
@echo off
echo Reassembling images...
copy /b images\splash.img.* splash.img >nul
copy /b images\boot.img.* boot.img >nul
copy /b images\vendor.img.* vendor.img >nul
copy /b images\system.img.* system.img >nul
echo Flashing Google PixelOS Android 18 for daisy...
fastboot set_active a
fastboot flash splash splash.img
fastboot flash boot_a boot.img
fastboot flash vendor_a vendor.img
fastboot flash system_a system.img
del /q splash.img boot.img vendor.img system.img
echo Done! For a clean install from another ROM, run: fastboot -w
fastboot reboot
pause
EOF

echo "==> [4/5] Creating ZIP archive (busybox, installer.sh & preinstall APK STORED, images DEFLATED)..."
ZIP_UNSIGNED="$WORK/unsigned.zip"
ZIP_FINAL="$REL_DIR/Google_PixelOS_Android18_daisy.zip"
(
    cd "$WORK"
    # Store busybox & installer.sh uncompressed (method 0) so static update-binary extracts them directly,
    # and store the already-compressed MGC 8.9 APK with -0 for fast packaging & recovery extraction.
    zip -0 -q "$ZIP_UNSIGNED" \
        META-INF/com/google/android/busybox \
        META-INF/com/google/android/installer.sh \
        "preinstall/$PREINSTALL_APK_NAME"
    # Deflate everything else at balanced compression (-6)
    zip -6 -q "$ZIP_UNSIGNED" \
        META-INF/com/google/android/update-binary \
        META-INF/com/google/android/updater-script \
        flash_fastboot.sh flash_fastboot.bat SHA256SUMS.txt \
        images/*
)

echo "==> [5/5] Signing OTA ZIP & generating SHA-256..."
python3 "$ROOT/scripts/sign_ota_zip.py" "$ZIP_UNSIGNED" "$ZIP_FINAL" "$KEY_PEM" "$CERT_PEM"
(cd "$REL_DIR" && sha256sum Google_PixelOS_Android18_daisy.zip > Google_PixelOS_Android18_daisy.zip.sha256)
rm -rf "$WORK"
ls -lh "$ZIP_FINAL"
cat "$REL_DIR/Google_PixelOS_Android18_daisy.zip.sha256"
