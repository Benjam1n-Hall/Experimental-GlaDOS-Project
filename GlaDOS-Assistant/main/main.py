import config
from tts import play_listening_sound
import tts
from ai import ask_ai, ask_ai_get_text
from shutdown import shutdown_sequence
from display import build_window, log, input_queue, activity_queue
from weather import get_weather_summary, get_weather_alerts
from news import get_news_summary
from datetime import datetime
import pyaudio
import struct
import random
import threading
import time
import requests
import queue
import speech_recognition as sr
import re
import os
import subprocess
from vosk import Model, KaldiRecognizer
import json
from audio_device import ResilientAudioStream, SAMPLE_RATE, CHUNK
from web import run_web_panel
import arduino

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

VOSK_MODEL_PATH = config.get("VOSK_MODEL_PATH", os.path.join(SCRIPT_DIR, "vosk-model-small-en-us-0.15"))
SAMPLE_RATE = 16000
CHUNK = 4000

WAKE_WORDS = ["hey glados", "hey gladys", "hey glad us"]

frames = []
recognizer = sr.Recognizer()

listening_lines =  [
    os.path.join(config.RESOURCES_DIR, "glados_listening_1.wav"),
    os.path.join(config.RESOURCES_DIR, "glados_listening_2.wav"),
    os.path.join(config.RESOURCES_DIR, "glados_listening_3.wav"),
    os.path.join(config.RESOURCES_DIR, "glados_listening_4.wav"),
    os.path.join(config.RESOURCES_DIR, "glados_listening_5.wav"),
    os.path.join(config.RESOURCES_DIR, "glados_listening_6.wav"),
    os.path.join(config.RESOURCES_DIR, "glados_listening_7.wav"),
]

verb_pattern = re.compile(r"\b(begin|start|run|engage|open|initiate)\b", re.IGNORECASE)

web_thread = threading.Thread(target=run_web_panel, daemon=True)
web_thread.start()

silent_mode = False
mic_muted = False

def set_silent(value):
    """Silent mode now just mutes actual audio playback (via tts.set_muted),
    rather than short-circuiting requests before they're made. This way
    every caller -- ask_ai, weather_report, news_report, alerts -- is
    muted uniformly instead of only chat responses (previous bug: news/
    weather bypassed silent mode entirely since they never checked it)."""
    global silent_mode
    silent_mode = value
    tts.set_muted(value)
    print(f"Silent mode {'ON' if value else 'OFF'}.")

def set_mic_muted(value):
    global mic_muted
    mic_muted = value
    print(f"Mic {'MUTED' if value else 'unmuted'}.")

from tts import generate_audio_to_file, play_audio_queue, clean_ai_text
import threading
import queue as queue_module

def urgent_weather_report(alerts):
    """Overrides the normal report when an active NWS alert is found.
    Speaks the most severe alert directly, no AI-generated opening/closing."""
    top = alerts[0]
    print("SEVERE WEATHER ALERT:", top["event"], top["severity"])

    arduino.buzz(times=3)

    sentences = [
        f"Attention. A {top['event']} has been issued for this area.",
        top["headline"] or f"Severity: {top['severity']}.",
    ]
    if top["instruction"]:
        sentences.append(top["instruction"])

    audio_queue = queue_module.Queue()
    player_thread = threading.Thread(target=play_audio_queue, args=(audio_queue,))
    player_thread.start()

    for sentence in sentences:
        sentence = clean_ai_text(sentence)
        print("Alert sentence:", sentence)
        log(f"  {sentence}", "error")
        tmp_path = generate_audio_to_file(sentence)
        audio_queue.put(tmp_path)

    audio_queue.put(None)
    player_thread.join()


