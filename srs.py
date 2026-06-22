"""Spaced-repetition scheduling (Leitner-style, kept deliberately simple).

Each question has a "level". The level maps to how many days until you should
see it again. Get it right -> level goes up (review further out). Get it wrong
-> level resets to 0 (review tomorrow).
"""

from datetime import date, timedelta

# Interval (in days) for each level. Higher level = longer wait.
INTERVALS = [1, 2, 4, 7, 15, 30]


def today():
    return date.today()


def _interval_for_level(level):
    level = max(0, min(level, len(INTERVALS) - 1))
    return INTERVALS[level]


def is_due(prog_entry, on=None):
    """A question is due if it has never been seen, or its due date <= today."""
    on = on or today()
    if not prog_entry or "due" not in prog_entry:
        return True
    try:
        return date.fromisoformat(prog_entry["due"]) <= on
    except (ValueError, TypeError):
        return True


def update_schedule(prog_entry, got_it, score=None):
    """Return an updated progress entry after a review.

    got_it=True  -> advance one level (longer interval)
    got_it=False -> reset to level 0 (due tomorrow)
    """
    entry = dict(prog_entry or {})
    level = entry.get("level", 0)
    level = min(level + 1, len(INTERVALS) - 1) if got_it else 0
    interval = _interval_for_level(level)

    entry["level"] = level
    entry["due"] = (today() + timedelta(days=interval)).isoformat()
    entry["last_reviewed"] = today().isoformat()
    entry["times_seen"] = entry.get("times_seen", 0) + 1
    if score is not None:
        entry["last_score"] = score
    return entry


def due_questions(questions, progress, on=None):
    """Filter a list of questions down to the ones due for review."""
    return [q for q in questions if is_due(progress.get(q["id"]), on)]


def next_due_label(prog_entry):
    """Human-friendly 'due in N days' string for the caught-up view."""
    if not prog_entry or "due" not in prog_entry:
        return "due now"
    try:
        delta = (date.fromisoformat(prog_entry["due"]) - today()).days
    except (ValueError, TypeError):
        return "due now"
    if delta <= 0:
        return "due now"
    if delta == 1:
        return "in 1 day"
    return f"in {delta} days"
