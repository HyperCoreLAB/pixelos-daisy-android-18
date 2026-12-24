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

### Release Notes (`v18.0-20261224-r5`) & Known Notes

- **New in `v18.0-20261224-r5`:**
  - **Rootless Full At a Glance Fix (`28.31 MiB` free on `/system`):**
    - Added the untouched, Google-signed `1.02 MiB` Android System Intelligence stub (`com.google.android.as`, `vc=2097238`, matching Google `v3` certificate) to `/system/product/priv-app/AndroidSystemIntelligence/`.
    - Applied a minimal, package-scoped `services.jar` `PermissionPolicy` patch (`classes2.dex`, DEX `039`, unsigned) granting all `34/34` allowlisted `signature|privileged` permissions (`READ_DEVICE_CONFIG`, `MANAGE_SMARTSPACE`, `WRITE_SECURE_SETTINGS`, etc.) for `com.google.android.as`, still strictly verified against Google's certificate and `privapp-permissions-google-p.xml`.
    - Added `config_defaultContentCaptureService` (`AiAiContentCaptureService`) to `PixelRecentsOverlay.apk` so AGSA and DeskClock `DataShare` card delivery works natively.
    - Enabled all `14` local ASI `Echo__smartspace_*` flags in `/system/bin/pixelos_daisy_init.sh` (Weather, Calendar/Upcoming, Tasks, Flashlight, Clock/Timer/Stopwatch, Bedtime, Bluetooth devices, Alerts, Delivery, Travel, Commute, Cross-device timers, Air Quality, Steps), added a synchronous cold-boot `content_capture` bind retry loop + one-shot Pixel Launcher refresh so Weather and At a Glance cards populate automatically after cold boot, set unset-only (`null` -> `1`) `smartspace_pref_*` defaults, and persisted runtime/Doze grants across ASI, AGSA, Weather, Clock, Calendar, Tasks, and Pixel Launcher (`0` crashes, `0` ANRs, `0` AVC denials).
  - **Clean Flash Note:** After a clean flash, update **Android System Intelligence** and **Gboard** from the Google Play Store so the `1.02 MiB` ASI stub upgrades to the full Play Store release (preserving `SYSTEM | UPDATED_SYSTEM_APP | PRIVILEGED`) and Gboard upgrades to `18.x` for Rambler + Material 3 Expressive.
  - **At a Glance Behavior Notes:** On Android 18, active **Timer & Stopwatch** cards appear in the native **Live Updates** status-bar pill and lockscreen card (`isLiveUpdate=true`). The At a Glance **High contrast background** toggle has minimal effect because window blurs are intentionally locked off (`disable_window_blurs=1`) for Adreno 506 60 Hz fluidity. Lockscreen At a Glance uses AOSP `SystemUI`.
- **How to Flash (`v18.0-20261224-r5`):**
  - **Clean Flash (Recovery):** Flash/boot `PixelOSRecovery_daisy.img` (or OrangeFox/TWRP) -> **Format Data FIRST** (mandatory — formatting after wipes the bundled camera) -> Flash/sideload `Google_PixelOS_Android18_daisy.zip` -> Reboot. Wait ~2 minutes after first unlock for the camera to finish installing automatically, then update **Android System Intelligence** and **Gboard** from Google Play.
  - **Update (from r3 / r4):** Flash `Google_PixelOS_Android18_daisy.zip` in recovery -> Reboot (no wipe needed).
  - **Fastboot:** Extract `Google_PixelOS_Android18_daisy.zip` and run `flash_fastboot.sh` (Linux/macOS) or `flash_fastboot.bat` (Windows).
  - **Optional Pixel Apps Add-on:** Download from the separate [`pixel-apps-addon`](https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/tag/pixel-apps-addon) release for extra Pixel apps (Pixel Weather, Recorder, Tips, Shots Studio) and a backup `MGC_8.9` APK if you formatted `/data` after flashing or used fastboot.
  - **Notes:** `boot.img` is already inside the ROM ZIP (extract `images/boot.img.00` if patching for KernelSU). Because `MGC_8.9` installs to `/data`, a few banking/KYC apps or browser forms that require a system camera may not open it directly.
- **Included from `v18.0-20261224-r4`:**
  - **Removed Legacy Lite Camera & Bundled BSG GCam `MGC_8.9`:** Removed `/system/product/app/PixelCamera` (`cameralite`) and bundled `MGC_8.9.097_A11_V25_snap.apk` inside the ROM ZIP with SHA-256-verified recovery staging, first-boot silent install, automatic `speed` ART compilation, and zero-byte cleanup (`0` AVC denials).
  - **20-Flag Permanent Official Gboard Hook (`/system/bin/pixelos_daisy_gboard.sh`):** Persists **Rambler** voice dictation, **Material 3 Expressive** rounded keys, **Scan Text (OCR)**, **Undo** chunk fusion/post-correction, extended clipboard history & quick direct paste, `super_insert`, and WebView grammar check on unmodified Google-signed Gboard (rooted or unrooted).
  - **Synchronous First-Boot `speed` ART Compile (`pixelos_daisy_init.sh`):** Compiles `Gboard`, `Gemini`, `Messages`, and `MGC_8.9` cleanly when `/data` has `>= 2 GB` free without redundant recompiles on subsequent boots.
