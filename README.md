# OrangeFox Recovery (`R12.0_2`) — Xiaomi Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Tree / Branch:** `fox_12.1` (`R12.0_2`, `vendor_boot` v4, Virtual A/B)  
**GoFile Mirror:** https://gofile.io/d/iXOQogv9  
**GitHub Actions Cloud Builder:** [`.github/workflows/build_orangefox.yml`](.github/workflows/build_orangefox.yml)

## Verified `R12.0_2` Release Downloads (`vendor_boot` v4, `67,108,864 B` / `64 MiB` each)

All four `.img` files include the verified `275,488 B` `mt6886.dtb` (`4291e450`), `fstab.mt6886`, `/sys/class/thermal/thermal_zone47/temp`, `/system/bin/mkfs.f2fs`, and `Maintainer: PR (@Thetradergod)` splash:

| Variant | File | Kernel Modules (`vermagic`) | SHA-256 |
| --- | --- | --- | --- |
| **Universal HOS3 (Enforcing)** | `OrangeFox-R12.0_2-Unofficial-zircon-Universal-HOS3-Enforcing-vendor_boot.img` | `5.15.194` (`HOS3` / Stock / HyperOS Ports) | `bd07df4aa030214a49234975355a366720ddf2c8206f00e975a6b0c81835e240` |
| **Universal HOS3 (Permissive)** | `OrangeFox-R12.0_2-Unofficial-zircon-Universal-HOS3-Permissive-vendor_boot.img` | `5.15.194` (`androidboot.selinux=permissive`) | `24df6b968daa9a962149271ba27c952a1df8dc8c3d7b7d34c5ad048c2426ea9c` |
| **AOSP 5.15 (Enforcing)** | `OrangeFox-R12.0_2-Unofficial-zircon-AOSP-5.15-Enforcing-vendor_boot.img` | `5.15.227-android13-8-g65630bb6f73e` | `6d4fdce97106e5b132ebdd8ea1b9b53402e37b10d24d327ad9a7ec6d2d5fce7e` |
| **AOSP 5.15 (Permissive)** | `OrangeFox-R12.0_2-Unofficial-zircon-AOSP-5.15-Permissive-vendor_boot.img` | `5.15.227-android13-8` (`permissive`) | `8161787de24f1359981559f921e9a68b7a0e3a6bf957b3f877b59b3219ab6a91` |

*(Need a custom kernel module set for another port kernel? Use [`scripts/build_zircon_ofox_vb.py`](scripts/build_zircon_ofox_vb.py) locally.)*

## Permanent `R12.0_2` + Device-Tree Fixes Included
- **`overrideprops.sh` Android 16/17 Prop Detection (`recovery/root/system/bin/overrideprops.sh`):**
  - Expanded property lookup across `/system/build.prop`, `/system/etc/build.prop`, `/build.prop`, `/system/system_ext/etc/build.prop`, `/my_manifest/build.prop`, and `/my_product/build.prop`, falling back to `ro.build.version.release_or_codename` (`16`/`17` AOSP builds without `ro.build.version.release`), plus `/vendor/build.prop` and `/vendor/etc/build.prop` with safe `umount -l` lazy unmount fallback.
- **Full Torch & Sensor Module Dependencies (`scripts/build_zircon_ofox_vb.py`):**
  - Preserves and overlays `v4l2-fwnode.ko`, `v4l2-async.ko`, `v4l2-flash-led-class.ko`, `mtk_bp_thl.ko`, `flashlight.ko`, `lm3644.ko`, `zircon_lm3644.ko`, `haptic.ko`, `awinic_haptic.ko`, and `haptic_hv.ko` alongside matching kernel `vermagic`.
- **Universal Multi-ROM Module Stack (`HOS3 5.15.194` & `AOSP 5.15.227` + `miev.ko` + `275,488 B` DTB) & AVB-Clean Fstab (`recovery/root/lib/modules/`, `prebuilt/dtb`):**
  - Keeps Stage-1 `modules.load` minimal (`miev.ko` + core boot modules without preloading `xiaomi_touch.ko`/`goodix_core.ko` over System OS) while `modules.load.recovery` loads the full touch + torch + haptics stack inside recovery.
  - Note: For `zircon` (Virtual A/B single-ramdisk `vendor_boot`), always flash the verified `.img` directly (`fastboot flash vendor_boot`) rather than legacy zip installers.
- **KeyMint 2.0 & `keystore2` FBEv2, Haptics, `fastbootd` USB:**
  - `android.hidl.manager@1.2` VINTF manifest, F2FS `/metadata`, `miteelog` disable, `awinic_haptic` `0640` guard, `vibratorfeature` HAL, `ro.orangefox.fastbootd=1`, `0x4EE0`/`0xD001` USB gadget transitions.
  - Upstream build note: On `fox_12.1` trees where `OUT` is relative, normalize relative `outDir` via `getBuildAbsDir(ctx) + outDir` in `bootable/recovery/gui/libguitwrp_defaults.go` lines 44 & 176.

## Flash Commands (Bootloader — Choose Matching Variant)
```cmd
:: For AOSP ROMs (RR / RisingOS / Lunaris / AxionOS / crDroid / Infinity-X / Evolution-X):
fastboot flash vendor_boot_a OrangeFox-R12.0_2-Unofficial-zircon-AOSP-5.15-Enforcing-vendor_boot.img
fastboot flash vendor_boot_b OrangeFox-R12.0_2-Unofficial-zircon-AOSP-5.15-Enforcing-vendor_boot.img
fastboot reboot recovery

:: For HyperOS / ColorOS / Stock 5.15.194 ROMs:
fastboot flash vendor_boot_a OrangeFox-R12.0_2-Unofficial-zircon-Universal-HOS3-Enforcing-vendor_boot.img
fastboot flash vendor_boot_b OrangeFox-R12.0_2-Unofficial-zircon-Universal-HOS3-Enforcing-vendor_boot.img
fastboot reboot recovery
```
