# Google PixelOS Android 18 for Xiaomi Mi A2 Lite (`daisy`)

<p align="center">
  <img src="https://img.shields.io/badge/Android-18%20(SDK%2037)-34A853?style=for-the-badge&logo=android&logoColor=white" alt="Android 18"/>
  <img src="https://img.shields.io/badge/Device-Xiaomi%20Mi%20A2%20Lite%20(daisy)-4285F4?style=for-the-badge&logo=xiaomi&logoColor=white" alt="daisy"/>
  <img src="https://img.shields.io/badge/SoC-Snapdragon%20625%20(MSM8953)-EA4335?style=for-the-badge&logo=qualcomm&logoColor=white" alt="MSM8953"/>
  <img src="https://img.shields.io/badge/Kernel-Linux%204.9-FBBC04?style=for-the-badge&logo=linux&logoColor=black" alt="Kernel 4.9"/>
  <img src="https://img.shields.io/badge/Status-Stable%20Release-0F9D58?style=for-the-badge" alt="Stable"/>
</p>

> **Google PixelOS Android 18 for daisy** brings the authentic Google Pixel experience on Android 18 to the Xiaomi Mi A2 Lite (`daisy` / MSM8953 / Adreno 506 / 1080×2280) with hardware MDP 60 FPS composition, full Chrome / Chromium compatibility on kernel 4.9, 2.0 GB LZ4 ZRAM multitasking, white Google Pixel splash & boot animation, and zero-crash Google Wallpaper & Style.

> **Tip after first boot:** Install **Google Chrome** and **Files by Google** from the Google Play Store (Chrome & Chromium browsers work 100% out of the box).

🌐 **Live Website:** Open [index.html](index.html) (or GitHub Pages) for the interactive animated showcase & download portal.  
📖 **Installation Guide:** See [INSTALL.md](INSTALL.md) for complete Recovery & Fastboot flashing instructions.  
📦 **Downloads:** Grab the latest ROM ZIP & Recovery image from [GitHub Releases](https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest).

---

## ✨ Key Highlights & Engineering Fixes

| Area | Improvement |
| :--- | :--- |
| **Chrome & Chromium Browsers** | Redirected `NativeOnlySandboxedProcessService*` → `SandboxedProcessService*` in `services.jar` (`ComputerEngine` + `ActiveServices`) with `IsolatedUidRange` null guard & `createProcessGroup` kernel 4.9 compatibility — Chrome & all Chromium browsers render live web pages with `com.android.chrome_zygote` + `sandboxed_process0`. |
| **60 FPS Hardware MDP Composition** | Enabled `persist.hwc.mdpcomp.enable=true` and `persist.sys.sf.color_saturation=1.0` across `system`, `product`, and `vendor`, restoring `usesClientComposition=false` (`DEVICE` hardware overlays) for buttery-smooth scrolling and Quick Settings pull-down. |
| **Zero-Flicker Popups & Smooth UI** | Configured `debug.sf.disable_client_composition_cache=1`, `debug.sf.enable_layer_caching=0`, `debug.sf.enable_gl_backpressure=0`, `debug.sf.disable_backpressure=1`, and `persist.sys.sf.disable_blurs=1` for Adreno 506. |
| **2.0 GB ZRAM & ART Speed** | 2.0 GB LZ4 ZRAM (`zramsize=2147483648`, `page-cluster=0`), `ro.lmk.use_psi=false` + `ro.lmk.use_minfree_levels=true`, and AOT `speed` / `speed-profile` compilation for `SystemUI`, `Launcher3`, `Settings`, `SoundPicker`, and Google apps. |
| **Google Wallpaper & Style** | Removed duplicate AOSP `ThemePicker.apk` causing `SecurityException` on `RecentWallpapersProvider`; Google Pixel Wallpaper & Style (`com.google.android.apps.wallpaper`) works cleanly with zero crashes. |
| **Authentic Pixel Look** | Pure `#FFFFFF` white RLE24 Google "G" `splash.img`, crisp `1080x2280` white Google "G" + 4-color loading bar `bootanimation.zip`, circular Pixel icon shape, full-bleed Pixel Camera icon, and Google Messages + Google Photos. |
| **Verified Filesystem Integrity** | Both `system.img` and `vendor.img` verified with `e2fsck -fn` (0 errors) and bundled with streaming SHA-256 readback verification in `update-binary`. |

---

## 📁 Repository Tree

```text
pixelos-daisy-android-18/
├── index.html                        # Colorful animated PixelOS showcase & download website
├── README.md                         # Project overview, changelog & tree
├── INSTALL.md                        # Complete Recovery & Fastboot installation guideline
├── SECURITY_UPDATE.md                # Security patch notes
├── recovery/
│   └── PixelOSRecovery_daisy.img     # Custom PixelOS Recovery image for daisy (25 MB)
├── root/
│   └── Magisk-v31.1.apk              # Verified Magisk APK for optional rooting (36 MB)
├── scripts/
│   ├── build_pixelos_images.sh       # System & vendor ext4 image build pipeline
│   └── update_security_patch.sh      # Security patch level updater
├── release/
│   ├── Google_PixelOS_Android18_daisy.zip.sha256  # SHA-256 checksum for final ROM ZIP
│   ├── flash_fastboot.sh             # Linux/macOS fastboot flasher
│   └── README_ROOT_MAGISK_APATCH.txt # Optional root notes
└── ota-pipeline/                     # OTA metadata & pipeline scripts
```

---

## 📱 Device Specifications

- **Device:** Xiaomi Mi A2 Lite (`daisy` / `daisy_sprout`)
- **SoC:** Qualcomm Snapdragon 625 (MSM8953)
- **GPU:** Adreno 506 (`skiagl` + Hardware MDP `DEVICE` composition)
- **Display:** 1080 × 2280 (FHD+, 60 Hz)
- **Kernel:** Linux 4.9 (ext4 `/system` & `/vendor`, A/B seamless slots)

---

## 🛠️ Maintainer & Credits

- **Maintainer:** [HyperCoreLAB](https://github.com/HyperCoreLAB)
- **Base:** Google Android 18 / PixelOS for `daisy`
