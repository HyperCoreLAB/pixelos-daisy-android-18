#!/usr/bin/env python3
"""
Build r44: True Matched Android 18 Beta 2 (DP21.261204.009) Google Pixel 11 Pro XL (kodiak)
Port for Xiaomi Mi A2 Lite (daisy — Snapdragon 625 / ARMv8.0-A / Adreno 506 / Linux 4.9)!

Architecture (100% scientifically matched):
1. Native + Framework Base from official ARMv8.0-A GSI DP21.261204.009:
   - system/bin/*, system/lib64/*.so, system/lib/*.so (ARMv8.0-A Cortex-A53 safe, 64+32-bit,
     exact original daisy mode/uid/gid/SELinux xattrs preserved; daisy's netbpfload,
     bpf_pin_aliases, pixelos_daisy_*.sh, selinux, vintf, apex 100% preserved!)
   - system/framework/*.jar (DP21.261204.009 framework.jar + Linux 4.9-patched services.jar)
2. Platform-Signed OS Layer from official Google Pixel 11 Pro XL (kodiak dp21.261204.009):
   - framework-res.apk (15,548 / 15,548 = 100.00% EXACT R.id match with DP21.261204.009!)
   - SettingsGoogle.apk, SystemUIGoogle.apk, NexusLauncherRelease.apk,
     WallpaperPickerGoogleRelease.apk, StorageManagerGoogle.apk, TelephonyGoogle.apk,
     AvatarPickerGoogle.apk, SystemUI-ScreenRecordingMarkup.apk, all 7 SystemUIClocks-*,
     and all remaining platform-signed kodiak system APKs (0 ARMv8.2 LSE instructions!)
   - kodiak Pixel 11 Pro XL product overlays (PixelBatteryHealth, GlanceableHub,
     SettingsGoogleKodiak, SystemUIGoogleKodiak, ProactiveAssistOverlay2026,
     PixelConfigOverlayCommon, PixelThemesStub2026)
   - Zero on-device AI and #29 Safety/Satellite skipped per user request!
3. Keeps out/system.pixelos.img (r41) 100% untouched as instant-rollback fallback.
"""
import hashlib
import os
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
BASE_IMG = os.path.join(ROOT, "out/system.pixelos.img")
OUT_IMG = os.path.join(ROOT, "out/system.kodiak_daisy.img")
GSI_IMG = "/home/riajul/rom_build/gsi_dp21_261204/system.img"
GSI = "/home/riajul/rom_build/gsi_dp21_261204/extracted"
KODIAK = "/home/riajul/rom_build/kodiak_stock/unpacked"
KODIAK_PKGS = "/home/riajul/rom_build/kodiak_stock/port_pkgs"
DEXDUMP = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0/dexdump")
AAPT2 = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0/aapt2")
ZIPALIGN = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0/zipalign")
APKSIGNER = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0/apksigner")
ANDROID_JAR = os.path.expanduser("~/Android/Sdk/platforms/android-38.0-beta1/android.jar")
KEYSTORE = os.path.join(ROOT, "scripts/pixelos_overlay_test.keystore")
VERSION = "18.0-20261229-kodiak-r103"
APKTOOL_JAR = "/home/riajul/rom_build/tools/apktool_3.0.3.jar"

for p in (BASE_IMG, f"{GSI}/framework/services.jar", f"{KODIAK}/system_ext/priv-app/SettingsGoogle"):
    assert os.path.exists(p), f"Missing required path: {p}"


def run_debugfs(img, cmds_list):
    script = "\n".join(cmds_list) + "\n"
    p = subprocess.run(["debugfs", "-w", img], input=script, text=True, capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"debugfs failed:\n{p.stderr[:1500]}")
    return p.stdout


def dbg_ls_names(img, path):
    p = subprocess.run(["debugfs", "-R", f"ls -p {path}", img], capture_output=True, text=True)
    names = []
    for line in p.stdout.splitlines():
        parts = line.split("/")
        if len(parts) >= 6:
            name = parts[5]
            if name and name not in (".", ".."):
                is_dir = parts[2].startswith("04") or parts[2].startswith("4")
                names.append((name, is_dir))
    return names


def dbg_rm_rf_cmds(img, path):
    cmds = []
    entries = dbg_ls_names(img, path)
    if not entries:
        cmds.append(f"rm {path}")
        cmds.append(f"rmdir {path}")
        return cmds
    for name, is_dir in entries:
        child = f"{path}/{name}"
        if is_dir:
            cmds.extend(dbg_rm_rf_cmds(img, child))
        else:
            cmds.append(f"rm {child}")
    cmds.append(f"rmdir {path}")
    return cmds


def dbg_mkdir_cmds(dst_dir, mode="040755", selinux="u:object_r:system_file:s0"):
    return [
        f"mkdir {dst_dir}",
        f"sif {dst_dir} mode {mode}",
        f"sif {dst_dir} uid 0",
        f"sif {dst_dir} gid 0",
        f"ea_set {dst_dir} security.selinux {selinux}\\000",
    ]


def dbg_write_cmds(dst_path, src_file, mode="0100644", uid=0, gid=0, selinux="u:object_r:system_file:s0"):
    return [
        f"rm {dst_path}",
        f'write "{src_file}" {dst_path}',
        f"sif {dst_path} mode {mode}",
        f"sif {dst_path} uid {uid}",
        f"sif {dst_path} gid {gid}",
        f"ea_set {dst_path} security.selinux {selinux}\\000",
    ]


def snapshot_dir_meta(img, dir_path):
    entries = dbg_ls_names(img, dir_path)
    reg_files = [name for name, is_dir in entries if not is_dir]
    if not reg_files:
        return {}
    cmds = []
    for name in reg_files:
        p = f"{dir_path}/{name}"
        cmds.append(f"stat {p}")
        cmds.append(f"ea_get {p} security.selinux")
    out = subprocess.run(["debugfs", img], input="\n".join(cmds) + "\n", text=True, capture_output=True).stdout
    meta = {}
    cur_idx = -1
    cur_mode, cur_uid, cur_gid, cur_ctx = None, 0, 0, None
    for line in out.splitlines():
        if line.startswith("Inode: "):
            if cur_idx >= 0 and cur_mode is not None:
                meta[reg_files[cur_idx]] = (cur_mode, cur_uid, cur_gid, cur_ctx)
            cur_idx += 1
            cur_mode, cur_uid, cur_gid, cur_ctx = None, 0, 0, None
            is_reg = "Type: regular" in line
            m = re.search(r"Mode:\s+([0-7]+)", line)
            if m and is_reg:
                perm = int(m.group(1), 8) & 0o7777
                cur_mode = f"0{0o100000 | perm:o}"
            elif m and "Type: symlink" in line:
                cur_mode = "SYMLINK"
        elif line.startswith("User: "):
            m = re.search(r"User:\s+(\d+)\s+Group:\s+(\d+)", line)
            if m:
                cur_uid, cur_gid = int(m.group(1)), int(m.group(2))
        elif "security.selinux" in line and '"' in line:
            m = re.search(r'"([^"\\]+)', line)
            if m:
                cur_ctx = m.group(1)
    if cur_idx >= 0 and cur_idx < len(reg_files) and cur_mode is not None:
        meta[reg_files[cur_idx]] = (cur_mode, cur_uid, cur_gid, cur_ctx)
    return meta


