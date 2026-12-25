# src/extractor.py
import argparse
import re
from datetime import datetime

import ollama
from pydantic import ValidationError

from src.config import OLLAMA_MODEL
from src.schema import Incident, Location

SYSTEM_PROMPT = """You extract facts from an emergency call transcript.
Rules:
- Use only what the caller says. Never guess. Unknown = null or empty list.
- Lines starting with "Assistant:" are questions, not facts.
- The transcript comes from speech recognition and may contain wrong words. Ignore words that make no sense.
- A later correction by the caller replaces an earlier statement.
- services: only those clearly needed. ambulance = injury or illness. police = crime, violence or weapon. fire = fire, smoke, gas or a trapped person. A simple fall needs only ambulance.
- location.text: the place of the incident. location.evidence: exact words copied from the caller.
- floor: the floor of the building, such as "5" or "ground". Only if the caller says it. A house or street number is not a floor.
- incident_time: only if the caller says when it happened.
- situation: one short sentence.
- injured_count: a number only if stated or clearly countable.
- weapon_or_hazard: a real weapon or danger only. If the caller says there is none, write "no weapon or danger".
- caller_phone: only if the caller says a phone number.
- summary: at most two short sentences for the operator with the most important facts.
- priority: critical = immediate threat to life; high = injury or active danger; normal = no immediate danger; unknown = not enough information.
"""


def model_schema() -> dict:
    schema = Incident.model_json_schema()
    for name in ("call_received_at", "missing_fields", "handoff_required"):
        schema["properties"].pop(name, None)
    schema["required"] = list(schema["properties"])
    return schema


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def caller_only(transcript: str) -> str:
    lines = transcript.splitlines()
    return "\n".join(x.removeprefix("Caller:") for x in lines if not x.startswith("Assistant:"))


def check_location(incident: Incident, transcript: str) -> Incident:
    evidence = normalize(incident.location.evidence or "")
    if evidence and f" {evidence} " in f" {normalize(caller_only(transcript))} ":
        return incident
    data = incident.model_dump()
    data["location"] = Location().model_dump()
    return Incident.model_validate(data)


def extract(transcript: str, received_at: datetime | None = None) -> Incident:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": transcript},
    ]
    for attempt in range(2):
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=messages,
            format=model_schema(),
            think=False,
            options={"temperature": 0, "num_ctx": 8192},
        )
        try:
            incident = Incident.model_validate_json(response.message.content)
            break
        except ValidationError:
            if attempt == 1:
                raise
    incident.call_received_at = received_at or datetime.now()
    return check_location(incident, transcript)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", required=True)
    args = parser.parse_args()
    print(extract(args.text).model_dump_json(indent=2))


if __name__ == "__main__":
    main()