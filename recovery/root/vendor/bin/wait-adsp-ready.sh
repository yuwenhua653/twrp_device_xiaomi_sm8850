#!/system/bin/sh

# Probe order is not an ABI. Match the firmware selected by qcom_q6v5_pas,
# then require that same remote processor to be running. A running CDSP or
# modem must not release the ADSP-dependent health/secure-element services.
# Optional arguments are used only by host fixtures; init passes none.
remoteproc_root=${1:-/sys/class/remoteproc}
max_tries=${2:-60}
tries=0
setprop twrp.adsp.ready false
while [ "$tries" -lt "$max_tries" ]; do
    for remoteproc in "$remoteproc_root"/remoteproc*; do
        [ -d "$remoteproc" ] || continue
        firmware=$(cat "$remoteproc/firmware" 2>/dev/null)
        case "$firmware" in
            adsp.mdt|*/adsp.mdt)
                state=$(cat "$remoteproc/state" 2>/dev/null)
                if [ "$state" = "running" ]; then
                    echo "ADSP ready: $remoteproc ($firmware)"
                    setprop twrp.adsp.ready true
                    exit 0
                fi
                ;;
        esac
    done
    tries=$((tries + 1))
    [ "$tries" -ge "$max_tries" ] || sleep 1
done

echo "ADSP did not become ready after $tries probes" >&2
setprop twrp.adsp.ready false
exit 1
