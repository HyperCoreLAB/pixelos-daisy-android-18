# PixelOS `daisy` Security Patch & Maintenance Runbook

## Workspace Artifacts (Stage A)
- **Patched System Image (`ext4`, SELinux-preserved):** `out/system.pixelos.img`
- **Patched Vendor Image (`ext4` fstab + `cgroup_apps_fix`):** `out/vendor.pixelos.img`
- **Boot Image (`4.9.337-Zero+` + `ext4` ramdisk):** `out/boot.origkern_ext4.img`
- **Image Builder Script:** `scripts/build_pixelos_images.sh`
- **Security Patch Script:** `scripts/update_security_patch.sh`

## Applying Future Monthly Security Patches
1. Update `ro.build.version.security_patch` (preserves SELinux xattrs and validates with `e2fsck`):
   ```bash
   sudo bash "/home/riajul/Pictures/Google pixelOS for daisy/scripts/update_security_patch.sh" 2026-12-05
   ```
2. Flash to the inactive slot on `daisy` (`a` or `b`):
   ```bash
   adb reboot bootloader
   fastboot flash system_a out/system.pixelos.img
   fastboot --set-active=a
   fastboot reboot
   ```
3. Verify on device:
   ```bash
   adb shell getprop ro.build.version.security_patch
   adb logcat -d -b crash
   ```

## Remaining Kernel Requirement (Google Sign-In / WebView)
- The prebuilt `4.9.337-Zero+` kernel returns `errno: -1 (EPERM)` in `cgroup_procs_write_permission()` when WebView spawns `sandboxed_process0`.
- Once the `4.9.337-Zero+` kernel source is available, apply the 6-line `cgroup_procs_write_permission()` patch (allowing `uid 1000` / `system_server`) and rebuild `boot.img` to enable full WebView + Google Sign-In.
