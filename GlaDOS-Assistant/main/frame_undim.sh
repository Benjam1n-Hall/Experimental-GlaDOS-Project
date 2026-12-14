#!/bin/bash
# Wakes the frame's screen back up and restores normal brightness.
source "$(dirname "$0")/.env"   # provides FRAME_IP
TARGET="$FRAME_IP:5555"
ADB="adb"
DAY_BRIGHTNESS=180   # 0-255, adjust to taste

$ADB connect "$TARGET" >/dev/null 2>&1
$ADB -s "$TARGET" shell input keyevent 224   # KEYCODE_WAKEUP
$ADB -s "$TARGET" shell settings put system screen_brightness_mode 0
$ADB -s "$TARGET" shell settings put system screen_brightness "$DAY_BRIGHTNESS"
