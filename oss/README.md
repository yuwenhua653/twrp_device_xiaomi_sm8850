# K90 Pro Max / myron OSS recovery

This fork adds `twrp_myron_oss` alongside upstream `twrp_sm8850`.
It targets our **6.12 lineage-24.0** kernel/ROM, not the separate 6.18 port.
Source integration is implemented; boot, display, touch, decryption, MTP,
sideload and fastbootd still require testing on the actual phone.

## Boot and module contract

The standard `recoveryimage` is header v4, LZ4, at most 104857600 bytes,
with **no kernel**. The bootloader uses the installed boot kernel and
vendor_boot ramdisk/DTB; DTBO is also supplied by the installed ROM.
Flashing recovery alone cannot repair a mismatched boot/vendor_boot/DTBO.
Do not use `fastboot boot recovery.img` as if it contained a kernel.

Keep boot, vendor_boot, vendor_dlkm and system_dlkm from the **same OSS
build**. Kernel version alone is insufficient: configuration, symbol CRCs
and module BTF must agree. This tree does not bundle stock kernel modules,
disable module validation or overwrite any of those partitions.
The existing `prebuilt/kernel` remains an upstream build input only;
`BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE` excludes it from recovery.img.

The OSS product enables TWRP's vendor_boot module search, including GKI
directory variants. Its 234 recovery roots are imported from
`android_device_xiaomi_myron` commit `4d213612bd0a6eb204087aeae69d4ec589b76493`,
plus DSP/NFC/SPSS roots needed by recovery HALs. The installed modules.dep
resolves their dependencies. In particular, OSS uses `focaltech_myron.ko`,
not the stock multi-device FocalTech filenames. Basic UFS/DM/EROFS support
must already be available through the matching boot/vendor_boot before
TWRP can mount vendor_dlkm. This is the existing OSS ROM boot contract.

Baseline reviewed:

| Repository | lineage-24.0 revision |
| --- | --- |
| android_kernel_xiaomi_sm8850 | 21f3e089708beeeda07d6e8ef7d7297d876cbca7 |
| android_kernel_xiaomi_sm8850-modules | b8ad97af71f817fb0dce59287591b1b6ece84377 |
| android_kernel_xiaomi_sm8850-devicetrees | d83a42c0cbf9d2740d74cf35fb0ccd7a624198ab |
| android_device_xiaomi_myron | 4d213612bd0a6eb204087aeae69d4ec589b76493 |

The common fstab already supports EROFS/ext4 dynamic partitions and the
OSS wrapped-key FBE policy. Preserve it rather than changing encryption
or formatting data. Myron super geometry is selected only for the OSS
product. ADSP readiness now follows `adsp.mdt`, not a probe-order-dependent
remoteproc number; no DSP other than a running ADSP releases dependent HALs.
The hardcoded thermal_zone25 override is removed for the OSS product.

Touch is also selected at runtime after modules and variant libraries are
ready. `focaltech_myron` directly reports Linux evdev multitouch events; it
does not implement the Xiaomi THP ioctl ABI. Recovery therefore skips
`touch_report` when that native driver/input is present. A kernel exposing
`/dev/xiaomi-touch` instead retains upstream THP startup. The selection is
reported by `getprop twrp.touch.mode`; it is not tied to a kernel release.

The partition-tool property `ro.dynamic.full_size` is selected with the
board geometry, so the OSS product cannot retain the upstream super size.

## Build

Use upstream TWRP-Test's `twrp-16.0` manifest, with this tree at
`device/xiaomi/sm8850`:

```sh
source build/envsetup.sh
lunch twrp_myron_oss bp2a eng
m recoveryimage
```

Output: `out/target/product/sm8850/recovery.img`. No kernel assembly helper
is involved. The `Myron OSS TWRP` workflow runs the same standard target,
uploads an experimental artifact and validates its actual header/ramdisk.
It records the resolved source manifest and device commit. The original
`twrp_sm8850` product remains available for upstream device support.

## Verification

```sh
python3 -m unittest discover -s tests -v
python3 tests/check_recovery_image.py /path/to/recovery.img
```

After entering recovery, `/tmp/myron-oss-status.txt` records module presence,
DSP states, input devices and DRM connectors. TWRP's `twrp.modules.loaded`
property only means module loading was attempted; it is not a success check.
Collect this file, `/tmp/recovery.log` and `adb shell dmesg` for failures.
The report does not change partitions or load/unload any modules.

Runtime acceptance: correct active-slot boot without slot toggling, display
and touch, unlock existing encrypted data without formatting, ADB/MTP,
OTG, sideload, recovery-to-fastbootd and return to Android. No device test
has yet established these results for this OSS product. The earlier AK3
BusyBox setup failure is not proven fixed by building a different recovery;
it must be checked with the actual installer log.
