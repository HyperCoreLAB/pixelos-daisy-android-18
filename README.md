<p align="center">
  <img src="assets/hero-banner.svg" alt="Google PixelOS Android 18 for Xiaomi Mi A2 Lite (daisy)" width="100%"/>
</p>

<p align="center">
  <a href="https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest">
    <img src="https://img.shields.io/badge/Download-Latest%20Release-4285F4?style=for-the-badge&logo=github&logoColor=white" alt="Download Latest Release"/>
  </a>
  <a href="INSTALL.md">
    <img src="https://img.shields.io/badge/Guide-Installation%20%26%20Root-34A853?style=for-the-badge&logo=android&logoColor=white" alt="Installation Guide"/>
  </a>
  <a href="index.html">
    <img src="https://img.shields.io/badge/Showcase-Animated%20Website-EA4335?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Animated Website"/>
  </a>
  <img src="https://img.shields.io/badge/Kernel-Linux%204.9%20(MSM8953)-FBBC04?style=for-the-badge&logo=linux&logoColor=black" alt="Linux 4.9"/>
</p>

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

## Overview

**Google PixelOS Android 18 for Xiaomi Mi A2 Lite (`daisy`)** is a carefully engineered build bringing a modern, authentic Google Pixel Android 18 experience to the Snapdragon 625 (MSM8953 / Adreno 506) platform on Linux 4.9.

Rather than stripping away features to chase synthetic benchmarks, every bottleneck on `daisy` was traced to its actual root cause and fixed cleanly at the framework, vendor, and system level — keeping full Pixel functionality intact while delivering stable thermals, responsive UI navigation, and reliable everyday performance.

> **First-Boot Recommendation:** After signing in to the Google Play Store, install **Google Chrome** and **Files by Google** directly from the Play Store. Chrome and all Chromium-based browsers work out of the box with sandboxed renderers active.

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

## Live Screenshots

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

## Engineering Highlights & Verified Fixes

<p align="center">
  <img src="assets/highlights-cards.svg" alt="Engineering Highlights Cards" width="100%"/>
</p>

| Subsystem | Root-Cause Fix Applied |
| :--- | :--- |
| **Chrome & Chromium Browsers** | Redirected `NativeOnlySandboxedProcessService*` to `SandboxedProcessService*` inside `services.jar` (`ComputerEngine` and `ActiveServices`) alongside `IsolatedUidRange` and `ProcessList.createProcessGroup` compatibility guards for Linux 4.9. Chrome spawns `com.android.chrome_zygote` and `sandboxed_process0` cleanly without crashes. |
| **Display & Control Center Smoothness** | Disabled the 89 px real-time Gaussian blur on `NotificationShade` (`persist.sysui.disableBlur=true`, `persist.sys.background_blur_supported=false`, and `BlurController` in `services.jar`), disabled SurfaceFlinger color management overhead, enabled `debug.hwui.render_dirty_regions=true`, and set `persist.hwc.mdpcomp.enable=false` to eliminate app open/close blank-display flicker on `daisy`. |
| **Thermals, CPU Scaling & I/O** | Resolved a post-unlock `init.qcom.rc` bug (`sys.user.0.ce_available=true`) that permanently pinned all eight Cortex-A53 cores to 2.016 GHz and `read_ahead_kb` to 2048 KB. Restored clean 652 MHz idle scaling, tuned `schedutil` and eMMC queues (`read_ahead_kb=128`, `nr_requests=64`), adjusted `thermal-engine.conf` (`47°C` trip / `44°C` clear), and capped background `dex2oat` threads (`2`/`4`) so Play Store updates no longer stall the interface. |
| **Memory & Multitasking** | Configured 2.0 GB LZ4 ZRAM (`zramsize=2147483648`, `page-cluster=0`, `swappiness=100`) paired with balanced non-PSI LMKD thresholds (`ro.lmk.use_minfree_levels=true`, `ro.lmk.kill_heaviest_task=false`) and AOT `speed` / `speed-profile` compilation for core system packages. |
| **Google Messages & Gemini** | Bundled the original, unmodified Google-signed `PrebuiltBugle.apk` in `/system/product/priv-app/PrebuiltBugle/` so Google Messages survives clean flashes and runs with zero signature errors. Added `PIXEL_2021` through `PIXEL_2025_EXPERIENCE` sysconfig features and `ro.opa.eligible_device=true` for Gemini. |
| **Google Wallpaper & Style** | Removed the conflicting duplicate AOSP `ThemePicker.apk` that caused `SecurityException` crashes on `RecentWallpapersProvider`, leaving Google Pixel Wallpaper & Style as the sole, crash-free customization app. |
| **Visual Polish** | Crafted a pure white (`#FFFFFF`) RLE24 Google "G" bootloader splash (`splash.img`), a matching 1080×2280 white Google "G" boot animation, circular Pixel icons, and a full-bleed Pixel Camera icon. |

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

