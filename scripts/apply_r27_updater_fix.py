#!/usr/bin/env python3
"""
v18.0-20261226-r27:
Install upgraded PixelSystemUpdater.apk (background ForegroundService + HTTP Range resume +
direct /cache/system_update.zip BCB install via IRecoverySystem.rebootRecoveryWithCommand,
bypassing missing /system/bin/uncrypt), Doze whitelist, and stamp ro.pixelos.build.version=18.0-20261226-r27.
"""
import os, re, shutil, subprocess, tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
UPD_APK = os.path.join(ROOT, "out/_build_updater/PixelSystemUpdater.apk")

# 1. Build upgraded PixelSystemUpdater.apk
subprocess.run(["python3", os.path.join(ROOT, "scripts/build_native_updater.py")], check=True)
assert os.path.exists(UPD_APK), f"Missing {UPD_APK}"


def dbg_cat(img, path):
    return subprocess.run(
        ["debugfs", "-R", f"cat {path}", img],
        capture_output=True, text=True, check=True
    ).stdout


def dbg_write_file(img, src_file, dst_path, mode="0100644", selinux="u:object_r:system_file:s0"):
    cmds = f"""rm {dst_path}
write "{src_file}" {dst_path}
sif {dst_path} mode {mode}
sif {dst_path} uid 0
sif {dst_path} gid 0
ea_set {dst_path} security.selinux {selinux}\\000
"""
    p = subprocess.run(["debugfs", "-w", img], input=cmds, text=True, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"debugfs failed for {dst_path}: {p.stderr}")


def dbg_write_text(img, dst_path, content, mode="0100644", selinux="u:object_r:system_file:s0"):
    with tempfile.NamedTemporaryFile("w", delete=False, newline="\n") as f:
        f.write(content)
        tmp = f.name
    try:
        dbg_write_file(img, tmp, dst_path, mode=mode, selinux=selinux)
    finally:
        os.unlink(tmp)


# 2. Install PixelSystemUpdater.apk into /system/system_ext/priv-app/PixelSystemUpdater/
dbg_write_file(
    SYS_IMG, UPD_APK,
    "system/system_ext/priv-app/PixelSystemUpdater/PixelSystemUpdater.apk",
    mode="0100644", selinux="u:object_r:system_file:s0"
)
print(f"[OK] Installed upgraded PixelSystemUpdater.apk ({os.path.getsize(UPD_APK)} bytes)")

# 3. Whitelist org.pixelos.daisy.updater from Doze & grant POST_NOTIFICATIONS in pixelos_daisy_init.sh
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")
R27_TAG = "# R27 Native System Updater Doze whitelist & notification grant"
if R27_TAG not in init_sh:
    r27_block = """
# R27 Native System Updater Doze whitelist & notification grant
dumpsys deviceidle whitelist +org.pixelos.daisy.updater >/dev/null 2>&1 || true
am set-standby-bucket org.pixelos.daisy.updater active >/dev/null 2>&1 || true
pm grant org.pixelos.daisy.updater android.permission.POST_NOTIFICATIONS >/dev/null 2>&1 || true
"""
    init_sh = init_sh.rstrip() + "\n" + r27_block
    dbg_write_text(
        SYS_IMG, "system/bin/pixelos_daisy_init.sh", init_sh,
        mode="0100755", selinux="u:object_r:system_file:s0"
    )
    print("[OK] Added updater Doze whitelist & notification grant to pixelos_daisy_init.sh")

# 4. Stamp ro.pixelos.build.version=18.0-20261226-r27 across system, product, vendor
PROPS = {
    "ro.pixelos.build.version": "18.0-20261226-r27",
    "ro.pixelos.build.date": "20261226",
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
    print(f"[OK] Stamped r27 build version in {path}")


patch_prop(SYS_IMG, "system/build.prop", "u:object_r:system_file:s0")
patch_prop(SYS_IMG, "system/product/etc/build.prop", "u:object_r:system_file:s0")
patch_prop(VND_IMG, "build.prop", "u:object_r:vendor_file:s0")

# 5. Cleanup temp build dir & verify both images with e2fsck -fn
shutil.rmtree(os.path.join(ROOT, "out/_build_updater"), ignore_errors=True)
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
