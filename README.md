# CallBrief

Local, voice-based decision support for emergency calls. An AI assistant asks the caller short questions, fills in an incident card and hands it to a human operator.

> **Prototype only.** Do not connect it to a real emergency line or rely on it for real decisions.

## How it works

Audio → faster-whisper → Ollama `qwen3:4b` (JSON schema) → Pydantic → Streamlit

The assistant collects the location, floor, situation, number of injured, weapons or hazards and phone number. Keyword rules, a request for a human, a critical priority or a model error trigger an urgent handoff.

## Requirements

- Windows 11 (spoken replies use the built-in Windows speech engine)
- Python 3.12
- [Ollama](https://ollama.com)
- NVIDIA GPU with CUDA (tested hardware: RTX 5060, 6 GB)

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
ollama pull qwen3:4b
```

The first run downloads the Whisper model set in `src/config.py`. After that the app runs offline.

## Usage

| Task | Command |
|---|---|
| Voice demo | `streamlit run app/voice.py` |
| Text demo | `python -m src.agent` |
| Transcribe audio | `python -m src.transcribe` |
| Label test and dev data | `streamlit run scripts/label.py` |
| Tests | `python -m pytest` |

## Data

Call audio from the [911 Recordings](https://www.kaggle.com/datasets/louisteitelbaum/911-recordings) dataset on Kaggle is used for testing only; no model is trained on it. No data is included in this repository.

## Limitations

- English only.
- Accuracy has not been measured yet.
- Speech recognition errors can produce wrong fields, so an operator must verify every card.
- Each answer is recorded manually; there is no continuous conversation yet.

## Roadmap

- [ ] Labeled test and dev sets
- [ ] Field accuracy, WER and latency evaluation
- [ ] Continuous microphone input
- [ ] Operator dashboard with confirmation and audit log
- [ ] Azerbaijani language support
