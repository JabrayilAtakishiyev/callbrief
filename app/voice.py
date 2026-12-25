# app/voice.py
import io
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agent import GREETING, next_question
from src.config import WHISPER_COMPUTE, WHISPER_DEVICE, WHISPER_MODEL
from src.extractor import extract
from src.rules import is_dangerous, wants_human
from src.schema import Incident
from src.transcribe import WhisperModel

GOODBYE = "I am connecting you to an operator now. Stay on the line."


@st.cache_resource(show_spinner="Loading Whisper...")
def load_whisper():
    return WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE)


@st.cache_data
def speak(text: str) -> bytes:
    path = Path(tempfile.gettempdir()) / "callbrief_tts.wav"
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$s.SetOutputToWaveFile($env:TTS_PATH);"
        "$s.Speak($env:TTS_TEXT);"
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True,
                   env={**os.environ, "TTS_PATH": str(path), "TTS_TEXT": text})
    return path.read_bytes()


def new_call():
    now = datetime.now()
    st.session_state.call = {
        "incident": Incident(call_received_at=now),
        "lines": [f"Assistant: {GREETING}"],
        "asked": {"location": 1},
        "reply": GREETING,
        "done": False,
        "turn": st.session_state.get("call", {}).get("turn", 0) + 1,
    }


def handle(audio: bytes):
    call = st.session_state.call
    segments, _ = load_whisper().transcribe(io.BytesIO(audio), vad_filter=True)
    answer = " ".join(s.text.strip() for s in segments).strip()
    call["turn"] += 1
    if not answer:
        call["reply"] = "Sorry, I did not hear you. Please repeat."
        return
    call["lines"].append(f"Caller: {answer}")
    urgent = is_dangerous(answer) or wants_human(answer)
    try:
        call["incident"] = extract("\n".join(call["lines"]),
                                   call["incident"].call_received_at)
    except Exception as error:
        st.session_state.error = str(error)
        urgent = True
    incident = call["incident"]
    if urgent or incident.priority == "critical":
        incident.handoff_required = True
    question = None if incident.handoff_required else next_question(incident, call["asked"])
    call["done"] = question is None
    call["reply"] = question or GOODBYE
    call["lines"].append(f"Assistant: {call['reply']}")


st.set_page_config(page_title="CallBrief", layout="wide")
st.title("CallBrief voice demo")

if "call" not in st.session_state:
    new_call()
if st.button("New call"):
    st.session_state.pop("error", None)
    new_call()
    st.rerun()

left, right = st.columns(2)
call = st.session_state.call

with left:
    for line in call["lines"]:
        role, text = line.split(": ", 1)
        st.chat_message("assistant" if role == "Assistant" else "user").write(text)
    st.audio(speak(call["reply"]), format="audio/wav", autoplay=True)
    if not call["done"]:
        audio = st.audio_input("Record your answer", key=f"mic_{call['turn']}")
        if audio:
            with st.spinner("Listening..."):
                handle(audio.getvalue())
            st.rerun()

with right:
    incident = call["incident"]
    if "error" in st.session_state:
        st.error(st.session_state.error)
    if incident.handoff_required:
        st.error("URGENT HANDOFF")
    elif call["done"]:
        st.warning("FOR OPERATOR REVIEW")
    st.text_input("Services", ", ".join(incident.services), disabled=True)
    st.text_input("Location", incident.location.text or "", disabled=True)
    st.text_input("Floor", incident.floor or "", disabled=True)
    st.text_input("Situation", incident.situation or "", disabled=True)
    st.text_input("Injured count", "" if incident.injured_count is None else str(incident.injured_count), disabled=True)
    st.text_input("Weapon or hazard", incident.weapon_or_hazard or "", disabled=True)
    st.text_input("Phone", incident.caller_phone or "", disabled=True)
    st.text_input("Priority", incident.priority, disabled=True)
    st.text_area("Summary", incident.summary or "", disabled=True)