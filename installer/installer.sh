#!/system/bin/sh
# Google PixelOS Android 18 for Xiaomi Mi A2 Lite (daisy) - recovery installer
#
# Executed by META-INF/com/google/android/update-binary (static launcher) as:
#   busybox sh installer.sh <api> <outfd> <zip>
#
# Design rules (root causes of the old "Error 1" / bootloop reports):
#  * No dependency on /sbin/sh or recovery-specific tools: a static busybox is bundled.
#  * Install to the CURRENT slot (the slot this recovery booted from). The old installer
#    wrote the inactive slot and relied on `bootctl`, which does not exist in TWRP,
#    OrangeFox or the PixelOS recovery, so the slot switch silently failed. Writing the
#    inactive slot also meant booting with that slot's (often stale) modem/tz/aboot
#    firmware on daisy. The current slot's firmware is known-good: it just booted recovery.
#  * Images are stored as <=512 MiB chunks so no entry exceeds 2 GiB (some recovery
#    unzip builds fail on large or ZIP64 entries).
#  * Every precondition (device, partitions, sizes) is checked BEFORE anything is written.
#  * Every partition is verified by SHA-256 readback after writing.

OUTFD_NUM="$2"
ZIPFILE="$3"
WORK=/tmp/pixelos_installer

# ---- tool setup -----------------------------------------------------------
if [ -n "$PIXELOS_BB" ] && [ -x "$PIXELOS_BB" ]; then
    mkdir -p "$WORK/bin"
    "$PIXELOS_BB" --install -s "$WORK/bin" 2>/dev/null
    export PATH="$WORK/bin:$PATH"
fi
export PATH="$PATH:/system/bin:/sbin:/vendor/bin"

ui_print() {
    if [ -n "$OUTFD_NUM" ] && [ "$OUTFD_NUM" -gt 2 ] 2>/dev/null; then
        eval "printf 'ui_print %s\nui_print\n' \"\$1\" >&$OUTFD_NUM" 2>/dev/null || echo "$1"
    else
        echo "$1"
    fi
}
set_progress() {
    if [ -n "$OUTFD_NUM" ] && [ "$OUTFD_NUM" -gt 2 ] 2>/dev/null; then
        eval "printf 'set_progress %s\n' \"\$1\" >&$OUTFD_NUM" 2>/dev/null || true
    fi
}
abort() {
    ui_print " "
    ui_print "ERROR: $1"
    ui_print "Nothing after this step was written. Do NOT reboot if a"
    ui_print "partition write started; re-flash this zip or use fastboot."
    exit 1
}

# @@MANIFEST@@  (replaced by scripts/package_rom.sh: IMAGES list + SHA-256 + sizes)

ui_print "=============================================="
ui_print " Google PixelOS Android 18 - Xiaomi Mi A2 Lite"
ui_print " Device: daisy (MSM8953)   Build: $BUILD_ID"
ui_print "=============================================="

# ---- device check -----------------------------------------------------------
DEV=""
for p in ro.product.device ro.product.vendor.device ro.build.product ro.product.system.device; do
    v=$(getprop "$p" 2>/dev/null)
    [ -n "$v" ] && { DEV="$v"; break; }
done
case "$DEV" in
    daisy|daisy_sprout|omni_daisy|twrp_daisy|ofox_daisy|sakura|"") ;;
    *) abort "This zip is only for Mi A2 Lite (daisy). Detected: '$DEV'" ;;
esac

# ---- block devices ------------------------------------------------------------
BYNAME="${PIXELOS_TEST_BYNAME:-}"
if [ -z "$BYNAME" ]; then
    for d in /dev/block/bootdevice/by-name /dev/block/platform/soc/7824900.sdhci/by-name /dev/block/by-name; do
        [ -e "$d/system_a" ] && { BYNAME="$d"; break; }
    done
fi
[ -n "$BYNAME" ] && [ -e "$BYNAME/system_a" ] || abort "daisy A/B partitions not found (system_a)"

