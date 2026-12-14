# -*- coding: utf-8 -*-
"""
GLaDOS TTS server -- runs on the LENOVO, not the Pi.

Same pattern as the Ollama move: instead of the Pi synthesizing audio
locally (slow, on Pi 3 hardware), it sends text over the ethernet link
and gets WAV bytes back. The model is loaded ONCE at startup and kept
warm in memory, same as before, just on a faster machine.

A VOICE MODEL IS REQUIRED and is not included. You need a VITS/Piper model
in ONNX format, packaged for sherpa-onnx. See MODELS.txt.

Run directly to test:
    python3 tts_server.py

Then from the Pi:
    curl -X POST http://SERVER_IP:5002/tts -H "Content-Type: application/json" \
         -d '{"text": "Hello, test subject."}' --output test.wav
"""

import io
import os
import wave
import psutil
import numpy
import sherpa_onnx
from flask import Flask, request, Response, abort

# -- Config ------------------------------------------------------------------
# You must supply a voice model (see MODELS.txt). Put the .onnx file,
# tokens.txt and espeak-ng-data/ next to this script, and set TTS_MODEL to
# the .onnx filename if yours is different.
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH  = os.path.join(BASE_DIR, os.environ.get("TTS_MODEL", "en_US-glados.onnx"))
TOKENS_PATH = os.path.join(BASE_DIR, "tokens.txt")
ESPEAK_DATA = os.path.join(BASE_DIR, "espeak-ng-data")

LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = 5002

# -- Load model once at startup -----------------------------------------------
print("Initializing TTS on Lenovo...")
tts = sherpa_onnx.OfflineTts(
    sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            vits=sherpa_onnx.OfflineTtsVitsModelConfig(
                model=MODEL_PATH,
                lexicon="",
                tokens=TOKENS_PATH,
                data_dir=ESPEAK_DATA,
            ),
            provider="cpu",
            num_threads=4,
        ),
        max_num_sentences=1,
    )
)
print("TTS ready.")

app = Flask(__name__)


@app.route("/tts", methods=["POST"])
def synthesize():
    data = request.get_json(force=True, silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        abort(400, description="no text provided")

    audio = tts.generate(text, sid=0, speed=1.0)
    samples = numpy.array(audio.samples)
    samples = (samples * 32767).astype(numpy.int16)

    # Build the WAV in memory -- no temp files needed on this side.
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(audio.sample_rate)
        wf.writeframes(samples.tobytes())

    return Response(buf.getvalue(), mimetype="audio/wav")


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}

@app.route("/cputemp", methods=["GET"])
def cputemp():
    try:
        temps = psutil.sensors_temperatures()
        if not temps:
            return {"error": "no sensors found"}, 500
        # Grab the first available sensor reading -- adjust the key
        # (e.g. "coretemp", "k10temp") if this picks the wrong one on
        # your specific hardware; print(temps.keys()) once to check.
        first_key = next(iter(temps))
        temp_c = temps[first_key][0].current
        temp_f = temp_c * 9 / 5 + 32
        return {"temp_c": temp_c, "temp_f": temp_f}
    except Exception as e:
        return {"error": str(e)}, 500
 


if __name__ == "__main__":
    # threaded=True so /health doesn't block behind a synth in progress.
    # The Pi only ever sends one sentence at a time, so no real concurrency
    # to worry about.
    app.run(host=LISTEN_HOST, port=LISTEN_PORT, threaded=True)
