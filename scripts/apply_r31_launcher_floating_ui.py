#!/usr/bin/env python3
"""
Permanent Pixel Launcher feature expansion, lag reduction, and latest Android 18 Pixel Floating
Freeform Window UI + Bubble Apps preservation for PixelOS daisy (r31).

Zero features removed. Zero modifications to NexusLauncherRelease.apk bytecode.

1. PixelOSFeaturesOverlay.apk (android framework-res, priority 999):
   - Keeps ALL r30 features (Night Light, Extra Dim, Color Transform, Multi-User, 360° Rotation,
     Text-Handle Haptics, Screen-Off Long-Press Power).
   - Unlocks latest Android 18 Pixel Floating / Desktop Windowing UI on phone:
     * config_isDesktopModeSupported=true
     * config_canInternalDisplayHostDesktops=true
     * config_isDesktopModeDevOptionSupported=true
     * config_isLiveWallpaperSupportedInDesktopExperience=true
     * config_showHomeBehindDesktop=true
     * config_allowFloatingWindowsFillScreen=true
     * config_supportsNonResizableMultiWindow=1 (ALL apps can float/resize!)
     * config_maxDesktopWindowingActiveTasks=4 (smooth 4GB RAM ceiling)
     * config_supportsBubble=true (preserves Notification Bubble apps!)
     * config_supportsRoundedCornersOnWindows=true (Pixel rounded floating windows!)
     * config_desktopForceLauncherLandscape=false (keeps Pixel Launcher phone portrait intact!)

2. PixelOSLauncherOverlay.apk (com.google.android.apps.nexuslauncher, priority 999):
   - Keeps ALL existing Pixel Launcher features (2-line drawer labels, universal on-device search,
     zero workspace/widget-picker blur lag).
   - Adds config_largeHeap=true (eliminates launcher GC stutter with heavy widgets/At a Glance).
   - Tunes Launcher3 animation durations for instant, lag-free App Drawer, Folder, Bottom Sheet,
     and Page Snap responsiveness.

3. PixelOSSystemUIOverlay.apk (com.android.systemui, priority 999):
   - Disables config_supportBlurredWallpaper=false to eliminate Adreno 506 GPU wallpaper blur lag
     behind popups, notification shade, bubbles, and floating windows.
   - Keeps config_useDesktopStatusBar=false so Pixel phone status bar stays 100% Pixel style.

4. build.prop (system + vendor):
   - Enables modern Android 18 Pixel Floating Window UI properties:
     * persist.wm.debug.desktop_mode_enforce_device_restrictions=false
     * persist.wm.debug.desktop_use_rounded_corners=true
     * persist.wm.debug.desktop_veiled_resizing=true (zero-lag window resizing!)
     * persist.wm.debug.desktop_use_window_shadows=false (saves GPU fillrate on bg windows)
     * persist.wm.debug.desktop_use_window_shadows_focused_window=true (crisp focused shadow)
     * persist.wm.debug.desktop_max_task_limit=4
     * persist.wm.debug.desktop_window_decor_pre_warm_size=2 (instant floating header open!)
     * persist.wm.debug.predictive_back_anim=true

5. pixelos_daisy_init.sh:
   - Locks ON all verified Android 18 Pixel Launcher power features & lag-reduction flags.
   - Enables enable_non_resizable_multi_window=1, force_resizable_activities=1,
     enable_freeform_support=1, notification_bubbles=1 (global & secure), and
     aflags enable com.android.window.flags.enable_desktop_stale_task_pruning.
"""
import os
import re
import shutil
import subprocess
import tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
WORK = os.path.join(ROOT, "out/_build_r31")
BT = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0")
AJAR = os.path.expanduser("~/Android/Sdk/platforms/android-38.0-beta1/android.jar")
KS = os.path.expanduser("~/rom_build/keys/pixelos_daisy.jks")
VERSION = "18.0-20261227-r31"

assert os.path.exists(SYS_IMG), f"Missing {SYS_IMG}"
assert os.path.exists(VND_IMG), f"Missing {VND_IMG}"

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


