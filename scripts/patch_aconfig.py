#!/usr/bin/env python3
"""Proper parser + patcher for Android 18 aconfig storage (package.map, flag.map, flag.val)
and aconfig_flags.pb protobuf metadata."""
import struct, sys

def parse_hdr(b):
    ver, slen = struct.unpack("<II", b[0:8])
    cont = b[8:8+slen].decode()
    pos = 8 + slen
    ftype = b[pos]; pos += 1
    fsize, nitems = struct.unpack("<II", b[pos:pos+8]); pos += 8
    return ver, cont, ftype, fsize, nitems, pos

def find_flag_val_offset(dir_path, target_pkg, target_flag):
    pm = open(f"{dir_path}/package.map", "rb").read()
    fm = open(f"{dir_path}/flag.map", "rb").read()
    fv = open(f"{dir_path}/flag.val", "rb").read()

    pver, pcont, _, _, pnitems, ppos = parse_hdr(pm)
    pbuck_off, pnode_off = struct.unpack("<II", pm[ppos:ppos+8])
    pos = pnode_off
    pkg_id, bool_start = None, None
    for _ in range(pnitems):
        slen = struct.unpack("<I", pm[pos:pos+4])[0]; pos += 4
        name = pm[pos:pos+slen].decode(); pos += slen
        pid = struct.unpack("<I", pm[pos:pos+4])[0]; pos += 4
        if pver >= 2:
            fp = struct.unpack("<Q", pm[pos:pos+8])[0]; pos += 8
        bstart, next_off = struct.unpack("<Ii", pm[pos:pos+8]); pos += 8
        if name == target_pkg:
            pkg_id, bool_start = pid, bstart
            break
    assert pkg_id is not None, f"pkg {target_pkg} not found"

    fver, fcont, _, _, fnitems, fpos = parse_hdr(fm)
    fbuck_off, fnode_off = struct.unpack("<II", fm[fpos:fpos+8])
    pos = fnode_off
    flag_idx = None
    for _ in range(fnitems):
        pid = struct.unpack("<I", fm[pos:pos+4])[0]; pos += 4
        slen = struct.unpack("<I", fm[pos:pos+4])[0]; pos += 4
        fname = fm[pos:pos+slen].decode(); pos += slen
        fltype = struct.unpack("<H", fm[pos:pos+2])[0]; pos += 2
        fidx, next_off = struct.unpack("<Hi", fm[pos:pos+6]); pos += 6
        if pid == pkg_id and fname == target_flag:
            flag_idx = bool_start + fidx
            break
    assert flag_idx is not None, f"flag {target_flag} not found"

    vver, vcont, _, _, vnitems, vpos = parse_hdr(fv)
    val_off = struct.unpack("<I", fv[vpos:vpos+4])[0]
    byte_off = val_off + flag_idx
    return byte_off, fv[byte_off]

def read_varint(b, i):
    v, s = 0, 0
    while True:
        c = b[i]; i += 1
        v |= (c & 0x7f) << s
        if not (c & 0x80): return v, i
        s += 7

def encode_varint(v):
    out = bytearray()
    while True:
        c = v & 0x7f; v >>= 7
        if v: out.append(c | 0x80)
        else: out.append(c); return bytes(out)

def patch_pb(in_path, out_path, target_set):
    data = open(in_path, "rb").read()
    i, n = 0, len(data)
    out = bytearray()
    changed = []
    while i < n:
        tag, i = read_varint(data, i)
        fn, wt = tag >> 3, tag & 7
        assert wt == 2 and fn == 1
        ln, i = read_varint(data, i)
        fb = bytearray(data[i:i+ln]); i += ln
        # Parse fields inside parsed_flag
        j, m = 0, len(fb)
        pkg, name = "", ""
        state_val_pos = None
        while j < m:
            ftag, j = read_varint(fb, j)
            ffn, fwt = ftag >> 3, ftag & 7
            if fwt == 0:
                vpos = j
                fv, j = read_varint(fb, j)
                if ffn == 6:
                    state_val_pos = (vpos, fv)
            elif fwt == 2:
                fln, j = read_varint(fb, j)
                fval = fb[j:j+fln]; j += fln
                if ffn == 1: pkg = fval.decode()
                elif ffn == 2: name = fval.decode()
            elif fwt == 1: j += 8
            elif fwt == 5: j += 4
        full = f"{pkg}.{name}"
        if full in target_set:
            vpos, old_st = state_val_pos
            assert old_st == 2, f"{full} expected state=2 (DISABLED), got {old_st}"
            fb[vpos] = 1  # ENABLED
            changed.append(full)
        out += encode_varint(tag) + encode_varint(len(fb)) + fb
    assert set(changed) == set(target_set), f"Mismatch: changed={changed} expected={target_set}"
    open(out_path, "wb").write(out)
    print(f"Patched PB {out_path}: {len(out)} bytes, flipped {changed}")

SCR = "/home/riajul/.gemini/antigravity/brain/50a92217-238c-4c6a-a733-5da78db5f417/scratch/aconfig"

# 1. Verify and patch system_ext/etc/aconfig/flag.val + aconfig_flags.pb
off_badge, cur_badge = find_flag_val_offset(f"{SCR}/ext", "com.android.launcher3", "enable_notification_count_badge")
print(f"system_ext: enable_notification_count_badge @ 0x{off_badge:x} cur={cur_badge}")
assert cur_badge == 0
ext_fv = bytearray(open(f"{SCR}/ext/flag.val", "rb").read())
ext_fv[off_badge] = 1
open(f"{SCR}/ext/flag.val.patched", "wb").write(ext_fv)
patch_pb(f"{SCR}/system_ext_aconfig_flags.pb", f"{SCR}/system_ext_aconfig_flags.pb.patched",
         {"com.android.launcher3.enable_notification_count_badge"})

# 2. Verify and patch system/etc/aconfig/flag.val + aconfig_flags.pb
off_aff, cur_aff = find_flag_val_offset(f"{SCR}/sys", "com.android.systemui.shared", "app_launch_quick_affordances")
off_clk, cur_clk = find_flag_val_offset(f"{SCR}/sys", "com.android.systemui", "clock_stack_update")
off_blur, cur_blur = find_flag_val_offset(f"{SCR}/sys", "com.android.systemui", "notification_shade_blur")
print(f"system: app_launch_quick_affordances @ 0x{off_aff:x} cur={cur_aff}")
print(f"system: clock_stack_update           @ 0x{off_clk:x} cur={cur_clk}")
print(f"system: notification_shade_blur      @ 0x{off_blur:x} cur={cur_blur} (UNTOUCHED)")
assert cur_aff == 0 and cur_clk == 0 and cur_blur == 1
sys_fv = bytearray(open(f"{SCR}/sys/flag.val", "rb").read())
sys_fv[off_aff] = 1
sys_fv[off_clk] = 1
open(f"{SCR}/sys/flag.val.patched", "wb").write(sys_fv)
patch_pb(f"{SCR}/system_aconfig_flags.pb", f"{SCR}/system_aconfig_flags.pb.patched",
         {"com.android.systemui.shared.app_launch_quick_affordances", "com.android.systemui.clock_stack_update"})
print("ALL_ACONFIG_PATCHES_VERIFIED")