def weather_report():
    try:
        alerts = get_weather_alerts()
        if alerts:
            urgent_weather_report(alerts)
            return

        data = get_weather_summary()
        print("Weather data:", data)
        now_str = datetime.now().strftime("%I:%M %p").lstrip("0")

        flavor_prompt = (
            "Say one short, in-character GLaDOS sentence introducing a weather report. "
            "Do not include any numbers or weather data, since you don't have any yet."
        )
        flavor_line = ask_ai_get_text(flavor_prompt)

        closing_prompt = (
            "Say one short, in-character GLaDOS snarky remark to close out a conversation. "
            "Do not reference weather or any specific data."
        )
        closing_line = ask_ai_get_text(closing_prompt)

        sentences = [flavor_line] if flavor_line else []
        sentences += [
            f"The time is {now_str}.",
            f"Current conditions: {data['weather_description']}.",
            f"Temperature: {data['temperature_2m']} degrees Fahrenheit.",
            f"Humidity: {data['relative_humidity_2m']} percent.",
            f"Precipitation: {data['precipitation']} millimeters.",
            f"Wind speed: {data['wind_speed_10m']} miles per hour.",
        ]
        if closing_line:
            sentences.append(closing_line)

        audio_queue = queue_module.Queue()
        player_thread = threading.Thread(target=play_audio_queue, args=(audio_queue,))
        player_thread.start()

        for sentence in sentences:
            print("Weather sentence:", sentence)
            log(f"  {sentence}", "glados")
            tmp_path = generate_audio_to_file(sentence)
            audio_queue.put(tmp_path)

        audio_queue.put(None)
        player_thread.join()

    except Exception as e:
        print("Weather error:", e)
        log(f"Weather error: {e}", "system")

def news_report():
    try:
        summary = get_news_summary()
        print("News data:", summary)

        flavor_line = ask_ai_get_text(
            "Say one short, in-character GLaDOS sentence introducing a news briefing. "
            "Do not include any headlines or specific data."
        )

        sentences = [flavor_line] if flavor_line else []
        for topic, articles in summary.items():
            sentences.append(f"{topic} news.")
            for a in articles:
                sentences.append(f"{a['title']}. Source: {a['source']}.")

        closing_line = ask_ai_get_text(
            "Say one short, in-character GLaDOS snarky remark to close out a conversation. "
            "Do not reference news or any specific data."
        )
        if closing_line:
            sentences.append(closing_line)

        audio_queue = queue_module.Queue()
        player_thread = threading.Thread(target=play_audio_queue, args=(audio_queue,))
        player_thread.start()

        for sentence in sentences:
            print("News sentence:", sentence)
            log(f"  {sentence}", "glados")
            tmp_path = generate_audio_to_file(sentence)
            audio_queue.put(tmp_path)

        audio_queue.put(None)
        player_thread.join()

    except Exception as e:
        print("News error:", e)
        log(f"News error: {e}", "system")

nouns = {
    "shutdown": {
        "action": lambda: shutdown_sequence(audio_stream, pa, recognizer, SAMPLE_RATE, CHUNK),
        "voice": None
    },
    "news": {
        "action": news_report,
        "voice": None
    },
    "weather": {
        "action": weather_report,
        "voice": None
    },
    "shut down": {
        "action": lambda: shutdown_sequence(audio_stream, pa, recognizer, SAMPLE_RATE, CHUNK),
        "voice": None
    },
    "silent mode on": {
        "action": lambda: set_silent(True),
        "voice": None
    },
    "silent mode off": {
        "action": lambda: set_silent(False),
        "voice": None
    },
    "good morning": {
        "action": lambda: good_morning(),
        "voice": None
    },
}

print("Loading Vosk model...")
vosk_model = Model(VOSK_MODEL_PATH)

#Keyword spotting mode: restrict vocab. to just wake words/variants
#Makes detection faster + no false positives

wake_word_grammar =  json.dumps(WAKE_WORDS + ["[unk]"])
wake_recognizer = KaldiRecognizer(vosk_model, SAMPLE_RATE, wake_word_grammar)
print('Vosk model loaded.')

pa = pyaudio.PyAudio()
audio_stream = ResilientAudioStream(pa)

arduino.connect()

fire_active = False
fire_lock = threading.Lock()

FIRE_ALERT_INTERVAL_S = 10

def _on_fire_state_change(is_fire):
    global fire_active
    with fire_lock:
        was_active = fire_active
        fire_active = is_fire
    if is_fire and not was_active:
        print("FIRE DETECTED - starting alert loop.")
        log("FIRE DETECTED near power cables.", "error")
        threading.Thread(target=fire_alert_loop, daemon=True).start()
    elif not is_fire and was_active:
        print("Fire condition cleared.")
        log("Fire condition cleared.", "system")

