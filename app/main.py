"""Local TinyASR speech-to-text server with an OpenAI-compatible API.

Designed for OpenWhisper's "Custom server" option. Audio never leaves this
computer: the server binds to 127.0.0.1 by default and the model files are
loaded from disk with ``offline=True``.

Configuration (environment variables):
    TINYASR_MODEL      Path to the .tzf / .tzf.gz model file.
    TINYASR_VAD        Path to the silero_vad.onnx / .onnx.gz file.
    TINYASR_LANGUAGES  Comma-separated default languages (default "fa,en").
    TINYASR_THREADS    Native threads, 1..64 (default 2).
    PORT               Port to listen on (default 8001).
"""

from __future__ import annotations

import logging
import os
import tempfile
import threading
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, PlainTextResponse

logger = logging.getLogger("tinyasr-openwhisper")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_ID = "tinyasr-en-fa"
MAX_UPLOAD_BYTES = 64 * 1024 * 1024  # 64 MiB; OpenWhisper chunks at ~23 MiB.


@dataclass(frozen=True)
class Config:
    model_path: Path
    vad_path: Path
    languages: tuple[str, ...]
    threads: int
    port: int

    @classmethod
    def from_env(cls) -> "Config":
        languages = tuple(
            code.strip().lower()
            for code in os.environ.get("TINYASR_LANGUAGES", "fa,en").split(",")
            if code.strip()
        ) or ("fa", "en")
        try:
            threads = int(os.environ.get("TINYASR_THREADS", "2"))
        except ValueError:
            threads = 2
        threads = min(64, max(1, threads))
        try:
            port = int(os.environ.get("PORT", "8001"))
        except ValueError:
            port = 8001
        return cls(
            model_path=Path(
                os.environ.get(
                    "TINYASR_MODEL", PROJECT_ROOT / "models" / "en-fa.tzf.gz"
                )
            ),
            vad_path=Path(
                os.environ.get(
                    "TINYASR_VAD", PROJECT_ROOT / "models" / "silero_vad.onnx.gz"
                )
            ),
            languages=languages,
            threads=threads,
            port=port,
        )


def _error(status: int, message: str) -> JSONResponse:
    """OpenAI-style error body."""
    return JSONResponse(
        status_code=status,
        content={"error": {"message": message, "type": "invalid_request_error"}},
    )


def _join_words(words) -> str:
    return "".join(
        (" " if i and not getattr(word, "join", False) else "") + word.text
        for i, word in enumerate(words)
    )


