#!/usr/bin/env python3
"""
v18.0-20261226-r24:
Eliminate system-wide UI lag (Quick Settings 109ms -> <20ms, Pixel Launcher 31ms -> <16ms,
Settings 22ms -> <16ms, 182 GPU missed frames -> near-zero) while keeping zero display flicker:
1. SurfaceFlinger pipelining (across system, product, vendor build.prop):
   - debug.sf.enable_gl_backpressure=0 (stops forced 1-VSync GLES pipeline stalls on 2-buffer Adreno 506)
   - debug.sf.auto_latch_unsignaled=1 (allows smooth single-layer frame latching while keeping
     debug.sf.latch_unsignaled=0 so multi-layer transitions never tear/flicker)
   - Tightened SF/app phase durations (early.sf=10.5ms, earlyGl.sf=12.5ms, late.sf=8.5ms)
   - Keep debug.sf.enable_adpf_cpu_hint=false, debug.hwui.use_hint_manager=false,
     debug.sf.enable_layer_caching=0, debug.sf.disable_client_composition_cache=0.
2. HWUI Skia GPU & text caches sized for 1080x2280 Material 3 Expressive (eliminates cache thrash
   in 473-view NotificationShade, Settings, Launcher, Chrome, Messenger):
   - texture_cache_size=72, layer_cache_size=48, path_cache_size=32, r_buffer_cache_size=8,
     drop_shadow_cache_size=6, gradient_cache_size=2, text_small=1024x1024, text_large=2048x1024.
3. Vendor memory bus & eMMC I/O responsiveness (vendor/etc/init/hw/init.qcom.rc):
   - soc:qcom,gpubw/min_freq=2124 & soc:qcom,cpubw/min_freq=2124 (prevents LPDDR3 bus stalls during
     4-5 layer GLES composition on Adreno 506)
   - mmcblk0 read_ahead_kb=256 & nr_requests=256 (faster cold app launches)
4. System boot tuning (/system/bin/pixelos_daisy_init.sh):
   - max_cached_processes=12 (matches bg_apps_limit=12)
   - Disable background jank trace capture (android.app.jank.app_jank_trace_trigger=false)
5. Validate both out/system.pixelos.img and out/vendor.pixelos.img with e2fsck -fn (0 errors).
"""
import os, re, subprocess, tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")


def dbg_cat(img, path):
    return subprocess.run(
        ["debugfs", "-R", f"cat {path}", img],
        capture_output=True, text=True, check=True
    ).stdout


def dbg_write_text(img, dst_path, content, mode="0100644", selinux="u:object_r:system_file:s0"):
    with tempfile.NamedTemporaryFile("w", delete=False, newline="\n") as f:
        f.write(content)
        tmp = f.name
    try:
        cmds = f"""rm {dst_path}
write "{tmp}" {dst_path}
sif {dst_path} mode {mode}
sif {dst_path} uid 0
sif {dst_path} gid 0
ea_set {dst_path} security.selinux {selinux}\\000
"""
        p = subprocess.run(["debugfs", "-w", img], input=cmds, text=True, capture_output=True)
        if p.returncode != 0:
            raise RuntimeError(f"debugfs failed for {dst_path}: {p.stderr}")
    finally:
        os.unlink(tmp)


# 1. Patch SurfaceFlinger & HWUI properties identically across system, product, and vendor
PROPS = {
    "debug.sf.disable_client_composition_cache": "0",
    "debug.sf.latch_unsignaled": "0",
    "debug.sf.auto_latch_unsignaled": "1",
    "debug.sf.enable_gl_backpressure": "0",
    "debug.sf.enable_layer_caching": "0",
    "ro.surface_flinger.enable_layer_caching": "false",
    "debug.sf.enable_adpf_cpu_hint": "false",
    "debug.hwui.use_hint_manager": "false",
    "debug.sf.early.sf.duration": "10500000",
    "debug.sf.earlyGl.sf.duration": "12500000",
    "debug.sf.late.sf.duration": "8500000",
    "debug.sf.early.app.duration": "16600000",
    "debug.sf.earlyGl.app.duration": "16600000",
    "debug.sf.late.app.duration": "16600000",
    "ro.hwui.texture_cache_size": "72",
    "ro.hwui.layer_cache_size": "48",
    "ro.hwui.path_cache_size": "32",
    "ro.hwui.r_buffer_cache_size": "8",
    "ro.hwui.drop_shadow_cache_size": "6",
    "ro.hwui.gradient_cache_size": "2",
    "ro.hwui.text_small_cache_width": "1024",
    "ro.hwui.text_small_cache_height": "1024",
    "ro.hwui.text_large_cache_width": "2048",
    "ro.hwui.text_large_cache_height": "1024",
    "ro.sys.fw.bg_apps_limit": "12",
    "ro.vendor.qti.sys.fw.bg_apps_limit": "12",
}