- **Included from `v18.0-20261224-r3` & `r2`:**
  - **Permanent Official Gboard Rambler + Material 3 Expressive:** Update **Gboard** from the Google Play Store (built-in `8.6.10` → `18.x`) and select **Gboard Settings → Voice typing → Dictation type → Rambler** once if needed. Rambler supports Google's official languages (English, Arabic, Hindi & supported Indian languages, etc.; Bengali may require Standard dictation).
  - **Native App Drawer Monet Themed Icons:** Minimal 1-byte bytecode fix in `NexusLauncherRelease.apk` (`BubbleTextView.getIconCreationFlagsForInfo`, `0x233838: 1200 -> 1210`) enabling Monet themed icons directly inside Pixel Launcher's App Drawer (controlled cleanly by **Wallpaper & style → Themed icons**; apps without a `<monochrome>` layer stay full-color, with zero third-party launchers or Xposed required).
  - **Setup reminders for optional Pixel Apps Add-on:** Open **Pixel Weather** and **Home settings → At a Glance → Customize** once after install; use **cloud Gemini API** mode in Shots Studio; in BSG GCam `MGC_8.9`, disable aux depth camera ID `2` under **MGC Settings → Modules** (keep `0` rear + `1` front) and set **Execute finish on = Cpu** for front selfie & video.
- **Included from `v18.0-20261224`:** Full **At a Glance** + M3 Expressive Customize (`config_defaultSmartspaceService` + `pcc_sandbox` allowlist), App Drawer suggestions (`config_defaultAppPredictionService`), **Lock Screen Shortcuts** (`+ Add new` any-app picker), 16 official Pixel 11 Pro XL **Ebb and Flow** static wallpapers (`1080×2280` WebP), staggered 60 Hz SurfaceFlinger durations, and Adreno 506 `default_pwrlevel=3` (`510 MHz` burst, `216 MHz` true idle).
- **Unlock & Launcher Stability:** Fixed the Android 18 Beta 1 `scene_container` blank/dark screen when unlocking over an open app (`services.jar` `KeyguardController.convertTransitFlags` patch) and added automatic first-boot `speed` compilation + odex mapping for Pixel Launcher in `pixelos_daisy_init.sh` so launcher never stalls in interpreter mode.
- **Numbered Notification Badges & Pixel Launcher Signing:** Native Android 18 **Settings → Notifications → Notification badges** (`Number / Dot / None`) is enabled and defaults to `Number` (`notification_badging=2`) on clean install, with red `#FFD93025` badges (`PixelBadgeColorOverlay.apk`) and full unread message count summing (`Notification.number`). `NexusLauncherRelease` is re-signed so Play Store will not auto-update over the Beta 1 fingerprint-matched build.
- **Known Hardware Limits (Snapdragon 625 / MSM8953):**
  - Tensor G6 on-device AI apps (`AICore`, Gemini Nano, Gboard Writing Tools v2, Pixel Studio, Pixel Screenshots, Pixel Camera 11, and GCam 9.x builds requiring Vulkan/Hexagon) are hardware-locked and unsupported on Snapdragon 625 (3.5 GB usable RAM, no Vulkan). Use cloud **Gemini**, **Shots Studio** (cloud Gemini API mode), and bundled **BSG GCam `MGC_8.9`**.
  - **Background RAM Tip (3.5 GB devices):** Meta apps (`Facebook` and `Threads`) keep background video/MQTT services (`HeroKeepAliveService` / `InappFbnsService`) alive. Setting **Facebook** and **Threads** battery usage to **Restricted** in **Settings → Apps → Battery** frees ~250–350 MB of RAM and reduces scrolling stalls.
  - **Haptics:** `daisy` uses a legacy ERM on/off buzz motor (`capabilities=[ON_CALLBACK]`, zero amplitude/primitive composition support).
- **Video Encoding (`screenrecord`):** Hardware video **decoding** (`OMX.qcom.video.decoder.*` via Venus) is fully active for playback. Video **encoding** (such as `screenrecord`) uses software `c2.android.avc.encoder` because Android 18 filters legacy OMX surface encoders.
- **Vulkan & Flutter / bKash QR Camera:** Legacy 2018 `vulkan.msm8953.so` and `ro.hardware.vulkan=msm8953` are removed so Flutter apps (including bKash QR scanner) and all other apps run cleanly on native Adreno 506 OpenGL ES 3.2.
- **Unlimited Google Photos Storage:** `pixelos_experience.xml` declares `PIXEL_2026_EXPERIENCE` alongside `NEXUS_PRELOAD` to keep modern Pixel and Gemini features working cleanly. For original-quality unlimited Google Photos backup, use a Photos-only Zygisk/KernelSU spoof module (scoped strictly to `com.google.android.apps.photos`).
- **USSD / SIM Toolkit Dialogs:** USSD (`"USSD code running..."`) and SIM Toolkit / Class 0 flash dialogs use stock AOSP dark alert styling (`Theme.DeviceDefault.Dialog.Alert`).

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
