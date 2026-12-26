# Installation Guide — Google PixelOS Android 18 for Xiaomi Mi A2 Lite (`daisy`)

> **Prerequisites:**
> - Unlocked bootloader on Xiaomi Mi A2 Lite (`daisy`)
> - Latest `adb` and `fastboot` (Android Platform Tools) on your PC
> - Battery charged to at least **50%**
> - Back up all important data before switching from another ROM

---

## Downloads

Download from the [Latest GitHub Release](https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest):
1. `Google_PixelOS_Android18_daisy.zip` — Complete signed flashable ROM (static aarch64 installer with bundled BusyBox, 512 MiB chunked images for universal TWRP / OrangeFox / PixelOS Recovery compatibility, post-write SHA-256 verification, and Fastboot scripts)
2. `Google_PixelOS_Android18_daisy.zip.sha256` — Checksum file
3. `PixelOSRecovery_daisy.img` — Matching PixelOS Android 18 Recovery (`boot.img` with matching OTA certificate)

Verify your download before flashing:
```bash
sha256sum -c Google_PixelOS_Android18_daisy.zip.sha256
```

---

## Method 1: Recovery Installation (PixelOS Recovery / OrangeFox / TWRP)

Works via **both `adb sideload` and Internal Storage / SD Card** on PixelOS Recovery, OrangeFox, and TWRP.

> **Important (A/B Partition Safety):** On `daisy`, recovery lives inside `boot`. Always **temporarily boot** a recovery with `fastboot boot` when testing or switching ROMs instead of overwriting your working ROM's `boot` partition beforehand.

1. **Boot into Recovery:**
   - If you already have **OrangeFox** or **TWRP** installed, reboot into Recovery (`Volume Up + Power`).
   - Or from Fastboot (`Volume Down + Power`), temporarily boot PixelOS Recovery:
     ```bash
     fastboot boot PixelOSRecovery_daisy.img
     ```

2. **Format Data (Mandatory when coming from another ROM):**
   - **PixelOS Recovery:** `Factory reset` -> `Format data/factory reset` -> confirm.
   - **OrangeFox / TWRP:** `Wipe` -> `Format Data` -> type `yes` -> confirm.
   - *(Why this is required: PixelOS `daisy` uses unencrypted `/data`; encrypted userdata from MIUI/LineageOS/other ROMs will bootloop unless formatted.)*

3. **Flash `Google_PixelOS_Android18_daisy.zip`:**
   - **Option A — ADB Sideload:**
     - In PixelOS Recovery: `Apply update` -> `Apply from ADB`.
     - In OrangeFox / TWRP: `ADB Sideload` -> swipe to start.
     - On your PC:
       ```bash
       adb sideload Google_PixelOS_Android18_daisy.zip
       ```
   - **Option B — SD Card / Internal Storage:**
     - Copy `Google_PixelOS_Android18_daisy.zip` to your SD card (or internal storage after Format Data), select it in Recovery, and flash.
   - The installer verifies device, partition sizes, writes `splash`, `vendor`, `system`, and `boot` directly to your **current active slot** (preserving your slot's known-good modem/firmware), and verifies every partition with **SHA-256 eMMC readback**.

4. **Reboot to System:**
   - After `adb sideload` reaches 100%, the phone automatically reboots back into Recovery once so the updated A/B slot settles cleanly. This is normal — just tap **Reboot system now**.
   - First boot takes about 60–90 seconds. Once you sign in to Play Store, install or update **Google Chrome** and **Files by Google**.

---

## Method 2: Fastboot Installation (PC Fallback — Linux / macOS / Windows)

Use this if you prefer PC flashing or do not want to use Recovery:

1. **Extract** `Google_PixelOS_Android18_daisy.zip` to a folder on your PC.
2. **Reboot `daisy` to Fastboot mode** (hold **Volume Down + Power**).
3. **Run the included flasher script:**
   - **Linux / macOS:**
     ```bash
     chmod +x flash_fastboot.sh
     ./flash_fastboot.sh
     ```
   - **Windows:**
     Double-click `flash_fastboot.bat`
4. **Clean Install Format (Mandatory when coming from another ROM):**
   - If `fastboot -w` was not run, boot into Recovery (`Volume Up + Power`), choose **Format Data**, and reboot to system.

---

## Safe Revert / Returning to TWRP & Another ROM (No Bootloops)

If you ever want to switch back to another ROM cleanly:
1. Reboot to **Fastboot** (`Volume Down + Power`).
2. **Temporarily boot** your custom recovery (do NOT `fastboot flash boot twrp.img` on top of another ROM's system):
   ```bash
   fastboot boot twrp_or_orangefox.img
   ```
3. In Recovery: **Wipe -> Format Data -> type `yes`** (removes incompatible `/data` metadata).
4. Flash your previous ROM ZIP (which installs its own matching `boot` + `system` + `vendor`), then reboot.

---

## Optional: Root (Magisk — Tested & Verified)

1. Install `root/Magisk-v31.1.apk` on `daisy`.
2. Reassemble `boot.img` (`cat images/boot.img.* > boot.img`), copy to phone, and patch it in Magisk (`Install -> Select and Patch a File`).
3. Flash the patched boot image to your active slot:
   ```bash
   fastboot flash boot_a magisk_patched-*.img
   fastboot reboot
   ```
   *(Use `boot_b` if your active slot is `b`.)*
