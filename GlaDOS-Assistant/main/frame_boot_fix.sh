#!/bin/bash
source "$(dirname "$0")/.env"   # provides FRAME_IP
TARGET="$FRAME_IP:5555"
ADB="adb"

while true; do
    # Retry connect until it actually succeeds - handles the case where
    # the Pi's own WiFi is briefly down when this loop iteration starts.
    until $ADB connect "$TARGET" 2>/dev/null | grep -q "connected"; do
        sleep 5
    done

    $ADB -s "$TARGET" wait-for-local-device

    echo "Frame online. Applying fix..."
    sleep 5
    $ADB -s "$TARGET" shell setprop service.bootanim.exit 1
    sleep 2
    $ADB -s "$TARGET" shell am start -n de.ozerov.fully/.MainActivity
    echo "Fix applied."

    $ADB -s "$TARGET" wait-for-local-disconnect

    echo "Frame disconnected. Waiting for it to come back..."
done