def create_app(config: Optional[Config] = None) -> FastAPI:
    config = config or Config.from_env()
    state: dict = {"model": None, "languages": config.languages}
    # The native model is shared; serialize calls so concurrent OpenWhisper
    # chunk uploads cannot race inside the engine.
    native_lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        for label, path in (("model", config.model_path), ("VAD", config.vad_path)):
            if not path.is_file():
                raise RuntimeError(
                    f"TinyASR {label} file not found: {path}\n"
                    "Run install.bat first (it downloads the model files), or set "
                    "TINYASR_MODEL / TINYASR_VAD to existing files."
                )
        try:
            import tinyasr
        except ImportError as exc:  # pragma: no cover - environment problem
            raise RuntimeError(
                "The 'tinyasr' package is not installed in this Python. "
                "Run install.bat first."
            ) from exc
        logger.info("Loading TinyASR model from %s ...", config.model_path)
        # Always pass vad + offline=True: otherwise tinyasr would try to
        # download the VAD into its cache on first use.
        model = tinyasr.Model(
            str(config.model_path),
            vad=str(config.vad_path),
            offline=True,
            threads=config.threads,
        )
        state["model"] = model
        model_languages = tuple(
            code.lower() for code in getattr(model, "languages", ()) or ()
        )
        if model_languages:
            state["languages"] = model_languages
        logger.info("Model loaded. Languages: %s", ", ".join(state["languages"]))
        yield
        state["model"] = None

    app = FastAPI(title="TinyASR for OpenWhisper", version="1.0.0", lifespan=lifespan)
    app.state.config = config
    app.state.runtime = state

    @app.get("/health")
    async def health():
        return {
            "status": "ok",
            "model_loaded": state["model"] is not None,
            "model": MODEL_ID,
            "languages": list(state["languages"]),
        }

    @app.get("/v1/models")
    async def list_models():
        return {
            "object": "list",
            "data": [
                {
                    "id": MODEL_ID,
                    "object": "model",
                    "created": 1700000000,
                    "owned_by": "tinyasr-openwhisper-windows",
                }
            ],
        }

    def parse_languages(raw: Optional[str]) -> Optional[list[str]]:
        """None -> error sentinel handled by caller via ValueError."""
        if raw is None or not raw.strip() or raw.strip().lower() == "auto":
            # OpenWhisper omits language (Persian is not selectable in its
            # UI), so default to fa+en and let the engine pick per segment.
            return list(config.languages)
        codes = [c.strip().lower() for c in raw.split(",") if c.strip()]
        if not codes or codes == ["auto"]:
            return list(config.languages)
        allowed = set(state["languages"])
        invalid = [c for c in codes if c not in allowed]
        if invalid:
            raise ValueError(
                f"unsupported language(s): {', '.join(invalid)}; "
                f"model languages: {', '.join(sorted(allowed))}"
            )
        return codes

    def transcribe_file(path: str, languages: list[str]):
        with native_lock:
            return state["model"].transcribe(path, language=languages)

    @app.post("/v1/audio/transcriptions")
    async def transcriptions(
        request: Request,
        file: UploadFile = File(...),
        model: str = Form(MODEL_ID),
        language: Optional[str] = Form(None),
        response_format: str = Form("json"),
        prompt: Optional[str] = Form(None),
        temperature: Optional[float] = Form(None),
    ):
        # model/prompt/temperature are accepted for OpenAI compatibility and
        # intentionally ignored (single local model; no prompt support).
        del model, prompt, temperature
        if state["model"] is None:
            return _error(503, "model is not loaded yet")
        fmt = (response_format or "json").strip().lower()
        if fmt not in ("json", "text", "verbose_json"):
            return _error(
                400,
                f"unsupported response_format {response_format!r}; "
                "use json, text or verbose_json",
            )
        try:
            languages = parse_languages(language)
        except ValueError as exc:
            return _error(400, str(exc))

        # Read with a hard size cap instead of trusting Content-Length.
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                return _error(413, "audio file is too large (limit 64 MiB)")
            chunks.append(chunk)
        if total == 0:
            return _error(400, "audio file is empty")

        suffix = Path(file.filename or "").suffix.lower()
        if not suffix or len(suffix) > 10 or not suffix[1:].isalnum():
            suffix = ".wav"
        tmp_path: Optional[str] = None
        try:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=suffix, prefix="tinyasr-"
            ) as tmp:
                for chunk in chunks:
                    tmp.write(chunk)
                tmp_path = tmp.name
            try:
                result = await run_in_threadpool(
                    transcribe_file, tmp_path, languages
                )
            except Exception as exc:  # corrupt/unsupported audio, engine error
                logger.warning("Transcription failed: %s", exc)
                return _error(400, f"could not transcribe audio: {exc}")
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        text = getattr(result, "text", "") or ""
        if fmt == "text":
            return PlainTextResponse(text)
        if fmt == "json":
            return {"text": text}

        # verbose_json: build real segments from pieces/words.
        pieces = getattr(result, "pieces", ()) or ()
        words = getattr(result, "words", ()) or ()
        segments = []
        for index, piece in enumerate(pieces):
            piece_words = getattr(piece, "words", ()) or ()
            if not piece_words:
                continue
            segments.append(
                {
                    "id": index,
                    "start": piece_words[0].start,
                    "end": piece_words[-1].end,
                    "text": _join_words(piece_words),
                    "language": getattr(piece, "language", None),
                }
            )
        duration = max((word.end for word in words), default=0.0)
        detected = segments[0]["language"] if segments else (
            languages[0] if len(languages) == 1 else None
        )
        return {
            "task": "transcribe",
            "language": detected,
            "duration": duration,
            "text": text,
            "segments": segments,
            "words": [
                {"word": word.text, "start": word.start, "end": word.end}
                for word in words
            ],
        }

    return app


app = create_app()


def main() -> None:
    import uvicorn

    logging.basicConfig(level=logging.INFO)
    config = app.state.config
    uvicorn.run(app, host="127.0.0.1", port=config.port, log_level="info")


if __name__ == "__main__":
    main()
