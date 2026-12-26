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
| **In-Call Audio & Kernel `__close_range`** | Patched Linux 4.9 `Image` (`__close_range` upper-bound clamp) eliminating 100% sys CPU stalls, and patched `/vendor/lib/hw/audio.primary.msm8953.so` (`voice_start_call` / `voice_stop_call`) to start/stop both `VoiceMMode1` (`pcm34`) and `VoiceMMode2` (`pcm35`). Verified working earpiece/speaker and microphone on live calls. |
| **Display, GPU & Zero Dark Flicker** | Confirmed native Adreno 506 OpenGL ES 3.2 (`skiagl`, `ro.hwui.use_vulkan=false`), reverted SurfaceFlinger layer caching to eliminate 60 Hz `mdss_fb_atomic_commit_ioctl` (`ret:-22`) dark display flicker (**0.00%** Chrome scroll jank, **5.8%** SurfaceFlinger CPU), persisted `wm disable-blur 1` (`Blur enabled: false`), tuned staggered 60 Hz SurfaceFlinger durations (`late.sf=10.5ms`, `late.app=16.6ms`, `early/earlyGl.sf=13.5ms`), and set Adreno 506 `default_pwrlevel=3` (`510 MHz` burst, `216 MHz` true idle). |
| **Memory, PSI LMKD & Responsiveness** | Configured **2.5 GB LZ4 ZRAM**, tuned VM & PSI LMKD (`vm.swappiness=60`, `min_free_kbytes=16384`, `vfs_cache_pressure=80`, `psi_partial_stall_ms=150`, `psi_complete_stall_ms=700`, `swap_free_low_percentage=10`, `thrashing_limit=100`, `max_cached_processes=16`) — verified **5/5 apps kept alive with 0 LMKD kills**, `0` page-alloc/swap-write errors, and **10/10 loaded wakes in 90–215 ms** — disabled unsupported `ro.dalvik.vm.enable_uffd_gc` on kernel 4.9, tuned `schedutil` wake/boost & eMMC `noop` queues (`302 MB/s`), and enabled heads-up notifications. |
| **Venus Hardware Video Decoding** | Fixed Linux 4.9 `CONFIG_CMA_AREAS=8` overflow by patching `venus_region@0` in `boot.img` DTB to `removed-dma-pool` at `0x8f000000` (8 MiB, zero `/proc/iomem` overlap), and patched deprecated `0x2000` usage bit (`0x2900 -> 0x0900`) in 64-bit and 32-bit `libstagefright.so`. All `OMX.qcom.video.decoder.*` codecs (`avc`, `hevc`, `vp9`, `vp8`) render directly via HWC `DEVICE` overlay with `GRALLOC2_INVALID_BITS=0`. |
| **Pixel 11 Pro XL Experience, Native App Drawer Themed Icons, At a Glance & Unlock Fix** | Integrated official Android 18 Beta 1 `kodiak` `NexusLauncherRelease.apk` (fingerprint-matched to Beta 1 `Settings.apk`) with `PixelRecentsOverlay.apk` (`Quickstep` Recents + `AiAiSearchUiService` + `AiAiSmartspaceService` + `AiAiPredictionService`), `pcc_sandbox` allowlist for `com.google.android.as` (fixing At a Glance + M3 Expressive Customize), **native App Drawer Monet themed icons** (`BubbleTextView.getIconCreationFlagsForInfo` 1-byte DEX fix, `0x233838: 1200 -> 1210`, controlled by **Wallpaper & style → Themed icons**), `PixelLockscreenShortcutsOverlay.apk` (unlocking Lock Screen Shortcuts + `+ Add new` any-app picker), 16 official Pixel 11 Pro XL `Ebb and Flow` wallpapers (`PixelWallpapers2026.apk`, downscaled to `1080×2280` WebP), first-boot `speed` ART compile + odex map in `pixelos_daisy_init.sh`, `PixelBadgeColorOverlay.apk` (`#FFD93025` red pill + unread message count summing, default `Number` on clean install), and patched `services.jar` (`KeyguardController.convertTransitFlags`, clearing `0x100`) to fix the Beta 1 `scene_container` blank/dark screen on app unlock (`STUCK_ALPHA0=0`). |
| **bKash QR & Flutter Camera Preview** | Removed legacy 2018 Adreno 506 `vulkan.msm8953.so` and `ro.hardware.vulkan=msm8953` so Flutter Impeller uses native Adreno 506 OpenGL ES 3.2 instead of failing `AHardwareBuffer` Vulkan external texture import. Verified live camera preview and QR scanning in **bKash**, plus `cameralite`, WhatsApp, Messenger, and Instagram. |
| **Universal Error-1-Free Recovery ZIP** | Built a static `aarch64` `update-binary` + bundled `busybox` installer (`installer/installer.sh`) with 512 MiB chunked images (fixing 32-bit `sh` `-1536 MiB` overflow and >2 GiB ZIP limits), direct active-slot flashing, eMMC SHA-256 readback verification, dirty-flash `/metadata/aconfig` cache cleanup, and whole-file OTA CMS signing matching `PixelOSRecovery_daisy.img`. |
| **Chrome & Chromium Browsers** | Redirected `NativeOnlySandboxedProcessService*` to `SandboxedProcessService*` inside `services.jar` (`ComputerEngine` and `ActiveServices`) alongside `IsolatedUidRange` and `ProcessList.createProcessGroup` guards for Linux 4.9. Chrome spawns `com.android.chrome_zygote` and `sandboxed_process0` cleanly without crashes. |
| **Google Messages, Wallpaper & Visual Polish** | Bundled unmodified Google-signed `PrebuiltBugle.apk`, removed conflicting AOSP `ThemePicker.apk`, added `PIXEL_2026_EXPERIENCE` + `ro.opa.eligible_device=true` for Gemini, and crafted pure white (`#FFFFFF`) Google "G" `splash.img` and 1080×2280 boot animation. |

