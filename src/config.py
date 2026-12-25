# src/config.py
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
GOLD_DIR = DATA_DIR / "gold"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
RESULTS_DIR = ROOT / "results"
DB_PATH = DATA_DIR / "callbrief.db"

OLLAMA_MODEL = "qwen3:4b"
WHISPER_MODEL = "medium.en"
WHISPER_DEVICE = "cuda"
WHISPER_COMPUTE = "int8_float16"