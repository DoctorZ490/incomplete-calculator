"""The weighted-average math for the Incomplete grade calculator.

All of the grade math is here, and it needs nothing else to run.

How the grade is worked out (the same way Canvas does it):

1. Each group's percent is the points earned divided by the points possible,
   over the assignments that count. One with no score doesn't count.
2. Each group's percent times its weight, added up.
3. A group where nothing counts is left out, and the other groups are scaled
   up to make 100%. To count it as a zero instead, give it a percent of 0.
"""

from __future__ import annotations


def counted_score(canvas_score: float | None, override: float | None, missing: bool, fill_missing: bool) -> float | None:
    """The score to use for one assignment, or None if it doesn't count.
    Your override wins, then Canvas's score, then 0 for missing work once
    "Fill missing with 0" is on."""
    if override is not None:
        return override
    if canvas_score is not None:
        return canvas_score
    return 0 if missing and fill_missing else None


def weighted_average(groups: list[dict]) -> dict:
    """groups: [{"weight": 10, "scores": [(score or None, points possible), ...],
                 "percent": a typed percent to use for the whole group, or None}]

    Returns {"total": percent or None, "groups": [{"earned", "possible", "percent"}]},
    with the groups in the same order. Percents are rounded to 2 decimals,
    but only after all the math is done."""
    results, total, weight_used = [], 0.0, 0.0
    for g in groups:
        counted = [(score, points or 0) for score, points in g["scores"] if score is not None]
        earned, possible = sum(s for s, _ in counted), sum(p for _, p in counted)
        percent = g.get("percent")
        if percent is None and possible > 0:
            percent = 100 * earned / possible
        if percent is not None:
            total += percent * g["weight"] / 100
            weight_used += g["weight"]
        results.append({"earned": round(earned, 2), "possible": round(possible, 2),
                        "percent": None if percent is None else _round(percent)})
    if weight_used <= 0:
        return {"total": None, "groups": results}
    if weight_used < 100:
        total *= 100 / weight_used
    return {"total": _round(total), "groups": results}


def _round(n: float) -> float:
    return round(n + 1e-9, 2)  # so 89.995 becomes 90.00, as you'd round by hand
