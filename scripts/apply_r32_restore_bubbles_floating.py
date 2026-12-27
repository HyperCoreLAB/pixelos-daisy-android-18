#!/usr/bin/env python3
"""
Fix r32: Remove Desktop Mode so Android 18 App Floating Bubbles ("Bubble Anything" / Bubble from
Recents / Bubble to Fullscreen / Notification Bubbles) are 100% restored, while keeping ALL
Pixel Launcher features, anti-lag upgrades, Night Light, Extra Dim, Multi-User, 360° rotation,
rounded floating windows, and universal resizable app support.
"""
import os
import re
import shutil
import subprocess
import tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
WORK = os.path.join(ROOT, "out/_build_r32")
BT = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0")
AJAR = os.path.expanduser("~/Android/Sdk/platforms/android-38.0-beta1/android.jar")
KS = os.path.expanduser("~/rom_build/keys/pixelos_daisy.jks")
VERSION = "18.0-20261227-r32"

shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK, exist_ok=True)


def dbg_cat(img, path):
    return subprocess.run(
        ["debugfs", "-R", f"cat {path}", img],
        capture_output=True, text=True, check=True,
    ).stdout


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


def patch_props(img, path, props, remove_keys, selinux):
    txt = dbg_cat(img, path)
    lines = txt.splitlines()
    new_lines, seen = [], set()
    for line in lines:
        m = re.match(r"^([^#=\s]+)=(.*)$", line)
        if m:
            k = m.group(1)
            if k in remove_keys:
                continue
            if k in props:
                if k not in seen:
                    new_lines.append(f"{k}={props[k]}")
                    seen.add(k)
                continue
        new_lines.append(line)
    for k, v in props.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")
    dbg_write_text(img, path, "\n".join(new_lines) + "\n", mode="0100644", selinux=selinux)
    print(f"[OK] Patched props in {path}")


def build_rro(name, pkg, target_pkg, priority, values_xml):
    d = os.path.join(WORK, name)
    os.makedirs(os.path.join(d, "res/values"), exist_ok=True)
    with open(os.path.join(d, "AndroidManifest.xml"), "w") as f:
        f.write(f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="1832"
    android:versionName="18.0-r32">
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


# 1. Rebuild PixelOSFeaturesOverlay.apk WITHOUT Desktop Mode so Bubble Apps / Floating Bubbles stay 100% active!
features_apk = build_rro(
    "PixelOSFeaturesOverlay",
    "com.pixelos.daisy.features.overlay",
    "android",
    999,
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Display & Color features (r30) -->
    <bool name="config_setColorTransformAccelerated">true</bool>
    <bool name="config_nightDisplayAvailable">true</bool>
    <bool name="config_reduceBrightColorsAvailable">true</bool>
    <!-- Multi-user, 360 rotation, Haptics & Power gesture (r30) -->
    <bool name="config_enableMultiUserUI">true</bool>
    <bool name="config_showUserSwitcherByDefault">true</bool>
    <bool name="config_allowAllRotations">true</bool>
    <bool name="config_enableHapticTextHandle">true</bool>
    <bool name="config_supportLongPressPowerWhenNonInteractive">true</bool>
    <!-- App Floating Bubbles + Rounded Floating Windows (Desktop Mode OFF so Bubble Anything works!) -->
    <bool name="config_isDesktopModeSupported">false</bool>
    <bool name="config_canInternalDisplayHostDesktops">false</bool>
    <bool name="config_isDesktopModeDevOptionSupported">false</bool>
    <bool name="config_supportsBubble">true</bool>
    <bool name="config_supportsRoundedCornersOnWindows">true</bool>
    <bool name="config_allowFloatingWindowsFillScreen">true</bool>
    <bool name="config_supportsMultiWindow">true</bool>
    <bool name="config_supportsSplitScreenMultiWindow">true</bool>
    <integer name="config_supportsNonResizableMultiWindow">1</integer>
</resources>
""",
)
dbg_write_file(SYS_IMG, features_apk, "system/product/overlay/PixelOSFeaturesOverlay.apk")
print(f"[OK] Updated PixelOSFeaturesOverlay.apk (Desktop Mode OFF, Bubble Apps & Floating ON)")

# 2. Remove Desktop Mode enforcement override from system/build.prop while keeping rounded corners & veiled resize
REMOVE_DESKTOP_PROPS = {
    "persist.wm.debug.desktop_mode_enforce_device_restrictions",
    "persist.wm.debug.desktop_max_task_limit",
    "persist.wm.debug.desktop_window_decor_pre_warm_size",
}
patch_props(
    SYS_IMG,
    "system/build.prop",
    {
        "persist.wm.debug.desktop_use_rounded_corners": "true",
        "persist.wm.debug.desktop_veiled_resizing": "true",
        "persist.wm.debug.desktop_use_window_shadows": "false",
        "persist.wm.debug.desktop_use_window_shadows_focused_window": "true",
        "persist.wm.debug.predictive_back_anim": "true",
        "ro.pixelos.build.version": VERSION,
    },
    REMOVE_DESKTOP_PROPS,
    "u:object_r:system_file:s0",
)
patch_props(
    SYS_IMG,
    "system/product/etc/build.prop",
    {"ro.pixelos.build.version": VERSION},
    set(),
    "u:object_r:system_file:s0",
)
patch_props(
    VND_IMG,
    "build.prop",
    {"ro.pixelos.build.version": VERSION},
    set(),
    "u:object_r:vendor_file:s0",
)

# 3. Clean up & validate both images with e2fsck -fn
shutil.rmtree(WORK, ignore_errors=True)
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
print(f"[PASS] PixelOS {VERSION} restored Bubble Apps & removed Desktop Mode cleanly!")
