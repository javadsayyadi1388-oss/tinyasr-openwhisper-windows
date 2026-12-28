"""Download the pinned TinyASR model files into models/ (stdlib only).

Files are verified by exact size + SHA-256 before being moved into place.
Already-valid files are skipped, so re-running is safe and offline-friendly.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import urllib.request
from pathlib import Path

BASE = (
    "https://raw.githubusercontent.com/dkaraush/tinyasr/"
    "979d2682ddc14cf88ddedf9e661049765f239143/models"
)
ASSETS = [
    {
        "name": "en-fa.tzf.gz",
        "url": f"{BASE}/en-fa.tzf.gz",
        "size": 30111631,
        "sha256": "026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411",
    },
    {
        "name": "silero_vad.onnx.gz",
        "url": f"{BASE}/silero_vad.onnx.gz",
        "size": 1936861,
        "sha256": "4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13",
    },
]


def is_valid(path: Path, size: int, sha256: str) -> bool:
    if not path.is_file() or path.stat().st_size != size:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == sha256


def download(asset: dict, dest: Path) -> bool:
    print(f"در حال دانلود {asset['name']} ... / Downloading {asset['name']} ...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    request = urllib.request.Request(
        asset["url"], headers={"User-Agent": "tinyasr-openwhisper-windows"}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response, tmp.open(
            "wb"
        ) as out:
            total = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > asset["size"]:
                    print(
                        "خطا: فایل دانلودشده بزرگ‌تر از حد انتظار است. / "
                        "Error: downloaded file is larger than expected.",
                        file=sys.stderr,
                    )
                    tmp.unlink(missing_ok=True)
                    return False
                out.write(chunk)
                percent = total * 100 // asset["size"]
                print(f"\r  {percent}%", end="", flush=True)
        print()
    except OSError as exc:
        print(
            f"خطا در دانلود: {exc}\nDownload failed: {exc}",
            file=sys.stderr,
        )
        tmp.unlink(missing_ok=True)
        return False
    if not is_valid(tmp, asset["size"], asset["sha256"]):
        print(
            "خطا: اندازه یا SHA-256 فایل دانلودشده درست نیست؛ فایل حذف شد. "
            "دوباره تلاش کنید.\n"
            "Error: size/SHA-256 mismatch; the file was discarded. Try again.",
            file=sys.stderr,
        )
        tmp.unlink(missing_ok=True)
        return False
    os.replace(tmp, dest)  # atomic on the same volume
    print(f"تمام شد: {dest.name} / Done: {dest.name}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="only verify existing files; do not download anything",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "models",
        help="where the model files live (default: ../models)",
    )
    args = parser.parse_args()
    models_dir: Path = args.models_dir
    models_dir.mkdir(parents=True, exist_ok=True)

    ok = True
    for asset in ASSETS:
        dest = models_dir / asset["name"]
        if is_valid(dest, asset["size"], asset["sha256"]):
            print(f"موجود و سالم است: {asset['name']} / OK, already present: {asset['name']}")
            continue
        if args.check:
            print(
                f"نیست یا سالم نیست: {asset['name']} / Missing or invalid: {asset['name']}",
                file=sys.stderr,
            )
            ok = False
            continue
        if not download(asset, dest):
            ok = False
    if ok:
        print("همه مدل‌ها آماده‌اند. / All model files are ready.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
