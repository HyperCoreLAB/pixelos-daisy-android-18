<p align="center">
  <img src="assets/hero-banner.svg" alt="Google PixelOS Android 18 for Xiaomi Mi A2 Lite (daisy)" width="100%"/>
</p>

<p align="center">
  <a href="https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest">
    <img src="https://img.shields.io/badge/Download-Latest%20Release-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Download Latest Release"/>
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

<p align="left">
  <img src="assets/sec-overview.svg" alt="Overview — Built Cleanly for Xiaomi Mi A2 Lite" width="100%"/>
</p>

**Google PixelOS Android 18 for Xiaomi Mi A2 Lite (`daisy`)** is an engineered, hardware-verified build bringing a clean, authentic Google Pixel Android 18 experience to the Snapdragon 625 (MSM8953 / Adreno 506) platform on Linux 4.9.

Rather than stripping away features to chase synthetic numbers, every bottleneck on `daisy` was diagnosed down to its root cause and resolved cleanly at the framework, vendor, and system level — preserving full Pixel functionality while delivering cool thermals, generous free memory, and smooth everyday performance.

> **First-Boot Recommendation:** After signing in to the Google Play Store, install **Google Chrome** and **Files by Google** directly from the Play Store. Chrome and all Chromium-based browsers work out of the box with sandboxed renderers active.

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
  <img src="assets/sec-engineering.svg" alt="Root-Cause Engineering — Verified System, Memory and Graphics Fixes" width="100%"/>
</p>

<p align="center">
  <img src="assets/highlights-cards.svg" alt="Engineering Highlights Cards" width="100%"/>
</p>

| Subsystem | Root-Cause Fix Applied |
| :--- | :--- |
| **Zero App OOM Crashes** | Upgraded Dalvik/ART heap ceilings to `256m` / `512m` across `vendor/build.prop`, `system/build.prop`, and `product/build.prop`, eliminating `OutOfMemoryError` crashes in Meta Messenger, Facebook, and heavy apps. |
| **Memory & App Management** | Tightened ART heap utilization (`0.75`, `minfree=2m`, `maxfree=8m`), locked non-PSI LMKD (`use_psi=false`, `kill_heaviest_task=false`), capped idle background caching (`max_cached_processes=12`), disabled Linux 4.9 `cached_apps_freezer` to prevent unkillable threads, and paired with 2.0 GB LZ4 ZRAM (`page-cluster=0`, `swappiness=100`). Verified **1.6 GB+ free RAM** at idle. |
| **Chrome & Chromium Browsers** | Redirected `NativeOnlySandboxedProcessService*` to `SandboxedProcessService*` inside `services.jar` (`ComputerEngine` and `ActiveServices`) alongside `IsolatedUidRange` and `ProcessList.createProcessGroup` guards for Linux 4.9. Chrome spawns `com.android.chrome_zygote` and `sandboxed_process0` cleanly without crashes. |
| **Display & Control Center** | Disabled the 89 px real-time Gaussian blur on `NotificationShade` (`persist.sysui.disableBlur=true`, `persist.sys.background_blur_supported=false`, and `BlurController` in `services.jar`), disabled SurfaceFlinger color management overhead, enabled `debug.hwui.render_dirty_regions=true`, and set `persist.hwc.mdpcomp.enable=false` to eliminate app open/close blank-display flicker. |
| **Thermals, CPU Scaling & I/O** | Resolved a post-unlock `init.qcom.rc` bug (`sys.user.0.ce_available=true`) that permanently pinned all eight Cortex-A53 cores to 2.016 GHz and `read_ahead_kb` to 2048 KB. Restored 652 MHz idle scaling, tuned `schedutil` and eMMC queues (`read_ahead_kb=128`, `nr_requests=64`), adjusted `thermal-engine.conf` (`47°C` trip / `44°C` clear), and capped background `dex2oat` threads (`2`/`4`). |
| **Google Messages & Gemini** | Bundled the original, unmodified Google-signed `PrebuiltBugle.apk` in `/system/product/priv-app/PrebuiltBugle/` so Google Messages survives clean flashes with zero crashes. Added `PIXEL_2021` through `PIXEL_2025_EXPERIENCE` sysconfig features and `ro.opa.eligible_device=true` for Gemini. |
| **Google Wallpaper & Style** | Removed the conflicting duplicate AOSP `ThemePicker.apk` that caused `SecurityException` crashes on `RecentWallpapersProvider`, leaving Google Pixel Wallpaper & Style as the sole, crash-free customization app. |
| **Visual Polish** | Crafted a pure white (`#FFFFFF`) RLE24 Google "G" bootloader splash (`splash.img`), a matching 1080×2280 white Google "G" boot animation, circular Pixel icons, and a full-bleed Pixel Camera icon. |

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-specs.svg" alt="Architecture and Tree — Repository Structure and Device Specs" width="100%"/>
</p>