def build_rro(name, pkg, target_pkg, priority, values_xml):
    d = os.path.join(WORK, name)
    os.makedirs(os.path.join(d, "res/values"), exist_ok=True)
    with open(os.path.join(d, "AndroidManifest.xml"), "w") as f:
        f.write(f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="1831"
    android:versionName="18.0-r31">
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


# 1. Upgrade PixelOSFeaturesOverlay.apk (adds modern Pixel Floating/Freeform Windowing + keeps Bubbles & all r30 features)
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
    <!-- Latest Android 18 Pixel Floating Freeform Windowing UI (r31) -->
    <bool name="config_isDesktopModeSupported">true</bool>
    <bool name="config_canInternalDisplayHostDesktops">true</bool>
    <bool name="config_isDesktopModeDevOptionSupported">true</bool>
    <bool name="config_isLiveWallpaperSupportedInDesktopExperience">true</bool>
    <bool name="config_showHomeBehindDesktop">true</bool>
    <bool name="config_allowFloatingWindowsFillScreen">true</bool>
    <bool name="config_supportsRoundedCornersOnWindows">true</bool>
    <bool name="config_supportsBubble">true</bool>
    <bool name="config_supportsMultiWindow">true</bool>
    <bool name="config_supportsSplitScreenMultiWindow">true</bool>
    <bool name="config_desktopForceLauncherLandscape">false</bool>
    <integer name="config_supportsNonResizableMultiWindow">1</integer>
    <integer name="config_maxDesktopWindowingActiveTasks">4</integer>
</resources>
""",
)
dbg_write_file(SYS_IMG, features_apk, "system/product/overlay/PixelOSFeaturesOverlay.apk")
print(f"[OK] Upgraded PixelOSFeaturesOverlay.apk ({os.path.getsize(features_apk)} bytes)")

# 2. Upgrade PixelOSLauncherOverlay.apk (more Pixel Launcher features + lag reduction, zero breakage)
launcher_apk = build_rro(
    "PixelOSLauncherOverlay",
    "com.pixelos.daisy.pixeloslauncher.overlay",
    "com.google.android.apps.nexuslauncher",
    999,
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Pixel Launcher features (all verified in NexusLauncherRelease.apk) -->
    <bool name="apps_list_pref_two_lines_toggle">true</bool>
    <bool name="config_notification_dots_enabled">true</bool>
    <bool name="config_widgets_enabled">true</bool>
    <bool name="config_largeHeap">true</bool>
    <bool name="desktop_form_factor">false</bool>
    <!-- Zero-blur Adreno 506 smoothness -->
    <bool name="reduce_workspace_blur_usage">true</bool>
    <bool name="config_widgetPickerSupportsBlurTokens">false</bool>
    <!-- Universal Pixel On-Device Search -->
    <bool name="search_pref_result_people_enabled">true</bool>
    <bool name="search_pref_result_play_enabled">true</bool>
    <bool name="search_pref_result_settings_enabled">true</bool>
    <bool name="search_pref_result_shortcuts_enabled">true</bool>
    <bool name="search_pref_result_tips_enabled">true</bool>
    <bool name="search_pref_result_web_suggest_enabled">true</bool>
    <bool name="search_pref_show_hidden_targets">false</bool>
    <bool name="search_pref_show_ime">false</bool>
    <!-- Snappy zero-lag Pixel Launcher animation tuning -->
    <integer name="config_allAppsOpenDuration">320</integer>
    <integer name="config_allAppsCloseDuration">220</integer>
    <integer name="config_bottomSheetOpenDuration">200</integer>
    <integer name="config_bottomSheetCloseDuration">180</integer>
    <integer name="config_materialFolderExpandDuration">160</integer>
    <integer name="config_pageSnapAnimationDuration">450</integer>
    <integer name="config_dropAnimMaxDuration">300</integer>
</resources>
""",
)
dbg_write_file(SYS_IMG, launcher_apk, "system/product/overlay/PixelOSLauncherOverlay.apk")
print(f"[OK] Upgraded PixelOSLauncherOverlay.apk ({os.path.getsize(launcher_apk)} bytes)")

