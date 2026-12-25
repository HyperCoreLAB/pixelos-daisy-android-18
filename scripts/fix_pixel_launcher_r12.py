#!/usr/bin/env python3
"""
Fix Pixel Launcher UI elements cleanly in out/system.pixelos.img (v18.0-20261225-r12):
1. Restore clean r5 NexusLauncherRelease.apk (keeps verified Monet App Drawer themed icons fix,
   reverts broken r10 t[3]/t[5] switch patch that exposed non-functional Double-tap to turn off screen).
2. Remove DaisyDoubleTapOverlay.apk so dead Double-tap to sleep UI is not exposed.
3. Rebuild PixelRecentsOverlay.apk adding config_defaultContentSuggestionsService ->
   com.google.android.as/com.google.android.apps.miphone.aiai.app.AiAiContentSuggestionsService
   so Recents -> Select works natively without ContentSuggestionsManager timeout.
4. Refine PixelOSLauncherOverlay.apk (search_pref_show_hidden_targets=false, search_pref_show_ime=false,
   keeping two-line app labels, zero-blur Adreno 506 optimization, and universal on-device search).
5. Preserve SELinux xattrs, UID/GID 0:0, mode 0644, and run e2fsck -fn (0 errors).
"""
import os, shutil, subprocess

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
R5_IMG = os.path.join(ROOT, "backups/system.v18.0-20261224-r5_final.img")
WORK = os.path.join(ROOT, "out/_build_r12")
BT = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0")
AJAR = os.path.expanduser("~/Android/Sdk/platforms/android-38.0-beta1/android.jar")
KS = os.path.expanduser("~/rom_build/keys/pixelos_daisy.jks")

assert os.path.exists(SYS_IMG), f"Missing {SYS_IMG}"
assert os.path.exists(R5_IMG), f"Missing {R5_IMG}"

shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK, exist_ok=True)


def dbg_dump(img, path, dst):
    subprocess.run(["debugfs", "-R", f'dump {path} "{dst}"', img], capture_output=True, check=True)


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


def build_rro(name, pkg, target_pkg, priority, values_xml):
    d = os.path.join(WORK, name)
    os.makedirs(os.path.join(d, "res/values"), exist_ok=True)
    with open(os.path.join(d, "AndroidManifest.xml"), "w") as f:
        f.write(f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="1812"
    android:versionName="18.0-r12">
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
        "--out", out_apk, f"{d}/a.apk"
    ], check=True)
    return out_apk


# 1. Restore clean r5 NexusLauncherRelease.apk
nl_clean = os.path.join(WORK, "NexusLauncherRelease_r5.apk")
dbg_dump(R5_IMG, "system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk", nl_clean)
assert os.path.getsize(nl_clean) > 10_000_000, "Restored NexusLauncherRelease.apk unexpectedly small"
dbg_write_file(SYS_IMG, nl_clean, "system/system_ext/priv-app/NexusLauncherRelease/NexusLauncherRelease.apk")
print(f"[OK] Restored clean r5 NexusLauncherRelease.apk ({os.path.getsize(nl_clean)} bytes)")

# 2. Remove DaisyDoubleTapOverlay.apk
dbg_run(SYS_IMG, "rm system/product/overlay/DaisyDoubleTapOverlay.apk\n")
print("[OK] Removed system/product/overlay/DaisyDoubleTapOverlay.apk")

# 3. Rebuild PixelRecentsOverlay.apk with config_defaultContentSuggestionsService added
recents_apk = build_rro(
    "PixelRecentsOverlay",
    "com.pixelos.daisy.recents.overlay",
    "android",
    999,
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="config_defaultAppPredictionService" translatable="false">com.google.android.as/com.google.android.apps.miphone.aiai.app.AiAiPredictionService</string>
    <string name="config_defaultContentCaptureService" translatable="false">com.google.android.as/com.google.android.apps.miphone.aiai.app.AiAiContentCaptureService</string>
    <string name="config_defaultContentSuggestionsService" translatable="false">com.google.android.as/com.google.android.apps.miphone.aiai.app.AiAiContentSuggestionsService</string>
    <string name="config_defaultSearchUiService" translatable="false">com.google.android.as/com.google.android.apps.miphone.aiai.app.AiAiSearchUiService</string>
    <string name="config_defaultSmartspaceService" translatable="false">com.google.android.as/com.google.android.apps.miphone.aiai.app.AiAiSmartspaceService</string>
    <string name="config_recentsComponentName" translatable="false">com.google.android.apps.nexuslauncher/com.android.quickstep.RecentsActivity</string>
</resources>
"""
)
dbg_write_file(SYS_IMG, recents_apk, "system/product/overlay/PixelRecentsOverlay.apk")
print("[OK] Updated PixelRecentsOverlay.apk (+config_defaultContentSuggestionsService)")

# 4. Refine PixelOSLauncherOverlay.apk
pl_apk = build_rro(
    "PixelOSLauncherOverlay",
    "com.pixelos.daisy.pixeloslauncher.overlay",
    "com.google.android.apps.nexuslauncher",
    999,
    """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <bool name="apps_list_pref_two_lines_toggle">true</bool>
    <bool name="reduce_workspace_blur_usage">true</bool>
    <bool name="config_widgetPickerSupportsBlurTokens">false</bool>
    <bool name="search_pref_result_people_enabled">true</bool>
    <bool name="search_pref_result_play_enabled">true</bool>
    <bool name="search_pref_result_settings_enabled">true</bool>
    <bool name="search_pref_result_shortcuts_enabled">true</bool>
    <bool name="search_pref_result_tips_enabled">true</bool>
    <bool name="search_pref_result_web_suggest_enabled">true</bool>
    <bool name="search_pref_show_hidden_targets">false</bool>
    <bool name="search_pref_show_ime">false</bool>
</resources>
"""
)
dbg_write_file(SYS_IMG, pl_apk, "system/product/overlay/PixelOSLauncherOverlay.apk")
print("[OK] Updated PixelOSLauncherOverlay.apk")

# 5. Validate ext4 filesystem cleanly
shutil.rmtree(WORK, ignore_errors=True)
print("[INFO] Running e2fsck -fn on out/system.pixelos.img ...")
res = subprocess.run(["e2fsck", "-fn", SYS_IMG], capture_output=True, text=True)
print(res.stdout.strip())
if res.stderr.strip():
    print(res.stderr.strip())
assert res.returncode == 0, f"e2fsck failed with code {res.returncode}"
print("[PASS] out/system.pixelos.img verified cleanly with 0 errors!")
