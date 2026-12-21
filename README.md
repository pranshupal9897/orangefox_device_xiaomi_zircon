# OrangeFox Recovery Device Tree — Xiaomi Redmi Note 13 Pro+ 5G (`zircon`)

**Maintainer:** PR (`@Thetradergod`)  
**SoC / Board:** MediaTek Dimensity 7200-Ultra (`mt6886`) • Virtual A/B (`vendor_boot` v4)  
**Branch:** OrangeFox `R12.0_1` (`fox_12.1`)  
**Supported ROMs:** HyperOS 1 / 2 / 3 • Android 14 / 15 / 16 / 17 • ColorOS 16 • MYUI 8 • AOSP Base ROMs

---

## Hardware-Tested Features & Fixes
- **Universal FBEv2 Decryption (`overrideprops.sh` + `keystore2` VINTF):** Dynamically maps & syncs `ro.build.version.release`, `ro.build.version.security_patch`, and `ro.vendor.build.security_patch` across `system`, `vendor`, `my_manifest`, and `my_product` before starting KeyMint & Gatekeeper.
- **Hardware Torch (`zircon_torch0` / `zircon_torch1`):** `OF_FLASHLIGHT_ENABLE := 1` with `lm3644` / `flashlight` / `v4l2-async` / `mtk_bp_thl` module support.
- **`aw86927` Haptics & `vibratorfeature` HAL:** Includes `libc++_a15.so` + `camera.provider@2.4/2.5` shims and `custom_wave` `0640` lock to eliminate LRA workqueue hangs.
- **`fastbootd` (`0x4EE0`) & ADB/MTP (`0xD001`) Switching:** Clean USB gadget teardown/rebind and active vibrator HAL under `ro.orangefox.fastbootd=1` (`postfastboot.sh`).
- **`Format Data` & Storage:** Disables `miteelog` lock holder, fixes F2FS `/metadata`, multi-FS USB OTG (`/dev/block/sdd1`), and reads `thermal_zone47`.
- **Maintainer Credit:** Displayed in About (`ro.orangefox.maintainer=PR (@Thetradergod)`) and Splash (`splash.xml`).

---

## Download & Flash (`R12.0_1-zircon`)

Download the verified release image from **[GitHub Releases](https://github.com/pranshupal9897/orangefox_device_xiaomi_zircon/releases/tag/R12.0_1-zircon)**:
- **`OrangeFox-R12.0_1-Unofficial-zircon-vendor_boot.img`** (`67,108,864 B` / `64 MiB`)

> **Important:** Never use `fastboot boot` on `mt6886` (`zircon`). Always flash directly to `vendor_boot` in Bootloader Fastboot mode.

```powershell
fastboot set_active a
fastboot flash vendor_boot OrangeFox-R12.0_1-Unofficial-zircon-vendor_boot.img
fastboot reboot recovery
```

### Bootloader Fastboot Driver Note (`VID_18D1&PID_D00D`)
If Windows Device Manager shows a yellow warning on `Android` in Bootloader mode:
- **Update driver** -> **Browse my computer** -> **Let me pick from a list** -> **Android Device** -> **Android Bootloader Interface** (`Google, Inc.`).
