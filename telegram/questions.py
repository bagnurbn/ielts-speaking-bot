import json
import random
from pathlib import Path

# Simple storage: keep questions in Python list for MVP.
# Optionally, you can store them in telegram/data/questions.json (same schema) and load from there.

DEFAULT_QUESTIONS = [
    "Describe a person who has interesting ideas or opinions.\n"
    "You should say:\n"
    "- Who this person is\n"
    "- How you know this person\n"
    "- What interesting ideas/opinions he or she has\n"
    "And explain why you think his/her ideas are interesting."
]

DATA_PATH = Path(__file__).resolve().parent / "data" / "questions.json"

def _load_from_json(path: Path) -> list[str]:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(obj, list) and all(isinstance(x, str) for x in obj):
            return obj
    except Exception:
        pass
    return []

def get_questions() -> list[str]:
    if DATA_PATH.exists():
        qs = _load_from_json(DATA_PATH)
        if qs:
            return qs
    return DEFAULT_QUESTIONS

def get_random_question() -> str:
    return random.choice(get_questions())