# ---- slot detection (install to the slot this recovery booted from) -----------
SLOT="${PIXELOS_TEST_SLOT:-}"
[ -z "$SLOT" ] && SLOT=$(getprop ro.boot.slot_suffix 2>/dev/null)
if [ -z "$SLOT" ]; then
    SLOT=$(sed -n 's/.*androidboot.slot_suffix=\(_[ab]\).*/\1/p' /proc/cmdline 2>/dev/null)
fi
if [ -z "$SLOT" ]; then
    s=$(sed -n 's/.*androidboot.slot=\([ab]\).*/\1/p' /proc/cmdline 2>/dev/null)
    [ -n "$s" ] && SLOT="_$s"
fi
case "$SLOT" in
    _a|_b) ;;
    *) abort "Cannot detect current slot. Use the fastboot method." ;;
esac
ui_print "- Current slot: $SLOT (installing here; no slot switch needed)"

# ---- unmount anything the recovery mounted from the target partitions ----------
target_of() { # $1 = logical name (boot/system/vendor/splash)
    case "$1" in
        splash) echo "$BYNAME/splash" ;;
        *) echo "$BYNAME/$1$SLOT" ;;
    esac
}
if [ -z "$PIXELOS_TEST_BYNAME" ]; then
    for n in system vendor; do
        dev=$(readlink -f "$(target_of $n)" 2>/dev/null)
        [ -n "$dev" ] || continue
        grep -E "^($dev|$(target_of $n)) " /proc/mounts 2>/dev/null | while read -r _src mnt _rest; do
            umount "$mnt" 2>/dev/null || umount -l "$mnt" 2>/dev/null
        done
    done
fi

