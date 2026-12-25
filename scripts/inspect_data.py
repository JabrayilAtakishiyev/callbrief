# scripts/inspect_data.py
import json

import pandas as pd

from src.config import RAW_DIR


def main():
    with open(RAW_DIR / "calls.jsonl", encoding="utf-8") as f:
        calls = [json.loads(line) for line in f if line.strip()]
    turns = [len(c["messages"]) for c in calls]
    print(f"calls.jsonl: {len(calls)} calls, avg {sum(turns) / max(len(turns), 1):.1f} turns")

    audio_dir = RAW_DIR / "911"
    files = {p.name for p in audio_dir.rglob("*.mp3")}
    meta = pd.read_csv(audio_dir / "911_metadata.csv")
    listed = set(meta["file_name"].dropna())
    print(f"audio files: {len(files)}, metadata rows: {len(meta)}")
    print(f"listed but missing: {len(listed - files)}, not listed: {len(files - listed)}")


if __name__ == "__main__":
    main()