## Repository Structure

```text
pixelos-daisy-android-18/
├── index.html                        # Animated interactive showcase & download website
├── README.md                         # Project documentation, fixes & support information
├── INSTALL.md                        # Step-by-step Recovery, Fastboot & Magisk root guide
├── SECURITY_UPDATE.md                # Security patch notes
├── assets/
│   ├── hero-banner.svg               # Animated SVG header banner
│   ├── divider.svg                   # Animated gradient section divider
│   ├── screenshots-carousel.svg      # Auto-sliding SVG screenshot carousel for GitHub
│   ├── bkash-bangla-qr.jpg           # Bangla QR code for bKash support
│   └── screenshots/                  # 15 full-resolution live device screenshots
├── recovery/
│   └── PixelOSRecovery_daisy.img     # PixelOS Recovery image for daisy (25 MB)
├── root/
│   └── Magisk-v31.1.apk              # Tested & verified Magisk APK for optional rooting
├── scripts/
│   ├── build_pixelos_images.sh       # ext4 system & vendor image build pipeline
│   └── update_security_patch.sh      # Security patch level updater
└── release/
    ├── Google_PixelOS_Android18_daisy.zip.sha256
    ├── flash_fastboot.sh
    └── README_ROOT_MAGISK_APATCH.txt
```

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

## Device Specifications & Verification

- **Device:** Xiaomi Mi A2 Lite (`daisy` / `daisy_sprout`)
- **Platform:** Qualcomm Snapdragon 625 (MSM8953) with Adreno 506 GPU
- **Display:** 1080 × 2280 FHD+ (60 Hz)
- **Kernel & Partitions:** Linux 4.9, A/B seamless slots, `ext4` `/system` and `/vendor` (both verified clean via `e2fsck -fn`)
- **Flashing & Root:** Full Recovery (`adb sideload` via OrangeFox/TWRP), Fastboot scripts, and Magisk v31.1 rooting instructions are documented in [INSTALL.md](INSTALL.md).

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

## Support the Project

Building and refining this Android 18 ROM for the Xiaomi Mi A2 Lite took seven consecutive days of late nights, debugging, testing, and countless flashes — often skipping meals just to hunt down kernel, graphics, and framework bugs so `daisy` could run cleanly and reliably.

Try the ROM on your device first. If it brings new life to your Mi A2 Lite and you would like to support continued updates and maintenance, any contribution is deeply appreciated.

<p align="center">
  <img src="assets/bkash-bangla-qr.jpg" alt="bKash Bangla QR - 01934169243" width="320" style="border-radius: 16px;"/>
</p>

<p align="center">
  <strong>bKash / Bangla QR (Bangladesh):</strong> <code>01934169243</code><br/>
  Scan the Bangla QR above with bKash or any supported Bangladeshi banking app.
</p>

---

<p align="center">
  Maintained by <a href="https://github.com/HyperCoreLAB">HyperCoreLAB</a> · Xiaomi Mi A2 Lite (<code>daisy</code>)
</p>
