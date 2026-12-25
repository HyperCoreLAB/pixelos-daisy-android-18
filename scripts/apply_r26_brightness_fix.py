#!/usr/bin/env python3
"""
v18.0-20261226-r26:
Fix lowest brightness not dim enough & dead zone on the lower 35% of the brightness slider:
- Root cause: /vendor/bin/hw/android.hardware.light-service.xiaomi_msm8953 had a hardcoded
  minimum clamp of 12/255 at offsets 0x8658..0x8664:
      8654: 12001ee1  and  w1, w23, #0xff
      8658: 52800188  mov  w8, #0xc   // =12
      8660: 7100303f  cmp  w1, #0xc
      8664: 1a81b101  csel w1, w8, w1, lt
  Every brightness setting from 1 through 12 was crushed to 12/255 (locking out the panel's
  11 dimmest hardware steps and creating a huge dead zone on the bottom of the slider).
- Fix: Lower the clamp from 12 (#0xc) to 1 (#0x1):
      8658: 52800028  mov  w8, #0x1
      8660: 7100043f  cmp  w1, #0x1
  Screen-off (0) uses its own branch so screen-off still writes 0, while screen-on safely
  unlocks every hardware step 1..255 with zero dead zone and preserves auto-brightness.
- Preserves UID/GID 0:0, mode 0755, SELinux u:object_r:hal_light_default_exec:s0, and
  verifies out/vendor.pixelos.img with e2fsck -fn (0 errors).
"""
import os, struct, subprocess, tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
VND_IMG = os.path.join(ROOT, "out/vendor.pixelos.img")
HAL_PATH = "bin/hw/android.hardware.light-service.xiaomi_msm8953"

tmp = tempfile.NamedTemporaryFile(delete=False).name
try:
    subprocess.run(["debugfs", "-R", f'dump {HAL_PATH} "{tmp}"', VND_IMG], check=True, capture_output=True)
    data = bytearray(open(tmp, "rb").read())

    # Verify exact original instructions before patching
    i_and, i_mov, i_add, i_cmp, i_csel = struct.unpack_from("<5I", data, 0x8654)
    assert i_and == 0x12001ee1, f"Unexpected insn at 0x8654: {hex(i_and)}"
    assert i_mov == 0x52800188, f"Unexpected insn at 0x8658: {hex(i_mov)}"
    assert i_cmp == 0x7100303f, f"Unexpected insn at 0x8660: {hex(i_cmp)}"
    assert i_csel == 0x1a81b101, f"Unexpected insn at 0x8664: {hex(i_csel)}"

    # Patch clamp threshold from 12 (#0xc) -> 1 (#0x1)
    struct.pack_into("<I", data, 0x8658, 0x52800028)  # mov w8, #0x1
    struct.pack_into("<I", data, 0x8660, 0x7100043f)  # cmp w1, #0x1

    with open(tmp, "wb") as f:
        f.write(data)

    # Verify patched disassembly
    dis = subprocess.check_output(
        ["llvm-objdump", "-d", "--start-address=0x8654", "--stop-address=0x866c", tmp],
        text=True
    )
    print(dis.strip())
    assert "mov\tw8, #0x1" in dis and "cmp\tw1, #0x1" in dis, "Disassembly verification failed"

    # Write back to vendor image preserving mode 0755, uid/gid 0:0, and SELinux label
    cmds = f"""rm {HAL_PATH}
write "{tmp}" {HAL_PATH}
sif {HAL_PATH} mode 0100755
sif {HAL_PATH} uid 0
sif {HAL_PATH} gid 0
ea_set {HAL_PATH} security.selinux u:object_r:hal_light_default_exec:s0\\000
"""
    p = subprocess.run(["debugfs", "-w", VND_IMG], input=cmds, text=True, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"debugfs failed: {p.stderr}")
    print(f"[OK] Patched {HAL_PATH} in {VND_IMG}")
finally:
    if os.path.exists(tmp):
        os.unlink(tmp)

# Validate ext4 filesystem
p = subprocess.run(["e2fsck", "-fn", VND_IMG], capture_output=True, text=True)
if p.returncode != 0:
    raise RuntimeError(f"e2fsck failed on vendor:\n{p.stdout}\n{p.stderr}")
print("[OK] e2fsck -fn vendor: 0 errors")
