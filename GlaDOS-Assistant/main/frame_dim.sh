#!/bin/bash
# Turns the frame's screen fully off (not just dimmed). Run via cron at
# the desired hour.
source "$(dirname "$0")/.env"   # provides FRAME_IP
TARGET="$FRAME_IP:5555"
ADB="adb"

$ADB connect "$TARGET" >/dev/null 2>&1
$ADB -s "$TARGET" shell input keyevent 223   # KEYCODE_SLEEP - turns display off
