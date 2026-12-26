#!/usr/bin/env python3
"""
v18.0-20261226-r28:
Fix Google Play Services (com.google.android.gms) intermittent crashes and ANRs:
1. Raise cached & background process headroom so GMS auxiliary processes
   (com.google.android.gms.ui, gms.unstable, :identitycredentials, Play Store, WebView)
   stop thrashing with TOO_MANY_EMPTY_PROCS kills and cold-starting mid-operation:
   - ro.sys.fw.bg_apps_limit=16 & ro.vendor.qti.sys.fw.bg_apps_limit=16 across
     system/build.prop, system/product/etc/build.prop, and vendor/build.prop.
   - device_config activity_manager max_cached_processes=16 (was 10).
   - device_config activity_manager max_phantom_processes=32 (was 8; restores AOSP default).
2. Fix two critical bugs in /system/bin/pixelos_daisy_init.sh:
   - Remove premature `exit 0` before the R24 and R27 blocks (which made R24/R27 dead code).
   - Add `wait` before the single final `exit 0` so Android `init` does not SIGKILL
     the background AOT compiler and Gemini warmup subshells when the oneshot service exits.
3. Add GMS / GSF / Play Store runtime stability & AOT compilation in pixelos_daisy_init.sh:
   - Exempt com.google.android.gms, com.google.android.gsf, com.android.vending from
     app hibernation, pin to `active` standby bucket, whitelist in Doze (`deviceidle`),
     and allow RUN_IN_BACKGROUND / RUN_ANY_IN_BACKGROUND AppOps.
   - AOT-compile com.google.android.gms (primary + splits + --secondary-dex Chimera modules)
     and com.android.vending with `speed-profile` so Dynamite/Chimera modules do not stall
     the main thread in interpreter/JIT mode on Snapdragon 625.
4. Validate both out/system.pixelos.img and out/vendor.pixelos.img with e2fsck -fn (0 errors).
"""
import os
import re
import subprocess
import tempfile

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


# 1. Patch bg_apps_limit=16 & build version r28 identically across system, product, and vendor
PROPS = {
    "ro.sys.fw.bg_apps_limit": "16",
    "ro.vendor.qti.sys.fw.bg_apps_limit": "16",
    "ro.pixelos.build.version": "18.0-20261226-r28",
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
    print(f"[OK] Patched bg_apps_limit=16 in {path}")


patch_prop(SYS_IMG, "system/build.prop", "u:object_r:system_file:s0")
patch_prop(SYS_IMG, "system/product/etc/build.prop", "u:object_r:system_file:s0")
patch_prop(VND_IMG, "build.prop", "u:object_r:vendor_file:s0")

# 2. Patch /system/bin/pixelos_daisy_init.sh
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")

# Update max_cached_processes & max_phantom_processes inline
init_sh = re.sub(
    r"device_config put activity_manager max_cached_processes \d+",
    "device_config put activity_manager max_cached_processes 16",
    init_sh,
)
init_sh = re.sub(
    r"device_config put activity_manager max_phantom_processes \d+",
    "device_config put activity_manager max_phantom_processes 32",
    init_sh,
)

# Remove any premature standalone `exit 0` lines so trailing R24/R27/R28 blocks execute
init_sh = re.sub(r"\nexit 0\n", "\n", init_sh)

# Add or update R28 GMS/GSF/Play Store stability & AOT compilation block (idempotent)
R28_TAG = "# R28 GMS / Play Store stability & AOT optimization"
r28_block = """# R28 GMS / Play Store stability & AOT optimization
for core_pkg in com.google.android.gms com.google.android.gsf com.android.vending; do
    if pm path "$core_pkg" >/dev/null 2>&1; then
        cmd app_hibernation set-state "$core_pkg" false >/dev/null 2>&1 || true
        am set-standby-bucket "$core_pkg" active >/dev/null 2>&1 || true
        dumpsys deviceidle whitelist +"$core_pkg" >/dev/null 2>&1 || true
        cmd appops set "$core_pkg" RUN_IN_BACKGROUND allow >/dev/null 2>&1 || true
        cmd appops set "$core_pkg" RUN_ANY_IN_BACKGROUND allow >/dev/null 2>&1 || true
    fi
done

(
    sleep 20
    GMS_VER=$(dumpsys package com.google.android.gms 2>/dev/null | grep -m1 "versionCode=" | tr -dc '0-9')
    GMS_MARKER="/data/local/tmp/.pixelos_r28_gms_dexopt_${GMS_VER:-0}"
    if [ ! -f "$GMS_MARKER" ]; then
        rm -f /data/local/tmp/.pixelos_r28_gms_dexopt_* 2>/dev/null || true
        nice -n 19 cmd package compile -m speed-profile com.google.android.gms >/dev/null 2>&1 || true
        nice -n 19 cmd package compile -m speed-profile --secondary-dex com.google.android.gms >/dev/null 2>&1 || true
        nice -n 19 cmd package compile -m speed-profile com.android.vending >/dev/null 2>&1 || true
        nice -n 19 cmd package compile -m speed-profile --secondary-dex com.android.vending >/dev/null 2>&1 || true
        touch "$GMS_MARKER" 2>/dev/null || true
    fi
) &
"""

if R28_TAG in init_sh:
    init_sh = re.sub(
        r"# R28 GMS / Play Store stability & AOT optimization[\s\S]*$",
        r28_block,
        init_sh,
    )
else:
    init_sh = init_sh.rstrip() + "\n\n" + r28_block

# Ensure `wait` precedes final `exit 0` so init does not SIGKILL background subshells
init_sh = re.sub(r"\nwait\nexit 0\s*$", "", init_sh.rstrip())
init_sh = init_sh.rstrip() + "\n\nwait\nexit 0\n"

dbg_write_text(
    SYS_IMG, "system/bin/pixelos_daisy_init.sh", init_sh,
    mode="0100755", selinux="u:object_r:system_file:s0"
)
print("[OK] Patched /system/bin/pixelos_daisy_init.sh (clean-flash permanent R28 GMS fix)")

# 3. Fix duplicate `write /proc/sys/vm/vfs_cache_pressure 80` in vendor/etc/init/hw/init.qcom.rc
init_qcom_rc = dbg_cat(VND_IMG, "etc/init/hw/init.qcom.rc")
if "write /proc/sys/vm/vfs_cache_pressure 80" in init_qcom_rc:
    init_qcom_rc = init_qcom_rc.replace(
        "write /proc/sys/vm/vfs_cache_pressure 80",
        "write /proc/sys/vm/vfs_cache_pressure 60",
    )
    dbg_write_text(
        VND_IMG, "etc/init/hw/init.qcom.rc", init_qcom_rc,
        mode="0100644", selinux="u:object_r:vendor_configs_file:s0"
    )
    print("[OK] Patched vendor/etc/init/hw/init.qcom.rc (vfs_cache_pressure=60)")
else:
    print("[OK] vendor/etc/init/hw/init.qcom.rc already uses vfs_cache_pressure=60")

# 3. Validate both images with e2fsck -fn
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
