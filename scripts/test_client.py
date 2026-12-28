"""Smoke-test the local server (stdlib only): health, models, transcription."""

from __future__ import annotations

import io
import json
import sys
import urllib.error
import urllib.request
import uuid
import wave

BASE = "http://127.0.0.1:8001"


def get_json(path: str):
    with urllib.request.urlopen(BASE + path, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def silent_wav(seconds: float = 1.0, rate: int = 16000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"\x00\x00" * int(seconds * rate))
    return buffer.getvalue()


def post_transcription(audio: bytes):
    boundary = "----tinyasr" + uuid.uuid4().hex
    parts = []
    for name, value in (("model", "tinyasr-en-fa"), ("response_format", "json")):
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    parts.append(
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="silence.wav"\r\n'
        "Content-Type: audio/wav\r\n\r\n".encode()
        + audio
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    request = urllib.request.Request(
        BASE + "/v1/audio/transcriptions",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    try:
        health = get_json("/health")
        print("health:", health)
        models = get_json("/v1/models")
        print("models:", [item["id"] for item in models.get("data", [])])
        result = post_transcription(silent_wav())
        print("transcription of 1s silence:", result)
    except (urllib.error.URLError, OSError) as exc:
        print(
            "سرور جواب نمی‌دهد. اول start.bat را اجرا کنید، بعد دوباره test.bat.\n"
            f"The server is not answering ({exc}). Run start.bat first, "
            "then test.bat again.",
            file=sys.stderr,
        )
        return 1
    print("تست موفق بود. / Test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