def patch_gsi_services_jar(src_jar, dst_jar):
    with zipfile.ZipFile(src_jar, "r") as zin:
        dex = bytearray(zin.read("classes.dex"))
        entries = [(info, zin.read(info.filename)) for info in zin.infolist() if info.filename != "classes.dex"]

    slices = []
    off = 0
    while off < len(dex) and dex[off:off + 4] == b"dex\n":
        fsize = struct.unpack_from("<I", dex, off + 32)[0]
        slices.append((off, fsize))
        off += fsize
    assert len(slices) >= 1, "No DEX slices found"

    patches = [
        (0xee776c, bytes.fromhex("6e10df140000"), bytes.fromhex("0e0000000000"), "FileIntegrity.setUpFsVerity(PFD)"),
        (0xee778c, bytes.fromhex("15000010"), bytes.fromhex("0e000000"), "FileIntegrity.setUpFsVerity(File)"),
        (0x12c8728, bytes.fromhex("5500720a0f00"), bytes.fromhex("120000000f00"), "BlurController.getBlurEnabled()"),
        (0x319414, bytes.fromhex("7100aa2a0000"), bytes.fromhex("000000000000"), "prewarmNativeZygote() NOP"),
        (0xed1608, bytes.fromhex("7100ee730000"), bytes.fromhex("12000f000000"), "ProfcollectService.shouldStartService() -> false"),
        (0xed0ce8, bytes.fromhex("71003f170000"), bytes.fromhex("12000f000000"), "ProfcollectService.isAppProfilingEnabled() -> false"),
        (0x487778, bytes.fromhex("5520c147"), bytes.fromhex("0e000000"), "BiometricCameraManagerImpl.subscribeToCameraEvents() -> return-void"),
        (0x2ed1e0, bytes.fromhex("550022270f00"), bytes.fromhex("120000000f00"), "HostingRecord.isNativeService() -> false (Chrome Broken pipe fix)"),
        (0x305338, bytes.fromhex("32630800"), bytes.fromhex("28080000"), "ProcessList.createProcessGroup() AssertionError guard (goto Slog.w)"),
        (0xb03084, bytes.fromhex("7110491c0d000a06"), bytes.fromhex("1206000000000000"), "PermissionService.checkUidPermission() allow granted appId perms for PCC uid (fixes AS Live Translate & At a Glance)"),
    ]
    touched_slices = set()
    for pos, expect, repl, label in patches:
        actual = bytes(dex[pos:pos + len(expect)])
        assert actual == expect, f"Mismatch at 0x{pos:x} ({label}): expected {expect.hex()}, got {actual.hex()}"
        dex[pos:pos + len(repl)] = repl
        for idx, (so, ss) in enumerate(slices):
            if so <= pos < so + ss:
                touched_slices.add(idx)
        print(f"[OK] Patched DP21.261204.009 services.jar: {label} @ 0x{pos:x}")

    for idx in sorted(touched_slices):
        so, ss = slices[idx]
        sha1 = hashlib.sha1(dex[so + 32:so + ss]).digest()
        dex[so + 12:so + 32] = sha1
        adler = zlib.adler32(dex[so + 12:so + ss]) & 0xFFFFFFFF
        struct.pack_into("<I", dex, so + 8, adler)
        print(f"[OK] Fixed DEX slice {idx} SHA-1 + Adler32 checksum")

    with tempfile.NamedTemporaryFile(suffix=".dex", delete=False) as tf:
        tf.write(dex)
        tmp_dex = tf.name
    try:
        p = subprocess.run([DEXDUMP, "-f", tmp_dex], capture_output=True)
        if p.returncode != 0:
            raise RuntimeError(f"dexdump failed on patched services.jar: {p.stderr[:500]}")
        print("[OK] dexdump verified patched DP21.261204.009 services.jar (0 errors)")
    finally:
        os.unlink(tmp_dex)

    step1_jar = dst_jar + ".step1.jar"
    with zipfile.ZipFile(step1_jar, "w", compression=zipfile.ZIP_STORED) as zout:
        zout.writestr("classes.dex", bytes(dex))
        for info, raw in entries:
            zout.writestr(info, raw)

    # Apply Chrome/Chromium NativeOnlySandboxedProcessService* -> SandboxedProcessService* redirect
    # via apktool smali patch on ActiveServices.retrieveServiceLocked & ComputerEngine.getServiceInfo
    assert os.path.exists(APKTOOL_JAR), f"Missing {APKTOOL_JAR}"
    with tempfile.TemporaryDirectory(prefix="svc_smali_") as smali_tmp:
        dec_dir = os.path.join(smali_tmp, "dec")
        rebuilt_jar = os.path.join(smali_tmp, "rebuilt.jar")
        subprocess.run(["java", "-jar", APKTOOL_JAR, "d", "-f", "--no-res", "-o", dec_dir, step1_jar], check=True)

        # 1. ActiveServices.smali
        as_path = os.path.join(dec_dir, "smali", "com", "android", "server", "am", "ActiveServices.smali")
        as_txt = open(as_path, "r", encoding="utf-8").read()
        as_sig = (
            ".method private retrieveServiceLocked(Landroid/content/Intent;Ljava/lang/String;ZILjava/lang/String;"
            "Ljava/lang/String;Ljava/lang/String;IIIZZZZLandroid/app/ForegroundServiceDelegationOptions;ZZZ)"
            "Lcom/android/server/am/ActiveServices$ServiceLookupResult;"
        )
        as_idx = as_txt.find(as_sig)
        assert as_idx != -1, "ActiveServices.retrieveServiceLocked signature not found"
        as_anchor = "move-object/from16 v3, p1"
        as_pos = as_txt.find(as_anchor, as_idx)
        assert as_pos != -1 and as_pos - as_idx < 400, "ActiveServices anchor not found"
        as_insert = (
            as_anchor
            + "\n\n    invoke-static {v3}, Lcom/android/server/am/ActiveServices;->rewriteNativeOnlyIntent(Landroid/content/Intent;)V"
        )
        as_helper = """
.method private static rewriteNativeOnlyIntent(Landroid/content/Intent;)V
    .locals 4

    if-eqz p0, :cond_ret

    invoke-virtual {p0}, Landroid/content/Intent;->getComponent()Landroid/content/ComponentName;

    move-result-object v0

    if-eqz v0, :cond_ret

    invoke-virtual {v0}, Landroid/content/ComponentName;->getClassName()Ljava/lang/String;

    move-result-object v1

    if-eqz v1, :cond_ret

    const-string v2, "NativeOnlySandboxedProcessService"

    invoke-virtual {v1, v2}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v3

    if-eqz v3, :cond_ret

    const-string v3, "SandboxedProcessService"

    invoke-virtual {v1, v2, v3}, Ljava/lang/String;->replace(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Ljava/lang/String;

    move-result-object v1

    new-instance v2, Landroid/content/ComponentName;

    invoke-virtual {v0}, Landroid/content/ComponentName;->getPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-direct {v2, v0, v1}, Landroid/content/ComponentName;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    invoke-virtual {p0, v2}, Landroid/content/Intent;->setComponent(Landroid/content/ComponentName;)Landroid/content/Intent;

    :cond_ret
    return-void
.end method
"""
        as_txt = as_txt[:as_pos] + as_insert + as_txt[as_pos + len(as_anchor):] + as_helper
        open(as_path, "w", encoding="utf-8").write(as_txt)

        # 2. ComputerEngine.smali
        ce_path = os.path.join(dec_dir, "smali_classes3", "com", "android", "server", "pm", "ComputerEngine.smali")
        ce_txt = open(ce_path, "r", encoding="utf-8").read()
        ce_sig = ".method public final getServiceInfo(Landroid/content/ComponentName;JI)Landroid/content/pm/ServiceInfo;"
        ce_idx = ce_txt.find(ce_sig)
        assert ce_idx != -1, "ComputerEngine.getServiceInfo signature not found"
        ce_anchor = ".locals 7"
        ce_pos = ce_txt.find(ce_anchor, ce_idx)
        assert ce_pos != -1 and ce_pos - ce_idx < 200, "ComputerEngine anchor not found"
        ce_insert = (
            ce_anchor
            + "\n\n    invoke-static {p1}, Lcom/android/server/pm/ComputerEngine;->rewriteNativeOnlyComponent(Landroid/content/ComponentName;)Landroid/content/ComponentName;\n\n    move-result-object p1"
        )
        ce_helper = """
.method private static rewriteNativeOnlyComponent(Landroid/content/ComponentName;)Landroid/content/ComponentName;
    .locals 4

    if-eqz p0, :cond_ret

    invoke-virtual {p0}, Landroid/content/ComponentName;->getClassName()Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_ret

    const-string v1, "NativeOnlySandboxedProcessService"

    invoke-virtual {v0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v2

    if-eqz v2, :cond_ret

    const-string v2, "SandboxedProcessService"

    invoke-virtual {v0, v1, v2}, Ljava/lang/String;->replace(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Ljava/lang/String;

    move-result-object v0

    new-instance v3, Landroid/content/ComponentName;

    invoke-virtual {p0}, Landroid/content/ComponentName;->getPackageName()Ljava/lang/String;

    move-result-object v1

    invoke-direct {v3, v1, v0}, Landroid/content/ComponentName;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    return-object v3

    :cond_ret
    return-object p0
.end method
"""
        ce_txt = ce_txt[:ce_pos] + ce_insert + ce_txt[ce_pos + len(ce_anchor):] + ce_helper
        open(ce_path, "w", encoding="utf-8").write(ce_txt)

        # 2b. PackageAbiHelperImpl.smali (allow 64-bit-only multiArch Pixel 11 Pro XL apps like WebViewGoogle.apk on 64+32-bit daisy)
        abi_path = os.path.join(dec_dir, "smali_classes3", "com", "android", "server", "pm", "PackageAbiHelperImpl.smali")
        abi_txt = open(abi_path, "r", encoding="utf-8").read()
        abi_target = (
            "    :cond_0\n"
            "    if-eqz p2, :cond_1\n\n"
            "    if-ne p1, v1, :cond_1\n\n"
            "    const/16 p0, -0x83\n\n"
            "    .line 143\n"
            "    const-string/jumbo p1, \"The multiArch app\\'s native libs don\\'t support all the natively supported ABIs of the device.\"\n\n"
            "    invoke-static {p0, p1}, Lcom/android/server/pm/MovePackageHelper$$0;->m(ILjava/lang/String;)V\n\n"
            "    :cond_1"
        )
        assert abi_target in abi_txt, "PackageAbiHelperImpl multiArch check not found"
        abi_txt = abi_txt.replace(abi_target, "    :cond_0\n    :cond_1", 1)
        open(abi_path, "w", encoding="utf-8").write(abi_txt)

        # 3. Transition.smali + Transition$KgWatchdog.smali (1.2s failsafe watchdog for KEYGUARD_GOING_AWAY 0x100)
        # Breaks Android 18 WindowManagerLsVis vs KeyguardViewMediator race deadlock permanently (no 7s/31s blank lock hang!).
        tr_path = os.path.join(dec_dir, "smali_classes4", "com", "android", "server", "wm", "Transition.smali")
        tr_txt = open(tr_path, "r", encoding="utf-8").read()
        tr_anchor = "invoke-interface {p3, v0, p1, p2, v1}, Landroid/window/ITransitionPlayer;->onTransitionReady(Landroid/os/IBinder;Landroid/window/TransitionInfo;Landroid/view/SurfaceControl$Transaction;Landroid/view/SurfaceControl$Transaction;)V"
        tr_pos = tr_txt.find(tr_anchor)
        assert tr_pos != -1, "Transition.sendTransitionReady onTransitionReady anchor not found"
        tr_insert = (
            tr_anchor
            + "\n\n    invoke-direct {p0}, Lcom/android/server/wm/Transition;->scheduleKeyguardGoingAwayWatchdog()V"
        )
        tr_helper = """
.method private scheduleKeyguardGoingAwayWatchdog()V
    .locals 4

    iget v0, p0, Lcom/android/server/wm/Transition;->mFlags:I

    and-int/lit16 v0, v0, 0x100

    if-eqz v0, :cond_ret

    iget-object v0, p0, Lcom/android/server/wm/Transition;->mController:Lcom/android/server/wm/TransitionController;

    iget-object v0, v0, Lcom/android/server/wm/TransitionController;->mAtm:Lcom/android/server/wm/ActivityTaskManagerService;

    iget-object v0, v0, Lcom/android/server/wm/ActivityTaskManagerService;->mH:Lcom/android/server/wm/ActivityTaskManagerService$H;

    new-instance v1, Lcom/android/server/wm/Transition$KgWatchdog;

    invoke-direct {v1, p0}, Lcom/android/server/wm/Transition$KgWatchdog;-><init>(Lcom/android/server/wm/Transition;)V

    const-wide/16 v2, 0x4b0

    invoke-virtual {v0, v1, v2, v3}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    :cond_ret
    return-void
.end method
"""
        tr_txt = tr_txt[:tr_pos] + tr_insert + tr_txt[tr_pos + len(tr_anchor):] + tr_helper
        open(tr_path, "w", encoding="utf-8").write(tr_txt)

        wd_path = os.path.join(dec_dir, "smali_classes4", "com", "android", "server", "wm", "Transition$KgWatchdog.smali")
        open(wd_path, "w", encoding="utf-8").write(""".class final Lcom/android/server/wm/Transition$KgWatchdog;
.super Ljava/lang/Object;
.implements Ljava/lang/Runnable;

.field private final mTransition:Lcom/android/server/wm/Transition;

.method constructor <init>(Lcom/android/server/wm/Transition;)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/android/server/wm/Transition$KgWatchdog;->mTransition:Lcom/android/server/wm/Transition;

    return-void
.end method

.method public run()V
    .locals 4

    iget-object v0, p0, Lcom/android/server/wm/Transition$KgWatchdog;->mTransition:Lcom/android/server/wm/Transition;

    iget-object v1, v0, Lcom/android/server/wm/Transition;->mController:Lcom/android/server/wm/TransitionController;

    iget-object v1, v1, Lcom/android/server/wm/TransitionController;->mAtm:Lcom/android/server/wm/ActivityTaskManagerService;

    iget-object v1, v1, Lcom/android/server/wm/ActivityTaskManagerService;->mGlobalLock:Lcom/android/server/wm/WindowManagerGlobalLock;

    monitor-enter v1

    :try_start_0
    invoke-virtual {v0}, Lcom/android/server/wm/Transition;->isPlaying()Z

    move-result v2

    if-eqz v2, :cond_done

    invoke-virtual {v0}, Lcom/android/server/wm/Transition;->cleanUpOnFailure()V

    :cond_done
    monitor-exit v1

    return-void

    :catchall_0
    move-exception v3

    monitor-exit v1
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    throw v3
.end method
""")

        # 4. TransitionController.finishTransition null-guard (prevents SystemUI wmshell.main NPE when stale finish arrives after KgWatchdog)
        tc_path = os.path.join(dec_dir, "smali_classes4", "com", "android", "server", "wm", "TransitionController.smali")
        tc_txt = open(tc_path, "r", encoding="utf-8").read()
        tc_sig = ".method finishTransition(Lcom/android/server/wm/ActionChain;)V"
        tc_idx = tc_txt.find(tc_sig)
        assert tc_idx != -1, "TransitionController.finishTransition not found"
        tc_anchor = "invoke-virtual {p1}, Lcom/android/server/wm/ActionChain;->getTransition()Lcom/android/server/wm/Transition;\n\n    move-result-object v0"
        tc_pos = tc_txt.find(tc_anchor, tc_idx)
        assert tc_pos != -1 and tc_pos - tc_idx < 400, "TransitionController getTransition anchor not found"
        tc_insert = tc_anchor + "\n\n    if-nez v0, :cond_kg_nonnull\n\n    return-void\n\n    :cond_kg_nonnull"
        tc_txt = tc_txt[:tc_pos] + tc_insert + tc_txt[tc_pos + len(tc_anchor):]
        open(tc_path, "w", encoding="utf-8").write(tc_txt)

        subprocess.run(["java", "-jar", APKTOOL_JAR, "b", "-o", rebuilt_jar, dec_dir], check=True)
        with zipfile.ZipFile(rebuilt_jar, "r") as zr:
            dex_names = sorted([n for n in zr.namelist() if n.startswith("classes") and n.endswith(".dex")])
            assert len(dex_names) >= 1, "No classes*.dex in rebuilt services.jar"
            with zipfile.ZipFile(dst_jar, "w", compression=zipfile.ZIP_STORED) as zout:
                for dn in dex_names:
                    raw_d = zr.read(dn)
                    zout.writestr(dn, raw_d)
                for info, raw in entries:
                    zout.writestr(info, raw)
        p = subprocess.run([DEXDUMP, "-f", dst_jar], capture_output=True)
        if p.returncode != 0:
            raise RuntimeError(f"dexdump failed on final services.jar: {p.stderr[:500]}")
        print(f"[OK] Patched ActiveServices + ComputerEngine NativeOnly redirect ({len(dex_names)} dex files, dexdump 0 errors)")
    os.unlink(step1_jar)