### Release Summary (`v18.0-20261226-r27`)

- **Upgraded Native System Update (True Background Downloads, HTTP Resume & Direct Recovery Install):**
  - Rebuilt `PixelSystemUpdater.apk` (`v1827`) with a `dataSync` background `ForegroundService` featuring live progress notifications, **HTTP Range resume** across Wi-Fi and mobile data, persisted 6-hour background update checks, and automatic post-update `/cache` cleanup.
  - Fixed automatic recovery installation by writing directly to `/cache/system_update.zip` (on the 51 GB `/data/cache` partition) and invoking `IRecoverySystem.rebootRecoveryWithCommand()` + `/cache/recovery/command`, bypassing missing `/system/bin/uncrypt` on Android 18 GSI.
  - Stamped `ro.pixelos.build.version=18.0-20261226-r27` across `system`, `product`, and `vendor` so devices accurately report up-to-date status immediately after updating.
- **Official Google-Signed Gboard `18.8.4` + Permanent Clear-Storage-Proof Rambler:**
  - Replaced legacy Gboard with unmodified Google-signed **Gboard `18.8.4.1022711984-release-arm64-v8a`** split cluster in `/system/product/app/LatinImeGoogle/`.
  - Added two SELinux-clean resident init services (`pixelos_daisy_gboard` + event-driven `pixelos_daisy_gboard_reloader`) that automatically restore all 36 Rambler + Material 3 Expressive flags, DE voice preferences, and `RECORD_AUDIO` permission even after **App Info -> Clear storage**.
- **True Lowest Brightness (`1/255`) & Zero-Dead-Zone Smooth Brightness Slider:**
  - Patched `/vendor/bin/hw/android.hardware.light-service.xiaomi_msm8953` to lower its hardcoded minimum backlight clamp from `12/255` down to **`1/255`**, unlocking the panel's 11 dimmest hardware steps and removing the lower ~35% slider dead zone while preserving auto-brightness and clean screen-off (`0`).
