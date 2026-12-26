#!/usr/bin/env python3
"""
Permanent clean-flash-safe system & vendor bugfixes for PixelOS Android 18 (daisy):
1. Fix SELinux-denied VM writes in vendor/etc/init/hw/init.qcom.rc:
   - `vendor_init` is denied `proc_extra_free_kbytes` and `proc_dirty_ratio`, so
     extra_free_kbytes stayed at 28856 (instead of 49152) and dirty_ratio stayed at 20.
   - Remove those denied writes from vendor/etc/init/hw/init.qcom.rc and apply them
     from /system/etc/init/pixelos_daisy.rc (u:r:init:s0).
2. Fix SELinux-denied schedutil writes in /system/etc/init/pixelos_daisy.rc:
   - Remove duplicate up_rate_limit_us / down_rate_limit_us writes that fail under
     system init (vendor/etc/init/hw/init.qcom.rc already sets them cleanly).
3. Eliminate 8,500+ WifiDataStall logcat error spam lines on legacy wcnss driver
   (`log.tag.WifiDataStall=S`, `persist.log.tag.WifiDataStall=S`).
4. Disable unsupported Linux 4.9 fs-verity ioctls (`ro.apk_verity.mode=0`) so
   system_server ResilientAtomicFile / AccessPersistence stop throwing ENOTTY IOExceptions.
5. Validate both out/system.pixelos.img and out/vendor.pixelos.img with e2fsck -fn (0 errors).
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


# 1. Patch /system/etc/init/pixelos_daisy.rc
daisy_rc = dbg_cat(SYS_IMG, "system/etc/init/pixelos_daisy.rc")
# Replace dirty_ratio 20 -> 15 and ensure extra_free_kbytes 49152 is written by system init
daisy_rc = daisy_rc.replace(
    "    write /proc/sys/vm/dirty_ratio 20\n",
    "    write /proc/sys/vm/extra_free_kbytes 49152\n    write /proc/sys/vm/dirty_ratio 15\n",
)
if "write /proc/sys/vm/extra_free_kbytes 49152" not in daisy_rc:
    daisy_rc = daisy_rc.replace(
        "    write /proc/sys/vm/dirty_ratio 15\n",
        "    write /proc/sys/vm/extra_free_kbytes 49152\n    write /proc/sys/vm/dirty_ratio 15\n",
    )
# Remove SELinux-denied schedutil writes (already set cleanly in vendor/etc/init/hw/init.qcom.rc)
daisy_rc = re.sub(r"^\s*write /sys/devices/system/cpu/cpufreq/schedutil/(up|down)_rate_limit_us .*\n", "", daisy_rc, flags=re.M)

dbg_write_text(
    SYS_IMG, "system/etc/init/pixelos_daisy.rc", daisy_rc,
    mode="0100644", selinux="u:object_r:system_file:s0"
)
print("[OK] Patched /system/etc/init/pixelos_daisy.rc")

# 2. Remove SELinux-denied extra_free_kbytes / dirty_ratio writes from vendor/etc/init/hw/init.qcom.rc
qcom_rc = dbg_cat(VND_IMG, "etc/init/hw/init.qcom.rc")
qcom_rc = re.sub(r"^\s*write /proc/sys/vm/(extra_free_kbytes|dirty_ratio) .*\n", "", qcom_rc, flags=re.M)
dbg_write_text(
    VND_IMG, "etc/init/hw/init.qcom.rc", qcom_rc,
    mode="0100644", selinux="u:object_r:vendor_configs_file:s0"
)
print("[OK] Cleaned SELinux-denied VM writes from vendor/etc/init/hw/init.qcom.rc")

# 3. Remove unused backup file from vendor
subprocess.run(
    ["debugfs", "-w", "-R", "rm etc/perf/perfboostsconfig.xml.bak", VND_IMG],
    capture_output=True, text=True
)
print("[OK] Removed dead backup vendor/etc/perf/perfboostsconfig.xml.bak (if present)")

# 4. Patch build.prop (WifiDataStall log silence + USAP pool RAM trim + disable unsupported Linux 4.9 fs-verity)
SYS_PROPS = {
    "ro.apk_verity.mode": "0",
    "log.tag.WifiDataStall": "S",
    "persist.log.tag.WifiDataStall": "S",
    "dalvik.vm.usap_pool_enabled": "true",
    "persist.device_config.runtime_native.usap_pool_enabled": "true",
    "dalvik.vm.usap_pool_size_max": "2",
    "dalvik.vm.usap_pool_size_min": "1",
    "ro.pixelos.build.version": "18.0-20261226-r29",
}
patch_props(SYS_IMG, "system/build.prop", SYS_PROPS, "u:object_r:system_file:s0")
patch_props(
    SYS_IMG,
    "system/product/etc/build.prop",
    {
        "dalvik.vm.usap_pool_size_max": "2",
        "dalvik.vm.usap_pool_size_min": "1",
        "ro.pixelos.build.version": "18.0-20261226-r29",
    },
    "u:object_r:system_file:s0",
)
patch_props(
    VND_IMG,
    "build.prop",
    {
        "ro.apk_verity.mode": "0",
        "ro.pixelos.build.version": "18.0-20261226-r29",
    },
    "u:object_r:vendor_file:s0",
)

# 5. Build and install upgraded PixelSystemUpdater.apk (v1829: GitHub fallback, redirect Range resume, post-install success UI/notification, full /cache sweep)
UPD_APK = os.path.join(ROOT, "out/_build_updater/PixelSystemUpdater.apk")
subprocess.run(["python3", os.path.join(ROOT, "scripts/build_native_updater.py")], check=True)
assert os.path.exists(UPD_APK), f"Missing {UPD_APK}"
upd_cmds = f"""rm system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk
write "{UPD_APK}" system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk
sif system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk mode 0100644
sif system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk uid 0
sif system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk gid 0
ea_set system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk security.selinux u:object_r:system_file:s0\\000
"""
p_upd = subprocess.run(["debugfs", "-w", SYS_IMG], input=upd_cmds, text=True, capture_output=True)
if p_upd.returncode != 0:
    raise RuntimeError(f"debugfs failed for PixelSystemUpdater.apk: {p_upd.stderr}")
print(f"[OK] Installed PixelSystemUpdater.apk v1830 ({os.path.getsize(UPD_APK)} bytes)")

# 5b. Whitelist org.pixelos.daisy.updater for hidden APIs so IRecoverySystem.rebootRecoveryWithCommand(String)
# writes the BCB directly to /misc instead of throwing NoSuchMethodException under targetSdk 36.
hiddenapi_xml = """<?xml version="1.0" encoding="utf-8"?>
<config>
    <hidden-api-whitelisted-app package="org.pixelos.daisy.updater" />
</config>
"""
dbg_write_text(
    SYS_IMG,
    "system/system_ext/etc/sysconfig/pixelos-updater-hiddenapi.xml",
    hiddenapi_xml,
    mode="0100644",
    selinux="u:object_r:system_file:s0",
)
print("[OK] Installed system/system_ext/etc/sysconfig/pixelos-updater-hiddenapi.xml")

# 6. Validate both images with e2fsck -fn
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
