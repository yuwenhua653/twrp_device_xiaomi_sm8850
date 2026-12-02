# SPDX-License-Identifier: Apache-2.0
include $(DEVICE_PATH)/oss/modules.mk

# Recovery uses the kernel and early modules from the installed matching
# boot/vendor_boot pair. Do not embed a second kernel or stock .ko files.
BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE := true
TW_LOAD_VENDOR_BOOT_MODULES := true
TW_LOAD_VENDOR_MODULES_EXCLUDE_GKI := false
TW_LOAD_VENDOR_MODULES := "$(MYRON_OSS_RECOVERY_MODULES)"

# Match the current myron OSS ROM's logical partition geometry. Building
# recoveryimage does not build or replace super, DTB, DTBO or vendor_boot.
BOARD_SUPER_PARTITION_SIZE := 14495514624
BOARD_QTI_DYNAMIC_PARTITIONS_SIZE := 14491320320
BOARD_VENDOR_DLKMIMAGE_FILE_SYSTEM_TYPE := erofs
TARGET_SYSTEM_PROP := $(filter-out $(DEVICE_PATH)/config/dynamic-stock.prop,$(TARGET_SYSTEM_PROP))
TARGET_SYSTEM_PROP += $(DEVICE_PATH)/oss/system.prop

# thermal_zone numbers depend on probe order. Do not show an unrelated sensor
# as CPU temperature; the recovery default can be used until a stable path is
# established on-device.
TW_CUSTOM_CPU_TEMP_PATH :=
