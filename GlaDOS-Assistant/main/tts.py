# -*- coding: utf-8 -*-
import config
import subprocess
import tempfile
import requests
import os
import re

LENOVO_TTS_URL = config.get("TTS_URL", "http://localhost:5002/tts")

# Global output mute flag. Gates actual playback only -- audio is still
# generated (TTS call still happens) so callers don't need special-case
# logic; muting all output here (instead of skipping requests upstream)
# is what keeps silent mode, bedtime, and sleep mode consistent across
# every caller (ask_ai, weather_report, news_report, alerts, etc).
_muted = False

# Under systemd there is no login session, so XDG_RUNTIME_DIR is unset and
# aplay can't find the desktop user's PipeWire/PulseAudio server.
os.environ.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")


def _play(path):
    """Play a WAV, and say so in the log if it can't be heard."""
    if _muted:
        print(f"Audio muted (silent/sleep mode), skipping: {path}")
        return
    result = subprocess.run(["aplay", path], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"aplay failed ({result.returncode}): {result.stderr.strip()}")


def set_muted(value):
    global _muted
    _muted = value


def is_muted():
    return _muted


def split_into_sentences(text):
    # Split on . ! ? but keep punctuation attached
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    # Filter out empty strings
    return [s for s in sentences if s.strip()]


def generate_audio_to_file(sentence):
    """Ask the Lenovo's TTS server to synthesize `sentence`, save the
    returned WAV bytes to a temp file on the Pi, and return that path."""
    resp = requests.post(LENOVO_TTS_URL, json={"text": sentence}, timeout=15)
    resp.raise_for_status()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(resp.content)
        tmp_path = f.name

    return tmp_path


def clean_ai_text(text):
    text = re.sub(r'\s+', ' ', text)
    text = text.replace("\u2014", " ")
    return text.strip()


def play_listening_sound(path):
    _play(path)


def play_audio_queue(audio_queue):
    while True:
        tmp_path = audio_queue.get()
        if tmp_path is None:
            break
        _play(tmp_path)
        os.remove(tmp_path)