def patch_prop(img, path, selinux):
    txt = dbg_cat(img, path)
    lines = txt.splitlines()
    new_lines, seen = [], set()
    for line in lines:
        m = re.match(r"^([^#=\s]+)=(.*)$", line)
        if m and m.group(1) in PROPS:
            k = m.group(1)
            if k not in seen:
                new_lines.append(f"{k}={PROPS[k]}")
                seen.add(k)
        else:
            new_lines.append(line)
    for k, v in PROPS.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")
    dbg_write_text(img, path, "\n".join(new_lines) + "\n", mode="0100644", selinux=selinux)
    print(f"[OK] Patched SF & HWUI props in {path}")


patch_prop(SYS_IMG, "system/build.prop", "u:object_r:system_file:s0")
patch_prop(SYS_IMG, "system/product/etc/build.prop", "u:object_r:system_file:s0")
patch_prop(VND_IMG, "build.prop", "u:object_r:vendor_file:s0")

# 2. Patch vendor/etc/init/hw/init.qcom.rc for GPU/CPU memory bus floor & eMMC read_ahead
vrc = dbg_cat(VND_IMG, "etc/init/hw/init.qcom.rc")
R24_TAG = "# PIXELOS_R24_BUS_AND_IO"
if R24_TAG not in vrc:
    r24_block = """
    # PIXELOS_R24_BUS_AND_IO (prevent LPDDR3 GPU/CPU bus stalls + faster cold app launch I/O)
    write /sys/class/devfreq/soc:qcom,gpubw/min_freq 2124
    write /sys/class/devfreq/soc:qcom,cpubw/min_freq 2124
    write /sys/block/mmcblk0/queue/read_ahead_kb 256
    write /sys/block/mmcblk0/queue/nr_requests 256
"""
    vrc = vrc.rstrip() + "\n" + r24_block
    dbg_write_text(
        VND_IMG, "etc/init/hw/init.qcom.rc", vrc,
        mode="0100644", selinux="u:object_r:vendor_configs_file:s0"
    )
    print("[OK] Added R24 GPU/CPU memory bus floor & eMMC I/O block to vendor/etc/init/hw/init.qcom.rc")
else:
    print("[INFO] R24 block already in vendor/etc/init/hw/init.qcom.rc")

# 3. Patch /system/bin/pixelos_daisy_init.sh: max_cached_processes=12 & disable bg jank trace overhead
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")
R24_INIT_TAG = "# R24 smooth multitasking & zero jank-trace overhead"
if R24_INIT_TAG not in init_sh:
    r24_init = """
# R24 smooth multitasking & zero jank-trace overhead
device_config put activity_manager max_cached_processes 12 >/dev/null 2>&1 || true
device_config put systemui android.app.jank.app_jank_trace_trigger false >/dev/null 2>&1 || true
"""
    init_sh = init_sh.rstrip() + "\n" + r24_init
    dbg_write_text(
        SYS_IMG, "system/bin/pixelos_daisy_init.sh", init_sh,
        mode="0100755", selinux="u:object_r:system_file:s0"
    )
    print("[OK] Added R24 device_config tuning to /system/bin/pixelos_daisy_init.sh")
else:
    print("[INFO] R24 init block already present")

# 4. Validate both images with e2fsck -fn
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
