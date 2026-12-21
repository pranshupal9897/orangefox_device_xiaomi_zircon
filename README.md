# OrangeFox Recovery Device Tree — Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Branch / Manifest:** OrangeFox `R12.0` (`fox_12.1`, `vendor_boot` v4, Virtual A/B)  
**GitHub Actions Cloud Builder:** `.github/workflows/build_orangefox.yml`

## Key Specs & Verified Bring-Up Fixes
- **OrangeFox R12.0 Compliance:** Migrated away from obsolete `FOX_VERSION` to `FOX_MAINTAINER_PATCH_VERSION := 1` (`R12.0_1`), `FOX_BUILD_TYPE := Unofficial`, and `FOX_VENDOR_BOOT_RECOVERY := 1` with verified Make macro quoting (`OF_FL_PATH1`, `OF_FL_PATH2`, `OF_QUICK_BACKUP_LIST`, `TARGET_USE_CUSTOM_LUN_FILE_PATH`). Standard output name: `OrangeFox-R12.0_1-Unofficial-zircon-vendor_boot.img` & `OrangeFox-R12.0_1-Unofficial-zircon.zip`.
- **Display & Backlight:** `1220x2712 @ 120 Hz` (`OF_SCREEN_H=2712`, `OF_STATUS_H=106`, `OF_HIDE_NOTCH=1`, `OF_STATUS_INDENT_LEFT/RIGHT=48`, `TW_MAX_BRIGHTNESS=16383`, `TW_DEFAULT_BRIGHTNESS=8000`).
- **Exact `vendor_boot` v4 Geometry:** Verified from stock `zircon` `vendor_boot.img` (`67,108,864 B` partition, `dtb=275,488 B`, `page_sz=4096`, `kernel=0x40000000`, `ramdisk=0x66f00000`, `dtb=0x47c80000`, `lz4_legacy`).
- **Clean Default Cmdline:** `bootopt=64S3,32N2,64N2` (no `androidboot.selinux=permissive` — keeps stock/AOSP/HyperOS ROMs SELinux Enforcing).
- **Exact Super Size:** `9,126,805,504` (`OF_DYNAMIC_FULL_SIZE=9122611200`).
- **Fixed `/metadata` & USB-OTG Fstab (`twrp.flags` & `recovery.fstab`):**
  - `/metadata` changed to `f2fs` (matching real `zircon` HyperOS / AOSP / Custom ROM partitioning).
  - Removed duplicate `11200000.xhci*` line in `recovery.fstab` that caused `/auto0` mount errors.
  - Updated `/usb_otg` in `twrp.flags` to `/dev/block/sdd1 /dev/block/sdd` without `fsflags=utf8` so FAT32, exFAT, NTFS, and ext4 USB OTG drives mount cleanly whether partitioned or superfloppy.
- **Fixed `keystore2` & Universal KeyMint 2.0 FBEv2 Decryption (`manifest.xml`, `overrideprops.sh`, `init.recovery.mt6886.rc`):**
  - Declared `android.hidl.manager@1.2::IServiceManager/default` in `system/etc/vintf/manifest.xml` so `libkm_compat` / `keystore2` resolves `hwservicemanager` cleanly (`keystore.crash_count=0`, zero 5s crash loops or `waitForService` hangs).
  - Enhanced `/system/bin/overrideprops.sh` to dynamically map and mount the installed ROM's `system` and `vendor` partitions via `lptools` during `on post-fs`, extract exact `ro.build.version.release`, `ro.build.version.security_patch`, and `ro.vendor.build.security_patch` (checking `/system/build.prop`, `/system/system/build.prop`, `/my_manifest/build.prop`, `/my_product/build.prop`, and `/vendor/build.prop`) via `resetprop`, cleanly unmount/unmap, and only then raise `crypto.ready=1` to start `vendor.keymint-mitee` and `vendor.gatekeeper-1-0`. Prevents KeyMint `-62`/`-38` rollback-upgrade failures across Android 13–16 ROMs (verified live with both default FBEv2 and lockscreen PIN decryption on Enforcing `InfinityX v5`, plus `ColorOS 16.1`).
