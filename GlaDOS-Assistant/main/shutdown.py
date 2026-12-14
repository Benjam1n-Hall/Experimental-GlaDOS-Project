# -*- coding: utf-8 -*-
import config
import os
import threading
import subprocess
import speech_recognition as sr
from tts import play_listening_sound
import time

SHUTDOWN_PASSPHRASE = config.get("SHUTDOWN_PASSPHRASE").strip().lower()
SHUTDOWN_CONFIRM_VOICE = os.path.join(config.RESOURCES_DIR, "glados_are_you_sure_1.wav")
SHUTDOWN_AUTHORIZE_VOICE = os.path.join(config.RESOURCES_DIR, "glados_authorize_shutdown.wav")
ANNOUNCER_PASSPHRASE_ACCEPTED = os.path.join(config.RESOURCES_DIR, "passphrase_accepted_announcer_final.wav")
ANNOUNCER_SHUTDOWN_MESSAGE = os.path.join(config.RESOURCES_DIR, "announcer_shutdownmessage_final.wav")


def _record_until_event(audio_stream, chunk, stop_event):
    """Record audio chunks into a list until stop_event is set."""
    frames = []
    while not stop_event.is_set():
        data = audio_stream.read(chunk, exception_on_overflow=False)
        frames.append(data)
    return frames


def shutdown_sequence(audio_stream, pa, recognizer, sample_rate, chunk):
    """Multi-step shutdown: confirm -> passphrase -> power off."""
    
    # ------------------------------------------------------------------ #
    # Step 1: "Are you sure?" voiceline
    # ------------------------------------------------------------------ #
    play_listening_sound(SHUTDOWN_CONFIRM_VOICE)
    print("Awaiting verbal confirmation -- say 'yes', then press ENTER...")

    # ------------------------------------------------------------------ #
    # Step 2: Record confirmation
    # ------------------------------------------------------------------ #
    confirm_stop = threading.Event()
    confirm_frames = []

    def _record_confirm():
        nonlocal confirm_frames
        confirm_frames = _record_until_event(audio_stream, chunk, confirm_stop)

    confirm_thread = threading.Thread(target=_record_confirm)
    confirm_thread.start()
    input()                     # block until ENTER
    confirm_stop.set()
    confirm_thread.join()

    raw = b"".join(confirm_frames)
    audio_data = sr.AudioData(raw, sample_rate, 2)

    try:
        heard = recognizer.recognize_google(audio_data).lower().strip()
        print(f"Confirmation heard: '{heard}'")
    except (sr.UnknownValueError, sr.RequestError):
        heard = ""

    if "yes" not in heard:
        print("Shutdown aborted -- confirmation not received.")
        return

    # ------------------------------------------------------------------ #
    # Step 3: Passphrase prompt (text only now)
    # ------------------------------------------------------------------ #
    play_listening_sound(SHUTDOWN_AUTHORIZE_VOICE)
    print("Please type the passphrase to authorize full system shutdown.")

    # ------------------------------------------------------------------ #
    # Step 4: Typed passphrase only
    # ------------------------------------------------------------------ #
    typed = input("Passphrase (typed): ").strip().lower()

    if SHUTDOWN_PASSPHRASE and typed == SHUTDOWN_PASSPHRASE:
        # ------------------------------------------------------------------ #
        # Step 5: Execute shutdown
        # ------------------------------------------------------------------ #
        print(f"Passphrase accepted (typed). Initiating full system shutdown...")



        # Play announcement sounds
        subprocess.run(["aplay", ANNOUNCER_PASSPHRASE_ACCEPTED])
        subprocess.run(["aplay", ANNOUNCER_SHUTDOWN_MESSAGE])
        
        # Clean up audio resources
        try:
            audio_stream.stop_stream()
            audio_stream.close()
        except Exception:
            pass

        pa.terminate()

        # Final graceful shutdown
        subprocess.run(["sudo", "systemctl", "poweroff"])

    else:
        print("Incorrect passphrase. Shutdown aborted.")