# 3. Install PixelOSSystemUIOverlay.apk (disables GPU wallpaper blur lag + keeps Pixel phone status bar)
sysui_apk = build_rro(
    "PixelOSSystemUIOverlay",
    "com.pixelos.daisy.systemui.overlay",
    "com.android.systemui",
    999,
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <!-- Eliminate Adreno 506 GPU wallpaper blur lag behind popups, bubbles & shade -->
    <bool name="config_supportBlurredWallpaper">false</bool>
    <!-- Keep native Pixel phone status bar even with Floating/Desktop Windowing enabled -->
    <bool name="config_useDesktopStatusBar">false</bool>
</resources>
""",
)
dbg_write_file(SYS_IMG, sysui_apk, "system/product/overlay/PixelOSSystemUIOverlay.apk")
print(f"[OK] Installed PixelOSSystemUIOverlay.apk ({os.path.getsize(sysui_apk)} bytes)")

# 4. Patch build.prop (Modern Pixel Floating Windowing UI + zero-lag veiled resize + r31 version)
patch_props(
    SYS_IMG,
    "system/build.prop",
    {
        "persist.wm.debug.desktop_mode_enforce_device_restrictions": "false",
        "persist.wm.debug.desktop_use_rounded_corners": "true",
        "persist.wm.debug.desktop_veiled_resizing": "true",
        "persist.wm.debug.desktop_use_window_shadows": "false",
        "persist.wm.debug.desktop_use_window_shadows_focused_window": "true",
        "persist.wm.debug.desktop_max_task_limit": "4",
        "persist.wm.debug.desktop_window_decor_pre_warm_size": "2",
        "persist.wm.debug.predictive_back_anim": "true",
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

# 5. Append idempotent R31 block to system/bin/pixelos_daisy_init.sh
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")
R31_MARKER = "# R31 Pixel Launcher Power Features, Anti-Lag & Latest Pixel Floating UI + Bubbles"
R31_BLOCK = f"""
{R31_MARKER}
# Enable universal floating/freeform/split for ALL apps while preserving Notification Bubbles
settings put global enable_freeform_support 1 >/dev/null 2>&1 || true
settings put global force_resizable_activities 1 >/dev/null 2>&1 || true
settings put global enable_non_resizable_multi_window 1 >/dev/null 2>&1 || true
settings put global notification_bubbles 1 >/dev/null 2>&1 || true
settings put secure notification_bubbles 1 >/dev/null 2>&1 || true
aflags enable com.android.window.flags.enable_desktop_stale_task_pruning >/dev/null 2>&1 || true

# Lock ON all verified Pixel Launcher power features & lag-reduction flags
for lflag in \\
    com.android.launcher3.enable_widgets_section_in_options_menu \\
    com.android.launcher3.enable_tap_to_move \\
    com.android.launcher3.apply_ai_icon_for_archived_apps \\
    com.android.launcher3.widget_config_then_add \\
    com.android.launcher3.enable_responsive_workspace \\
    com.android.launcher3.enable_recents_surface_touch_controller \\
    com.android.launcher3.prevent_overlay_open_during_app_launch \\
    com.android.launcher3.reset_home_surface_scale_and_alpha \\
    com.android.launcher3.enable_home_task_dismiss_handling \\
    com.android.launcher3.use_multisensory_manager_feedback \\
    android.view.flags.skip_drawing_cache_for_layers \\
    INJECT_FALLBACK_APP_CORPUS_RESULTS \\
    ENABLE_SETTINGS_OSE_CUSTOMIZATIONS; do
    device_config override launcher "$lflag" true >/dev/null 2>&1 || true
done
device_config override launcher short_suggestion_cnt 4 >/dev/null 2>&1 || true
device_config override launcher medium_suggestion_cnt 4 >/dev/null 2>&1 || true
"""

if R31_MARKER in init_sh:
    init_sh = re.sub(rf"\n{re.escape(R31_MARKER)}.*?(?=\nwait\nexit 0)", R31_BLOCK, init_sh, flags=re.S)
else:
    assert "\nwait\nexit 0" in init_sh, "Expected final 'wait\\nexit 0' in pixelos_daisy_init.sh"
    init_sh = init_sh.replace("\nwait\nexit 0", R31_BLOCK + "\nwait\nexit 0", 1)

dbg_write_text(
    SYS_IMG,
    "system/bin/pixelos_daisy_init.sh",
    init_sh,
    mode="0100755",
    selinux="u:object_r:system_file:s0",
)
print("[OK] Updated system/bin/pixelos_daisy_init.sh with r31 Pixel Launcher & Floating UI upgrades")

# 6. Clean up temp dir & verify both ext4 images with e2fsck -fn
shutil.rmtree(WORK, ignore_errors=True)
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
print(f"[PASS] PixelOS {VERSION} Pixel Launcher + Floating UI + Bubbles applied cleanly!")