- **Fixed `Format Data` / `/data` Unmount Lock (`miteelog.rc`):** Kept `/vendor/bin/miteelog` disabled in recovery so it does not hold `/data/vendor/mitee/mitee.log` open and block `umount /data` / `make_f2fs` (`Error: In use by the system!`). Also added `/system/bin/mkfs.f2fs -> /system/bin/make_f2fs` symlink.
- **Fixed Health HAL (`init.recovery.mt6886.rc`):** Started `health-hal-2-1` on `hwservicemanager.ready=true` alongside `vendor.health-default` (`example_recovery`), eliminating `HealthHalUtils: health: cannot get default service` warnings and enabling live battery telemetry.
- **Fixed AIDL Haptics (`vibratorfeature-hal-service`):** Bundled `android.hardware.camera.provider@2.4.so` / `@2.5.so` in `vendor/lib64/` and `libc++_a15.so` in `system/lib64/` with `LD_PRELOAD=/system/lib64/libc++_a15.so` (never shadowed when `/vendor` mounts), `awinic_haptic` `0-005a`/`1-005a` permissions with `custom_wave` restricted (`0640 root:root`) so `DynamicEffectDevice` never enters `effect_id=197` (`aw86927_rtp_work_routine`) and deadlocks `aw86927_vibrator_work_q`, and startup on both `orangefox.postinit.status=1` (normal recovery, eliminating early `/vendor`-mount link fail) and `ro.orangefox.fastbootd=1` (fastbootd, via `/system/bin/postfastboot.sh`, eliminating `--fastboot` touch stalls).
- **Fixed `fastbootd` & ADB USB Gadget Switching (`init.recovery.usb.rc`, `init.recovery.mt6886.rc`):** Standardized `fastbootd` to `0x18D1:0x4EE0` (matching Windows `android_winusb.inf`), stopped `fastbootd`/`adbd` cleanly across transitions with state-guarded `sys.usb.ffs.ready=0`, removed `setprop sys.usb.config adb` from `on boot` to prevent `--fastboot` races, and deferred `adb`/`sideload`/`fastboot` `ffs.ready=1` UDC binds to `system/etc/init/hw/init.rc` (`0xD001`/`0x4EE0`) so UDC is never torn down mid-enumeration.
- **Tested ROM Compatibility:** Verified live on `InfinityX v5` (`5.15.194` Enforcing, Android 16, FBEv2 + PIN `1234` decrypt), `ColorOS 16.1` (`5.15.194`, Android 16, FBEv2 + PIN `000000` decrypt), and `MYUI 8` (`5.15.94-nebula`, Android 16).
- **Fixed `tee-supplicant.rc` (`MITEE` TEE / KeyMint):** Runs as `user system` / `group system` (`CAP_SYS_RAWIO`) in `on post-fs` after mounting `/persist` and symlinking `/mnt/vendor/persist -> /persist`.
- **Fixed Flashlight & Thermal (`BoardConfig.mk`, `fox_zircon.mk`, `init.recovery.mt6886.rc`):** Configured `OF_FL_PATH1=/sys/class/leds/zircon_torch0` + `OF_FL_PATH2=/sys/class/leds/zircon_torch1` (`rw-rw-r-- system:system` on `twrp.modules.loaded=true`), removed duplicate `start mtk.plpath.utils.link`, and switched `TW_CUSTOM_CPU_TEMP_PATH` from non-existent `thermal_zone54` to live `thermal_zone47` (`mtk-master-charger`).
- **Extras:** `fastbootd`, `lptools`/`lpdump`/`dmctl`, `magiskboot`, `FUSE exFAT/NTFS`, `IST-5:30` default timezone, `en` default language.

## Important Custom-Kernel Note (Single Unified `vendor_boot` Ramdisk)
On `zircon` (`mt6886`), `vendor_boot.img` uses a single `type=1` (`platform`) ramdisk that supplies **both** Recovery and the OS boot kernel modules/fstab/DTB/cmdline. Match `lib/modules/*.ko`, `first_stage_ramdisk/`, `dtb`, and `cmdline` to your installed ROM's kernel (`modversions`) when flashing across different kernel branches (e.g. `5.15.104` stock, `5.15.194` AOSP/ColorOS, `5.15.167` HyperOS 2, `5.15.94-nebula`).

## Cloud Build (GitHub Actions)
1. Open **Actions -> Build OrangeFox Recovery (zircon) -> Run workflow**.
2. Keep `fox_branch: 12.1` (syncs latest OrangeFox `R12.0` codebase) and `build_tag: R12.0`.
3. Download artifact `OrangeFox-R12.0-zircon-vendor_boot` containing `OrangeFox-R12.0_1-Unofficial-zircon-vendor_boot.img`, installer zip, and logs.

## Flashing (Bootloader Mode)
Always back up your current working `vendor_boot.img` first!
```bash
fastboot flash vendor_boot OrangeFox-R12.0_1-Unofficial-zircon-vendor_boot.img
fastboot reboot recovery
```
> **Note:** On `mt6886` (`zircon`), do **NOT** use `fastboot boot`; flash `vendor_boot` directly.

## Credits
Maintained, debugged, and configured for OrangeFox `R12.0` (`fox_12.1`) on `zircon` by **PR (`@Thetradergod`)**, incorporating open-source Apache 2.0 / GPL `mt6886` TWRP bring-up components (`bootctrl`, `init_zircon`, `mtk_plpath_utils`, vendor recovery HALs).
