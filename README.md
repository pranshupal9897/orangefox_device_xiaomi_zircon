# OrangeFox Recovery (`R12.0_1`) — Xiaomi Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Tree / Branch:** `fox_12.1` (`R12.0`, `vendor_boot` v4, Virtual A/B)  
**GitHub Actions Cloud Builder:** [`.github/workflows/build_orangefox.yml`](.github/workflows/build_orangefox.yml)

## Verified Release Downloads (`Enforcing` & `Permissive` — 2 Files Only)

Both `.img` files are built by GitHub Actions CI Run `#8` (`50850885142`, commit `7725c7a`) with all verified hardware/UI/FBEv2/`fastbootd` fixes AND the **Universal `HOS3 5.15.194` + `miev.ko` Multi-ROM Touch/Module Stack** (`Maintainer: PR (@Thetradergod)` splash):

| Mode | File | Kernel / Mode | Size | SHA-256 |
| --- | --- | --- | --- | --- |
| **Enforcing** | `OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-vendor_boot.img` | `Universal 5.15.94-5.15.194` (`bootopt=64S3,32N2,64N2`) | 67,108,864 B | `06ae0a2549ea186d6b47ecdf0f4f89466643433adc2fc74713e4f6a54ab5af62` |
| **Permissive** | `OrangeFox-R12.0_1-Unofficial-zircon-Permissive-vendor_boot.img` | `Universal 5.15.94-5.15.194` (`androidboot.selinux=permissive`) | 67,108,864 B | `527d949dcdd1fda7d92ae385110c0cf8324f02f4c1a1b547818807817ba8cf51` |

*(Need a custom kernel module set for another port kernel? Use [`scripts/build_zircon_ofox_vb.py`](scripts/build_zircon_ofox_vb.py) locally.)*

## Permanent Device-Tree & CI Fixes Included
- **Universal Multi-ROM Module Stack (`HOS3 5.15.194` + `miev.ko` + `275,488 B` DTB) & AVB-Clean Fstab (`recovery/root/lib/modules/`, `prebuilt/dtb`):**
  - Bundles `206` unified `5.15.194-android13-8` modules (**including `miev.ko`**, `mediatek-drm.ko`, `mtk_charger_framework.ko`, `xiaomi_touch.ko`, `goodix_core.ko`) plus `6` hardware-verified recovery modules (`flashlight.ko`, `zircon_lm3644.ko`, `v4l2-fwnode.ko`, `v4l2-async.ko`, `mtk_bp_thl.ko`, `haptic.ko`) = **`212` `.ko` modules** with **`275,488 B`** DTB (`BOARD_DTB_SIZE := 275488`), removes stale `vendor/lib/modules/1.1/haptic.ko`, and keeps AVB-clean `first_stage_ramdisk/fstab.*`.
  - Fixes **dead System OS touchscreen on HyperOS 3 / HyperOS 4 / ColorOS 16 / NothingOS v2** while preserving touchscreen across HyperOS 1 / HyperOS 2 / AOSP (`5.15.94`–`5.15.194` GKI KMI-compatible): `modules.load` (`181` lines) loads **`miev.ko`** in Stage 1 (`first_stage_init`) for `/vendor_dlkm/lib/modules/xiaomi_touch.ko` without preloading `xiaomi_touch.ko`/`goodix_core.ko` over System OS, while `modules.load.recovery` (`203` lines) loads the full touch + torch + haptics stack inside recovery.
- **Permanent CI Post-Baker & Dual Output (`scripts/finalize_ofox_ci.py` + `.github/workflows/build_orangefox.yml`):**
  - Injects `Maintainer: PR (@Thetradergod)` onto both splash screens, adds `/system/bin/mkfs.f2fs -> /system/bin/make_f2fs`, enforces `/sys/class/thermal/thermal_zone47/temp`, verifies `miev.ko`/`xiaomi_touch.ko`/`goodix_core.ko`/`flashlight.ko`/`zircon_lm3644.ko`/`haptic.ko`, Stage-1 vs recovery module separation, `modules.dep` chain, + `0` missing SELinux types, and emits ONLY the clean **Enforcing + Permissive** pair + `sha256sums.txt`.
- **KeyMint 2.0 & `keystore2` FBEv2:** `android.hidl.manager@1.2` VINTF manifest + dynamic `overrideprops.sh` + F2FS `/metadata` + `miteelog` disable for clean Format Data & PIN/Pattern decrypt.
- **LRA Haptics & `fastbootd` USB:** `awinic_haptic` `0640` guard against `custom_wave` deadlock, `vibratorfeature` HAL on `orangefox.postinit.status=1`, `ro.orangefox.fastbootd=1`, `ro.twrp.fastbootd=1`, `zircon.postinit.vibrator=1`, and `0x4EE0`/`0xD001` USB gadget transitions.

## Flash Commands (Bootloader)
```cmd
fastboot flash vendor_boot_a OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-vendor_boot.img
fastboot flash vendor_boot_b OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-vendor_boot.img
fastboot reboot recovery
```
