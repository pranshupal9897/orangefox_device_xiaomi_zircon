# OrangeFox Recovery Device Tree — Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Branch / Manifest:** OrangeFox `R12.0` (`fox_12.1`, `vendor_boot` v4, Virtual A/B)  
**GitHub Actions Cloud Builder:** `.github/workflows/build_orangefox.yml`

## Key Specs & Verified Bring-Up Fixes
- **OrangeFox R12.0 Compliance:** Migrated away from obsolete `FOX_VERSION` to `FOX_MAINTAINER_PATCH_VERSION := 1` (`R12.0_1`), `FOX_BUILD_TYPE := Unofficial`, and `FOX_VENDOR_BOOT_RECOVERY := 1` with verified Make macro quoting (`OF_FL_PATH1`, `OF_FL_PATH2`, `OF_QUICK_BACKUP_LIST`, `TARGET_USE_CUSTOM_LUN_FILE_PATH`).
- **Display & Backlight:** `1220x2712 @ 120 Hz` (`OF_SCREEN_H=2712`, `OF_STATUS_H=106`, `OF_HIDE_NOTCH=1`, `OF_STATUS_INDENT_LEFT/RIGHT=48`, `TW_MAX_BRIGHTNESS=16383`, `TW_DEFAULT_BRIGHTNESS=8000` updated on `b6543ad`).
- **Exact `vendor_boot` v4 Geometry:** Verified from stock `zircon` `vendor_boot.img` (`67,108,864 B` partition, `dtb=275,488 B`, `page_sz=4096`, `kernel=0x40000000`, `ramdisk=0x66f00000`, `dtb=0x47c80000`, `lz4_legacy`).
- **Clean Default Cmdline:** `bootopt=64S3,32N2,64N2` (no `androidboot.selinux=permissive` — keeps stock/Enforcing ROMs Enforcing).
- **Exact Super Size:** `9,126,805,504` (`OF_DYNAMIC_FULL_SIZE=9122611200`).
- **Fixed `/metadata` fstab:** `/metadata` uses `f2fs` (matching real `zircon` HyperOS / MYUI / InfinityX partitioning).
- **Fixed `tee-supplicant.rc` (`MITEE` TEE / KeyMint):** Runs as `user system` / `group system` (preserving `/dev/teepriv0` `0660 system:system` access with `CAP_SYS_RAWIO`) in `on post-fs` after mounting `/persist` and symlinking `/mnt/vendor/persist -> /persist`.
- **Fixed `init.recovery.mt6886.rc`:** Cleaned `overrideprops` & `vendor.health-default`, moved `bootdevice` symlink & `mtk_plpath_utils` into `on post-fs`, added `awinic_haptic` sysfs permissions for both `0-005a` and `1-005a`, and set `zircon_torch0`/`zircon_torch1` brightness permissions on `twrp.modules.loaded=true`.
- **Extras:** `fastbootd`, `lptools`/`lpdump`/`dmctl`, `magiskboot`, `FUSE exFAT/NTFS`, `IST-5:30` default timezone, `en` default language.

## Important Custom-Kernel Note (Single Unified `vendor_boot` Ramdisk)
On `zircon` (`mt6886`), `vendor_boot.img` uses a single `type=1` (`platform`) ramdisk that supplies **both** Recovery and the OS boot kernel modules/fstab/DTB/cmdline:
- If you run a **custom kernel / ROM** (for example `MYUI8 v6.0` on `5.15.94-nebula` with `androidboot.selinux=permissive` and `275,436 B` DTB, where `flashlight.ko` + `zircon_lm3644.ko` come from `vendor_dlkm`), match `lib/modules/*.ko`, `first_stage_ramdisk/`, `dtb`, and `cmdline` to that ROM's kernel (`modversions`) rather than flashing mismatched `5.15.104` `.ko` modules blindly.
- Live-verified on `MYUI8 v6.0` (`5.15.94-nebula` merged build): Touch (`goodix_ts`), haptics (`aw86927`), TEE (`tee-supplicant` + `keymint-mitee` + `miteelog`), flashlight sysfs (`zircon_torch0/1`), MTP, storage, and normal Android OS boot (`sys.boot_completed=1`, Wi-Fi `ok`) all confirmed working.

## Cloud Build (GitHub Actions)
1. Open **Actions -> Build OrangeFox Recovery (zircon) -> Run workflow**.
2. Keep `fox_branch: 12.1` (syncs latest OrangeFox `R12.0` codebase) and `build_tag: R12.0`.
3. Download artifact `OrangeFox-R12.0-zircon-vendor_boot` containing the verified `vendor_boot.img`, installer zip, and logs.

## Flashing (Bootloader Mode)
Always back up your current working `vendor_boot.img` first!
```bash
fastboot flash vendor_boot OrangeFox-R12.0-zircon-*-vendor_boot.img
fastboot reboot recovery
```
> **Note:** On `mt6886` (`zircon`), do **NOT** use `fastboot boot`; flash `vendor_boot` directly.

## Credits
Maintained, debugged, and configured for OrangeFox `R12.0` (`fox_12.1`) on `zircon` by **PR (`@Thetradergod`)**, incorporating open-source Apache 2.0 / GPL `mt6886` TWRP bring-up components (`bootctrl`, `init_zircon`, `mtk_plpath_utils`, vendor recovery HALs).
