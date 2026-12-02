#!/system/bin/sh
# Read-only boot diagnostics. TWRP's modules.loaded means attempts completed,
# not that all requested modules loaded successfully.
report=/tmp/myron-oss-status.txt
{
    echo "Myron OSS recovery diagnostics"
    uname -a
    echo "sku=$(getprop ro.boot.hardware.sku) slot=$(getprop ro.boot.slot_suffix)"
    echo "touch_mode=$(getprop twrp.touch.mode) (selection may still be pending)"
    for module in ufs_qcom arm_smmu msm_drm focaltech_myron smcinvoke_dlkm \
        qcom_q6v5_pas adsp_loader_dlkm qti_pmic_glink qcom_hv_haptics nxp_nci; do
        if [ -d "/sys/module/$module" ]; then
            echo "present: $module"
        else
            echo "missing: $module"
        fi
    done
    for remoteproc in /sys/class/remoteproc/remoteproc*; do
        [ -d "$remoteproc" ] || continue
        echo "$remoteproc"
        cat "$remoteproc/name" "$remoteproc/firmware" "$remoteproc/state" 2>/dev/null
    done
    echo "Input devices:"
    cat /proc/bus/input/devices
    echo "DRM connectors:"
    for status in /sys/class/drm/card*-*/status; do
        [ -f "$status" ] || continue
        echo "$status: $(cat "$status")"
    done
} > "$report" 2>&1
cat "$report"
