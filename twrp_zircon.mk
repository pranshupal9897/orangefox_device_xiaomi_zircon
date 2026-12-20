#
# Copyright (C) 2026 OrangeFox Recovery Project - zircon (@Thetradergod)
# SPDX-License-Identifier: Apache-2.0
#

# Inherit base Android 64-bit + virtual A/B vendor_boot ramdisk configs
$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/launch_with_vendor_ramdisk.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/emulated_storage.mk)

# Inherit TWRP/OrangeFox common config
$(call inherit-product, vendor/twrp/config/common.mk)

# Device specific configs
$(call inherit-product, device/xiaomi/zircon/device.mk)

# OrangeFox Recovery overrides
$(call inherit-product-if-exists, device/xiaomi/zircon/fox_zircon.mk)

# Device identifiers
PRODUCT_DEVICE := zircon
PRODUCT_NAME := twrp_zircon
PRODUCT_BRAND := Redmi
PRODUCT_MODEL := 23090RA98G
PRODUCT_MANUFACTURER := Xiaomi

# Vendor boot recovery indicator
PRODUCT_PROPERTY_OVERRIDES += \
    ro.twrp.vendor_boot=true
