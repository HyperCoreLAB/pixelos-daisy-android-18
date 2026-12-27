#!/usr/bin/env python3
"""
Configure Google Pixel 11 Pro XL (kodiak) identity for Google services on PixelOS daisy port (r34):
- Google / Play Store / Wallpaper & Style / Gemini / Photos recognize the device as:
  * Brand: google
  * Manufacturer: Google
  * Model / Marketname: Pixel 11 Pro XL
  * Fingerprint: google/kodiak/kodiak:18/DP21.261120.006/17058340:user/release-keys
  * Client ID base: android-google
- Preserves 100% daisy port & hardware compatibility:
  * ro.product.device=daisy, ro.build.product=daisy, ro.pixelos.device=daisy
  * vendor/build.prop hardware props (daisy / Mi A2 Lite) untouched
  * PixelOS OTA updater (HyperCoreLAB/pixelos-daisy-android-18) untouched
"""
import os
import re
import subprocess
import tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
VERSION = "18.0-20261227-r34"
FP = "google/kodiak/kodiak:18/DP21.261120.006/17058340:user/release-keys"

assert os.path.exists(SYS_IMG), f"Missing {SYS_IMG}"
assert os.path.exists(VND_IMG), f"Missing {VND_IMG}"


def dbg_cat(img, path):
    return subprocess.run(
        ["debugfs", "-R", f"cat {path}", img],
        capture_output=True, text=True, check=True,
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


# 1. system/build.prop
patch_props(
    SYS_IMG,
    "system/build.prop",
    {
        "ro.product.brand": "google",
        "ro.product.manufacturer": "Google",
        "ro.product.model": "Pixel 11 Pro XL",
        "ro.product.marketname": "Pixel 11 Pro XL",
        "ro.product.system.brand": "google",
        "ro.product.system.manufacturer": "Google",
        "ro.product.system.model": "Pixel 11 Pro XL",
        "ro.build.fingerprint": FP,
        "ro.system.build.fingerprint": FP,
        "ro.com.google.clientidbase": "android-google",
        "ro.pixelos.build.version": VERSION,
    },
    "u:object_r:system_file:s0",
)

# 2. system/product/etc/build.prop
patch_props(
    SYS_IMG,
    "system/product/etc/build.prop",
    {
        "ro.product.product.brand": "google",
        "ro.product.product.manufacturer": "Google",
        "ro.product.product.model": "Pixel 11 Pro XL",
        "ro.product.product.marketname": "Pixel 11 Pro XL",
        "ro.product.build.fingerprint": FP,
        "ro.com.google.clientidbase": "android-google",
        "ro.pixelos.build.version": VERSION,
    },
    "u:object_r:system_file:s0",
)

# 3. system/system_ext/etc/build.prop
patch_props(
    SYS_IMG,
    "system/system_ext/etc/build.prop",
    {
        "ro.product.system_ext.brand": "google",
        "ro.product.system_ext.manufacturer": "Google",
        "ro.product.system_ext.model": "Pixel 11 Pro XL",
        "ro.system_ext.build.fingerprint": FP,
    },
    "u:object_r:system_file:s0",
)

# 4. vendor/build.prop (keep all daisy hardware props untouched, only bump build version)
patch_props(
    VND_IMG,
    "build.prop",
    {"ro.pixelos.build.version": VERSION},
    "u:object_r:vendor_file:s0",
)

# 5. Validate both ext4 images with e2fsck -fn
for label, img in [("system", SYS_IMG), ("vendor", VND_IMG)]:
    p = subprocess.run(["e2fsck", "-fn", img], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {label}:\n{p.stdout}\n{p.stderr}")
    print(f"[OK] e2fsck -fn {label}: 0 errors")
print(f"[PASS] PixelOS {VERSION} configured as Google Pixel 11 Pro XL on daisy port!")
