# scripts/make_synthetic.py
import json, random, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data/synthetic/dev.jsonl"
URL = "http://localhost:11434/api/chat"
TOTAL = 100
CASES = [
    "a medical emergency", "a fire", "a violent crime with a weapon",
    "a traffic crash that needs police, ambulance and fire",
    "an emergency where the caller never says the location",
    "a caller who first gives a wrong address or number and then corrects it",
    "a non-emergency such as a noise complaint or a question",
    "a confused caller with very little information",
    "a call that says there is no weapon and nobody is hurt",
    "a person trapped or not breathing",
]


def obj(props):
    return {"type": "object", "properties": props, "required": list(props)}


TEXT = {"type": ["string", "null"]}
GOLD = obj({
    "services": {"type": "array", "items": {"enum": ["police", "ambulance", "fire"]}},
    "location": obj({"text": TEXT, "evidence": TEXT}),
    "incident_time": TEXT,
    "situation": TEXT,
    "injured_count": {"type": ["integer", "null"]},
    "weapon_or_hazard": TEXT,
    "priority": {"enum": ["critical", "high", "normal", "unknown"]},
    "missing_fields": {"type": "array", "items": {"type": "string"}},
})
SCHEMA = obj({"transcript": {"type": "string"}, "gold": GOLD})


def generate(case, seed):
    prompt = (
        f"Write a realistic English emergency phone call about {case}. "
        "Plain text with both speakers, no speaker labels, 60-200 words, with hesitations. "
        "Then label it. Use only facts said in the call; unknown is null. "
        "location.evidence is an exact quote from the transcript."
    )
    body = {"model": "qwen3:4b", "messages": [{"role": "user", "content": prompt}],
            "format": SCHEMA, "think": False, "stream": False,
            "options": {"temperature": 0.9, "seed": seed, "num_ctx": 4096}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as res:
        return json.loads(json.load(res)["message"]["content"])


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    start = len(OUT.read_text(encoding="utf-8").splitlines()) if OUT.exists() else 0
    rng = random.Random(42)
    seeds = [rng.randrange(10**6) for _ in range(TOTAL * 2)]
    n, attempt = start, start
    while n < TOTAL and attempt < TOTAL * 2:
        try:
            data = generate(CASES[n % len(CASES)], seeds[attempt])
            data["gold"]["call_received_at"] = None
            row = {"id": f"syn_{n:03d}", "file": None, "duration": None,
                   "transcript": data["transcript"], "received_at": None,
                   "gold": data["gold"], "verified": False}
            with OUT.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
            print(f"{n}/{TOTAL}")
        except (OSError, ValueError, KeyError) as e:
            print(f"retry: {e}")
        attempt += 1


if __name__ == "__main__":
    main()
