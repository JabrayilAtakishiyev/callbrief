# scripts/label.py
import json, random, sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.extractor import extract
TRANSCRIPTS = ROOT / "data/interim/transcripts.jsonl"
AUDIO = ROOT / "data/raw/911"
TEST = ROOT / "data/gold/test.jsonl"
IDS = ROOT / "data/gold/test_ids.json"
DEV = ROOT / "data/synthetic/dev.jsonl"
SERVICES = ["police", "ambulance", "fire"]
PRIORITIES = ["unknown", "critical", "high", "normal"]


def read(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(path)


def test_rows():
    calls = {Path(r["file"]).name: r for r in read(TRANSCRIPTS)}
    if IDS.exists():
        ids = json.loads(IDS.read_text(encoding="utf-8"))
    else:
        pool = sorted(k for k, r in calls.items() if 20 <= r["duration"] <= 300)
        ids = random.Random(42).sample(pool, 50)
        IDS.parent.mkdir(parents=True, exist_ok=True)
        IDS.write_text(json.dumps(ids), encoding="utf-8")
    saved = {r["id"]: r for r in read(TEST)}
    return [saved.get(i) or {"id": i, "file": i, "duration": calls[i]["duration"],
                             "transcript": calls[i]["text"], "received_at": None,
                             "gold": {}, "verified": False} for i in ids]


@st.cache_data(show_spinner="AI is filling the form...")
def ai_draft(transcript):
    return extract(transcript).model_dump(mode="json")


mode = st.sidebar.radio("Set", ["test", "dev"])
rows = test_rows() if mode == "test" else read(DEV)
if not rows:
    st.warning("No rows. Run: python -m scripts.make_synthetic")
    st.stop()

done = sum(r["verified"] for r in rows)
st.sidebar.write(f"{done}/{len(rows)} verified")
first = next((n for n, r in enumerate(rows) if not r["verified"]), 0)
key = f"pos_{mode}"
st.session_state.setdefault(key, first + 1)
i = st.sidebar.number_input("Row", 1, len(rows), key=key) - 1
row = rows[i]
g = row["gold"]
if not row["verified"] and not g:
    try:
        g = ai_draft(row["transcript"])
        row["ai_assisted"] = True
    except Exception as e:
        st.error(f"AI draft failed (is Ollama running?): {e}")
loc = g.get("location") or {}
k = f"{mode}_{row['id']}"

st.subheader(f"{row['id']} {'✅' if row['verified'] else ''}")
if row.get("file"):
    st.audio(str(AUDIO / row["file"]))

with st.form(k):
    transcript = st.text_area("Transcript", row["transcript"], height=250, key=k + "t")
    services = st.multiselect("Services", SERVICES, g.get("services", []), key=k + "s")
    loc_text = st.text_input("Location", loc.get("text") or "", key=k + "l")
    loc_ev = st.text_input("Location evidence (exact quote)", loc.get("evidence") or "", key=k + "e")
    when = st.text_input("Incident time", g.get("incident_time") or "", key=k + "w")
    situation = st.text_input("Situation", g.get("situation") or "", key=k + "d")
    count = g.get("injured_count")
    injured = st.text_input("Injured count (empty = unknown)", "" if count is None else str(count), key=k + "i")
    weapon = st.text_input("Weapon or hazard", g.get("weapon_or_hazard") or "", key=k + "h")
    priority = st.selectbox("Priority", PRIORITIES, PRIORITIES.index(g.get("priority", "unknown")), key=k + "p")
    missing = st.text_input("Missing fields (comma separated)", ", ".join(g.get("missing_fields", [])), key=k + "m")
    save = st.form_submit_button("Save as verified")

if save:
    if injured.strip() and not injured.strip().isdigit():
        st.error("Injured count must be a number or empty.")
        st.stop()
    row["transcript"] = transcript.strip()
    row["gold"] = {
        "services": services,
        "location": {"text": loc_text.strip() or None, "evidence": loc_ev.strip() or None},
        "incident_time": when.strip() or None,
        "call_received_at": row["received_at"],
        "situation": situation.strip() or None,
        "injured_count": int(injured) if injured.strip() else None,
        "weapon_or_hazard": weapon.strip() or None,
        "priority": priority,
        "missing_fields": [x.strip() for x in missing.split(",") if x.strip()],
    }
    row["verified"] = True
    if mode == "test":
        write(TEST, [r for r in rows if r["verified"]])
    else:
        write(DEV, rows)
    st.success("Saved. Pick the next row in the sidebar.")
