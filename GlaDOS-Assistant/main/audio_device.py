# -*- coding: utf-8 -*-
import time
import pyaudio

DEVICE_NAME_HINT = "GoMic"   # substring match, adjust if needed
SAMPLE_RATE = 16000
CHUNK = 4000

RECONNECT_RETRY_DELAY = 1.0
RECONNECT_MAX_DELAY = 10.0


def find_device_index(pa, name_hint=DEVICE_NAME_HINT):
    """Return the index of the first input device whose name contains
    name_hint. Falls back to None if not found (caller decides what to do)."""
    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        if info.get("maxInputChannels", 0) > 0 and name_hint.lower() in info.get("name", "").lower():
            print(f"Found input device '{info['name']}' at index {i}")
            return i
    print(f"No input device matching '{name_hint}' found.")
    return None


def open_stream(pa, name_hint=DEVICE_NAME_HINT, sample_rate=SAMPLE_RATE, chunk=CHUNK):
    """Open a stream on the device matching name_hint. Raises OSError if
    no matching device exists or it can't be opened."""
    index = find_device_index(pa, name_hint)
    if index is None:
        raise OSError(f"Input device '{name_hint}' not found")
    return pa.open(
        rate=sample_rate,
        channels=1,
        format=pyaudio.paInt16,
        input=True,
        input_device_index=index,
        frames_per_buffer=chunk,
    )


class ResilientAudioStream:
    """Wraps a pyaudio stream + device (re)discovery. read() auto-recovers
    from disconnects by re-scanning devices and reopening the stream,
    with exponential backoff. Use like a normal stream object: .read(chunk)."""

    def __init__(self, pa, name_hint=DEVICE_NAME_HINT, sample_rate=SAMPLE_RATE, chunk=CHUNK):
        self.pa = pa
        self.name_hint = name_hint
        self.sample_rate = sample_rate
        self.chunk = chunk
        self.stream = None
        self._connect(initial=True)

    def _connect(self, initial=False):
        delay = RECONNECT_RETRY_DELAY
        while True:
            try:
                if self.stream is not None:
                    try:
                        self.stream.stop_stream()
                        self.stream.close()
                    except Exception:
                        pass
                self.stream = open_stream(self.pa, self.name_hint, self.sample_rate, self.chunk)
                if not initial:
                    print("Audio device reconnected.")
                return
            except OSError as e:
                print(f"Audio device unavailable ({e}). Retrying in {delay:.1f}s...")
                time.sleep(delay)
                delay = min(delay * 1.5, RECONNECT_MAX_DELAY)

    def read(self, chunk, exception_on_overflow=False):
        try:
            return self.stream.read(chunk, exception_on_overflow=exception_on_overflow)
        except (OSError, IOError) as e:
            print(f"Audio read error ({e}). Reconnecting to input device...")
            self._connect()
            # after reconnecting, return silence for this cycle rather than
            # recursing indefinitely on a still-bad device
            return b"\x00" * (chunk * 2)

    def stop_stream(self):
        try:
            self.stream.stop_stream()
        except Exception:
            pass

    def close(self):
        try:
            self.stream.close()
        except Exception:
            pass