def fire_alert_loop():
    """Repeats buzz + fixed spoken alert every FIRE_ALERT_INTERVAL_S
    seconds until the Arduino reports FIRE:0. Sentence is fixed/
    deterministic on purpose -- this is a safety alert, not a place
    for AI-generated phrasing (see project lessons on the AI dropping
    factual details)."""
    while True:
        with fire_lock:
            if not fire_active:
                break
        arduino.buzz(times=3)
        sentence = clean_ai_text(
            "Warning. Abnormal heat detected near the power cables. "
            "Investigate and address the source immediately."
        )
        log(f"  {sentence}", "error")
        audio_queue = queue_module.Queue()
        player_thread = threading.Thread(target=play_audio_queue, args=(audio_queue,))
        player_thread.start()
        tmp_path = generate_audio_to_file(sentence)
        audio_queue.put(tmp_path)
        audio_queue.put(None)
        player_thread.join()

        for _ in range(FIRE_ALERT_INTERVAL_S * 10):
            with fire_lock:
                if not fire_active:
                    return
            time.sleep(0.1)

arduino.register_fire_callback(_on_fire_state_change)
arduino.start_listener()

# --- LCD status display ---

LENOVO_TEMP_URL = config.get("CPU_TEMP_URL", "http://localhost:5002/cputemp")

LCD_FLAVOR_LINES = [
    "GlaDOS ONLINE",
    "SYSTEM INTEGRITY 100%",
    "MONITORING FOR SCIENCE",
    "ALL SUBJECTS ACCOUNTED FOR",
]

LCD_ROTATE_INTERVAL_S = 12

# -- Bedtime / sleep mode ------------------------------------------------
BEDTIME_HOUR, BEDTIME_MIN = 22, 0     # 10:00 PM
WAKETIME_HOUR, WAKETIME_MIN = 7, 0    # 7:00 AM

# -- Alarm / good morning -------------------------------------------------
ALARM_HOUR, ALARM_MIN = 7, 0          # fires good_morning() once daily

INACTIVITY_TIMEOUT_S = 5 * 60         # 5 minutes

FRAME_DIM_SCRIPT   = os.path.join(SCRIPT_DIR, "frame_dim.sh")
FRAME_UNDIM_SCRIPT = os.path.join(SCRIPT_DIR, "frame_undim.sh")

sleep_lock = threading.Lock()
sleep_active = False
sleep_reason = None  # "nigt" or "inactivity"
last_activity = [time.time()]


WLR_OUTPUT = "HDMI-A-1"  # confirmed via `wlr-randr` -- update if the port/monitor changes


def blank_main_screen():
    """Turns the physical display output off via wlr-randr, without
    touching the process itself -- tkinter keeps running, the system
    stays fully alive, only the monitor output is cut. This Pi runs a
    Wayland compositor (labwc), not X11 -- `xset`/`xrandr` don't apply
    here at all, hence wlr-randr instead."""
    try:
        subprocess.run(["wlr-randr", "--output", WLR_OUTPUT, "--off"], timeout=5)
    except Exception as e:
        print(f"Main screen blank error: {e}")


def unblank_main_screen():
    """Re-enables the display output."""
    try:
        subprocess.run(["wlr-randr", "--output", WLR_OUTPUT, "--on"], timeout=5)
    except Exception as e:
        print(f"Main screen unblank error: {e}")


def blank_frame():
    try:
        subprocess.run(["bash", FRAME_DIM_SCRIPT], timeout=15)
    except Exception as e:
        print(f"Frame dim error: {e}")


def unblank_frame():
    try:
        subprocess.run(["bash", FRAME_UNDIM_SCRIPT], timeout=15)
    except Exception as e:
        print(f"Frame undim error: {e}")


def enter_sleep_mode(reason):
    """Puts the whole system to sleep: mic muted, all audio muted, main
    display and frame blanked black, and Arduino power cut entirely
    (so its LEDs/LCD backlight aren't left idling and wasting power).
    Used for both bedtime and 5-minute inactivity timeout."""
    global sleep_active, sleep_reason
    with sleep_lock:
        if sleep_active:
            return
        sleep_active = True
        sleep_reason = reason
    print(f"Entering sleep mode ({reason}).")
    log(f"Entering sleep mode ({reason}).", "system")
    set_silent(True)
    set_mic_muted(True)
    blank_main_screen()
    blank_frame()
    arduino.power_off()


