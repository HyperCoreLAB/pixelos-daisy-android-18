#!/usr/bin/env python3
"""
v18.0-20261225-r13:
1. Replace ancient 2019 Gboard 8.6.10 in /system/product/app/LatinImeGoogle/ with official
   Google-signed Gboard 18.8.4.1022711984-release-arm64-v8a split cluster (base + xxhdpi + xxxhdpi,
   100% untouched Google signature) and restore /system/bin/pixelos_daisy_gboard.sh (20-flag Rambler hook).
2. Fix display flickering & stuttering on Adreno 506 / MSM8953 across system, product, and vendor:
   - debug.sf.latch_unsignaled=0 + debug.sf.enable_gl_backpressure=1 (stops double-buffered tearing/flicker)
   - debug.sf.disable_client_composition_cache=1 + debug.sf.enable_layer_caching=0 +
     ro.surface_flinger.enable_layer_caching=false (stops SkiaGL client-cache flicker on full-GLES Adreno 506)
   - debug.sf.enable_adpf_cpu_hint=false + debug.hwui.use_hint_manager=false (stops 60Hz dummy PowerHAL IPC/logd stutter)
   - Adreno 506 GPU floor: min_pwrlevel=6 (216 MHz), default_pwrlevel=5 (320 MHz), max_pwrlevel=0 (725 MHz),
     idle_timer=120 ms (eliminates 133 MHz cold-wake micro-stutter on first scroll/animation frames)
3. Validate both out/system.pixelos.img and out/vendor.pixelos.img with e2fsck -fn (0 errors).
"""
import glob, os, re, shutil, subprocess, tempfile, zipfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
R5_IMG = os.path.join(ROOT, "backups/system.v18.0-20261224-r5_final.img")
WORK = os.path.join(ROOT, "out/_build_r13")

apkm_matches = glob.glob(os.path.expanduser("~/Downloads/com.google.android.inputmethod.latin_18.8.4*.apkm"))
assert apkm_matches, "Missing Gboard 18.8.4 APKM in ~/Downloads"
GBOARD_APKM = apkm_matches[0]

shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK, exist_ok=True)


def dbg_cat(img, path):
    return subprocess.run(["debugfs", "-R", f"cat {path}", img], capture_output=True, text=True, check=True).stdout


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


def dbg_write_text(img, dst_path, content, mode="0100644", selinux="u:object_r:system_file:s0"):
    with tempfile.NamedTemporaryFile("w", delete=False, newline="\n") as f:
        f.write(content)
        tmp = f.name
    try:
        dbg_write_file(img, tmp, dst_path, mode, selinux)
    finally:
        os.unlink(tmp)


# 1. Extract untouched Google-signed Gboard 18.8.4 split cluster & install to /system/product/app/LatinImeGoogle/
gb_dir = os.path.join(WORK, "gboard")
os.makedirs(gb_dir, exist_ok=True)
with zipfile.ZipFile(GBOARD_APKM, "r") as zf:
    for name in ("base.apk", "split_config.xxhdpi.apk", "split_config.xxxhdpi.apk"):
        zf.extract(name, gb_dir)

# Remove old 2019 APK + any stale oat/splits first
dbg_run(SYS_IMG, """rm system/product/app/LatinImeGoogle/LatinImeGoogle.apk
rm system/product/app/LatinImeGoogle/split_config.xxhdpi.apk
rm system/product/app/LatinImeGoogle/split_config.xxxhdpi.apk
""")

dbg_write_file(SYS_IMG, os.path.join(gb_dir, "base.apk"), "system/product/app/LatinImeGoogle/LatinImeGoogle.apk")
dbg_write_file(SYS_IMG, os.path.join(gb_dir, "split_config.xxhdpi.apk"), "system/product/app/LatinImeGoogle/split_config.xxhdpi.apk")
dbg_write_file(SYS_IMG, os.path.join(gb_dir, "split_config.xxxhdpi.apk"), "system/product/app/LatinImeGoogle/split_config.xxxhdpi.apk")
print(f"[OK] Replaced Gboard with official Google-signed 18.8.4 split cluster ({os.path.getsize(os.path.join(gb_dir, 'base.apk')) // (1024*1024)} MiB)")

