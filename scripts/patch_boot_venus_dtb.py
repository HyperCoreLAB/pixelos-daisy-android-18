#!/usr/bin/env python3
"""Patch venus_region@0 in appended DTBs of boot.origkern_ext4.img from shared-dma-pool
(which overflows CONFIG_CMA_AREAS=8) to removed-dma-pool at 0x8f000000..0x8f800000 (8 MiB)."""
import struct, sys

FDT_BEGIN_NODE, FDT_END_NODE, FDT_PROP, FDT_NOP, FDT_END = 1, 2, 3, 4, 9

def align4(n): return (n + 3) & ~3

def find_str_off(strings, name):
    needle = name.encode() + b"\x00"
    off = 0
    while True:
        idx = strings.find(needle, off)
        if idx < 0:
            raise RuntimeError(f"String {name!r} not in DTB string table")
        if idx == 0 or strings[idx-1] == 0:
            return idx
        off = idx + 1

def prop_bytes(nameoff, val):
    pad = b"\x00" * (align4(len(val)) - len(val))
    return struct.pack(">III", FDT_PROP, len(val), nameoff) + val + pad

def patch_dtb(b):
    magic, totalsize, off_struct, off_strings, off_rsv, ver, lcv, bootcpu, sz_str, sz_struct = struct.unpack(">10I", b[:40])
    assert magic == 0xd00dfeed
    strings = b[off_strings:off_strings+sz_str]
    off_compat = find_str_off(strings, "compatible")
    off_nomap  = find_str_off(strings, "no-map")
    off_reg    = find_str_off(strings, "reg")
    off_ph     = find_str_off(strings, "phandle")

    pos = off_struct
    out_struct = bytearray()
    stack = []
    in_venus = False
    venus_phandle = None
    patched = False

    while pos < off_struct + sz_struct:
        tok = struct.unpack(">I", b[pos:pos+4])[0]; pos += 4
        if tok == FDT_BEGIN_NODE:
            end = b.index(b"\x00", pos)
            name = b[pos:end].decode()
            raw_name = b[pos:align4(end + 1)]
            pos = align4(end + 1)
            stack.append(name)
            out_struct += struct.pack(">I", FDT_BEGIN_NODE) + raw_name
            if name == "venus_region@0":
                in_venus = True
        elif tok == FDT_END_NODE:
            if in_venus:
                assert venus_phandle is not None
                out_struct += prop_bytes(off_compat, b"removed-dma-pool\x00")
                out_struct += prop_bytes(off_nomap, b"")
                out_struct += prop_bytes(off_reg, struct.pack(">QQ", 0x8f000000, 0x800000))
                out_struct += prop_bytes(off_ph, venus_phandle)
                in_venus = False
                patched = True
            stack.pop()
            out_struct += struct.pack(">I", FDT_END_NODE)
        elif tok == FDT_PROP:
            plen, nameoff = struct.unpack(">II", b[pos:pos+8]); pos += 8
            val = b[pos:pos+plen]
            next_pos = pos + align4(plen)
            if in_venus:
                pname = strings[nameoff:strings.index(b"\x00", nameoff)].decode()
                if pname == "phandle":
                    venus_phandle = val
            else:
                out_struct += struct.pack(">III", FDT_PROP, plen, nameoff) + b[pos:next_pos]
            pos = next_pos
        elif tok == FDT_NOP:
            out_struct += struct.pack(">I", FDT_NOP)
        elif tok == FDT_END:
            out_struct += struct.pack(">I", FDT_END)
            break
        else:
            raise RuntimeError(f"Unknown FDT token {tok}")

    assert patched, "venus_region@0 not found!"
    new_sz_struct = len(out_struct)
    new_off_strings = off_struct + new_sz_struct
    new_totalsize = new_off_strings + sz_str
    hdr = struct.pack(">10I", magic, new_totalsize, off_struct, new_off_strings, off_rsv, ver, lcv, bootcpu, sz_str, new_sz_struct)
    return hdr + b[40:off_struct] + bytes(out_struct) + strings

def patch_boot_img(path):
    img = open(path, "rb").read()
    assert img[:8] == b"ANDROID!"
    ksize, kaddr, rsize, raddr, ssize, saddr, taddr, psize, hdrver = struct.unpack("<9I", img[8:44])
    kstart = psize
    kpages = (ksize + psize - 1) // psize
    rstart = kstart + kpages * psize
    kernel = img[kstart:kstart+ksize]

    # Locate all appended DTBs
    dtbs = []
    pos = 0
    while True:
        idx = kernel.find(b"\xd0\x0d\xfe\xed", pos)
        if idx < 0: break
        tsz = struct.unpack(">I", kernel[idx+4:idx+8])[0]
        if 10000 < tsz < 2000000 and idx + tsz <= len(kernel):
            dtbs.append((idx, tsz))
            pos = idx + tsz
        else:
            pos = idx + 4
    assert len(dtbs) >= 1, "No appended DTBs found"
    first_dtb = dtbs[0][0]
    new_kernel = bytearray(kernel[:first_dtb])
    for i, (off, sz) in enumerate(dtbs):
        pdtb = patch_dtb(kernel[off:off+sz])
        print(f"Patched DTB[{i}]: {sz} -> {len(pdtb)} bytes")
        new_kernel += pdtb
    # Keep any trailing bytes after last DTB (if any)
    last_end = dtbs[-1][0] + dtbs[-1][1]
    if last_end < len(kernel):
        new_kernel += kernel[last_end:]

    new_ksize = len(new_kernel)
    new_kpages = (new_ksize + psize - 1) // psize
    new_hdr = bytearray(img[:psize])
    struct.pack_into("<I", new_hdr, 8, new_ksize)
    kpad = b"\x00" * (new_kpages * psize - new_ksize)
    rest = img[rstart:]
    new_img = bytes(new_hdr) + bytes(new_kernel) + kpad + rest
    open(path, "wb").write(new_img)
    print(f"Updated {path}: ksize {ksize} -> {new_ksize}, total {len(img)} -> {len(new_img)} bytes")

if __name__ == "__main__":
    patch_boot_img(sys.argv[1])