# ---- pre-flight: all images present, all partitions large enough ----------------
part_size() {
    sz=$(blockdev --getsize64 "$1" 2>/dev/null)
    [ -z "$sz" ] && sz=$(wc -c < "$1" 2>/dev/null)
    echo "${sz:-0}"
}
for spec in $IMAGES; do
    name=${spec%%:*}; rest=${spec#*:}; size=${rest%%:*}
    part=$(target_of "$name")
    [ -e "$part" ] || abort "Partition $part missing"
    psz=$(part_size "$part")
    [ "$psz" -ge "$size" ] || abort "$name image ($size B) larger than $part ($psz B)"
done
unzip -l "$ZIPFILE" > "$WORK/listing" 2>/dev/null || abort "Cannot read zip (unzip failed)"
for spec in $IMAGES; do
    name=${spec%%:*}
    grep -q "images/$name.img.00" "$WORK/listing" || abort "images/$name.img.00 missing from zip"
done
ui_print "- Pre-flight checks passed"

# ---- write + verify -------------------------------------------------------------
CHUNK_MB=512
flash_one() { # name size sha chunks
    name=$1; size=$2; sha=$3; chunks=$4
    part=$(target_of "$name")
    blockdev --setrw "$part" 2>/dev/null
    ui_print "- Writing $name -> $(basename "$part") ($((size / 1048576)) MiB)"
    i=0
    while [ "$i" -lt "$chunks" ]; do
        idx=$(printf '%02d' "$i")
        unzip -p "$ZIPFILE" "images/$name.img.$idx" | \
            dd of="$part" bs=1048576 seek=$((i * CHUNK_MB)) conv=notrunc 2>"$WORK/dd.err"
        rc=$?
        [ $rc -eq 0 ] || abort "write failed: $name chunk $idx ($(tail -n1 "$WORK/dd.err"))"
        i=$((i + 1))
    done
    sync
    echo 3 > /proc/sys/vm/drop_caches 2>/dev/null
    ui_print "  verifying SHA-256..."
    act=$(head -c "$size" "$part" | sha256sum | cut -d' ' -f1)
    [ "$act" = "$sha" ] || abort "SHA-256 mismatch on $(basename "$part"): got $act"
    ui_print "  OK"
}

total=0; for spec in $IMAGES; do total=$((total + 1)); done
n=0
for spec in $IMAGES; do
    name=${spec%%:*}; rest=${spec#*:}
    size=${rest%%:*}; rest=${rest#*:}
    sha=${rest%%:*}; chunks=${rest#*:}
    flash_one "$name" "$size" "$sha" "$chunks"
    n=$((n + 1))
    set_progress "$(awk "BEGIN{printf \"%.2f\", $n/$total}")"
done

# Clear stale /metadata/aconfig caches on dirty flash so patched flag.val takes effect cleanly
if [ -z "$PIXELOS_TEST_BYNAME" ] && [ -d /metadata/aconfig ]; then
    rm -f /metadata/aconfig/platform_storage_records.pb \
          /metadata/aconfig/flags/system* \
          /metadata/aconfig/boot/system* 2>/dev/null || true
fi

# Stage bundled MGC 8.9 Camera APK into /data/local/tmp/preinstall for SHA-256-verified first-boot install
if [ -z "$PIXELOS_TEST_BYNAME" ] && [ -n "${PREINSTALL_APK:-}" ] && grep -q "preinstall/$PREINSTALL_APK" "$WORK/listing"; then
    ui_print "- Staging bundled camera ($PREINSTALL_APK)..."
    DATA_MNT_BY_US=0
    if ! grep -q ' /data ' /proc/mounts 2>/dev/null; then
        mkdir -p /data 2>/dev/null || true
        if mount /data 2>/dev/null || mount -t ext4 "$BYNAME/userdata" /data 2>/dev/null || mount -t f2fs "$BYNAME/userdata" /data 2>/dev/null; then
            DATA_MNT_BY_US=1
        fi
    fi
    if grep -q ' /data ' /proc/mounts 2>/dev/null && [ ! -L /data/local ] && [ ! -L /data/local/tmp ]; then
        PRE_DIR="/data/local/tmp/preinstall"
        mkdir -p "$PRE_DIR" 2>/dev/null || true
        chmod 0751 /data/local 2>/dev/null || true
        chmod 0771 /data/local/tmp 2>/dev/null || true
        chmod 0775 "$PRE_DIR" 2>/dev/null || true
        chown 2000:2000 /data/local/tmp 2>/dev/null || true
        chown 0:2000 "$PRE_DIR" 2>/dev/null || true
        if unzip -p "$ZIPFILE" "preinstall/$PREINSTALL_APK" > "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null; then
            sync
            act_apk_sha=$(sha256sum "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null | cut -d' ' -f1)
            if [ "$act_apk_sha" = "$PREINSTALL_SHA" ]; then
                chmod 0644 "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null || true
                chown 0:2000 "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null || true
                if command -v chcon >/dev/null 2>&1; then
                    chcon u:object_r:shell_data_file:s0 /data/local/tmp "$PRE_DIR" "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null || true
                fi
                ui_print "  Camera staged & SHA-256 verified (installs on first boot)"
            else
                rm -f "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null || true
                ui_print "  WARN: Camera SHA-256 mismatch; install via Pixel Apps Add-on"
            fi
        else
            rm -f "$PRE_DIR/$PREINSTALL_APK" 2>/dev/null || true
            ui_print "  WARN: Could not write /data; install via Pixel Apps Add-on"
        fi
    else
        ui_print "  Note: /data not mountable; format data BEFORE flashing or use Pixel Apps Add-on"
    fi
    if [ "$DATA_MNT_BY_US" -eq 1 ]; then
        sync
        umount /data 2>/dev/null || true
    fi
fi

# Keep the current slot active and reset its retry counter where a HAL tool exists.
if command -v bootctl >/dev/null 2>&1 && [ -z "$PIXELOS_TEST_BYNAME" ]; then
    case "$SLOT" in _a) bootctl set-active-boot-slot 0 ;; _b) bootctl set-active-boot-slot 1 ;; esac 2>/dev/null
fi

ui_print " "
ui_print "=============================================="
ui_print " Installed to slot $SLOT and verified."
ui_print " Clean flash? Format Data BEFORE flashing this zip"
ui_print " (formatting after wipes the bundled MGC 8.9 camera)."
ui_print " Reboot system now and wait ~2 min after unlock."
ui_print "=============================================="
exit 0
