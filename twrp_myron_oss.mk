# SPDX-License-Identifier: Apache-2.0
# Keep the common tree's device path/output directory; select OSS by product.
$(call inherit-product, device/xiaomi/sm8850/twrp_sm8850.mk)
PRODUCT_NAME := twrp_myron_oss
PRODUCT_MODEL := REDMI K90 Pro Max OSS
PRODUCT_PROPERTY_OVERRIDES += ro.twrp.myron_oss=true
