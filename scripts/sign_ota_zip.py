#!/usr/bin/env python3
"""
Append an Android AOSP whole-file OTA signature (SignApk v1/v2-compatible PKCS#7
detached signature in the ZIP EOCD comment) so stock AOSP / PixelOS Recovery
accepts the ZIP when our matching public certificate is in otacerts.zip.

Reference: AOSP recovery/otautil/verifier.cpp (verify_file).
Layout at end of signed ZIP:
  [ZIP data up to EOCD comment_len (2 bytes)]
  [PKCS#7 DER signature bytes]
  [2-byte LE: start of signature from EOF (sig_len + 6)]
  [2-byte magic: 0xff 0xff]
  [2-byte LE: total EOCD comment length (sig_len + 6)]
"""
import os
import struct
import subprocess
import sys
import tempfile


def sign_ota_zip(in_zip: str, out_zip: str, key_pem: str, cert_pem: str) -> None:
    file_size = os.path.getsize(in_zip)
    with open(in_zip, "rb") as f:
        f.seek(max(0, file_size - 65557))
        tail = f.read()

    eocd_rel = tail.rfind(b"PK\x05\x06")
    if eocd_rel < 0:
        raise RuntimeError("ZIP EOCD not found")
    eocd_abs = max(0, file_size - 65557) + eocd_rel
    orig_comment_len = struct.unpack_from("<H", tail, eocd_rel + 20)[0]
    if orig_comment_len != 0:
        raise RuntimeError(f"Expected 0-byte EOCD comment, got {orig_comment_len}")

    # Signed data is the entire ZIP up to (and NOT including) the 2-byte comment_len
    signed_len = eocd_abs + 20

    with tempfile.NamedTemporaryFile(delete=False) as sig_tmp:
        sig_path = sig_tmp.name

    try:
        # Stream the exact signed_len bytes into openssl cms -sign (SHA-256, PKCS#7 DER, noattr)
        cmd = [
            "openssl", "cms", "-sign",
            "-binary", "-noattr", "-nosmimecap",
            "-md", "sha256",
            "-signer", cert_pem,
            "-inkey", key_pem,
            "-outform", "DER",
            "-out", sig_path,
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        with open(in_zip, "rb") as f:
            rem = signed_len
            while rem > 0:
                chunk = f.read(min(1 << 20, rem))
                if not chunk:
                    break
                proc.stdin.write(chunk)
                rem -= len(chunk)
        proc.stdin.close()
        _, err = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"openssl cms failed: {err.decode(errors='replace')}")

        sig = open(sig_path, "rb").read()
    finally:
        if os.path.exists(sig_path):
            os.unlink(sig_path)

    comment_len = len(sig) + 6
    if comment_len > 65535:
        raise RuntimeError(f"Signature too large: {len(sig)}")

    footer = (
        struct.pack("<H", comment_len)  # EOCD comment length
        + sig
        + struct.pack("<H", comment_len)  # signature start from EOF
        + b"\xff\xff"                     # AOSP OTA footer magic
        + struct.pack("<H", comment_len)  # EOCD comment length (repeated)
    )

    tmp_out = out_zip + ".signing_tmp"
    with open(in_zip, "rb") as fin, open(tmp_out, "wb") as fout:
        rem = signed_len
        while rem > 0:
            chunk = fin.read(min(4 << 20, rem))
            if not chunk:
                break
            fout.write(chunk)
            rem -= len(chunk)
        fout.write(footer)
    os.replace(tmp_out, out_zip)
    print(f"Signed OTA ZIP: {out_zip} (sig={len(sig)} B, comment={comment_len} B)")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(f"Usage: {sys.argv[0]} <in.zip> <out.zip> <key.pem> <cert.pem>", file=sys.stderr)
        sys.exit(2)
    sign_ota_zip(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