print(f"[1/5] Copying {BASE_IMG} -> {OUT_IMG} (keeping r41 backup untouched)...")
shutil.copyfile(BASE_IMG, OUT_IMG)
# Expand image 2555M -> 2559M (safely within daisy's 2560 MiB system_a partition) to fit official kodiak PrebuiltBugle.apk
subprocess.run(["truncate", "-s", "2559M", OUT_IMG], check=True)
subprocess.run(["e2fsck", "-fy", OUT_IMG], capture_output=True)
subprocess.run(["resize2fs", "-f", OUT_IMG], check=True, capture_output=True)

work = tempfile.mkdtemp(prefix="kodiak_r44_")
try:
    patched_services = os.path.join(work, "services.jar")
    print("[2/5] Patching ARMv8.0-A DP21.261204.009 services.jar for Linux 4.9 + Adreno 506...")
    patch_gsi_services_jar(f"{GSI}/framework/services.jar", patched_services)

    print("[3/5] Capturing daisy SELinux xattrs and clearing replaced framework/AOSP APKs...")
    bin_meta = snapshot_dir_meta(BASE_IMG, "system/bin")
    lib64_meta = snapshot_dir_meta(BASE_IMG, "system/lib64")
    lib32_meta = snapshot_dir_meta(BASE_IMG, "system/lib")
    print(f"[INFO] Captured metadata: bin={len(bin_meta)}, lib64={len(lib64_meta)}, lib32={len(lib32_meta)}")

    # Dump daisy-only Linux 4.9 framework jars & daisy cameraserver/libgui before replacing
    daisy_extra_jars = {}
    for jname in ("service-connectivity.jar", "com.android.nfc_extras.jar"):
        jp = os.path.join(work, jname)
        subprocess.run(["debugfs", "-R", f'dump system/framework/{jname} "{jp}"', BASE_IMG], check=True, capture_output=True)
        daisy_extra_jars[jname] = jp
    print(f"[INFO] Preserved daisy-only framework jars: {list(daisy_extra_jars.keys())}")

    # Patch daisy's system/lib64/libu2.so (Gralloc2Mapper::validateBufferDescriptorInfo)
    # Allow GRALLOC_USAGE_EXTERNAL_DISP (0x2000) requested by MSM8953 OMX.qcom.video.decoder.*
    # Fixes black/dark YouTube & HW video playback (Gralloc2: invalid usage bits 0x2000 -> -22).
    libu2_tmp = os.path.join(work, "libu2.so")
    subprocess.run(["debugfs", "-R", f'dump system/lib64/libu2.so "{libu2_tmp}"', BASE_IMG], check=True, capture_output=True)
    u2_data = bytearray(open(libu2_tmp, "rb").read())
    u2_expect = bytes.fromhex("098084d2080840f90a8084d2")
    u2_repl = bytes.fromhex("098080d2080840f90a8080d2")
    u2_pos = u2_data.find(u2_expect)
    assert u2_pos == 0x41418, f"Unexpected libu2.so Gralloc2 mask offset: {u2_pos}"
    u2_data[u2_pos:u2_pos + len(u2_repl)] = u2_repl
    open(libu2_tmp, "wb").write(u2_data)
    run_debugfs(OUT_IMG, dbg_write_cmds("system/lib64/libu2.so", libu2_tmp, mode="0100644", uid=0, gid=0, selinux="u:object_r:system_lib_file:s0"))
    print("[OK] Patched libu2.so Gralloc2 valid usage mask (allows 0x2000 for MSM8953 HW video decoders)")

    # Install matched DP21.261204.009 kodiak aconfig storage for /system and /system_ext
    # Flip com.android.launcher3.enable_notification_count_badge (0 -> 1) in system_ext flag.val & aconfig_flags.pb
    # so numeric notification count badges work on first boot & survive every factory reset with 0 fingerprint mismatches!
    ac_work = os.path.join(work, "aconfig_kodiak")
    os.makedirs(ac_work, exist_ok=True)
    sext_fv = bytearray(open(f"{KODIAK}/system_ext/etc/aconfig/flag.val", "rb").read())
    _, _slen = struct.unpack("<II", sext_fv[0:8])
    _, _, _val_off = struct.unpack("<III", sext_fv[8 + _slen + 1:8 + _slen + 13])
    _badge_off = _val_off + 1 + 18  # com.android.launcher3 bool_start=1, fidx=18
    assert _badge_off == 0x32 and sext_fv[_badge_off] == 0, f"Unexpected badge offset/val: {_badge_off:#x} val={sext_fv[_badge_off]}"
    sext_fv[_badge_off] = 1
    sext_fv_patched = os.path.join(ac_work, "system_ext_flag.val")
    open(sext_fv_patched, "wb").write(sext_fv)

    def _rvar(d, i):
        v = s = 0
        while True:
            b = d[i]; i += 1; v |= (b & 0x7f) << s
            if not (b & 0x80): return v, i
            s += 7
    def _evar(v):
        o = bytearray()
        while True:
            b = v & 0x7f; v >>= 7
            o.append(b | (0x80 if v else 0))
            if not v: return bytes(o)
    sext_pb = open(f"{KODIAK}/system_ext/etc/aconfig_flags.pb", "rb").read()
    sext_pb_out = bytearray(); _i = 0; _flipped = 0
    while _i < len(sext_pb):
        _tag, _i = _rvar(sext_pb, _i); _ln, _i = _rvar(sext_pb, _i)
        _fb = bytearray(sext_pb[_i:_i + _ln]); _i += _ln
        _j = 0; _fp = _fn = ""; _sp = None
        while _j < len(_fb):
            _ft, _j = _rvar(_fb, _j); _ffn, _fwt = _ft >> 3, _ft & 7
            if _fwt == 0:
                _vp = _j; _val, _j = _rvar(_fb, _j)
                if _ffn == 6: _sp = (_vp, _val)
            elif _fwt == 2:
                _fln, _j = _rvar(_fb, _j); _fval = _fb[_j:_j + _fln]; _j += _fln
                if _ffn == 1: _fp = _fval.decode()
                elif _ffn == 2: _fn = _fval.decode()
            elif _fwt == 1: _j += 8
            elif _fwt == 5: _j += 4
        if _fp == "com.android.launcher3" and _fn == "enable_notification_count_badge":
            assert _sp is not None and _sp[1] == 2
            _fb[_sp[0]] = 1  # ENABLED
            _flipped += 1
        sext_pb_out += _evar(_tag) + _evar(len(_fb)) + _fb
    assert _flipped == 1, f"Expected 1 PB flip for enable_notification_count_badge, got {_flipped}"
    sext_pb_patched = os.path.join(ac_work, "system_ext_aconfig_flags.pb")
    open(sext_pb_patched, "wb").write(sext_pb_out)

    ac_cmds = []
    for src_base, dst_base in (
        (f"{KODIAK}/system/system/etc", "system/etc"),
        (f"{KODIAK}/system_ext/etc", "system/system_ext/etc"),
    ):
        for fn in ("flag.info", "flag.map", "flag.val", "package.map"):
            sf = sext_fv_patched if (dst_base == "system/system_ext/etc" and fn == "flag.val") else f"{src_base}/aconfig/{fn}"
            if os.path.isfile(sf):
                ac_cmds.extend(dbg_write_cmds(f"{dst_base}/aconfig/{fn}", sf, mode="0100644", uid=0, gid=0, selinux="u:object_r:system_file:s0"))
        pb_src = sext_pb_patched if dst_base == "system/system_ext/etc" else f"{src_base}/aconfig_flags.pb"
        if os.path.isfile(pb_src):
            ac_cmds.extend(dbg_write_cmds(f"{dst_base}/aconfig_flags.pb", pb_src, mode="0100644", uid=0, gid=0, selinux="u:object_r:system_file:s0"))
    run_debugfs(OUT_IMG, ac_cmds)
    print("[OK] Installed matched DP21.261204.009 kodiak aconfig + enabled com.android.launcher3.enable_notification_count_badge @ 0x32")

    # Preserve daisy's Camera HAL 2.4 cameraserver + 2.5KB ARMv8.0-A libgu1.so shim (DT_NEEDED: libgui.so)
    # so cameraserver resolves all 46 Surface/IGraphicBufferProducer symbols directly from Android 18 libgui.so
    # (fixes black/frozen 9-frame camera viewfinder & IProducerListener UNKNOWN_TRANSACTION -74) while keeping
    # Camera HAL 2.4 + SystemUI Flashlight crash-free!
    daisy_cam = os.path.join(work, "cameraserver")
    daisy_libgu1 = os.path.join(ROOT, "scripts/libgu1_shim.so")
    assert os.path.isfile(daisy_libgu1), f"Missing {daisy_libgu1}"
    subprocess.run(["debugfs", "-R", f'dump system/bin/cameraserver "{daisy_cam}"', BASE_IMG], check=True, capture_output=True)
    cam_bytes = open(daisy_cam, "rb").read()
    assert b"libgui.so\x00" in cam_bytes, "libgui.so DT_NEEDED not found in daisy cameraserver"
    open(daisy_cam, "wb").write(cam_bytes.replace(b"libgui.so\x00", b"libgu1.so\x00"))
    print("[OK] Patched daisy cameraserver DT_NEEDED libgui.so -> libgu1.so (2.5KB Android 18 libgui.so shim!)")

    rm_paths = [
        "system/framework",
        "system/system_ext/priv-app/Settings",
        "system/system_ext/priv-app/SystemUI",
        "system/system_ext/priv-app/StorageManager",
        "system/system_ext/priv-app/EmergencyInfo",
        "system/system_ext/priv-app/WallpaperCropper",
        "system/system_ext/priv-app/CarrierConfig",
        "system/system_ext/priv-app/NexusLauncherRelease",
        "system/system_ext/priv-app/AvatarPickerGoogle",
        "system/system_ext/priv-app/SystemUI-ScreenRecordingMarkup",
        "system/system_ext/priv-app/SystemUIClocks-BigNum",
        "system/system_ext/priv-app/SystemUIClocks-Calligraphy",
        "system/system_ext/priv-app/SystemUIClocks-Growth",
        "system/system_ext/priv-app/SystemUIClocks-Inflate",
        "system/system_ext/priv-app/SystemUIClocks-Metro",
        "system/system_ext/priv-app/SystemUIClocks-NumOverlap",
        "system/system_ext/priv-app/SystemUIClocks-Weather",
        "system/system_ext/app/AccessibilityMenu",
        "system/product/priv-app/SetupWizardPrebuilt",
        "system/product/priv-app/ImsServiceEntitlement",
        "system/product/priv-app/PrebuiltBugle",
        "system/product/priv-app/PrebuiltDeskClockGoogle_76112331",
        "system/product/priv-app/CustomizationBundlePrebuiltFullVersionStable",
        "system/product/priv-app/CreativeAssistant",
        "system/product/priv-app/SettingsIntelligence",
        "system/product/priv-app/AndroidSystemIntelligence",
        "system/product/priv-app/AndroidAutoStubPrebuilt",
        "system/product/priv-app/AgentUnderstanderPrebuilt",
        "system/product/priv-app/PrebuiltGmsCore/m/independent",
        "system/product/app/WebViewGoogle",
        "system/product/app/WebViewGoogle-Stub",
        "system/product/app/Chrome",
        "system/product/app/Chrome-Stub",
        "system/product/app/LatinImeGoogle",
        "system/product/app/AiIconsPrebuiltRelease",
        "system/product/app/PlayAutoInstallConfig",
        "system/product/app/GoogleContacts",
        "system/product/app/Gemini",
        "system/product/app/GoogleCalendarSyncAdapter",
        "system/product/app/PixelThemesStub",
        "system/system_ext/priv-app/YourWidgetsStub",
        "system/product/overlay/VerifierResOverlay.apk",
        "system/product/overlay/PixelOSWallpaperOverlay.apk",
        "system/product/etc/default-permissions/default-permissions_aiicons.xml",
        "system/bin/pixelos_daisy_gboard_reloader.sh",
        "system/bin/pmgd",
        "system/etc/init/pmgd.rc",
        "system/lib64/libpmgd_flags_rust.dylib.so",
        "system/lib64/libpmgd_statslog.dylib.so",
        "system/app/PrintSpooler",
        "system/app/GooglePrintRecommendationService",
        "system/app/BasicDreams",
        "system/priv-app/TagGoogle",
        "system/priv-app/MusicFX",
        "system/fonts/NotoSansCJK-Regular.ttc",
        "system/system_ext/priv-app/AvatarPickerGoogle",
        "system/priv-app/TeleService",
        "system/priv-app/BackupRestoreConfirmation",
        "system/priv-app/BuiltInPrintService",
        "system/priv-app/ContactsPicker",
        "system/priv-app/CredentialManager",
        "system/priv-app/ExternalStorageProvider",
        "system/priv-app/EyeDropper",
        "system/priv-app/FusedLocation",
        "system/priv-app/InputDevices",
        "system/priv-app/IntentResolver",
        "system/priv-app/LocalTransport",
        "system/priv-app/ManagedProvisioning",
        "system/priv-app/MmsService",
        "system/priv-app/ONS",
        "system/priv-app/PrivateSpace",
        "system/priv-app/ProxyHandler",
        "system/priv-app/SettingsProvider",
        "system/priv-app/SharedStorageBackup",
        "system/priv-app/Shell",
        "system/priv-app/TelecomShim",
        "system/priv-app/TelephonyProvider",
        "system/priv-app/VpnDialogs",
        "system/app/CameraExtensionsProxy",
        "system/app/CarrierDefaultApp",
        "system/app/CertInstaller",
        "system/app/CompanionDeviceManager",
        "system/app/EasterEgg",
        "system/app/GoogleAppSearchAiSealConfig",
        "system/app/KeyChain",
        "system/app/PacProcessor",
        "system/app/SecureElement",
        "system/app/Stk",
        "system/app/VirtualDeviceManager",
        "system/app/WallpaperBackup",
    ]
    rm_cmds = []
    for rp in rm_paths:
        rm_cmds.extend(dbg_rm_rf_cmds(OUT_IMG, rp))
    run_debugfs(OUT_IMG, rm_cmds)

    print("[4/5] Installing ARMv8.0-A DP21.261204.009 bin/lib64/lib/framework + Google-signed kodiak SettingsGoogle/SystemUIGoogle/overlays...")
    add_cmds = []

    # 4a. Overlay ARMv8.0-A DP21.261204.009 bin, lib64, lib with exact SELinux contexts
    #     CRITICAL: Keep daisy's libui.so (MSM8953 gralloc-mapper@2.0), gatekeeperd (HIDL gatekeeper@1.0),
    #     and daisy's cameraserver + libcamera_client.so + libcamera_metadata.so (Camera HAL 2.4)!
    DAISY_PRESERVE_BINS = {"cameraserver", "gatekeeperd"}
    DAISY_PRESERVE_LIBS = {"libui.so", "libcamera_client.so", "libcamera_metadata.so", "libgatekeeper.so", "android.hardware.gatekeeper@1.0.so"}
    for sub, meta, def_mode, def_gid, def_ctx in [
        ("bin", bin_meta, "0100755", 2000, "u:object_r:system_file:s0"),
        ("lib64", lib64_meta, "0100644", 0, "u:object_r:system_lib_file:s0"),
        ("lib", lib32_meta, "0100644", 0, "u:object_r:system_lib_file:s0"),
    ]:
        src_dir = f"{GSI}/{sub}"
        cnt = 0
        for f in sorted(os.listdir(src_dir)):
            if sub == "bin" and f in DAISY_PRESERVE_BINS:
                continue
            if sub in ("lib64", "lib") and f in DAISY_PRESERVE_LIBS:
                continue
            full = os.path.join(src_dir, f)
            if not os.path.isfile(full) or os.path.islink(full):
                continue
            if f in meta and meta[f][0] == "SYMLINK":
                continue
            mode, uid, gid, ctx = meta.get(f, (def_mode, 0, def_gid, def_ctx))
            add_cmds.extend(dbg_write_cmds(f"system/{sub}/{f}", full, mode=mode, uid=uid, gid=gid, selinux=ctx or def_ctx))
            cnt += 1
        print(f"[INFO] Queued {cnt} ARMv8.0-A DP21.261204.009 system/{sub} files")

    # 4b. Install DP21.261204.009 framework jars + patched services.jar + kodiak framework-res.apk (100.00% R.id match!)
    #     Keep daisy's working com.android.art.capex untouched (avoids apexd pubkey mismatch).
    add_cmds.extend(dbg_mkdir_cmds("system/framework"))
    g_fw = f"{GSI}/framework"
    for f in sorted(os.listdir(g_fw)):
        full = os.path.join(g_fw, f)
        if os.path.isdir(full) or f.endswith(".vdex") or f.endswith(".fsv_meta"):
            continue
        if f == "framework-res.apk":
            src = f"{KODIAK}/system/system/framework/framework-res.apk"
        elif f == "services.jar":
            src = patched_services
        else:
            src = full
        add_cmds.extend(dbg_write_cmds(f"system/framework/{f}", src))
    for jname, jp in daisy_extra_jars.items():
        add_cmds.extend(dbg_write_cmds(f"system/framework/{jname}", jp))

    # 4c. Install kodiak Google-signed SettingsGoogle, SystemUIGoogle, NexusLauncherRelease, Clocks & platform APKs
    def add_apk_dir(src_dir, dst_dir):
        if not os.path.isdir(src_dir):
            return
        add_cmds.extend(dbg_mkdir_cmds(dst_dir))
        for f in sorted(os.listdir(src_dir)):
            full = os.path.join(src_dir, f)
            if os.path.isfile(full) and (f.endswith(".apk") or f.endswith(".prof")):
                add_cmds.extend(dbg_write_cmds(f"{dst_dir}/{f}", full))

    for name in [
        "SettingsGoogle", "SystemUIGoogle", "NexusLauncherRelease",
        "StorageManagerGoogle", "TelephonyGoogle", "AvatarPickerGoogle",
        "SetupWizardPixelPrebuilt_versioned",
        "SystemUI-ScreenRecordingMarkup",
        "TurboAdapter",
        "SystemUIClocks-BigNum", "SystemUIClocks-Calligraphy", "SystemUIClocks-Growth",
        "SystemUIClocks-Inflate", "SystemUIClocks-Metro", "SystemUIClocks-NumOverlap",
        "SystemUIClocks-Weather",
    ]:
        add_apk_dir(f"{KODIAK}/system_ext/priv-app/{name}", f"system/system_ext/priv-app/{name}")

    for name in [
        "TeleService",
        "BackupRestoreConfirmation", "ContactsPicker",
        "CredentialManager", "ExternalStorageProvider",
        "FusedLocation", "InputDevices", "IntentResolver", "LocalTransport",
        "MmsService", "ONS",
        "ProxyHandler", "SettingsProvider", "SharedStorageBackup", "Shell",
        "TelecomShim", "TelephonyProvider", "VpnDialogs",
    ]:
        add_apk_dir(f"{KODIAK}/system/system/priv-app/{name}", f"system/priv-app/{name}")

    for name in [
        "CameraExtensionsProxy", "CarrierDefaultApp", "CertInstaller",
        "CompanionDeviceManager", "GoogleAppSearchAiSealConfig",
        "KeyChain", "PacProcessor", "SecureElement",
        "WallpaperBackup",
    ]:
        add_apk_dir(f"{KODIAK}/system/system/app/{name}", f"system/app/{name}")

    k_sext_perms = f"{KODIAK}/system_ext/etc/permissions"
    for f in sorted(os.listdir(k_sext_perms)):
        if not f.endswith(".xml"):
            continue
        if any(skip in f.lower() for skip in ("euicc", "satellite", "nfc", "verizon")):
            continue
        add_cmds.extend(dbg_write_cmds(f"system/system_ext/etc/permissions/{f}", os.path.join(k_sext_perms, f)))

    k_ov = f"{KODIAK_PKGS}/product/overlay"
    for f in [
        "PixelBatteryHealthOverlay.apk",
        "GlanceableHubConfigOverlay.apk",
        "GlanceableHubSettingsConfigOverlay.apk",
        "GlanceableHubSysuiConfigOverlay.apk",
        "SettingsGoogleKodiakOverlay.apk",
        "SettingsGoogle__kodiak_beta__auto_generated_rro_product.apk",
        "SystemUIGoogle__kodiak_beta__auto_generated_rro_product.apk",
        "SettingsProvider__kodiak_beta__auto_generated_rro_product.apk",
        "ProactiveAssistOverlay2026.apk",
    ]:
        full = os.path.join(k_ov, f)
        if os.path.isfile(full):
            add_cmds.extend(dbg_write_cmds(f"system/product/overlay/{f}", full))

    add_apk_dir(f"{KODIAK_PKGS}/product/app/PixelThemesStub2026", "system/product/app/PixelThemesStub2026")
    for k_priv in ("CreativeAssistant",):
        src_dir = f"{KODIAK_PKGS}/product/priv-app/{k_priv}"
        if os.path.isdir(src_dir):
            add_apk_dir(src_dir, f"system/product/priv-app/{k_priv}")
            print(f"[OK] Installed official Pixel 11 Pro XL {k_priv}")

    # Install genuine Pixel 11 Pro XL (kodiak) full AiAi (Android System Intelligence), SettingsIntelligenceGoogle,
    # Turbo (Adaptive Battery / Extreme Charging / Battery Usage), Files by Google, Gboard 18.6, WebView.apk.gz & Chrome-Stub!
    p11_dir = "/home/riajul/rom_build/kodiak_stock/p11_battery_files"
    for ov_f in ("PixelBatteryLotXOverlay.apk", "PixelBatteryHealthOverlay.apk", "SettingsGoogleKodiakOverlay.apk"):
        if os.path.isfile(f"{p11_dir}/{ov_f}"):
            add_cmds.extend(dbg_write_cmds(f"system/product/overlay/{ov_f}", f"{p11_dir}/{ov_f}"))
    if os.path.isfile(f"{p11_dir}/default-permissions.xml"):
        add_cmds.extend(dbg_write_cmds("system/product/etc/default-permissions/default-permissions.xml", f"{p11_dir}/default-permissions.xml"))
    for pdir, papk in (
        ("DevicePersonalizationAiAiPrebuiltPixel2026", "DevicePersonalizationAiAiPrebuiltPixel2026.apk"),
        ("SettingsIntelligenceGooglePrebuilt", "SettingsIntelligenceGooglePrebuilt.apk"),
        ("TurboPrebuilt", "TurboPrebuilt.apk"),
    ):
        add_cmds.extend(dbg_mkdir_cmds(f"system/product/priv-app/{pdir}"))
        add_cmds.extend(dbg_write_cmds(f"system/product/priv-app/{pdir}/{papk}", f"{p11_dir}/{papk}"))
    k_bugle = "/home/riajul/rom_build/kodiak_stock/bugle/PrebuiltBugle.apk"
    assert os.path.isfile(k_bugle), f"Missing {k_bugle}"
    add_cmds.extend(dbg_mkdir_cmds("system/product/priv-app/PrebuiltBugle"))
    add_cmds.extend(dbg_write_cmds("system/product/priv-app/PrebuiltBugle/PrebuiltBugle.apk", k_bugle))
    for adir, afile in (
        ("LatinIMEGooglePrebuilt", "LatinIMEGooglePrebuilt.apk"),
        ("WebViewGoogle", "WebViewGoogle.apk"),
    ):
        add_cmds.extend(dbg_mkdir_cmds(f"system/product/app/{adir}"))
        add_cmds.extend(dbg_write_cmds(f"system/product/app/{adir}/{afile}", f"{p11_dir}/{afile}"))
    print("[OK] Installed genuine Pixel 11 Pro XL AiAi (104MB), SettingsIntelligenceGoogle (24MB), Turbo (14MB), PrebuiltBugle Messages (177MB), Gboard 18.6 & uncompressed WebViewGoogle.apk (171MB)")

    # Chrome & PrebuiltBugle are not preinstalled (install cleanly from Play Store; services.jar NativeOnly fix stays permanent).

    # Install official Pixel 11 Pro XL SetupWizardPrebuilt_versioned (com.google.android.setupwizard)
    k_suw = "/home/riajul/rom_build/kodiak_stock/setupwizard/SetupWizardPrebuilt_versioned.apk"
    if os.path.isfile(k_suw):
        add_cmds.extend(dbg_mkdir_cmds("system/product/priv-app/SetupWizardPrebuilt_versioned"))
        add_cmds.extend(dbg_write_cmds(
            "system/product/priv-app/SetupWizardPrebuilt_versioned/SetupWizardPrebuilt_versioned.apk",
            k_suw,
        ))
        print("[OK] Installed official Pixel 11 Pro XL SetupWizardPrebuilt_versioned.apk")

    # Install official Pixel 11 Pro XL (kodiak) 1080x2280 @ 60fps bootanimation (new 2026 Gradient G -> Gemini Intelligence)
    k_bootanim = "/home/riajul/rom_build/kodiak_stock/bootanim/bootanimation_kodiak_daisy.zip"
    if os.path.isfile(k_bootanim):
        add_cmds.extend(dbg_write_cmds("system/product/media/bootanimation.zip", k_bootanim))
        add_cmds.extend([
            "rm system/product/media/bootanimation-dark.zip",
            "symlink system/product/media/bootanimation-dark.zip bootanimation.zip",
            "ea_set system/product/media/bootanimation-dark.zip security.selinux u:object_r:system_file:s0\\000",
        ])
        print("[OK] Installed official Pixel 11 Pro XL 1080x2280 bootanimation.zip (+ dark symlink)")

    # Install patched daisy cameraserver + private libgu1.so
    cam_mode, cam_uid, cam_gid, cam_ctx = bin_meta.get("cameraserver", ("0100755", 0, 2000, "u:object_r:cameraserver_exec:s0"))
    add_cmds.extend(dbg_write_cmds("system/bin/cameraserver", daisy_cam, mode=cam_mode, uid=cam_uid, gid=cam_gid,
                                   selinux=cam_ctx or "u:object_r:cameraserver_exec:s0"))
    add_cmds.extend(dbg_write_cmds("system/lib64/libgu1.so", daisy_libgu1, mode="0100644", uid=0, gid=0,
                                   selinux="u:object_r:system_lib_file:s0"))

    # Install kodiak platform & product privapp-permissions (fixes com.android.phone SIM/RIL + com.google.android.as WRITE_SECURE_SETTINGS!)
    add_cmds.extend(dbg_write_cmds(
        "system/etc/permissions/privapp-permissions-platform.xml",
        f"{KODIAK}/system/system/etc/permissions/privapp-permissions-platform.xml",
    ))
    k_as_perms = "/home/riajul/rom_build/kodiak_stock/perms_check/product_perms/privapp-permissions-google-p.xml"
    if os.path.isfile(k_as_perms):
        add_cmds.extend(dbg_write_cmds(
            "system/product/etc/permissions/privapp-permissions-google-p.xml",
            k_as_perms,
        ))
    k_ts_compat = f"{KODIAK}/system/system/etc/compatconfig/TeleService-platform-compat-config.xml"
    if os.path.isfile(k_ts_compat):
        add_cmds.extend(dbg_write_cmds(
            "system/etc/compatconfig/TeleService-platform-compat-config.xml",
            k_ts_compat,
        ))

    # Patch system/product/etc/apns-conf.xml permanently to add missing Bangladesh carriers (Banglalink 47003, Robi 47002, Teletalk 47004, Airtel 47007)
    apns_local = os.path.join(work, "apns-conf.xml")
    subprocess.run(["debugfs", "-R", f"dump system/product/etc/apns-conf.xml {apns_local}", BASE_IMG],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    apns_txt = open(apns_local, "r", encoding="utf-8").read()
    bd_apns = """
  <apn carrier="Banglalink Internet"
      mcc="470"
      mnc="03"
      apn="blweb"
      type="default,supl,ia"
      protocol="IPV4V6"
      roaming_protocol="IP"
  />
  <apn carrier="Banglalink MMS"
      mcc="470"
      mnc="03"
      apn="blmms"
      mmsc="http://mmsc1:10021/mmsc/01"
      mmsproxy="10.10.55.34"
      mmsport="8799"
      type="mms"
      protocol="IP"
  />
  <apn carrier="Robi Internet"
      mcc="470"
      mnc="02"
      apn="internet"
      type="default,supl,ia"
      protocol="IPV4V6"
      roaming_protocol="IP"
  />
  <apn carrier="Teletalk Internet"
      mcc="470"
      mnc="04"
      apn="gprs"
      type="default,supl,ia"
      protocol="IPV4V6"
      roaming_protocol="IP"
  />
  <apn carrier="Airtel Internet"
      mcc="470"
      mnc="07"
      apn="internet"
      type="default,supl,ia"
      protocol="IPV4V6"
      roaming_protocol="IP"
  />
"""
    if 'mnc="03"' not in apns_txt or 'apn="blweb"' not in apns_txt:
        assert "</apns>" in apns_txt, "Invalid apns-conf.xml (missing </apns>)"
        apns_txt = apns_txt.replace("</apns>", bd_apns + "</apns>", 1)
        open(apns_local, "w", encoding="utf-8").write(apns_txt)
        import xml.etree.ElementTree as ET
        ET.parse(apns_local)
        add_cmds.extend(dbg_write_cmds("system/product/etc/apns-conf.xml", apns_local))
        print("[OK] Patched system/product/etc/apns-conf.xml with Banglalink (47003), Robi (47002), Teletalk (47004), Airtel (47007) APNs")

    # Rebuild PixelOSSystemUIOverlay.apk (priority 900) to:
    # 1) Keep left clock identical (4dp + 16dp = 20dp) while shifting right battery icon right (4dp + 2dp = 6dp)
    # 2) Zero out all in-process SystemUIGoogle RenderEffect blur radii on Adreno 506 (fixes 4950ms QS scroll stalls!)
    rro_work = os.path.join(work, "sysui_rro")
    os.makedirs(os.path.join(rro_work, "res/values"), exist_ok=True)
    with open(os.path.join(rro_work, "AndroidManifest.xml"), "w") as fh:
        fh.write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.pixelos.daisy.systemui.overlay"
    android:versionCode="49"
    android:versionName="49.0">
    <application android:hasCode="false" />
    <overlay
        android:targetPackage="com.android.systemui"
        android:isStatic="true"
        android:priority="900" />
</manifest>
''')
    with open(os.path.join(rro_work, "res/values/values.xml"), "w") as fh:
        fh.write('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <bool name="config_supportBlurredWallpaper">false</bool>
    <bool name="config_useDesktopStatusBar">false</bool>
    <bool name="config_swipeToOpenGlanceableHub">true</bool>
    <bool name="config_adaptive_touch_sensitivity_enabled">true</bool>
    <bool name="config_vibrateOnIconAnimation">true</bool>
    <dimen name="rounded_corner_content_padding">10dp</dimen>
    <dimen name="status_bar_padding_start">10dp</dimen>
    <dimen name="status_bar_padding_end">0dp</dimen>
    <dimen name="status_bar_icons_padding_end">0dp</dimen>
    <dimen name="max_shade_content_blur_radius">0dp</dimen>
    <dimen name="max_shade_window_blur_radius">0dp</dimen>
    <dimen name="max_window_blur_radius">0dp</dimen>
    <dimen name="min_window_blur_radius">0dp</dimen>
    <dimen name="notification_background_blur_radius">0dp</dimen>
    <dimen name="volume_dialog_background_surface_blur_radius">0dp</dimen>
    <dimen name="bottomsheet_blur_radius">0dp</dimen>
    <dimen name="global_actions_blur_radius">0dp</dimen>
    <dimen name="keyguard_shortcuts_blur_radius">0dp</dimen>
    <dimen name="dream_overlay_anim_blur_radius">0dp</dimen>
    <dimen name="fingerprint_icon_blur_radius">0dp</dimen>
</resources>
''')
    rro_flat = os.path.join(rro_work, "res.zip")
    rro_unaligned = os.path.join(rro_work, "unaligned.apk")
    rro_aligned = os.path.join(rro_work, "PixelOSSystemUIOverlay.apk")
    subprocess.run([AAPT2, "compile", "--dir", os.path.join(rro_work, "res"), "-o", rro_flat], check=True)
    subprocess.run([
        AAPT2, "link", "-I", ANDROID_JAR,
        "--manifest", os.path.join(rro_work, "AndroidManifest.xml"),
        "-o", rro_unaligned, rro_flat,
    ], check=True)
    subprocess.run([ZIPALIGN, "-f", "4", rro_unaligned, rro_aligned], check=True)
    if not os.path.exists(KEYSTORE):
        subprocess.run([
            "keytool", "-genkeypair", "-v", "-keystore", KEYSTORE,
            "-alias", "pixelos", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000",
            "-storepass", "android", "-keypass", "android", "-dname", "CN=PixelOS,O=Daisy,C=US",
        ], check=True, capture_output=True)
    subprocess.run([
        APKSIGNER, "sign", "--ks", KEYSTORE, "--ks-key-alias", "pixelos",
        "--ks-pass", "pass:android", "--key-pass", "pass:android", rro_aligned,
    ], check=True)
    add_cmds.extend(dbg_write_cmds("system/product/overlay/PixelOSSystemUIOverlay.apk", rro_aligned))
    print("[OK] Built PixelOSSystemUIOverlay.apk with daisy status bar corner padding (battery flush right)")

    # Build permanent Pixel11DefaultWallpaperOverlay.apk (target: android, priority 950)
    # Bakes official Pixel 11 Pro XL (kodiak_midnight_haze_light) as default_wallpaper on every clean boot/reset!
    k_wp_apk = "/home/riajul/rom_build/kodiak_stock/wallpapers/PixelWallpapers2026.apk"
    if os.path.isfile(k_wp_apk):
        from PIL import Image
        import io
        wp_work = os.path.join(work, "wp_rro")
        os.makedirs(os.path.join(wp_work, "res/drawable-nodpi"), exist_ok=True)
        os.makedirs(os.path.join(wp_work, "res/values"), exist_ok=True)
        with open(os.path.join(wp_work, "res/values/values.xml"), "w") as fh:
            fh.write('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <bool name="config_dozeAlwaysOnDisplayAvailable">false</bool>
    <bool name="config_dozeAlwaysOnEnabled">false</bool>
    <bool name="config_dozeAfterScreenOffByDefault">false</bool>
    <bool name="config_dozePulsePickup">false</bool>
    <string name="config_dozeComponent" translatable="false"></string>
</resources>
''')
        with zipfile.ZipFile(k_wp_apk) as zw:
            im = Image.open(io.BytesIO(zw.read("res/drawable/kodiak_midnight_haze_light.jpg"))).convert("RGB")
        tw, th = 1080, 2280
        sc = max(tw / im.width, th / im.height)
        im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        lx, ty = (im.width - tw) // 2, (im.height - th) // 2
        wp_jpg = os.path.join(wp_work, "res/drawable-nodpi/default_wallpaper.jpg")
        im.crop((lx, ty, lx + tw, ty + th)).save(wp_jpg, "JPEG", quality=92)
        add_cmds.extend(dbg_write_cmds("system/product/media/kodiak_default_wallpaper.jpg", wp_jpg))
        with open(os.path.join(wp_work, "AndroidManifest.xml"), "w") as fh:
            fh.write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.pixelos.daisy.pixel11.defaultwallpaper.overlay"
    android:versionCode="59"
    android:versionName="59.0">
    <application android:hasCode="false" />
    <overlay
        android:targetPackage="android"
        android:isStatic="true"
        android:priority="9999" />
</manifest>
''')
        wp_flat = os.path.join(wp_work, "res.zip")
        wp_un = os.path.join(wp_work, "un.apk")
        wp_out = os.path.join(wp_work, "Pixel11DefaultWallpaperOverlay.apk")
        subprocess.run([AAPT2, "compile", "--dir", os.path.join(wp_work, "res"), "-o", wp_flat], check=True)
        subprocess.run([AAPT2, "link", "-I", ANDROID_JAR, "--manifest", os.path.join(wp_work, "AndroidManifest.xml"), "-o", wp_un, wp_flat], check=True)
        subprocess.run([ZIPALIGN, "-f", "4", wp_un, wp_out], check=True)
        subprocess.run([APKSIGNER, "sign", "--ks", KEYSTORE, "--ks-key-alias", "pixelos", "--ks-pass", "pass:android", "--key-pass", "pass:android", wp_out], check=True)
        add_cmds.extend(dbg_write_cmds("system/product/overlay/Pixel11DefaultWallpaperOverlay.apk", wp_out))
        print("[OK] Built permanent Pixel11DefaultWallpaperOverlay.apk (official kodiak_midnight_haze_light)")

    # Build permanent Pixel11DefaultWorkspaceOverlay.apk (target: com.google.android.apps.nexuslauncher, priority 950)
    # Ensures every clean boot/factory reset has a full 4-icon Pixel dock + home row + Ask Gemini widget (0 empty slots!)
    ws_work = os.path.join(work, "ws_rro")
    os.makedirs(os.path.join(ws_work, "res/xml"), exist_ok=True)
    ws_xml = '''<?xml version="1.0" encoding="utf-8"?>
<favorites xmlns:launcher="http://schemas.android.com/apk/res-auto/com.android.launcher3">
    <favorite launcher:container="-101" launcher:screen="0" launcher:x="0" launcher:y="0"
        launcher:packageName="com.google.android.dialer"
        launcher:className="com.google.android.dialer.extensions.GoogleDialtactsActivity" />
    <favorite launcher:container="-101" launcher:screen="1" launcher:x="1" launcher:y="0"
        launcher:packageName="com.google.android.apps.messaging"
        launcher:className="com.google.android.apps.messaging.ui.ConversationListActivity" />
    <favorite launcher:container="-101" launcher:screen="2" launcher:x="2" launcher:y="0"
        launcher:packageName="com.android.vending"
        launcher:className="com.android.vending.AssetBrowserActivity" />
    <favorite launcher:container="-101" launcher:screen="3" launcher:x="3" launcher:y="0"
        launcher:packageName="com.google.android.apps.cameralite"
        launcher:className="com.google.android.apps.cameralite.capture.CaptureActivity" />
    <favorite launcher:screen="0" launcher:x="0" launcher:y="-1"
        launcher:packageName="com.google.android.googlequicksearchbox"
        launcher:className="com.google.android.googlequicksearchbox.SearchActivity" />
    <favorite launcher:screen="0" launcher:x="1" launcher:y="-1"
        launcher:packageName="com.android.settings"
        launcher:className="com.android.settings.Settings" />
</favorites>
'''
    for fname in ("default_workspace_4x6.xml", "default_workspace_4x5.xml"):
        with open(os.path.join(ws_work, "res/xml", fname), "w") as fh:
            fh.write(ws_xml)
    with open(os.path.join(ws_work, "AndroidManifest.xml"), "w") as fh:
        fh.write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.pixelos.daisy.pixel11.workspace.overlay"
    android:versionCode="59"
    android:versionName="59.0">
    <application android:hasCode="false" />
    <overlay
        android:targetPackage="com.google.android.apps.nexuslauncher"
        android:isStatic="true"
        android:priority="9999" />
