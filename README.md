# OrangeFox Recovery (`R12.0_1`) — Xiaomi Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Tree / Branch:** `fox_12.1` (`R12.0`, `vendor_boot` v4, Virtual A/B)  
**GitHub Actions Cloud Builder:** [`.github/workflows/build_orangefox.yml`](.github/workflows/build_orangefox.yml)

## Verified Release Variants (`Enforcing` & `Permissive`)

Pick the `.img` matching your ROM's kernel & SELinux policy (`boot.img` remains untouched from your ROM):

| Mode | File | Target ROM / Kernel | Size | SHA-256 |
| --- | --- | --- | --- | --- |
| **Enforcing** | `OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-HyperOS1_5.15.123-vendor_boot.img` | **HyperOS 1.0** (`5.15.123-android13-8`) | 67,108,864 B | `3868b78276ad8409e46cdacfb41a4c220a537611589d2a33af9045cf44bcfe4e` |
| **Enforcing** | `OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-Stock_5.15.180-vendor_boot.img` | **Stock HyperOS 2 / 3** (`5.15.180-android13-8`) | 67,108,864 B | `88242ba54f4408c5cd9c7c5fbe9706e9f19dec16a06bd5dd22f4fb23b08ae3e2` |
| **Enforcing** | `OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-AOSP_5.15.194-vendor_boot.img` | **AOSP / InfinityX** (`5.15.194-android13-8`, Enforcing) | 67,108,864 B | `412ae84f2a1a6e1ee70a11fe49656fa90953525c4c21474f096bfdb542b71149` |
| **Permissive** | `OrangeFox-R12.0_1-Unofficial-zircon-Permissive-ColorOS_5.15.194-vendor_boot.img` | **ColorOS 16.x Port** (`5.15.194-android13-8`, Permissive) | 67,108,864 B | `c1535b50814f5ebe477af92cdda0718469b1a63520022ca11c6f9c5cf1f1ce2e` |
| **Permissive** | `OrangeFox-R12.0_1-Unofficial-zircon-Permissive-MYUI8_Nebula_5.15.94-vendor_boot.img` | **MYUI 8 / Nebula Kernel** (`5.15.94-nebula`, Permissive) | 67,108,864 B | `78c7cb1a7e09a02d2a533bf5100818718fb991da43acfcfbbb110707499e6e14` |

## Hardware-Verified Fixes Included
- **Permanent CI Post-Baker (`scripts/finalize_ofox_ci.py`):** Automatically injects `Maintainer: PR (@Thetradergod)` onto both default and SED splash screens, verifies `/system/bin/mkfs.f2fs -> /system/bin/make_f2fs`, enforces `/sys/class/thermal/thermal_zone47/temp`, sets `.rc`/`.sh` permissions, and verifies **0** missing SELinux types.
- **KeyMint 2.0 & `keystore2` FBEv2:** `android.hidl.manager@1.2` VINTF manifest + dynamic `overrideprops.sh` (`system`, `vendor`, `my_manifest`, `my_product`) + F2FS `/metadata` + `miteelog` fix for clean Format Data & PIN/Pattern decrypt.
- **LRA Haptics & `fastbootd` USB:** `awinic_haptic` `0640` guard against `custom_wave` deadlock, `vibratorfeature` HAL in recovery & `fastbootd`, non-clashing `0x4EE0`/`0xD001`/`0xFF48` USB gadget transitions.
- **Multi-ROM Repacker (`scripts/build_zircon_ofox_vb.py`):** Combines verified userspace ramdisk with matching ROM `.ko` modules (`v4l2-fwnode`, `flashlight`, `zircon_lm3644`, `haptic`), `dtb`, and `first_stage_ramdisk`.

## Flash Commands (Bootloader)
```cmd
fastboot flash vendor_boot_a <matching-image>.img
fastboot flash vendor_boot_b <matching-image>.img
fastboot reboot recovery
```