def exit_sleep_mode():
    global sleep_active, sleep_reason
    with sleep_lock:
        if not sleep_active:
            return
        sleep_active = False
        sleep_reason = None
    # Restart the inactivity timer, or a stale one puts us straight back
    # to sleep (e.g. right after the 7 AM wake-up).
    last_activity[0] = time.time()
    print("Exiting sleep mode.")
    set_mic_muted(False)
    set_silent(False)
    unblank_main_screen()
    unblank_frame()
    arduino.power_on()
    log("Sleep mode ended.", "system")


def bedtime_schedule_loop():
    """Enters sleep mode for the whole 10 PM - 7 AM bedtime window,
    exits it automatically at 7 AM. Only acts on actual state
    transitions, same debounce-on-change pattern used elsewhere."""
    last_state = None
    bedtime_start_min = BEDTIME_HOUR * 60 + BEDTIME_MIN
    wake_min = WAKETIME_HOUR * 60 + WAKETIME_MIN
    while True:
        now = datetime.now()
        current_min = now.hour * 60 + now.minute
        # window wraps past midnight (e.g. 22:00 -> 07:00)
        should_sleep = current_min >= bedtime_start_min or current_min < wake_min
        if should_sleep != last_state:
            if should_sleep:
                enter_sleep_mode("bedtime")
            else:
                exit_sleep_mode()
            last_state = should_sleep
        time.sleep(30)


def inactivity_monitor_loop():
    """Sleeps the system after INACTIVITY_TIMEOUT_S seconds with no
    keyboard/voice activity. Does nothing if already asleep (bedtime
    already covers that case)."""
    while True:
        time.sleep(5)
        with sleep_lock:
            if sleep_active:
                continue
        if time.time() - last_activity[0] >= INACTIVITY_TIMEOUT_S:
            enter_sleep_mode("inactivity")


def activity_watcher_loop():
    """Consumes keypress events pushed from display.py. Any key hit
    wakes the system if it was put to sleep due to inactivity (bedtime
    sleep is not woken by a keypress -- it only ends at 7 AM)."""
    while True:
        activity_queue.get()
        mark_activity()


def mark_activity():
    """Any use of the system (key, typed/web command, wake word) restarts
    the inactivity timer and ends inactivity sleep."""
    last_activity[0] = time.time()
    with sleep_lock:
        active, reason = sleep_active, sleep_reason
    if active and reason == "inactivity":
        exit_sleep_mode()


def good_morning():
    """Wakes the system (if asleep) and runs the weather + news reports
    back to back."""
    print("Good morning sequence triggered.")
    log("Good morning.", "system")
    exit_sleep_mode()
    weather_report()
    news_report()


def alarm_schedule_loop():
    """Fires good_morning() once per day at ALARM_HOUR:ALARM_MIN."""
    last_trigger_date = None
    while True:
        now = datetime.now()
        if (now.hour, now.minute) == (ALARM_HOUR, ALARM_MIN) and last_trigger_date != now.date():
            last_trigger_date = now.date()
            good_morning()
        time.sleep(20)

def _get_pi_temp_f():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            millideg = int(f.read().strip())
        c = millideg / 1000.0
        return f"PI CPU: {c * 9 / 5 + 32:.1f}F"
    except Exception as e:
        print("Pi temp read error:", e)
        return "PI CPU: N/A"

def _get_lenovo_temp_f():
    try:
        r = requests.get(LENOVO_TEMP_URL, timeout=3)
        r.raise_for_status()
        data = r.json()
        return f"LENOVO CPU: {data['temp_f']:.1f}F"
    except Exception as e:
        print("Lenovo temp fetch error:", e)
        return "LENOVO CPU: N/A"

def _get_flavor_text():
    return random.choice(LCD_FLAVOR_LINES)

def _get_time_str():
    now_str = datetime.now().strftime("%I:%M %p").lstrip("0")
    return f"TIME: {now_str}"

_lcd_getters = [_get_pi_temp_f, _get_lenovo_temp_f, _get_flavor_text, _get_time_str]

def lcd_content_loop():
    idx = 0
    while True:
        # Skip while Arduino power is cut (bedtime/sleep) -- nothing to
        # write to, and it would otherwise spam failed reconnect attempts.
        if arduino.is_powered():
            text = _lcd_getters[idx % len(_lcd_getters)]()
            arduino.lcd_set_text(text)
            idx += 1
        time.sleep(LCD_ROTATE_INTERVAL_S)