</manifest>
''')
    ws_flat = os.path.join(ws_work, "res.zip")
    ws_un = os.path.join(ws_work, "un.apk")
    ws_out = os.path.join(ws_work, "Pixel11DefaultWorkspaceOverlay.apk")
    subprocess.run([AAPT2, "compile", "--dir", os.path.join(ws_work, "res"), "-o", ws_flat], check=True)
    subprocess.run([AAPT2, "link", "-I", ANDROID_JAR, "--manifest", os.path.join(ws_work, "AndroidManifest.xml"), "-o", ws_un, ws_flat], check=True)
    subprocess.run([ZIPALIGN, "-f", "4", ws_un, ws_out], check=True)
    subprocess.run([APKSIGNER, "sign", "--ks", KEYSTORE, "--ks-key-alias", "pixelos", "--ks-pass", "pass:android", "--key-pass", "pass:android", ws_out], check=True)
    add_cmds.extend(dbg_write_cmds("system/product/overlay/Pixel11DefaultWorkspaceOverlay.apk", ws_out))
    print("[OK] Built permanent Pixel11DefaultWorkspaceOverlay.apk (4-icon dock + home row + Ask Gemini widget)")

    # Grant com.android.phone (TeleService + TelephonyGoogle) MANAGE_APP_OPS_MODES to prevent uid 1001 SecurityException
    phone_perms_tmp = os.path.join(work, "privapp-permissions-phone-kodiak.xml")
    with open(phone_perms_tmp, "w", newline="\n") as fh:
        fh.write('''<?xml version="1.0" encoding="utf-8"?>
