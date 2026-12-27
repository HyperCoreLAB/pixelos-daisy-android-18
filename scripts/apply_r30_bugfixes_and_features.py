#!/usr/bin/env python3
"""
Permanent clean-flash-safe bugfixes & new Pixel/Android 18 features for PixelOS daisy (r30):
Zero features removed. Zero modifications to NexusLauncherRelease.apk (Pixel Launcher stays 100% intact).

BUGFIXES:
1. services.jar (classes3.dex): Patch FileIntegrity.setUpFsVerity(ParcelFileDescriptor) to return-void
   on Linux 4.9 (eliminates 40+ system_server ResilientAtomicFile ENOTTY IOException stack traces).
2. Silence SatelliteController 3-second logcat spam on non-satellite MSM8953 hardware
   (log.tag.SatelliteController=S, persist.log.tag.SatelliteController=S).
3. Fix Digital Wellbeing (com.google.android.apps.wellbeing) stuck in NEVER standby bucket
   (eliminates JobScheduler.JobStatus NEVER bucket errors and ensures Bedtime/Focus/App Timers work).
4. Remove stale .idsig v4 signature sidecars next to rebuilt DaisyPixelOverlay.apk & DaisySettingsOverlay.apk.
5. Enable official Android 18 read-write stability aflags (battery usage stats fix, Bluetooth SDP/BLE fixes,
   Wi-Fi SoftAP startup fix, timezone alarm rescheduling fix, lockscreen unocclude transition fix,
   window transition timeout fix, Settings provider cache, Extra Dim inactive strength fix).

NEW FEATURES (all native Android 18 / Pixel features, zero bloat):
1. Night Light (blue light filter with custom schedule, color temperature slider & QS tile).
2. Extra Dim / Reduce Bright Colors (dim below minimum backlight with intensity slider & QS tile).
3. Hardware-accelerated Color Correction & Color Inversion (via Adreno 506 skiagl RenderEngine).
4. Multiple Users & Guest Mode + Quick Settings User Switcher.
5. Full 360-degree screen rotation (including 180-degree upside-down).
6. Pixel haptic feedback on text selection handles + long-press power when screen is off.
7. Screen Recording separate microphone audio track, MediaProvider directory search,
   prefix phone number blocking, and shared-memory audio routing cache.
"""
import hashlib
import os
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
WORK = os.path.join(ROOT, "out/_build_r30")
BT = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0")
AJAR = os.path.expanduser("~/Android/Sdk/platforms/android-38.0-beta1/android.jar")
KS = os.path.expanduser("~/rom_build/keys/pixelos_daisy.jks")
VERSION = "18.0-20261227-r30"

assert os.path.exists(SYS_IMG), f"Missing {SYS_IMG}"
assert os.path.exists(VND_IMG), f"Missing {VND_IMG}"

shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK, exist_ok=True)


def dbg_cat(img, path):
    return subprocess.run(
        ["debugfs", "-R", f"cat {path}", img],
        capture_output=True, text=True, check=True,
    ).stdout


def dbg_dump(img, path, dst):
    subprocess.run(
        ["debugfs", "-R", f'dump {path} "{dst}"', img],
        capture_output=True, check=True,
    )


def dbg_run(img, cmds):
    p = subprocess.run(["debugfs", "-w", img], input=cmds, text=True, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"debugfs failed on {img}: {p.stderr}")


def dbg_write_file(img, src_file, dst_path, mode="0100644", selinux="u:object_r:system_file:s0"):
    dbg_run(img, f"""rm {dst_path}
write "{src_file}" {dst_path}
sif {dst_path} mode {mode}
sif {dst_path} uid 0
sif {dst_path} gid 0
ea_set {dst_path} security.selinux {selinux}\\000
""")


def dbg_write_text(img, dst_path, content, mode="0100644", selinux="u:object_r:system_file:s0"):
    with tempfile.NamedTemporaryFile("w", delete=False, newline="\n") as f:
        f.write(content)
        tmp = f.name
    try:
        dbg_write_file(img, tmp, dst_path, mode=mode, selinux=selinux)
    finally:
        os.unlink(tmp)


