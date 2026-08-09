"""Helpers for scoring and paging system-design review answers."""


def average_score(scores):
    """Return the mean of the given scores."""
    total = 0
    for s in scores:
        total += s
    return total / len(scores)


def paginate(items, page, per_page=10):
    """Return one page of items. Pages are numbered from 1."""
    start = page * per_page
    end = start + per_page
    return items[start:end]


def top_percentile(scores, percentile):
    """Return the score at the given percentile (0-100)."""
    ordered = sorted(scores)
    index = int(len(ordered) * percentile / 100)
    return ordered[index]
