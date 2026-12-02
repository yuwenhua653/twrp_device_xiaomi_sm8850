#!/usr/bin/env bash
# CI entry point only: use the platform's standard recoveryimage target.
set -e -o pipefail

# Refuse to run an unbounded build if scope creation/configuration regresses.
build_cgroup=$(awk -F: '$1 == "0" {print $3}' /proc/self/cgroup)
case "$build_cgroup" in
  */twrp-build.scope|*/twrp-preflight.scope) ;;
  *) echo "Build is outside its resource scope: $build_cgroup" >&2; exit 1 ;;
esac
build_cgroup_dir="/sys/fs/cgroup$build_cgroup"
test "$(cat "$build_cgroup_dir/memory.max")" = 13958643712
test "$(cat "$build_cgroup_dir/memory.swap.max")" = 12884901888
test "$SOONG_GOMEMLIMIT" = 10GiB
echo "Build scope verified: 13 GiB RAM cap, 12 GiB swap cap, Go soft target $SOONG_GOMEMLIMIT"
if [ "${1:-}" = --check-scope ]; then exit 0; fi

grep -q 'os.Getenv("SOONG_GOMEMLIMIT")' build/soong/ui/build/soong.go
source build/envsetup.sh
# lunch exports the product/release into this shell. Piping the
# function into tee would discard those exports in a subshell.
lunch twrp_myron_oss bp2a eng > >(tee ../logs/lunch.log) 2>&1
test "$TARGET_PRODUCT" = twrp_myron_oss
test "$TARGET_RELEASE" = bp2a
test "$TARGET_BUILD_VARIANT" = eng
m -j2 recoveryimage 2>&1 | tee ../logs/build.log
python3 device/xiaomi/sm8850/tests/check_recovery_image.py \
  out/target/product/sm8850/recovery.img | tee ../logs/image-check.txt
python3 system/tools/mkbootimg/unpack_bootimg.py \
  --boot_img out/target/product/sm8850/recovery.img --out ../unpacked \
  > ../logs/boot-header.txt
lz4 -dc ../unpacked/ramdisk | cpio -it > ../logs/ramdisk-files.txt
grep -q 'system/bin/myron-oss-status.sh$' ../logs/ramdisk-files.txt
grep -q 'vendor/bin/wait-adsp-ready.sh$' ../logs/ramdisk-files.txt
grep -q 'lib/firmware/focaltech_ts_fw_myron.bin$' ../logs/ramdisk-files.txt
sha256sum out/target/product/sm8850/recovery.img > ../logs/SHA256SUMS