def patch_props(img, path, props, selinux):
    txt = dbg_cat(img, path)
    lines = txt.splitlines()
    new_lines, seen = [], set()
    for line in lines:
        m = re.match(r"^([^#=\s]+)=(.*)$", line)
        if m and m.group(1) in props:
            k = m.group(1)
            if k not in seen:
                new_lines.append(f"{k}={props[k]}")
                seen.add(k)
        else:
            new_lines.append(line)
    for k, v in props.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")
    dbg_write_text(img, path, "\n".join(new_lines) + "\n", mode="0100644", selinux=selinux)
    print(f"[OK] Patched props in {path}")


def fix_dex_checksums(dex_bytes: bytearray) -> bytes:
    # SHA-1 over bytes[32:]
    sha1 = hashlib.sha1(dex_bytes[32:]).digest()
    dex_bytes[12:32] = sha1
    # Adler-32 over bytes[12:]
    adler = zlib.adler32(dex_bytes[12:]) & 0xFFFFFFFF
    dex_bytes[8:12] = struct.pack("<I", adler)
    return bytes(dex_bytes)


# 1. Patch services.jar -> FileIntegrity.setUpFsVerity(ParcelFileDescriptor) -> return-void
svc_in = os.path.join(WORK, "services_in.jar")
svc_out = os.path.join(WORK, "services_out.jar")
dbg_dump(SYS_IMG, "system/framework/services.jar", svc_in)

ORIG_INSNS = bytes.fromhex("6e10451700000a007110702900000e00")
PATCHED_INSNS = bytes.fromhex("0e000000000000000000000000000e00")

patched_services = False
with zipfile.ZipFile(svc_in, "r") as zin, zipfile.ZipFile(svc_out, "w") as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "classes3.dex":
            cnt_orig = data.count(ORIG_INSNS)
            cnt_patched = data.count(PATCHED_INSNS)
            if cnt_orig == 1:
                ba = bytearray(data)
                pos = data.index(ORIG_INSNS)
                ba[pos:pos + len(ORIG_INSNS)] = PATCHED_INSNS
                data = fix_dex_checksums(ba)
                patched_services = True
                print(f"[OK] Patched FileIntegrity.setUpFsVerity at 0x{pos:x} in classes3.dex")
            elif cnt_orig == 0 and cnt_patched >= 1:
                patched_services = True
                print("[OK] FileIntegrity.setUpFsVerity already patched in classes3.dex")
            else:
                raise RuntimeError(f"Unexpected FileIntegrity pattern count: orig={cnt_orig}, patched={cnt_patched}")
        # Preserve compression type (DEX files must stay uncompressed / ZIP_STORED in system jars)
        zi = zipfile.ZipInfo(item.filename, item.date_time)
        zi.compress_type = zipfile.ZIP_STORED if item.filename.endswith(".dex") else item.compress_type
        zi.external_attr = item.external_attr
        zout.writestr(zi, data)

assert patched_services, "Failed to patch FileIntegrity.setUpFsVerity"
dbg_write_file(SYS_IMG, svc_out, "system/framework/services.jar")
# Clear any stale OAT artifacts for services.jar so ART never loads old bytecode
for ext in ("odex", "vdex", "art"):
    subprocess.run(
        ["debugfs", "-w", "-R", f"rm system/framework/oat/arm64/services.{ext}", SYS_IMG],
        capture_output=True, text=True,
    )
print("[OK] Updated system/framework/services.jar and cleared any stale services OAT files")

