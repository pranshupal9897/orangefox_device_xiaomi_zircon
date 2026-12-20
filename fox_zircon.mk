#
# Copyright (C) 2026 OrangeFox Recovery Project - zircon (@Thetradergod)
# SPDX-License-Identifier: Apache-2.0
#

# Maintainer Branding
OF_MAINTAINER := PR (@Thetradergod)
FOX_MAINTAINER_PATCH_VERSION := 1
FOX_BUILD_TYPE := Unofficial

# Screen Layout (Redmi Note 13 Pro+ 5G: 1220x2712, center punch-hole 104px)
OF_SCREEN_H := 2712
OF_STATUS_H := 106
OF_STATUS_INDENT_LEFT := 48
OF_STATUS_INDENT_RIGHT := 48
OF_HIDE_NOTCH := 1
OF_CLOCK_POS := 1
OF_ALLOW_DISABLE_NAVBAR := 0
OF_OPTIONS_LIST_NUM := 9

# Hardware & Partitions (exact zircon values)
FOX_VENDOR_BOOT_RECOVERY := 1
FOX_VIRTUAL_AB_DEVICE := 1
FOX_RECOVERY_VENDOR_BOOT_PARTITION := "/dev/block/by-name/vendor_boot"
OF_DYNAMIC_FULL_SIZE := 9122611200
OF_NO_TREBLE_COMPATIBILITY_CHECK := 1
OF_NO_REFLASH_CURRENT_ORANGEFOX := 1
OF_USE_LZ4_COMPRESSION := 1

# Region & Defaults
OF_DEFAULT_TIMEZONE := IST-5:30
OF_USE_GREEN_LED := 0

# Flashlight (verified live sysfs on zircon 5.15 kernel: max_brightness=255)
OF_FLASHLIGHT_ENABLE := 1
OF_FL_PATH1 := "/sys/class/leds/zircon_torch0"
OF_FL_PATH2 := "/sys/class/leds/zircon_torch1"

# Data Format & FBE Safety
OF_UNBIND_SDCARD_F2FS := 1
OF_FORCE_DATA_FORMAT_F2FS := 1
OF_WIPE_METADATA_AFTER_DATAFORMAT := 1
OF_BIND_MOUNT_SDCARD_ON_FORMAT := 1
OF_LOOP_DEVICE_ERRORS_TO_LOG := 1
OF_FBE_METADATA_MOUNT_IGNORE := 1
OF_DONT_PATCH_ENCRYPTED_DEVICE := 1

# Partition & Compression Tools
OF_ENABLE_LPTOOLS := 1
OF_ENABLE_ALL_PARTITION_TOOLS := 1
OF_USE_DMCTL := 1

# Quick Backup List
OF_QUICK_BACKUP_LIST := "/boot;/init_boot;/vendor_boot;/dtbo;/data;"

# HyperOS / MIUI / Custom ROM Helpers
OF_NO_MIUI_PATCH_WARNING := 1
OF_PATCH_AVB20 := 1
OF_FIX_OTA_UPDATE_MANUAL_FLASH_ERROR := 1
OF_DISABLE_MIUI_OTA_BY_DEFAULT := 1
