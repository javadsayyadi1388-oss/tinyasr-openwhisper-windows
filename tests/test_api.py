"""API tests with a fake tinyasr module (no native engine or model needed)."""

from __future__ import annotations

import os
import sys
import types
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Dummy model files so the lifespan file checks pass; the fake Model never
# reads them. Set env before importing the app.
import tempfile

_TMP = Path(tempfile.mkdtemp(prefix="tinyasr-test-models-"))
(_TMP / "en-fa.tzf.gz").write_bytes(b"dummy")
(_TMP / "silero_vad.onnx.gz").write_bytes(b"dummy")
os.environ["TINYASR_MODEL"] = str(_TMP / "en-fa.tzf.gz")
os.environ["TINYASR_VAD"] = str(_TMP / "silero_vad.onnx.gz")

CALLS: dict = {}


@dataclass
class Word:
    text: str
    start: float
    end: float
    join: bool = False


@dataclass
class Piece:
    language: str
    words: tuple


@dataclass
class Result:
    pieces: tuple

    @property
    def words(self):
        return tuple(word for piece in self.pieces for word in piece.words)

    @property
    def text(self):
        return "".join(
            (" " if i and not word.join else "") + word.text
            for i, word in enumerate(self.words)
        )


class FakeModel:
    def __init__(self, model, *, vad=None, offline=False, threads=1):
        CALLS["init"] = {
            "model": model,
            "vad": vad,
            "offline": offline,
            "threads": threads,
        }

    @property
    def languages(self):
        return ("en", "fa")

    def transcribe(self, path, *, language=None):
        CALLS["language"] = language
        if Path(path).stat().st_size == 0:
            raise ValueError("empty")
        return Result(
            pieces=(
                Piece("fa", (Word("سلام", 0.0, 0.5), Word("دنیا", 0.5, 1.0))),
                Piece("en", (Word("hello", 1.0, 1.4),)),
            )
        )


fake_tinyasr = types.ModuleType("tinyasr")
fake_tinyasr.Model = FakeModel
sys.modules["tinyasr"] = fake_tinyasr

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def post(client, data=None, content=b"fake-audio-bytes"):
    return client.post(
        "/v1/audio/transcriptions",
        files={"file": ("audio.wav", content, "audio/wav")},
        data=data or {},
    )


def test_model_loaded_offline_with_vad(client):
    assert CALLS["init"]["offline"] is True
    assert CALLS["init"]["vad"].endswith("silero_vad.onnx.gz")


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_models(client):
    response = client.get("/v1/models")
    assert response.status_code == 200
    assert response.json()["data"][0]["id"] == "tinyasr-en-fa"


def test_transcribe_json_default_language_fa_en(client):
    response = post(client, {"model": "tinyasr-en-fa", "response_format": "json"})
    assert response.status_code == 200
    assert response.json() == {"text": "سلام دنیا hello"}
    # Language omitted (OpenWhisper Auto) -> server must ask for fa+en.
    assert CALLS["language"] == ["fa", "en"]


def test_transcribe_language_en_honored(client):
    response = post(client, {"language": "en"})
    assert response.status_code == 200
    assert CALLS["language"] == ["en"]


def test_transcribe_language_list(client):
    response = post(client, {"language": "fa,en"})
    assert response.status_code == 200
    assert CALLS["language"] == ["fa", "en"]


def test_transcribe_text_format(client):
    response = post(client, {"response_format": "text"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "سلام دنیا hello"


def test_transcribe_verbose_json(client):
    response = post(client, {"response_format": "verbose_json"})
    assert response.status_code == 200
    body = response.json()
    assert body["task"] == "transcribe"
    assert body["language"] == "fa"
    assert body["duration"] == pytest.approx(1.4)
    assert body["text"] == "سلام دنیا hello"
    assert len(body["segments"]) == 2
    assert body["segments"][0]["text"] == "سلام دنیا"
    assert body["segments"][1]["language"] == "en"
    assert body["words"][0]["word"] == "سلام"


def test_invalid_language_400(client):
    response = post(client, {"language": "de"})
    assert response.status_code == 400
    assert "error" in response.json()


def test_unknown_response_format_400(client):
    response = post(client, {"response_format": "srt"})
    assert response.status_code == 400


def test_empty_file_400(client):
    response = post(client, {}, content=b"")
    assert response.status_code == 400


def test_prompt_and_temperature_accepted(client):
    response = post(client, {"prompt": "TinyASR, OpenWhisper", "temperature": "0"})
    assert response.status_code == 200
