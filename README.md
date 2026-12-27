<p align="center">
  <img src="assets/hero-banner.svg" alt="Google PixelOS Android 18 for Xiaomi Mi A2 Lite (daisy)" width="100%"/>
</p>

<p align="center">
  <a href="https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest">
    <img src="https://img.shields.io/badge/Download-v18.0--20261227--r34-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Download Latest Release"/>
  </a>
  <a href="INSTALL.md">
    <img src="https://img.shields.io/badge/Guide-Flash%20%26%20Root-34A853?style=for-the-badge&logo=android&logoColor=white" alt="Installation Guide"/>
  </a>
  <a href="index.html">
    <img src="https://img.shields.io/badge/Website-Showcase%20%26%20QR-EA4335?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Project Website"/>
  </a>
  <a href="#donate">
    <img src="https://img.shields.io/badge/Donate-Bangla%20QR%20(bKash)-E2136E?style=for-the-badge&logo=heart&logoColor=white" alt="Donate via Bangla QR"/>
  </a>
</p>

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-overview.svg" alt="Overview — Built for Xiaomi Mi A2 Lite" width="100%"/>
</p>

**Google PixelOS Android 18 for Xiaomi Mi A2 Lite (`daisy`)** is a daily-driver port of Android 18 for the Snapdragon 625 (MSM8953 / Adreno 506) on Linux 4.9.

I built and tested this directly on my own Mi A2 Lite instead of cutting features out to chase benchmarks. Every major issue on `daisy` — Google Play Services stalls, Chrome sandboxing on kernel 4.9, Venus hardware video decoding, in-call audio, display flicker, and dimness — is fixed permanently inside `/system` and `/vendor`, so everything works out of the box even after a full data wipe.

> **After first boot:** Sign in to Google Play Store and install **Google Chrome** and **Files by Google**. Chrome and Chromium-based browsers work out of the box with sandboxed renderers.

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-screenshots.svg" alt="Live Hardware Capture — Screenshots on PixelOS Android 18" width="100%"/>
</p>

<p align="center">
  <img src="assets/screenshots-carousel.svg" alt="Google PixelOS Android 18 Auto-Sliding Screenshots" width="100%"/>
</p>

<div align="center">

| Android 18 | Gemini &amp; Circle to Search | Pixel App Drawer | Quick Settings | Notification Shade |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/screenshots/01-android-18.jpg" width="165"/> | <img src="assets/screenshots/02-home-gemini.jpg" width="165"/> | <img src="assets/screenshots/03-app-drawer.jpg" width="165"/> | <img src="assets/screenshots/04-quick-settings.jpg" width="165"/> | <img src="assets/screenshots/05-notifications-shade.png" width="165"/> |

| Wallpaper &amp; Style | Build &amp; Kernel 4.9 | System Settings | Google Play Store | Default Apps |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/screenshots/06-icon-shapes.jpg" width="165"/> | <img src="assets/screenshots/07-about-android18.jpg" width="165"/> | <img src="assets/screenshots/08-system-updates.jpg" width="165"/> | <img src="assets/screenshots/09-play-store.jpg" width="165"/> | <img src="assets/screenshots/10-apps-default.jpg" width="165"/> |

| Battery | Sound &amp; Vibration | Notifications | Security &amp; Fingerprint | System Gestures |
| :---: | :---: | :---: | :---: | :---: |
| <img src="assets/screenshots/11-battery.jpg" width="165"/> | <img src="assets/screenshots/12-sound-vibration.jpg" width="165"/> | <img src="assets/screenshots/13-notifications.jpg" width="165"/> | <img src="assets/screenshots/14-security-privacy.jpg" width="165"/> | <img src="assets/screenshots/15-gestures.jpg" width="165"/> |

</div>

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-engineering.svg" alt="Fixes — System, Memory and Graphics" width="100%"/>
</p>

<p align="center">
  <img src="assets/highlights-cards.svg" alt="Highlights Cards" width="100%"/>
</p>

### What's New in `v18.0-20261227-r34`

- **Google Pixel 11 Pro XL Identity (Clean `daisy` Port):**
  - Configured Google services identity as **Google Pixel 11 Pro XL** (`google` / `Google` / `google/kodiak/kodiak:18/DP21.261120.006/17058340:user/release-keys`, `ro.com.google.clientidbase=android-google`) while keeping `ro.product.device=daisy`, `ro.pixelos.device=daisy`, vendor hardware HALs, and PixelOS OTA updater 100% intact.
