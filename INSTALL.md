# Installation Guide — Google PixelOS Android 18 for Xiaomi Mi A2 Lite (`daisy`)

> ⚠️ **Prerequisites:**
> - Unlocked bootloader on Xiaomi Mi A2 Lite (`daisy`)
> - Latest `adb` and `fastboot` (Android Platform Tools) installed on your PC
> - Battery charged to at least **50%**
> - Back up all important data before a clean flash

---

## 📦 Downloads

Download from the [Latest GitHub Release](https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest):
1. `Google_PixelOS_Android18_daisy.zip` — Complete flashable ROM (includes `boot.img`, `system.img`, `vendor.img`, white Google `splash.img`, Recovery installer, and Fastboot scripts)
2. `PixelOSRecovery_daisy.img` — Official PixelOS Recovery for `daisy` (also included in `recovery/PixelOSRecovery_daisy.img`)

---

## Method 1: Recovery Installation (Recommended — OrangeFox / TWRP)

> ℹ️ **ADB Sideload Note:** Use **OrangeFox** or **TWRP** for `adb sideload Google_PixelOS_Android18_daisy.zip` (stock AOSP/PixelOS Recovery enforces OTA signature checks on unsigned `update-binary` ZIPs). For PC flashing without any custom recovery, use **Method 2 (Fastboot)** below.

1. **Boot into Fastboot mode** (hold **Volume Down + Power**):
   ```bash
   fastboot boot recovery/PixelOSRecovery_daisy.img
   ```
   *(Or flash recovery permanently if desired, or boot directly into your installed OrangeFox/TWRP.)*

2. **Format Data (Required for Clean Install):**
   - In Recovery, go to **Factory Reset → Format data/factory reset** (or **Wipe → Format Data → type `yes`** in TWRP/OrangeFox).

3. **Flash the ROM ZIP:**
   - **Via ADB Sideload:**
     ```bash
     adb sideload Google_PixelOS_Android18_daisy.zip
     ```
   - **Or via Internal Storage / SD Card:** Copy `Google_PixelOS_Android18_daisy.zip` to your device and install it from Recovery.
   - The built-in `update-binary` automatically streams `splash.img`, `vendor.img`, `system.img`, and `boot.img` to your inactive A/B slot, performs **post-write eMMC SHA-256 readback verification**, and switches the active slot.

4. **Reboot to System:**
   - **Normal A/B Behavior:** Right after `adb sideload` finishes, your phone may automatically reboot **back into Recovery** once (this is normal on A/B devices like `daisy` because the installer switches the active slot). Simply select **Reboot System Now** from Recovery to boot into Android 18. First boot takes ~60–90 seconds.

---

## Method 2: Fastboot Installation (PC — Linux / macOS / Windows)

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
   - **Or run commands manually:**
     ```bash
     fastboot set_active a
     fastboot flash splash images/splash.img
     fastboot flash boot_a images/boot.img
     fastboot flash vendor_a images/vendor.img
     fastboot flash system_a images/system.img
     # For clean install from another ROM:
     fastboot -w
     fastboot reboot
     ```

---

## ✅ Post-Install Tips

- **Install Chrome & Files by Google:** After first boot and signing in to Google Play Store, install **Google Chrome** and **Files by Google** directly from the Play Store for the best browsing and file management experience.
- **Default SMS App:** Google Messages (`PrebuiltBugle`) is pre-installed out of the box; set it as default if prompted on first launch.
- **Wallpaper & Style:** Long-press the home screen → **Wallpaper & style** to customize Pixel wallpapers, lock screen clock, and Material You colors.
- **Verify Integrity:** Before flashing, you can verify your download against `Google_PixelOS_Android18_daisy.zip.sha256`:
  ```bash
  sha256sum -c Google_PixelOS_Android18_daisy.zip.sha256
  ```

---

## 🔓 Optional: How to Root (Magisk — Tested & Verified)

Magisk v31.1 is tested and verified on `Google_PixelOS_Android18_daisy.zip` (`images/boot.img`).

1. **Install Magisk:** Download `Magisk-v31.1.apk` from `root/Magisk-v31.1.apk` (or the [GitHub Release](https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest)) and install it on `daisy`.
2. **Patch `boot.img`:**
   - Extract `images/boot.img` from `Google_PixelOS_Android18_daisy.zip` and copy it to your phone.
   - Open **Magisk** → **Install** → **Select and Patch a File** → select `boot.img`.
3. **Flash the patched boot image in Fastboot:**
   ```bash
   fastboot flash boot_a magisk_patched-*.img
   fastboot reboot
   ```
   *(If your active slot is `b`, use `fastboot flash boot_b magisk_patched-*.img`.)*
4. **To Unroot:** Flash the stock `images/boot.img` back to `boot_a` (or `boot_b`) and uninstall the Magisk app.
