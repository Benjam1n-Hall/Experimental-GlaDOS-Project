import config
from tts import generate_audio_to_file, play_audio_queue, clean_ai_text, split_into_sentences
import requests
import threading
import queue
import re
import json

OLLAMA_URL = config.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = "glados"

def stream_ai_response(prompt):
    data = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": True,
    }
    return requests.post(
        OLLAMA_URL,
        json=data, stream=True, timeout=30
    )

def parse_stream(response, audio_queue, display_callback=None):
    buffer = ""
    for line in response.iter_lines():
        if not line:
            continue
        try:
            chunk = json.loads(line.decode("utf-8"))
            # ollama uses "response" field, done signalled by "done": true
            delta = chunk.get("response", "")
            if not delta:
                if chunk.get("done"):
                    break
                continue
            buffer += delta
            stripped = buffer.strip()
            # Don't treat a trailing period as sentence-end if it's part of
            # a decimal number still streaming in (e.g. "91." before "8F").
            decimal_in_progress = re.search(r'\d\.$', stripped)
            if re.search(r'[.!?]', buffer) and not decimal_in_progress:
                sentences = split_into_sentences(buffer)
                if not sentences:
                    continue
                if not re.search(r'[.!?]$', stripped):
                    buffer = sentences[-1]
                    sentences = sentences[:-1]
                else:
                    buffer = ""
                for sentence in sentences:
                    sentence = clean_ai_text(sentence)
                    print("AI sentence:", sentence)
                    if display_callback:
                        display_callback(f"  {sentence}", "glados")
                    tmp_path = generate_audio_to_file(sentence)
                    audio_queue.put(tmp_path)
        except Exception as e:
            print("parse_stream error:", e)
            continue

    if buffer.strip():
        buffer = clean_ai_text(buffer)
        print("AI sentence:", buffer)
        if display_callback:
            display_callback(f"  {buffer}", "glados")
        tmp_path = generate_audio_to_file(buffer)
        audio_queue.put(tmp_path)

def ask_ai_get_text(prompt, timeout=15):
    """Non-streaming, non-spoken: returns generated text directly (no TTS, no display log).
    Used for short flavor lines that get spoken separately by the caller."""
    try:
        data = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": True}
        response = requests.post(OLLAMA_URL, json=data, stream=True, timeout=timeout)
        full_text = ""
        for line in response.iter_lines():
            if not line:
                continue
            try:
                chunk = json.loads(line.decode("utf-8"))
                full_text += chunk.get("response", "")
                if chunk.get("done"):
                    break
            except Exception:
                continue
        return clean_ai_text(full_text)
    except Exception as e:
        print("ask_ai_get_text error:", e)
        return ""

def ask_ai(prompt, silent=False, display_callback=None):
    print("Sending to ollama:", prompt)
    try:
        response = stream_ai_response(prompt)

        if silent:
            full_text = ""
            for line in response.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line.decode("utf-8"))
                    delta = chunk.get("response", "")
                    full_text += delta
                    if chunk.get("done"):
                        break
                except Exception:
                    continue
            cleaned = clean_ai_text(full_text)
            print("GLaDOS:", cleaned)
            if display_callback:
                display_callback(f"  {cleaned}", "glados")
            return

        audio_queue = queue.Queue()
        player_thread = threading.Thread(target=play_audio_queue, args=(audio_queue,))
        player_thread.start()

        parse_stream(response, audio_queue, display_callback)

        audio_queue.put(None)
        player_thread.join()

    except Exception as e:
        print("Ollama error:", e)
        print("I couldn't reach the AI.")