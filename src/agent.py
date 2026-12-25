# src/agent.py
from datetime import datetime

from src.config import INTERIM_DIR
from src.extractor import extract
from src.rules import is_dangerous, wants_human
from src.schema import Incident

GREETING = "Emergency assistant. What is the address of the emergency?"


def next_question(incident: Incident, asked: dict) -> str | None:
    questions = [
        ("location", incident.location.text, "Where exactly are you?", 2),
        ("floor", incident.floor, "If you are in a building, which floor?", 1),
        ("situation", incident.situation, "Tell me what happened.", 2),
        ("injured", incident.injured_count, "How many people are hurt?", 1),
        ("weapon", incident.weapon_or_hazard, "Is there any weapon or danger nearby?", 1),
        ("phone", incident.caller_phone, "What is your phone number?", 1),
    ]
    for key, value, question, limit in questions:
        if value is None and asked.get(key, 0) < limit:
            asked[key] = asked.get(key, 0) + 1
            return question
    return None


def say(lines: list, text: str):
    print(f"Assistant: {text}")
    lines.append(f"Assistant: {text}")


def main():
    received_at = datetime.now()
    incident = Incident(call_received_at=received_at)
    lines, asked = [], {"location": 1}
    say(lines, GREETING)

    while True:
        answer = input("Caller: ").strip()
        if not answer:
            continue
        lines.append(f"Caller: {answer}")
        urgent = is_dangerous(answer) or wants_human(answer)
        try:
            incident = extract("\n".join(lines), received_at)
        except Exception as error:
            print(f"[AI error: {error}]")
            urgent = True
        if urgent or incident.priority == "critical":
            incident.handoff_required = True
            break
        question = next_question(incident, asked)
        if question is None:
            break
        say(lines, question)

    say(lines, "I am connecting you to an operator now. Stay on the line.")
    label = "URGENT HANDOFF" if incident.handoff_required else "FOR OPERATOR REVIEW"
    print(f"\n=== {label} ===")
    print(incident.model_dump_json(indent=2))

    folder = INTERIM_DIR / "live"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{received_at:%Y%m%d_%H%M%S}"
    (folder / f"{name}.json").write_text(incident.model_dump_json(indent=2), encoding="utf-8")
    (folder / f"{name}.txt").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()