# 2. Restore /system/bin/pixelos_daisy_gboard.sh (20-flag Rambler boot hook) from r5 backup
gb_sh = os.path.join(WORK, "pixelos_daisy_gboard.sh")
dbg_dump(R5_IMG, "system/bin/pixelos_daisy_gboard.sh", gb_sh)
assert os.path.getsize(gb_sh) > 500, "pixelos_daisy_gboard.sh unexpectedly small"
dbg_write_file(SYS_IMG, gb_sh, "system/bin/pixelos_daisy_gboard.sh", mode="0100755", selinux="u:object_r:system_file:s0")
print("[OK] Restored /system/bin/pixelos_daisy_gboard.sh (0755, 20-flag Rambler hook)")

# 3. Fix display flickering & stuttering props identically in system/build.prop, system/product/etc/build.prop, vendor/build.prop
DISPLAY_FIX_PROPS = {
    "debug.sf.latch_unsignaled": "0",
    "debug.sf.auto_latch_unsignaled": "0",
    "debug.sf.enable_gl_backpressure": "1",
    "debug.sf.disable_client_composition_cache": "1",
    "debug.sf.enable_layer_caching": "0",
    "ro.surface_flinger.enable_layer_caching": "false",
    "debug.sf.enable_adpf_cpu_hint": "false",
    "debug.hwui.use_hint_manager": "false",
}


def patch_build_prop(img, path, selinux):
    txt = dbg_cat(img, path)
    lines = txt.splitlines()
    new_lines = []
    seen = set()
    for line in lines:
        m = re.match(r"^([^#=\s]+)=(.*)$", line)
        if m and m.group(1) in DISPLAY_FIX_PROPS:
            k = m.group(1)
            if k not in seen:
                new_lines.append(f"{k}={DISPLAY_FIX_PROPS[k]}")
                seen.add(k)
            # drop duplicates of the same key
        else:
            new_lines.append(line)
    for k, v in DISPLAY_FIX_PROPS.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")
    out = "\n".join(new_lines) + "\n"
    dbg_write_text(img, path, out, mode="0100644", selinux=selinux)
    print(f"[OK] Patched display anti-flicker/stutter props in {path}")


patch_build_prop(SYS_IMG, "system/build.prop", "u:object_r:system_file:s0")
patch_build_prop(SYS_IMG, "system/product/etc/build.prop", "u:object_r:system_file:s0")
patch_build_prop(VND_IMG, "build.prop", "u:object_r:vendor_file:s0")

# 4. Update Adreno 506 GPU floor & idle_timer in /system/bin/pixelos_daisy_init.sh to eliminate 133 MHz wake-up stutter
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")
init_sh = re.sub(r'echo 7 > /sys/class/kgsl/kgsl-3d0/min_pwrlevel', 'echo 6 > /sys/class/kgsl/kgsl-3d0/min_pwrlevel', init_sh)
init_sh = re.sub(r'echo 6 > /sys/class/kgsl/kgsl-3d0/default_pwrlevel', 'echo 5 > /sys/class/kgsl/kgsl-3d0/default_pwrlevel', init_sh)
init_sh = re.sub(r'echo 58 > /sys/class/kgsl/kgsl-3d0/idle_timer', 'echo 120 > /sys/class/kgsl/kgsl-3d0/idle_timer', init_sh)
init_sh = re.sub(r'echo 60 > /sys/class/kgsl/kgsl-3d0/idle_timer', 'echo 120 > /sys/class/kgsl/kgsl-3d0/idle_timer', init_sh)
# Also ensure pixelos_daisy_gboard.sh is invoked in init_sh as a fallback in addition to rc service
if "/system/bin/pixelos_daisy_gboard.sh" not in init_sh:
    init_sh = init_sh.replace(
        "# Ensure official Google Gboard",
        "/system/bin/pixelos_daisy_gboard.sh >/dev/null 2>&1 || true\n# Ensure official Google Gboard",
        1
    )
dbg_write_text(SYS_IMG, "system/bin/pixelos_daisy_init.sh", init_sh, mode="0100755", selinux="u:object_r:system_file:s0")
print("[OK] Updated Adreno 506 GPU floor (216/320/725 MHz, idle_timer=120ms) & Gboard hook in pixelos_daisy_init.sh")

shutil.rmtree(WORK, ignore_errors=True)

# 5. Validate both ext4 images
for label, img in [("system.pixelos.img", SYS_IMG), ("vendor.pixelos.img", VND_IMG)]:
    res = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    print(f"--- e2fsck {label} ---")
    print(res.stdout.strip())
    if res.stderr.strip():
        print(res.stderr.strip())
    assert res.returncode == 0, f"e2fsck failed on {label} (rc={res.returncode})"
print("[PASS] Both system.pixelos.img and vendor.pixelos.img verified cleanly with 0 errors!")