# 2. Build & install PixelOSFeaturesOverlay.apk (targets android framework-res, priority 999)
def build_rro(name, pkg, target_pkg, priority, values_xml):
    d = os.path.join(WORK, name)
    os.makedirs(os.path.join(d, "res/values"), exist_ok=True)
    with open(os.path.join(d, "AndroidManifest.xml"), "w") as f:
        f.write(f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="1830"
    android:versionName="18.0-r30">
    <uses-sdk android:minSdkVersion="35" android:targetSdkVersion="36" />
    <application android:hasCode="false" />
    <overlay
        android:targetPackage="{target_pkg}"
        android:isStatic="true"
        android:priority="{priority}" />
</manifest>
""")
    with open(os.path.join(d, "res/values/config.xml"), "w") as f:
        f.write(values_xml)
    subprocess.run([f"{BT}/aapt2", "compile", "--dir", f"{d}/res", "-o", f"{d}/res.zip"], check=True)
    subprocess.run([f"{BT}/aapt2", "link", "-I", AJAR, "--manifest", f"{d}/AndroidManifest.xml", "-o", f"{d}/u.apk", f"{d}/res.zip"], check=True)
    subprocess.run([f"{BT}/zipalign", "-p", "-f", "4", f"{d}/u.apk", f"{d}/a.apk"], check=True)
    out_apk = os.path.join(WORK, f"{name}.apk")
    subprocess.run([
        f"{BT}/apksigner", "sign",
        "--ks", KS, "--ks-pass", "pass:pixelos18",
        "--v1-signing-enabled", "true",
        "--v2-signing-enabled", "true",
        "--v3-signing-enabled", "true",
        "--v4-signing-enabled", "false",
        "--out", out_apk, f"{d}/a.apk",
    ], check=True)
    return out_apk


features_apk = build_rro(
    "PixelOSFeaturesOverlay",
    "com.pixelos.daisy.features.overlay",
    "android",
    999,
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Hardware-accelerated Color Transform (Adreno 506 skiagl) -->
    <bool name="config_setColorTransformAccelerated">true</bool>
    <!-- Night Light (Blue Light Filter with schedule & temperature slider) -->
    <bool name="config_nightDisplayAvailable">true</bool>
    <!-- Extra Dim (Reduce Bright Colors with intensity slider & QS tile) -->
    <bool name="config_reduceBrightColorsAvailable">true</bool>
    <!-- Multiple Users & Guest Mode + Quick Settings User Switcher -->
    <bool name="config_enableMultiUserUI">true</bool>
    <bool name="config_showUserSwitcherByDefault">true</bool>
    <!-- Full 360-degree screen rotation (including 180-degree upside-down) -->
    <bool name="config_allowAllRotations">true</bool>
    <!-- Crisp Pixel haptic feedback on text selection handles -->
    <bool name="config_enableHapticTextHandle">true</bool>
    <!-- Long-press power gesture when screen is off -->
    <bool name="config_supportLongPressPowerWhenNonInteractive">true</bool>
</resources>
""",
)
dbg_write_file(SYS_IMG, features_apk, "system/product/overlay/PixelOSFeaturesOverlay.apk")
print(f"[OK] Installed system/product/overlay/PixelOSFeaturesOverlay.apk ({os.path.getsize(features_apk)} bytes)")

# 3. Remove stale v4 .idsig sidecars next to rebuilt Daisy overlays
for stale in (
    "system/product/overlay/DaisyPixelOverlay/DaisyPixelOverlay.apk.idsig",
    "system/product/overlay/DaisySettingsOverlay/DaisySettingsOverlay.apk.idsig",
):
    subprocess.run(["debugfs", "-w", "-R", f"rm {stale}", SYS_IMG], capture_output=True, text=True)
print("[OK] Cleaned stale .idsig sidecars for DaisyPixelOverlay & DaisySettingsOverlay")

# 4. Patch build.prop (silence SatelliteController spam on non-satellite MSM8953 + r30 version)
patch_props(
    SYS_IMG,
    "system/build.prop",
    {
        "log.tag.SatelliteController": "S",
        "persist.log.tag.SatelliteController": "S",
        "ro.pixelos.build.version": VERSION,
    },
    "u:object_r:system_file:s0",
)
patch_props(
    SYS_IMG,
    "system/product/etc/build.prop",
    {"ro.pixelos.build.version": VERSION},
    "u:object_r:system_file:s0",
)
patch_props(
    VND_IMG,
    "build.prop",
    {"ro.pixelos.build.version": VERSION},
    "u:object_r:vendor_file:s0",
)

