#!/system/bin/sh
# Select by the installed kernel's interface, never by its version string.
# focaltech_myron reports standard evdev events and has no Xiaomi THP ABI.
# Other upstream drivers use touch_report and its /dev/xiaomi-touch ioctls.
# Optional paths/count are for host fixtures; init passes no arguments.
sysroot=${1:-/sys}
thp_node=${2:-/dev/xiaomi-touch}
max_tries=${3:-30}
tries=0
setprop twrp.touch.mode pending
while [ "$tries" -lt "$max_tries" ]; do
    if [ -d "$sysroot/module/focaltech_myron" ]; then
        echo "Touch: OSS focaltech_myron evdev; Xiaomi touch_report not required"
        setprop twrp.touch.mode direct
        exit 0
    fi
    for input in "$sysroot"/class/input/input*/name; do
        [ -f "$input" ] || continue
        if [ "$(cat "$input")" = "FocalTech Myron Touchscreen" ]; then
            echo "Touch: native Myron evdev input detected"
            setprop twrp.touch.mode direct
            exit 0
        fi
    done
    if [ -e "$thp_node" ]; then
        echo "Touch: Xiaomi THP interface detected"
        setprop twrp.touch.mode thp
        exit 0
    fi
    tries=$((tries + 1))
    [ "$tries" -ge "$max_tries" ] || sleep 1
done
echo "Touch: no supported interface after $tries probes" >&2
setprop twrp.touch.mode unavailable
exit 1