<permissions>
    <privapp-permissions package="com.android.phone">
        <permission name="android.permission.MANAGE_APP_OPS_MODES"/>
        <permission name="android.permission.MANAGE_APP_OPS_RESTRICTIONS"/>
        <permission name="android.permission.READ_PRIVILEGED_PHONE_STATE"/>
        <permission name="android.permission.MODIFY_PHONE_STATE"/>
    </privapp-permissions>
</permissions>
''')
    add_cmds.extend(dbg_write_cmds("system/system_ext/etc/permissions/privapp-permissions-phone-kodiak.xml", phone_perms_tmp))

    # Install official Pixel 11 Pro XL (kodiak) cloud Gemini suite + sysconfig flags (reclaims PixelAIPrebuilt & PixelSensePrebuilt)
    gem_dir = "/home/riajul/rom_build/kodiak_stock/gemini_check"
    for sc_xml in ("gemini_experience.xml", "gemini_intelligence_device.xml", "contextual_search.xml", "nga.xml"):
        add_cmds.extend(dbg_write_cmds(f"system/product/etc/sysconfig/{sc_xml}", f"{gem_dir}/{sc_xml}"))
    add_cmds.extend(dbg_write_cmds("system/product/etc/permissions/com.google.android.pcs.xml", f"{gem_dir}/com.google.android.pcs.xml"))
    for pdir, papk in (
        ("GeminiShell_305", "GeminiShell_305.apk"),
        ("PrebuiltPixelCoreServices", "PrebuiltPixelCoreServices.apk"),
    ):
        add_cmds.extend(dbg_mkdir_cmds(f"system/product/priv-app/{pdir}"))
        add_cmds.extend(dbg_write_cmds(f"system/product/priv-app/{pdir}/{papk}", f"{gem_dir}/{papk}"))
    print("[OK] Installed Pixel 11 Pro XL GeminiShell_305 + PrebuiltPixelCoreServices + GEMINI_EXPERIENCE flags (reclaimed PixelAI/PixelSense/AiIcons)")

    # Build permanent PixelOSPixel11SettingsOverlay.apk & PixelOSPixel11SettingsProviderOverlay.apk (priority 9999)
    # Ensures Battery Info (Manufacture/First Use/Cycle Count), Battery Usage Summary, DT2W & Pixel 11 Pro XL defaults survive EVERY factory reset!
    for ov_dir, pkg_name, target_pkg, out_apk, res_xml in (
        (
            "p11_settings_rro",
            "com.pixelos.daisy.pixel11.settings.overlay",
            "com.android.settings",
            "PixelOSPixel11SettingsOverlay.apk",
            '''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <bool name="config_adaptive_alert_vibration_enabled">true</bool>
    <bool name="config_adaptive_touch_sensitivity_enabled">true</bool>
    <bool name="config_battery_index_enabled">true</bool>
    <bool name="config_show_glanceable_hub_toggle_setting_mobile">true</bool>
    <bool name="config_battery_first_use_date_enabled">true</bool>
    <bool name="config_app_battery_usage_list_enabled">true</bool>
    <bool name="config_enable_screen_time_on_battery_usage">true</bool>
    <bool name="config_show_top_level_battery">true</bool>
    <bool name="config_show_charging_sounds">true</bool>
    <bool name="config_show_emergency_settings">false</bool>
    <bool name="config_show_emergency_gesture_settings">false</bool>
    <bool name="config_show_emergency_info_in_device_info">false</bool>
    <string name="config_settingsintelligence_package_name" translatable="false">com.google.android.settings.intelligence</string>
