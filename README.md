# OrangeFox Recovery (`R12.0_1`) — Xiaomi Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Tree / Branch:** `fox_12.1` (`R12.0`, `vendor_boot` v4, Virtual A/B)  
**GitHub Actions Cloud Builder:** [`.github/workflows/build_orangefox.yml`](.github/workflows/build_orangefox.yml)

## Verified Release Downloads (`Enforcing` & `Permissive` — 2 Files Only)

Both `.img` files ship with all verified hardware/UI/FBEv2/`fastbootd` fixes (`5.15.123` modules + `Maintainer: PR (@Thetradergod)` splash):

| Mode | File | Kernel / Mode | Size | SHA-256 |
| --- | --- | --- | --- | --- |
| **Enforcing** | `OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-vendor_boot.img` | `5.15.123-android13-8` (`bootopt=64S3,32N2,64N2`) | 67,108,864 B | `4684f99711ea3d2d20c7b77e902ab19f365605d785ecb224f6c510ce8810e000` |
| **Permissive** | `OrangeFox-R12.0_1-Unofficial-zircon-Permissive-vendor_boot.img` | `5.15.123-android13-8` (`androidboot.selinux=permissive`) | 67,108,864 B | `5605469b58746dd14340ade4d3b978e1641fb3c880309136abb470efb8a51a19` |

*(Need a custom kernel module set for another port kernel? Use [`scripts/build_zircon_ofox_vb.py`](scripts/build_zircon_ofox_vb.py) locally.)*

## Permanent Device-Tree & CI Fixes Included
- **Upgraded `5.15.123` Modules + Torch/Haptic `.ko`s & AVB-Clean Fstab (`recovery/root/lib/modules/`, `prebuilt/dtb`):**
  - Bundles all `211` `.ko` modules + `modules.*` (`216` files) including `flashlight.ko`, `zircon_lm3644.ko`, `v4l2-fwnode.ko`, `v4l2-async.ko`, `mtk_bp_thl.ko`, and `haptic.ko`, removes stale `vendor/lib/modules/1.1/haptic.ko`, updates `275,426 B` DTB, and AVB-clean `first_stage_ramdisk/fstab.*`.
- **Permanent CI Post-Baker & Dual Output (`scripts/finalize_ofox_ci.py` + `.github/workflows/build_orangefox.yml`):**
  - Injects `Maintainer: PR (@Thetradergod)` onto both splash screens, adds `/system/bin/mkfs.f2fs -> /system/bin/make_f2fs`, enforces `/sys/class/thermal/thermal_zone47/temp`, verifies `flashlight.ko`/`zircon_lm3644.ko`/`haptic.ko` + `0` missing SELinux types, and emits ONLY the clean **Enforcing + Permissive** pair + `sha256sums.txt`.
- **KeyMint 2.0 & `keystore2` FBEv2:** `android.hidl.manager@1.2` VINTF manifest + dynamic `overrideprops.sh` + F2FS `/metadata` + `miteelog` disable for clean Format Data & PIN/Pattern decrypt.
- **LRA Haptics & `fastbootd` USB:** `awinic_haptic` `0640` guard against `custom_wave` deadlock, `vibratorfeature` HAL on `orangefox.postinit.status=1`, `ro.orangefox.fastbootd=1`, `ro.twrp.fastbootd=1`, `zircon.postinit.vibrator=1`, and `0x4EE0`/`0xD001` USB gadget transitions.

## Flash Commands (Bootloader)
```cmd
fastboot flash vendor_boot_a OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-vendor_boot.img
fastboot flash vendor_boot_b OrangeFox-R12.0_1-Unofficial-zircon-Enforcing-vendor_boot.img
fastboot reboot recovery
```