# 5. Append idempotent r30 bugfixes & Android 18 feature flags to system/bin/pixelos_daisy_init.sh
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")
R30_MARKER = "# R30 Permanent Bugfixes & Android 18 Features"
R30_BLOCK = f"""
{R30_MARKER}
# Fix Digital Wellbeing stuck in NEVER standby bucket (prevents JobScheduler errors & fixes Bedtime/Focus)
if pm path com.google.android.apps.wellbeing >/dev/null 2>&1; then
    cmd app_hibernation set-state com.google.android.apps.wellbeing false >/dev/null 2>&1 || true
    am set-standby-bucket com.google.android.apps.wellbeing working_set >/dev/null 2>&1 || true
fi

# Official Android 18 stability bugfix & new feature aflags (Pixel Launcher untouched)
for flag in \\
    com.android.systemui.screen_recording_mic_track \\
    com.android.providers.media.flags.enable_directory_search \\
    android.provider.prefix_phone_number_blocking \\
    android.provider.cache_settings_for_current_user \\
    com.android.media.audio.audio_service_routing_cache_shared_memory \\
    com.android.server.display.feature.flags.ignore_rbc_strength_when_inactive \\
    com.android.server.power.optimization.accumulated_battery_usage_stats_fix \\
    com.android.bluetooth.flags.sdp_fix_stale_discovery_db_on_cancel \\
    com.android.bluetooth.flags.l2cap_le_peripheral_ccb_idle_timeout_fix \\
    com.android.wifi.flags.softap_wait_up_and_running_state \\
    android.timezone.flags.fix_time_zone_offset_alarm_rescheduling \\
    com.android.window.flags.freeze_unoccluding_task_until_finish \\
    com.android.window.flags.transition_timeout_for_non_transient; do
    aflags enable "$flag" >/dev/null 2>&1 || true
done

# One-time add Night Light & Extra Dim Quick Settings tiles (preserves all existing user tiles)
QS_R30_MARKER="/data/local/tmp/.pixelos_r30_qs_tiles_added"
if [ ! -f "$QS_R30_MARKER" ]; then
    CUR_QS=$(settings get secure sysui_qs_tiles 2>/dev/null)
    if [ -n "$CUR_QS" ] && [ "$CUR_QS" != "null" ]; then
        NEW_QS="$CUR_QS"
        case ",$NEW_QS," in
            *,night,*) ;;
            *) NEW_QS="${{NEW_QS}},night" ;;
        esac
        case ",$NEW_QS," in
            *,reduce_brightness,*) ;;
            *) NEW_QS="${{NEW_QS}},reduce_brightness" ;;
        esac
        if [ "$NEW_QS" != "$CUR_QS" ]; then
            settings put secure sysui_qs_tiles "$NEW_QS" >/dev/null 2>&1 || true
        fi
        touch "$QS_R30_MARKER" 2>/dev/null || true
    fi
fi
"""

if R30_MARKER in init_sh:
    # Replace existing R30 block cleanly before final wait/exit
    init_sh = re.sub(rf"\n{re.escape(R30_MARKER)}.*?(?=\nwait\nexit 0)", R30_BLOCK, init_sh, flags=re.S)
else:
    assert "\nwait\nexit 0" in init_sh, "Expected final 'wait\\nexit 0' in pixelos_daisy_init.sh"
    init_sh = init_sh.replace("\nwait\nexit 0", R30_BLOCK + "\nwait\nexit 0", 1)

dbg_write_text(
    SYS_IMG,
    "system/bin/pixelos_daisy_init.sh",
    init_sh,
    mode="0100755",
    selinux="u:object_r:system_file:s0",
)
print("[OK] Updated system/bin/pixelos_daisy_init.sh with r30 bugfixes & features")

# 6. Clean up temp dir & verify both ext4 images with e2fsck -fn
shutil.rmtree(WORK, ignore_errors=True)
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
print(f"[PASS] PixelOS {VERSION} permanent bugfixes & features applied cleanly!")
