#
# Copyright (C) 2026 OrangeFox Recovery Project - zircon (@Thetradergod)
# SPDX-License-Identifier: Apache-2.0
#

FOX_MANIFEST_ROOT="${FOX_MANIFEST_ROOT:-$(gettop 2>/dev/null || pwd)}"
if [ -f "$FOX_MANIFEST_ROOT/bootable/recovery/orangefox_defaults.go" ] && [ -f "$FOX_MANIFEST_ROOT/bootable/recovery/orangefox.mk" ]; then
    export TW_DEFAULT_LANGUAGE="en"
    export LC_ALL="C"

    # Build Identification (R12.0 uses FOX_MAINTAINER_PATCH_VERSION integer; FOX_VERSION is obsolete)
    export FOX_MAINTAINER_PATCH_VERSION="2"
    export FOX_BUILD_TYPE="Unofficial"
    export OF_MAINTAINER="PR (@Thetradergod)"
    export ALLOW_MISSING_DEPENDENCIES=true
    export TARGET_DEVICE_ALT="zircon"
    export FOX_VENDOR_BOOT_RECOVERY=1
    export FOX_VIRTUAL_AB_DEVICE=1
    export FOX_RECOVERY_VENDOR_BOOT_PARTITION="/dev/block/by-name/vendor_boot"

    # Magiskboot & AVB
    export OF_USE_MAGISKBOOT=1
    export OF_USE_MAGISKBOOT_FOR_ALL_PATCHES=1
    export FOX_PATCH_VBMETA_FLAG=1
    export OF_PATCH_AVB20=1

    # Shell & CLI Utilities
    export FOX_USE_BASH_SHELL=1
    export FOX_ASH_IS_BASH=1
    export FOX_USE_NANO_EDITOR=1
    export FOX_USE_GREP_BINARY=1
    export FOX_USE_TAR_BINARY=1
    export FOX_USE_SED_BINARY=1
    export FOX_USE_XZ_UTILS=1
    export FOX_REPLACE_TOOLBOX_GETPROP=1
    export OF_ENABLE_LPTOOLS=1
    export OF_ENABLE_ALL_PARTITION_TOOLS=1
    export OF_USE_DMCTL=1
    export OF_USE_LZ4_COMPRESSION=1

    # Decryption (FBEv2 + MITEE KeyMint 2.0)
    export OF_FBE_METADATA_MOUNT_IGNORE=1
    export OF_DONT_PATCH_ENCRYPTED_DEVICE=1

    # Display Layout (1220x2712, center punch-hole)
    export OF_SCREEN_H=2712
    export OF_STATUS_H=106
    export OF_STATUS_INDENT_LEFT=48
    export OF_STATUS_INDENT_RIGHT=48
    export OF_HIDE_NOTCH=1
    export OF_CLOCK_POS=1
    export OF_ALLOW_DISABLE_NAVBAR=0

    # Data Format Safety
    export OF_UNBIND_SDCARD_F2FS=1
    export OF_FORCE_DATA_FORMAT_F2FS=1
    export OF_WIPE_METADATA_AFTER_DATAFORMAT=1
    export OF_BIND_MOUNT_SDCARD_ON_FORMAT=1
    export OF_LOOP_DEVICE_ERRORS_TO_LOG=1

    # Quick Backup & Misc
    export OF_QUICK_BACKUP_LIST="/boot;/init_boot;/vendor_boot;/dtbo;/data;"
    export OF_NO_TREBLE_COMPATIBILITY_CHECK=1
    export OF_DYNAMIC_FULL_SIZE=9122611200
    export OF_DEFAULT_TIMEZONE="IST-5:30"
    export OF_NO_REFLASH_CURRENT_ORANGEFOX=1
    export OF_NO_MIUI_PATCH_WARNING=1
    export OF_FIX_OTA_UPDATE_MANUAL_FLASH_ERROR=1
    export OF_DISABLE_MIUI_OTA_BY_DEFAULT=1
    export OF_USE_GREEN_LED=0
    export OF_FLASHLIGHT_ENABLE=1
    export OF_FL_PATH1="/sys/class/leds/zircon_torch0"
    export OF_FL_PATH2="/sys/class/leds/zircon_torch1"
    export TW_MAX_BRIGHTNESS=16383
fi
