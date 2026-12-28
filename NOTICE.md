# Notices and credits

This project is a small local API server that connects two existing
open-source projects. It does not contain their source code or model files;
both are downloaded at install time from their official locations.

- **TinyASR engine** by dkaraush — https://github.com/dkaraush/tinyasr
  Licensed under GPL-3.0-or-later. The `en-fa` recognizer model downloaded by
  `scripts/download_models.py` comes from this repository (pinned commit
  `979d2682ddc14cf88ddedf9e661049765f239143`) and is also GPL-3.0-or-later.
  Training data is primarily ESPnet YODAS v3 (CC BY 3.0).
- **tinyasr Python bindings** by yshalsager —
  https://github.com/yshalsager/tinyasr-python — GPL-3.0-or-later.
  Upstream publishes no Windows wheel, so this repository's GitHub Actions
  workflow builds the Windows wheel from the official PyPI sdist of
  `tinyasr==0.2.0` and attaches it to this repo's releases.
- **Silero VAD** — https://github.com/snakers4/silero-vad — MIT license.
  The `silero_vad.onnx.gz` file (v6.3) is downloaded from the TinyASR
  repository above.
- **OpenWhisper** by Knuckles92 — https://github.com/Knuckles92/OpenWhisper
  — MIT license. This project only talks to it over a local HTTP API; it is
  not bundled.

This project itself is licensed under GPL-3.0-or-later (see `LICENSE`),
matching TinyASR.
