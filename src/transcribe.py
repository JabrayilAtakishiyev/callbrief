# src/transcribe.py
import argparse
import json
import time

import os
import sysconfig
from pathlib import Path

nvidia = Path(sysconfig.get_paths()["purelib"]) / "nvidia"
for dll_dir in nvidia.glob("*/bin"):
    os.environ["PATH"] = f"{dll_dir}{os.pathsep}{os.environ['PATH']}"

from faster_whisper import WhisperModel

from src.config import INTERIM_DIR, RAW_DIR, WHISPER_COMPUTE, WHISPER_DEVICE, WHISPER_MODEL

OUTPUT = INTERIM_DIR / "transcripts.jsonl"


def load_done() -> set:
    done = set()
    if OUTPUT.exists():
        for line in OUTPUT.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["file"])
            except (json.JSONDecodeError, KeyError):
                continue
    return done


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    done = load_done()
    files = sorted(p for p in (RAW_DIR / "911").rglob("*.mp3") if p.name not in done)
    if args.limit:
        files = files[: args.limit]

    model = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE)

    with open(OUTPUT, "a", encoding="utf-8") as out:
        for i, path in enumerate(files, 1):
            start = time.time()
            try:
                segments, info = model.transcribe(str(path), vad_filter=True)
                text = " ".join(s.text.strip() for s in segments)
            except Exception as error:
                print(f"{path.name}: FAILED {error}")
                continue
            row = {"file": path.name, "duration": round(info.duration, 1), "text": text}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(f"[{i}/{len(files)}] {path.name}: {info.duration:.0f}s audio, {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()