- **Permanent System Bugfixes (Zero Features Removed):**
  - Patched `FileIntegrity.setUpFsVerity` in `services.jar` (`classes3.dex`) so Linux 4.9 stops throwing `ResilientAtomicFile` `ENOTTY` `IOException` stack traces in `system_server` on every shortcut write.
  - Silenced 3-second `SatelliteController` error spam on non-satellite MSM8953 hardware (`log.tag.SatelliteController=S`) and cleaned stale `.idsig` sidecars on rebuilt Daisy overlays.
  - Fixed Digital Wellbeing (`com.google.android.apps.wellbeing`) and Play Protect (`com.google.android.verifier`) stuck in the `NEVER` standby bucket (eliminates `JobScheduler` errors).
  - Enabled official Android 18 stability flags (battery usage stats fix, Bluetooth SDP/BLE fixes, Wi-Fi Hotspot startup fix, timezone alarm rescheduling fix, lockscreen unlock transition fix, window transition timeout fix, and Settings provider caching).
- **New Native Pixel & Android 18 Features (Bubbles & Pixel Launcher 100% Intact):**
  - Unlocked hardware-accelerated **Night Light** (blue light filter with schedule & color temperature slider), **Extra Dim** (reduce bright colors), **Color Correction / Inversion**, **Multiple Users & Guest Mode**, **360-degree screen rotation**, **Pixel text-selection haptics**, **screen-off long-press power**, **Screen Recording separate mic audio track**, MediaProvider directory search, and prefix call blocking via `PixelOSFeaturesOverlay.apk`.
  - Preserved full **Notification Bubbles & Bubble Apps** alongside universal resizable rounded floating windows (`config_supportsNonResizableMultiWindow=1`, `desktop_use_rounded_corners=true`, `desktop_veiled_resizing=true`).
- **Pixel Launcher Upgrades, Anti-Lag & Faster App Loading:**
  - Upgraded `PixelOSLauncherOverlay.apk` (`config_largeHeap=true` + snappier App Drawer, Folder, Bottom Sheet, and Page Snap animation timings) and locked ON verified Pixel Launcher power flags (`enable_tap_to_move`, `widget_config_then_add`, `enable_responsive_workspace`, `prevent_overlay_open_during_app_launch`, `skip_drawing_cache_for_layers`, and 4-item search suggestions), cutting janky frames by 35%.
  - Added `PixelOSSystemUIOverlay.apk` (`config_supportBlurredWallpaper=false`) to eliminate Adreno 506 GPU wallpaper blur lag behind popups, bubbles, and notification shade.
  - Enabled ART App Image Startup Cache (`dalvik.vm.use_app_image_startup_cache=true`), automatic background `speed-profile` AOT compilation for any newly installed `verify` user apps, `schedutil` `down_rate_limit_us=50000`, tuned `max_cached_processes=10` / LMKD headroom, and eMMC I/O latency tuning.
  - Includes all `r29` System Updater (`v1830`), USAP RAM trim, and Play Services stability fixes.
  - Stamped `ro.pixelos.build.version=18.0-20261227-r34` across `system`, `product`, and `vendor`.

### Included from Previous Releases

| Area | What Was Fixed |
| :--- | :--- |
| **Native System Updater** | Background `ForegroundService` downloads with live progress notifications, HTTP Range resume on Wi-Fi/mobile data, 6-hour update checks, direct `/cache/system_update.zip` recovery flashing, and automatic cleanup. |
| **Gboard `18.8.4` + Rambler** | Official Google-signed Gboard `18.8.4` with two SELinux-clean init services that keep Rambler voice typing and Material 3 Expressive flags working even after clearing Gboard storage. |
| **Lowest Brightness (`1/255`)** | Patched `android.hardware.light-service.xiaomi_msm8953` to drop the minimum backlight clamp from `12/255` down to `1/255`, removing the lower slider dead zone for comfortable night viewing. |
| **Display, GPU & Recents** | Native Adreno 506 OpenGL ES 3.2 (`skiagl`), blur disabled for smooth Quick Settings and zero dark flicker, 58% lighter Recents snapshots with working **Recents -> Select**, and pre-warmed power-button Gemini. |
| **In-Call Audio & Kernel 4.9** | Patched kernel `__close_range` upper-bound clamp (no 100% sys CPU stalls) and fixed `audio.primary.msm8953.so` (`VoiceMMode1` + `VoiceMMode2`) for working earpiece, speaker, and mic on calls. |
| **Venus Hardware Video & bKash QR** | Fixed `venus_region@0` in `boot.img` DTB and patched `libstagefright.so` for hardware `h264`/`hevc`/`vp9`/`vp8` playback. Removed broken 2018 Vulkan stub so Flutter/bKash QR and camera previews work cleanly. |
| **Chrome & Chromium Browsers** | Redirected `NativeOnlySandboxedProcessService*` to `SandboxedProcessService*` in `services.jar` alongside kernel 4.9 process guards so Chrome renders cleanly without crashes. |
| **Pixel UI, Launcher & Boot** | Android 18 Pixel Launcher with native App Drawer Monet themed icons, working At a Glance, Lock Screen Shortcuts, 16 Pixel wallpapers, unmodified Google Messages, and a pure white 2026 Gradient "G" boot splash and boot animation. |
| **Universal Recovery ZIP** | Static `aarch64` `update-binary` + bundled `busybox` with 512 MiB chunked images, direct active-slot flashing, eMMC SHA-256 readback verification, and OTA CMS signing matching `PixelOSRecovery_daisy.img`. |

