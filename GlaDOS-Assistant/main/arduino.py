# -*- coding: utf-8 -*-
"""
Arduino serial interface. USB serial link to an Uno/Nano running
glados_buzzer.ino. Handles: sending BUZZ commands, and listening for
FIRE:1/FIRE:0 state-change lines from the flame sensor.
"""

import serial
import threading
import time
import RPi.GPIO as GPIO

SERIAL_PORT = "/dev/ttyACM0"   # TODO: replace with a stable udev symlink,
                                # e.g. /dev/glados-arduino, once set up.
                                # USB enumeration order isn't guaranteed,
                                # especially with the mic also on this Pi.
BAUD_RATE = 9600

# Power control: a relay/MOSFET on the Arduino's VCC line, switched from
# a Pi GPIO pin, so the whole board (and its LEDs/LCD backlight) can be
# fully de-energized during bedtime/sleep mode instead of just idling.
POWER_PIN = 17
# TODO: verify empirically -- relay modules are commonly active-LOW
# (see project lessons re: buzzer/flame-sensor polarity surprises).
# Assuming active-HIGH (HIGH = powered on) until confirmed otherwise.
POWER_ON_LEVEL = GPIO.HIGH
POWER_OFF_LEVEL = GPIO.LOW

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(POWER_PIN, GPIO.OUT, initial=POWER_ON_LEVEL)

_ser = None
_lock = threading.Lock()
_reader_thread = None
_fire_callback = None
_powered = True


def connect():
    """Open the serial connection. Safe to call multiple times."""
    global _ser
    with _lock:
        if _ser is not None and _ser.is_open:
            return
        try:
            _ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
            # Opening the port resets an Uno/Nano (DTR toggle on connect).
            # The board reboots and needs ~1-2s before it's actually
            # listening in loop() -- writing before this settles silently
            # drops the command.
            time.sleep(2)
            print(f"Arduino connected on {SERIAL_PORT}.")
        except Exception as e:
            print(f"Arduino connection failed: {e}")
            _ser = None


def power_off():
    """Cut power to the Arduino via the relay/MOSFET on its VCC line.
    Closes the serial connection first since the device is about to
    disappear. Used by bedtime/sleep mode so idle LEDs/LCD backlight
    don't waste power overnight or during inactivity sleep."""
    global _ser, _powered
    with _lock:
        if _ser is not None:
            try:
                _ser.close()
            except Exception:
                pass
            _ser = None
    GPIO.output(POWER_PIN, POWER_OFF_LEVEL)
    _powered = False
    print("Arduino power cut.")


def power_on():
    """Restore power to the Arduino and reconnect serial. The board
    reboots from cold on power-up (same as a fresh USB connect), so the
    thermistor's boot-time auto-calibration will re-run against wherever
    it's mounted -- expected and fine."""
    global _powered
    GPIO.output(POWER_PIN, POWER_ON_LEVEL)
    _powered = True
    time.sleep(2)  # let the board boot before opening serial
    connect()
    print("Arduino power restored.")


def is_powered():
    return _powered


def buzz(times=1, gap=0.3):
    """Send the buzz command, optionally repeated. Fails silently (logs
    only) if the Arduino isn't connected -- a missing buzzer should
    never break the weather alert flow itself."""
    global _ser
    if _ser is None or not _ser.is_open:
        connect()
    if _ser is None:
        print("Arduino not available, skipping buzz.")
        return
    for i in range(times):
        try:
            with _lock:
                _ser.write(b"BUZZ\n")
        except Exception as e:
            print(f"Arduino write error: {e}")
            _ser = None  # force reconnect attempt next time
            return
        if i < times - 1:
            time.sleep(gap)


def lcd_set_text(text):
    """Set the LCD's displayed text. Arduino handles scrolling itself if
    longer than 16 chars. Truncated to a safe length -- the Uno/Nano has
    very little RAM, so keep messages short."""
    global _ser
    if _ser is None or not _ser.is_open:
        connect()
    if _ser is None:
        print("Arduino not available, skipping LCD update.")
        return
    text = text.replace("\n", " ").replace("\r", "")[:48]
    try:
        with _lock:
            _ser.write(f"LCD:{text}\n".encode("utf-8"))
    except Exception as e:
        print(f"Arduino write error: {e}")
        _ser = None


def lcd_backlight(on):
    """Turn the LCD backlight on/off. This backpack only supports a hard
    on/off toggle, not a true dim."""
    global _ser
    if _ser is None or not _ser.is_open:
        connect()
    if _ser is None:
        print("Arduino not available, skipping backlight toggle.")
        return
    try:
        with _lock:
            _ser.write(f"BACKLIGHT:{1 if on else 0}\n".encode("utf-8"))
    except Exception as e:
        print(f"Arduino write error: {e}")
        _ser = None


def register_fire_callback(callback):
    """Register a function to be called as callback(is_fire: bool)
    whenever the Arduino reports a FIRE state change. Must be called
    before start_listener()."""
    global _fire_callback
    _fire_callback = callback


def _reader_loop():
    global _ser
    while True:
        if _ser is None or not _ser.is_open:
            time.sleep(1)
            continue
        try:
            line = _ser.readline().decode("utf-8", errors="ignore").strip()
        except Exception as e:
            print(f"Arduino read error: {e}")
            _ser = None
            time.sleep(1)
            continue
        if not line:
            continue
        if line.startswith("FIRE:"):
            state = line.split(":", 1)[1].strip()
            is_fire = (state == "1")
            print(f"Arduino reports FIRE state: {is_fire}")
            if _fire_callback:
                try:
                    _fire_callback(is_fire)
                except Exception as e:
                    print(f"Fire callback error: {e}")


def start_listener():
    """Start the background thread that reads serial lines and dispatches
    FIRE state changes to the registered callback. Safe to call once at
    startup, after connect() and register_fire_callback()."""
    global _reader_thread
    if _reader_thread is not None:
        return
    _reader_thread = threading.Thread(target=_reader_loop, daemon=True)
    _reader_thread.start()
    print("Arduino listener thread started.")