# NOTE: LCD backlight scheduling (previously its own loop) is now
# subsumed by bedtime_schedule_loop below. cutting Arduino power
# during bedtime/sleep turns the backlight off along with everything
# else, so a separate backlight-only schedule is no longer needed.

threading.Thread(target=lcd_content_loop, daemon=True).start()
threading.Thread(target=bedtime_schedule_loop, daemon=True).start()
threading.Thread(target=inactivity_monitor_loop, daemon=True).start()
threading.Thread(target=activity_watcher_loop, daemon=True).start()
threading.Thread(target=alarm_schedule_loop, daemon=True).start()

print("Audio stream opened. Listening for 'Hey GlaDOS'...")

SILENCE_TIMEOUT = 2.5
SILENCE_THRESHOLD = 900

def record_until_silence(audio_stream, chunk, sample_rate):
    #Record audio,stopping after SILENCE_TIMEOUT seconds of silence
    frames = []
    silent_chunks = 0
    chunks_for_timeout = int((sample_rate / chunk) * SILENCE_TIMEOUT)
    
    while True:
        data = audio_stream.read(chunk, exception_on_overflow=False)
        frames.append(data)
        #calculate RMS of this chunk
        shorts = struct.unpack(f"{len(data) // 2}h", data)
        rms = (sum(s *s for s in shorts) / len(shorts)) ** 0.5
        if rms < SILENCE_THRESHOLD:
            silent_chunks += 1
        else:
            silent_chunks = 0
        if silent_chunks >= chunks_for_timeout:
            break
        
    return frames

def _contains_wake_word(text: str) -> bool:
    text=text.lower().strip()
    return any(ww in text for ww in WAKE_WORDS)

def keyboard_input_loop():
    while True:	
        try:
            text = input_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        if not text.strip():
            continue
        print(f"Keyboard: {text}")
        mark_activity()
        matched = False
        for noun, details in nouns.items():
            if noun in text.lower():
                print(f"Matched command: {noun}")
                details["action"]()
                matched = True
                break
        if not matched:
            ask_ai(text, display_callback=log)

kb_thread = threading.Thread(target=keyboard_input_loop, daemon=True)
kb_thread.start()

def voice_loop():
    try:
        while True:
            data = audio_stream.read(CHUNK, exception_on_overflow=False)

            if mic_muted:
                # Still drain the stream to avoid overflow, but skip all
                # wake-word processing, as system is asleep (night or
                # inactivity timeout) and deliberately inaccessible by
                # voice until woken (keypress, for inactivity; 7 AM for
                # bedtime).
                continue

            if wake_recognizer.AcceptWaveform(data):
                result = json.loads(wake_recognizer.Result())
            else:
                result = json.loads(wake_recognizer.PartialResult())

            heard = result.get("text", result.get("partial", ""))
            if _contains_wake_word(heard):
                wake_recognizer.Reset()
                print(f"Wake word detected! Heard '{heard}'")
                log("Wake word detected...", "system")
                mark_activity()
                if not silent_mode:
                    play_listening_sound(random.choice(listening_lines))
                # RESPONSE TRIGGERED
                frames = record_until_silence(audio_stream, CHUNK, SAMPLE_RATE)

                print(f"Captured {len(frames)} chunks of audio")
                raw_data = b"".join(frames)
                audio_data = sr.AudioData(raw_data, SAMPLE_RATE, 2)
                try:
                    text = recognizer.recognize_google(audio_data)
                    print("You said:", text)
                    log(f"You: {text}", "user")

                    matched = False
                    for noun, details in nouns.items():
                        if noun in text.lower():
                            print(f"Matched command: {noun}")
                            log(f"Command: {noun}", "system")
                            details["action"]()
                            matched = True
                            break

                    if not matched:
                        ask_ai(text, display_callback=log)

                except sr.UnknownValueError:
                    print("Could not understand audio.")
                    log("Could not understand audio.", "system")
                except sr.RequestError as e:
                    print(f"Google API Error: {e}")
                    log(f"Google API Error: {e}", "system")

    except KeyboardInterrupt:
        print("Shutting down...")
    finally:
        audio_stream.stop_stream()
        audio_stream.close()
        pa.terminate()

voice_thread = threading.Thread(target=voice_loop, daemon=True)
voice_thread.start()

root = build_window()
root.mainloop()