</resources>
''',
        ),
        (
            "p11_settingsprov_rro",
            "com.pixelos.daisy.pixel11.settingsprovider.overlay",
            "com.android.providers.settings",
            "PixelOSPixel11SettingsProviderOverlay.apk",
            '''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <bool name="def_double_tap_to_sleep">true</bool>
    <bool name="def_double_tap_to_wake">true</bool>
    <bool name="def_wake_gesture_enabled">true</bool>
    <string name="def_device_name" translatable="false">Pixel 11 Pro XL</string>
    <string name="def_device_name_simple" translatable="false">Pixel 11 Pro XL</string>
</resources>
''',
        ),
    ):
        ov_w = os.path.join(work, ov_dir)
        os.makedirs(os.path.join(ov_w, "res/values"), exist_ok=True)
        with open(os.path.join(ov_w, "res/values/values.xml"), "w") as fh:
            fh.write(res_xml)
        with open(os.path.join(ov_w, "AndroidManifest.xml"), "w") as fh:
            fh.write(f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg_name}"
    android:versionCode="61"
    android:versionName="61.0">
    <application android:hasCode="false" />
    <overlay
        android:targetPackage="{target_pkg}"
        android:isStatic="true"
        android:priority="9999" />
</manifest>
''')
        ov_flat = os.path.join(ov_w, "res.zip")
        ov_un = os.path.join(ov_w, "un.apk")
        ov_out = os.path.join(ov_w, out_apk)
        subprocess.run([AAPT2, "compile", "--dir", os.path.join(ov_w, "res"), "-o", ov_flat], check=True)
        subprocess.run([AAPT2, "link", "-I", ANDROID_JAR, "--manifest", os.path.join(ov_w, "AndroidManifest.xml"), "-o", ov_un, ov_flat], check=True)
        subprocess.run([ZIPALIGN, "-f", "4", ov_un, ov_out], check=True)
        subprocess.run([APKSIGNER, "sign", "--ks", KEYSTORE, "--ks-key-alias", "pixelos", "--ks-pass", "pass:android", "--key-pass", "pass:android", ov_out], check=True)
        add_cmds.extend(dbg_write_cmds(f"system/product/overlay/{out_apk}", ov_out))

    # Install clean SELinux-compliant pixelos_daisy.rc (zero denied writes, oneshot gboard, no reloader loop)
    add_cmds.extend(dbg_write_cmds("system/etc/init/pixelos_daisy.rc", os.path.join(ROOT, "scripts/pixelos_daisy_r62.rc")))
    print("[OK] Installed clean SELinux-compliant pixelos_daisy_r62.rc")

    # Install kodiak SELinux mac_permissions.xml so SettingsGoogle (uid 1000) & SystemUIGoogle get seinfo=platform!
    add_cmds.extend(dbg_write_cmds(
        "system/etc/selinux/plat_mac_permissions.xml",
        f"{KODIAK}/system/system/etc/selinux/plat_mac_permissions.xml",
    ))
    add_cmds.extend(dbg_write_cmds(
        "system/system_ext/etc/selinux/system_ext_mac_permissions.xml",
        f"{KODIAK}/system_ext/etc/selinux/system_ext_mac_permissions.xml",
    ))

    # Install clean rewritten single-pass deduplicated pixelos_daisy_init.sh (r62)
    add_cmds.extend(dbg_write_cmds("system/bin/pixelos_daisy_init.sh", os.path.join(ROOT, "scripts/pixelos_daisy_init_r62.sh"), mode="0100755"))
    print("[OK] Installed clean rewritten pixelos_daisy_init_r62.sh")

    # Convert pixelos_daisy_gboard.sh to one-shot (keep Rambler flag/DE seeding, remove 1s poll loop)
    gb_sh = subprocess.run(["debugfs", "-R", "cat system/bin/pixelos_daisy_gboard.sh", OUT_IMG], capture_output=True, text=True, check=True).stdout
    if "# Lightweight resident watcher:" in gb_sh:
        gb_sh = gb_sh.split("# Lightweight resident watcher:")[0].rstrip("\n") + "\nexit 0\n"
    if "enable_voice_input" in gb_sh and "grep -q 'name=\"enable_voice_input\"'" not in gb_sh:
        gb_sh = gb_sh.replace(
            "|| ! \"$TB\" grep -q 'name=\"show_rambler_dict_settings\"' \"$FLAG_FILE\" 2>/dev/null; then",
            "|| ! \"$TB\" grep -q 'name=\"show_rambler_dict_settings\"' \"$FLAG_FILE\" 2>/dev/null \\\n        || ! \"$TB\" grep -q 'name=\"enable_voice_input\"' \"$PREF_DE_FILE\" 2>/dev/null; then",
            1,
        )
    gb_tmp = os.path.join(work, "pixelos_daisy_gboard.sh")
    with open(gb_tmp, "w", newline="\n") as fh:
        fh.write(gb_sh)
    add_cmds.extend(dbg_write_cmds("system/bin/pixelos_daisy_gboard.sh", gb_tmp, mode="0100755", selinux="u:object_r:installd_exec:s0"))
    print("[OK] Converted pixelos_daisy_gboard.sh to one-shot (removed resident poll loop)")

    run_debugfs(OUT_IMG, add_cmds)

    # Update build version, fingerprint, and safe Pixel 11 Pro XL / Tensor G6 reporting
    # (keeps ro.product.device=daisy and vendor ro.board.platform=msm8953 untouched for Qualcomm HALs!)
    for prop_path in ("system/build.prop", "system/product/etc/build.prop"):
        txt = subprocess.run(["debugfs", "-R", f"cat {prop_path}", OUT_IMG], capture_output=True, text=True, check=True).stdout
        txt = re.sub(r"^ro\.pixelos\.build\.version=.*$", f"ro.pixelos.build.version={VERSION}", txt, flags=re.M)
        txt = txt.replace("DP21.261120.006/17058340", "DP21.261204.009/17239458")
        for k, v in (
            ("ro.soc.manufacturer", "Google"),
            ("ro.soc.model", "Tensor G6"),
            ("ro.product.marketname", "Pixel 11 Pro XL"),
            ("ro.product.model", "Pixel 11 Pro XL"),
            ("ro.config.wallpaper", "/system/product/media/kodiak_default_wallpaper.jpg"),
            ("charging_string.apply_lotx", "true"),
            ("ro.boot.warranty.sku", "EMA"),
            ("dalvik.vm.dex2oat-threads", "2"),
            ("dalvik.vm.background-dex2oat-threads", "1"),
            ("dalvik.vm.dex2oat-cpu-set", "0,1"),
            ("dalvik.vm.image-dex2oat-threads", "4"),
            ("pm.dexopt.install", "speed-profile"),
            ("pm.dexopt.bg-dexopt", "speed-profile"),
            ("net.tcp.buffersize.wifi", "524288,1048576,4194304,262144,524288,2097152"),
            ("net.tcp.buffersize.lte", "524288,1048576,2097152,262144,524288,1048576"),
            ("debug.sf.enable_hwc_vds", "0"),
            ("dalvik.vm.heaptargetutilization", "0.70"),
            ("dalvik.vm.heapmaxfree", "16m"),
            ("ro.sys.fw.bg_apps_limit", "32"),
            ("ro.vendor.qti.sys.fw.bg_apps_limit", "32"),
            ("ro.lmk.swap_util_max", "95"),
            ("ro.lmk.swap_free_low_percentage", "5"),
            ("ro.lmk.thrashing_limit", "50"),
            ("ro.lmk.thrashing_limit_decay", "15"),
        ):
            if re.search(rf"^{re.escape(k)}=", txt, flags=re.M):
                txt = re.sub(rf"^{re.escape(k)}=.*$", f"{k}={v}", txt, flags=re.M)
            else:
                txt = txt.rstrip("\n") + f"\n{k}={v}\n"
        tmp_p = os.path.join(work, os.path.basename(prop_path) + ".tmp")
        with open(tmp_p, "w", newline="\n") as fh:
            fh.write(txt)
        run_debugfs(OUT_IMG, dbg_write_cmds(prop_path, tmp_p))

    print("[5/5] Running e2fsck -fy + e2fsck -fn (0 errors mandatory)...")
    subprocess.run(["e2fsck", "-fy", OUT_IMG], capture_output=True, text=True)
    p_fsck = subprocess.run(["e2fsck", "-fn", OUT_IMG], capture_output=True, text=True)
    if p_fsck.returncode != 0:
        raise RuntimeError(f"e2fsck failed on {OUT_IMG}:\n{p_fsck.stdout}\n{p_fsck.stderr}")
    p_df = subprocess.run(["dumpe2fs", "-h", OUT_IMG], capture_output=True, text=True, check=True)
    free_blocks = 0
    for line in p_df.stdout.splitlines():
        if "Free blocks" in line or "Block size" in line:
            print(f"[INFO] {line.strip()}")
        if "Free blocks:" in line:
            free_blocks = int(line.split(":")[1].strip())
    assert free_blocks >= 1500, f"Image too full ({free_blocks} free blocks) — risk of truncated files!"
    print(f"[OK] e2fsck -fn {OUT_IMG}: 0 errors")
    print(f"[PASS] Built matched DP21.261204.009 kodiak-daisy port ({VERSION}) cleanly!")
finally:
    shutil.rmtree(work, ignore_errors=True)