- **Instant Power-Button Gemini, Zero Display Flicker & Silky Recents / App Switching:**
  - Patched `/vendor/etc/init/hw/init.qcom.rc` (`vendor.post_boot.parsed=1`) so Adreno 506 GPU (`320 MHz` floor / `400 MHz` default / `725 MHz` peak, `idle_timer=250`), Snapdragon 625 `schedutil` (`2.016 GHz` hispeed, `0.5 ms` ramp), `input_boost_ms=300` (`1.80 GHz` across all 8 cores), LPDDR3 `gpubw`/`cpubw` floor (`2124`), and eMMC `read_ahead_kb=256` / `nr_requests=256` persist after boot.
  - Pre-warmed Gemini (`Velvet:interactor` + `Velvet:search`) on boot: power-button hold (`FloatyActivity`) initializes in **~171 ms** with **0 Davey! stalls** (warm launch **69 ms**).
  - Optimized Recents card GPU bandwidth by **58%** (`config_highResTaskSnapshotScale=0.65`, `config_lowResTaskSnapshotScale=0.30` in `PixelRecentsOverlay.apk`) alongside working **Recents -> Select** (`AiAiContentSuggestionsService`), expanded HWUI Skia caches (`texture=72`, `layer=48`, `path=32`), and flicker-free SurfaceFlinger pipelining (**4 HWC / 10 GPU missed frames**, down from 617 / 182).
- **Updated 2026 Gradient Google Boot Splash & Pixel Launcher UI Polish:**
  - Refined pure-white Qualcomm bootloader `splash.img` and boot animation with the 1:1 `220x220` 2026 Gradient "G" logo and compact `180x6` px progress pill bar.
  - Restored clean Pixel Launcher (preserving App Drawer Monet themed icons and removing non-functional Double-tap-to-sleep settings hook).

### How to Flash (`v18.0-20261226-r27`)

- **Recovery / ADB Sideload:**
  1. Boot into `PixelOSRecovery_daisy.img` (or OrangeFox / TWRP). For a clean install from another ROM, select **Format Data** first.
  2. Flash or sideload `Google_PixelOS_Android18_daisy.zip` (`adb sideload Google_PixelOS_Android18_daisy.zip`).
  3. **Important A/B Recovery Note:** After `adb sideload` reaches 100%, the device automatically reboots back into recovery so the updated slot settles cleanly — this is normal. Simply tap **Reboot system now** to boot into Android 18.
  4. Sign in to Google Play Store and install or update **Google Chrome**, **Files by Google**, and **Android System Intelligence** as needed.
- **Fastboot:** Extract `Google_PixelOS_Android18_daisy.zip` and run `flash_fastboot.sh` (Linux/macOS) or `flash_fastboot.bat` (Windows).
- **SHA-256 (`Google_PixelOS_Android18_daisy.zip`):** `cdfd205137962a4519c086eb3b679cc4dd9e0d425a943c022d55ac1966f4d5e4`
- **Optional Root:** The ROM is never rooted by default. `Magisk-v31.1.apk` is provided in the release assets as an optional manual install.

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
├── installer/
│   ├── update-binary.c               # Static aarch64 recovery launcher source
│   ├── update-binary                 # Compiled static aarch64 recovery launcher
│   ├── installer.sh                  # Chunked A/B active-slot flasher with SHA-256 readback
│   └── busybox                       # Bundled static BusyBox (64-bit ash arithmetic)
├── recovery/
│   └── PixelOSRecovery_daisy.img     # PixelOS Recovery image for daisy (25 MB)
├── root/
│   └── Magisk-v31.1.apk              # Tested & verified Magisk APK for optional rooting
├── scripts/
│   ├── build_pixelos_images.sh       # ext4 system & vendor image build pipeline
│   ├── package_rom.sh                # Chunked flashable ZIP packager & signer
│   ├── sign_ota_zip.py               # Whole-file Android OTA CMS ZIP signer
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
