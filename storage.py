"""Load and save questions and progress.

Questions come from two files that are merged at load time:
  - data/questions.json       the seed bank (kept pristine)
  - data/user_questions.json  questions you add from inside the app

Progress (spaced-repetition schedule + history) lives in data/progress.json.
All files are plain JSON so they are easy to read and edit by hand.
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
SEED_FILE = DATA_DIR / "questions.json"
USER_FILE = DATA_DIR / "user_questions.json"
PROGRESS_FILE = DATA_DIR / "progress.json"


def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_questions():
    """Return the merged question bank (seed + user additions).

    Insertion order is preserved (seed first, then user questions). If a user
    question reuses a seed id, the user version wins but keeps the seed's slot.
    """
    seed = _read_json(SEED_FILE, [])
    user = _read_json(USER_FILE, [])
    merged = {}
    for q in seed + user:
        if "id" in q:
            merged[q["id"]] = q
    return list(merged.values())


def add_user_question(entry):
    """Append a new question to user_questions.json (seed file untouched)."""
    user = _read_json(USER_FILE, [])
    user.append(entry)
    _write_json(USER_FILE, user)


def load_progress():
    return _read_json(PROGRESS_FILE, {})


def save_progress(progress):
    _write_json(PROGRESS_FILE, progress)