```text
pixelos-daisy-android-18/
├── index.html                        # Animated interactive showcase & download website
├── README.md                         # Project documentation, fixes & support information
├── INSTALL.md                        # Step-by-step Recovery, Fastboot & Magisk root guide
├── SECURITY_UPDATE.md                # Security patch notes
├── assets/
│   ├── hero-banner.svg               # Google-branded animated SVG hero banner
│   ├── sec-*.svg                     # Kinetic animated section header SVGs
│   ├── divider.svg                   # Animated gradient section divider
│   ├── highlights-cards.svg          # Colorful animated feature bento cards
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

- **Device:** Xiaomi Mi A2 Lite (`daisy` / `daisy_sprout`)
- **Platform:** Qualcomm Snapdragon 625 (MSM8953) with Adreno 506 GPU
- **Display:** 1080 × 2280 FHD+ (60 Hz)
- **Kernel & Partitions:** Linux 4.9, A/B seamless slots, `ext4` `/system` and `/vendor` (both verified clean via `e2fsck -fn`)
- **Flashing & Root:** Full Recovery (`adb sideload` via OrangeFox/TWRP), Fastboot scripts, and Magisk v31.1 rooting instructions are documented in [INSTALL.md](INSTALL.md).

<p align="center">
  <img src="assets/divider.svg" alt="" width="100%"/>
</p>

<p align="left">
  <img src="assets/sec-support.svg" alt="Community Support — Support Continued Development" width="100%"/>
</p>

### Behind the Build — Why Your Support Matters

Keeping a 2018 Snapdragon 625 phone running **Android 18** smoothly is not a weekend copy-paste job. This build took **seven consecutive days** of late-night debugging, binary tracing, and countless flashes — often skipping meals just to hunt down real framework, memory, thermal, and graphics bottlenecks so `daisy` could run cleanly without cutting corners.

Everything here is **100% free, open, and ad-free** for the entire community.

- **Try the ROM on your device first.** See how smooth Android 18 feels on your Xiaomi Mi A2 Lite.
- **Just visiting out of curiosity?** If seeing Android 18 alive and responsive on a Snapdragon 625 made you smile — or if this build gave your old phone a brand-new life — consider buying the developer a coffee or a meal.
- **What your contribution directly funds:** ongoing bug fixes, monthly Android security patches, deeper battery and thermal tuning, and keeping future Android releases alive for `daisy`.

Even a small tip goes a long way and genuinely motivates the next release.

<p align="center">
  <img src="assets/bkash-bangla-qr.jpg" alt="bKash Bangla QR - 01934169243" width="320"/>
</p>

<p align="center">
  <strong>bKash / Bangla QR (Send Money — Bangladesh):</strong> <code>01934169243</code><br/>
  Open <strong>bKash</strong> or any supported Bangladeshi banking app and scan the Bangla QR above.<br/>
  <em>Thank you for believing in independent development and keeping <code>daisy</code> alive.</em>
</p>

---

<p align="center">
  Maintained by <a href="https://github.com/HyperCoreLAB">HyperCoreLAB</a> · Xiaomi Mi A2 Lite (<code>daisy</code>)
</p>