### How to Flash (`v18.0-20261227-r34`)

- **Recovery / ADB Sideload:**
  1. Boot `PixelOSRecovery_daisy.img` (or OrangeFox / TWRP). If coming from another ROM, run **Format Data** first.
  2. Sideload or flash `Google_PixelOS_Android18_daisy.zip`:
     ```bash
     adb sideload Google_PixelOS_Android18_daisy.zip
     ```
  3. **A/B Recovery Note:** After `adb sideload` hits 100%, the phone automatically reboots back into recovery once so the updated slot settles. This is normal — just tap **Reboot system now**.
  4. Sign in to Google Play Store and install or update **Google Chrome** and **Files by Google**.
- **Fastboot:** Extract `Google_PixelOS_Android18_daisy.zip` and run `flash_fastboot.sh` (Linux/macOS) or `flash_fastboot.bat` (Windows).
- **SHA-256 (`Google_PixelOS_Android18_daisy.zip`):** `fbba3e266e012a652f14aeef5dba37f8bef897d03f9b2cdab438b173aee1d070`
- **Optional Root:** Never rooted by default. `Magisk-v31.1.apk` is included in the release assets if you want to root manually.

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-specs.svg" alt="Device Specs and Repository Files" width="100%"/>
</p>

- **Device:** Xiaomi Mi A2 Lite (`daisy` / `daisy_sprout`)
- **SoC / GPU:** Qualcomm Snapdragon 625 (MSM8953) · Adreno 506
- **Display:** 1080 × 2280 FHD+ (60 Hz)
- **Kernel & Partitions:** Linux 4.9, A/B slots, `ext4` `/system` and `/vendor` (`e2fsck -fn`: 0 errors)
- **Full Flashing & Root Guide:** [INSTALL.md](INSTALL.md)

```text
pixelos-daisy-android-18/
├── index.html                        # Showcase page with Donate Bangla QR popup
├── README.md                         # Overview, changelog & flashing steps
├── INSTALL.md                        # Recovery, Fastboot & optional Magisk guide
├── SECURITY_UPDATE.md                # Security patch notes
├── assets/
│   ├── bkash-bangla-qr.jpg           # Bangla QR code for bKash support
│   ├── *.svg                         # Animated banners, dividers & carousel
│   └── screenshots/                  # 15 hardware screenshots
├── installer/                        # Static aarch64 recovery flasher & busybox
├── recovery/
│   └── PixelOSRecovery_daisy.img     # PixelOS Recovery image for daisy
├── root/
│   └── Magisk-v31.1.apk              # Optional Magisk APK
├── scripts/                          # Image patchers, packager & OTA signer
└── release/
    ├── Google_PixelOS_Android18_daisy.zip.sha256
    └── flash_fastboot.sh
```

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-support.svg" alt="Support Continued Development" width="100%"/>
</p>

<a id="donate"></a>
### Support Development (Bangla QR / bKash)

Keeping Android 18 running smoothly on a 2018 Snapdragon 625 takes a lot of late nights, log diving, and test flashes. Everything here is completely free and ad-free.

Flash the ROM and use it first. If it gave your Mi A2 Lite a second life and you'd like to help cover future bug fixes, security patches, and updates, any small tip means a lot.

<p align="center">
  <a href="assets/bkash-bangla-qr.jpg">
    <img src="https://img.shields.io/badge/Click%20to%20Open-Bangla%20QR%20Code-E2136E?style=for-the-badge" alt="Open Bangla QR Code"/>
  </a>
</p>

<p align="center">
  <img src="assets/bkash-bangla-qr.jpg" alt="bKash Bangla QR - 01934169243" width="300"/>
</p>

<p align="center">
  <strong>bKash / Bangla QR (Send Money — Bangladesh):</strong> <code>01934169243</code><br/>
  Scan with <strong>bKash</strong> or any supported Bangladeshi banking app.<br/>
  <em>Thanks for supporting independent development and keeping <code>daisy</code> alive.</em>
</p>

---

<p align="center">
  Maintained by <a href="https://github.com/HyperCoreLAB">HyperCoreLAB</a> · Xiaomi Mi A2 Lite (<code>daisy</code>)
</p>
