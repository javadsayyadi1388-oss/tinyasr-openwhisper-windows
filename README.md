# 🎙️ TinyASR for OpenWhisper on Windows — Persian & English, fully offline

[فارسی](README.fa.md) | [English](README.md)

Persian and English speech-to-text on your own computer — no internet
needed, and your audio is never sent to any server. This project runs the
[TinyASR](https://github.com/dkaraush/tinyasr) engine as a small local
server that [OpenWhisper](https://github.com/Knuckles92/OpenWhisper) can
use as a Custom server.

## ✨ Features

- 🇮🇷🇬🇧 Automatic Persian/English detection with the bilingual `en-fa` model
- 🔒 Audio and transcripts never leave your PC; the server only listens
  on `127.0.0.1` (this computer itself)
- 📴 Fully offline after the first install
- 🖱️ Double-click install; no admin rights, no EXE installer
- 🧩 OpenAI-compatible audio API, so it also works with any app that
  accepts a custom OpenAI-compatible server
- ⏱️ `verbose_json` output with word timestamps and per-segment language

## ✅ Requirements

- Windows 10 or 11, 64-bit (x64)
- [Python 3.12 or newer, 64-bit](https://www.python.org/downloads/windows/) —
  tick **Add python.exe to PATH** during setup
- Internet **for the first install only** (packages + models, roughly
  100 MB in total). After that, everything works offline.
- [OpenWhisper](https://github.com/Knuckles92/OpenWhisper) itself

## 🚀 Install in three steps

1. Download this project (green **Code → Download ZIP** button on GitHub)
   and extract the ZIP somewhere, e.g. `C:\TinyASR`.
2. Double-click **`install.bat`** and wait until it says
   "Install finished". No admin rights needed, and re-running it is safe.
3. Double-click **`start.bat`**. A window opens; keep it open while you
   use OpenWhisper.

That's it — now configure OpenWhisper. 👇

## ⚙️ Configure OpenWhisper

In OpenWhisper, choose **Cloud API**, or go to
**Settings → Dictation → Voice model** and pick **API**. Then set the
**Server** field to **Custom server** and enter:

| Setting | Value |
|---|---|
| Base URL | `http://127.0.0.1:8001/v1` |
| Model | `tinyasr-en-fa` |
| API key | Leave blank (no key needed) |
| Language | **Auto** |

> ⚠️ **Do not set the language to English!** Persian is not in
> OpenWhisper's dictation language list for API servers. With **Auto**,
> OpenWhisper sends no language and this server detects Persian and
> English itself. Picking English would force English on every request
> and break Persian.

Now speak in OpenWhisper; Persian and English text is produced on the
same computer. 🎉

## 🖥️ Daily use

| Task | How |
|---|---|
| Start the server | Double-click **`start.bat`** (keep its window open) |
| Stop the server | Close the `start.bat` window, or double-click **`stop.bat`** |
| Check the server is healthy | Double-click **`test.bat`** (server must be running) |

`test.bat` checks three things: the `/health` response, the model list,
and a test transcription of one second of silence. If it ends with
"Test passed", everything works.

## 🔍 How it works

```
Microphone → OpenWhisper → http://127.0.0.1:8001 → this server → TinyASR engine
                                                              (model on your disk)
```

- `install.bat` creates a Python virtual environment (`.venv`) inside
  this folder, installs the server packages, downloads the TinyASR
  Windows wheel from this repo's **Releases**, and fetches two model
  files: the `en-fa.tzf.gz` recognizer (about 30 MB) and the Silero VAD
  voice-activity model (about 2 MB).
- Both model files are verified by exact size and **SHA-256**; a corrupt
  or incomplete file is discarded and downloaded again.
- The server (`app/main.py`) loads the model once from disk in offline
  mode (`offline=True`); there are no hidden downloads.
- OpenWhisper sends the recorded audio as a WAV file to this local
  server and receives the text back. No audio goes to the internet.

## 🌐 Server API

The server is compatible with OpenAI's audio API and runs at
`http://127.0.0.1:8001`:

| Path | Method | Description |
|---|---|---|
| `/health` | GET | Server status and whether the model is loaded |
| `/v1/models` | GET | Model list (only `tinyasr-en-fa`) |
| `/v1/audio/transcriptions` | POST | Transcribe audio (multipart) |

Transcription request fields:

| Field | Required | Description |
|---|---|---|
| `file` | Yes | Audio file (WAV, MP3, M4A, OGG, FLAC, WEBM, …), max 64 MiB |
| `model` | No | Accepted and ignored; there is only one local model |
| `language` | No | Empty or `auto` = auto-detect Persian+English; a single code like `fa` or `en`, or a comma list like `fa,en`. An invalid code returns HTTP 400 |
| `response_format` | No | `json` (default), `text`, or `verbose_json` |
| `prompt`, `temperature` | No | Accepted for compatibility and ignored |

- `json` response: `{"text": "..."}`
- `text` response: the raw transcript
- `verbose_json` response: text + duration + `segments` with the language
  of each segment + start/end time of every word (`words`)
- Errors use the OpenAI shape:
  `{"error": {"message": "...", "type": "invalid_request_error"}}`
- The `Authorization` header is ignored; the local server has no auth
  and only listens on `127.0.0.1`, so it is not reachable from your
  local network or the internet.

Example with curl on Windows:

```bat
curl.exe -X POST http://127.0.0.1:8001/v1/audio/transcriptions ^
  -F "file=@test.wav" ^
  -F "model=tinyasr-en-fa" ^
  -F "response_format=verbose_json"
```

## 🛠️ Advanced configuration (environment variables)

Not needed for normal use. Set them before starting the server if you want:

| Variable | Default | Description |
|---|---|---|
| `TINYASR_MODEL` | `models/en-fa.tzf.gz` | Path to the model file (`.tzf` or `.tzf.gz`) |
| `TINYASR_VAD` | `models/silero_vad.onnx.gz` | Path to the VAD file |
| `TINYASR_LANGUAGES` | `fa,en` | Default languages when a request has none |
| `TINYASR_THREADS` | `2` | Engine threads (1–64) |
| `PORT` | `8001` | Server port; only when run via `python -m app.main`. `start.bat` always uses 8001 |

## 🔄 Updating

1. Stop the server with `stop.bat`.
2. Download the new version of the project and extract it over the same
   folder (`.venv` and `models` stay in place).
3. Double-click `install.bat` again; packages and the TinyASR wheel are
   updated, and healthy model files are not downloaded again.
4. Start the server with `start.bat`.

## 🗑️ Uninstalling

1. Stop the server with `stop.bat`.
2. Delete the whole project folder. That's all — nothing was installed
   outside this folder, not in the registry or anywhere else.
3. Optionally, switch OpenWhisper's custom server back to your previous
   setting. Python was installed separately; removing it is up to you.

## ❓ Troubleshooting

- **"Python was not found" or a Python error during install** — install
  Python 3.12 or newer, **64-bit**, from
  [python.org](https://www.python.org/downloads/windows/), tick
  **Add python.exe to PATH**, and run `install.bat` again. The 32-bit
  version will not work.
- **Model download did not finish** — check your internet connection and
  run `install.bat` again; healthy files are not re-downloaded, and
  model integrity is verified with SHA-256.
- **"Port 8001 is in use" or the server will not start** — the server is
  already running, or another program uses this port. Run `stop.bat`
  first, then `start.bat`.
- **SmartScreen or antivirus warning** — the `.bat` files in this
  project are plain text; you can open them in Notepad and read them
  before running. There is no unknown executable in the project; the
  TinyASR package is downloaded from this repo's Releases and built
  from official source by GitHub Actions.
- **OpenWhisper does not respond** — make sure the `start.bat` window is
  open, the Base URL is exactly `http://127.0.0.1:8001/v1`, the model
  is `tinyasr-en-fa`, the API key is blank, and the language is **Auto**.
  Then run `test.bat`.
- **Server is running but no text is produced** — run `test.bat` first.
  If the test passes, the problem is on the OpenWhisper/microphone side:
  pick the right microphone in OpenWhisper and speak closer and more
  clearly. Silence or very quiet audio returns empty text.
- **English words inside a Persian sentence come out wrong** — see the
  honest limitation below; a natural pause before and after the English
  part helps.

## ℹ️ Honest limitation about accuracy

The `en-fa` model is built for Persian and English and picks the
language separately for each part of the speech, but word-by-word
switching in the middle of one continuous sentence without pauses is
not guaranteed. For best results, speak clearly with natural pauses.
This is a small, fast model running on your CPU; its accuracy is not
the same as large cloud models, but your audio never leaves your PC.

## 👩‍💻 For developers

Project layout:

```
├── app/main.py                     # FastAPI server
├── scripts/download_models.py      # model download with SHA-256 check
├── scripts/test_client.py          # server smoke test (stdlib only)
├── tests/test_api.py               # API tests with a fake engine
├── install.bat / start.bat / stop.bat / test.bat
└── .github/workflows/
    ├── test.yml                    # runs pytest
    └── build-windows-wheel.yml     # builds the TinyASR Windows wheel
```

- **Tests:** no real engine needed; the tests inject a fake `tinyasr`
  module.

  ```bat
  python -m pip install -r requirements.txt pytest httpx
  python -m pytest -q
  ```

- **Why do we build the Windows wheel ourselves?** Upstream
  [tinyasr-python](https://github.com/yshalsager/tinyasr-python) only
  publishes Linux and macOS wheels on PyPI. The
  `build-windows-wheel.yml` workflow runs on a GitHub Actions Windows
  runner, takes the official `tinyasr==0.2.0` sdist from PyPI, builds
  `tinyasr-0.2.0-cp312-abi3-win_amd64.whl` with maturin, smoke-tests
  install + import, and attaches it to this repo's GitHub Release on
  `v*` tags. `install.bat` downloads that wheel from `releases/latest`.
- **Releasing a new version:** push your changes and tag, e.g. `v1.0.0`;
  the workflow builds the wheel and publishes the Release. Until the
  first Release exists, the wheel download in `install.bat` will not work.
- **Running the server manually:** `.venv\Scripts\python.exe -m app.main`
  (port comes from the `PORT` variable).

## 📜 License and credits

This project is licensed under **GPL-3.0-or-later** (see [LICENSE](LICENSE)).

- [TinyASR](https://github.com/dkaraush/tinyasr) engine and model by
  dkaraush — GPL-3.0-or-later; training data is primarily ESPnet
  YODAS v3 (CC BY 3.0)
- [tinyasr-python](https://github.com/yshalsager/tinyasr-python) bindings
  by yshalsager — GPL-3.0-or-later
- [Silero VAD](https://github.com/snakers4/silero-vad) — MIT license
- [OpenWhisper](https://github.com/Knuckles92/OpenWhisper) by Knuckles92 —
  MIT license; this project only talks to it over a local API and does
  not bundle it

Full details in [NOTICE.md](NOTICE.md).
