# OrangeFox Recovery Device Tree — Redmi Note 13 Pro+ 5G (`zircon` / `mt6886`)

**Maintainer:** PR (`@Thetradergod`)  
**Branch / Manifest:** OrangeFox `fox_12.1` (`vendor_boot` v4, Virtual A/B)

## Key Specs & Fixes Included
- **Display:** `1220x2712 @ 120 Hz` (`OF_STATUS_H=106`, `OF_HIDE_NOTCH=1`, `OF_STATUS_INDENT_LEFT/RIGHT=48`).
- **Exact `vendor_boot` v4 Offsets:** Verified directly from stock `zircon` `vendor_boot.img` (`64 MiB`, `dtb=275,488 B`, `page_sz=4096`, `kernel=0x40000000`, `ramdisk=0x66f00000`, `dtb=0x47c80000`).
- **Clean Cmdline:** `bootopt=64S3,32N2,64N2` (no `androidboot.selinux=permissive` — keeps booted Android ROMs `SELinux Enforcing`).
- **Exact Super Size:** `9,126,805,504` (`OF_DYNAMIC_FULL_SIZE=9,122,611,200`).
- **Fixed `/metadata` fstab:** Changed `/metadata` from `ext4` -> `f2fs` to match real `zircon` HyperOS/MYUI/InfinityX partition formatting.
- **Fixed `init.recovery.mt6886.rc`:** Cleaned leading-space syntax error on `overrideprops`, removed duplicate `seclabel` on `vendor.health-default`, moved `bootdevice` symlink & `mtk_plpath_utils` into `on post-fs`, added `zircon_torch0/1` permissions (`OF_FLASHLIGHT_ENABLE=1`).
- **FBEv2 Decryption:** `MITEE` + `keymint@2.0-service.mitee` + `gatekeeper@1.0-service`, `PLATFORM_VERSION=15`, `PLATFORM_SECURITY_PATCH=2099-12-31`.
- **Extras:** `fastbootd`, `lptools`/`lpdump`/`dmctl`, `magiskboot`, `FUSE exFAT/NTFS`, `haptics` (`haptic.ko`), `IST-5:30` default timezone, `en` default language.

## Flashing (After Cloud Build)
Always back up your current working `vendor_boot.img` first!
```bash
fastboot flash vendor_boot OrangeFox-R11.3-zircon-*-vendor_boot.img
fastboot reboot recovery
```
> **Note:** On `mt6886` (`zircon`), do NOT use `fastboot boot`; flash `vendor_boot` directly.

## Credits
Based on open-source Apache 2.0 / GPL `mt6886` `zircon` TWRP bring-up components (`bootctrl`, `init_zircon`, `mtk_plpath_utils`, vendor recovery modules) cleaned, corrected, and configured for OrangeFox `fox_12.1` by **PR (`@Thetradergod`)**.
