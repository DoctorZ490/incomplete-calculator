"""Incomplete grade calculator: what a student's semester grade becomes once
the work tied to their Incomplete has a score.

Only reads from Canvas. Nothing here can post a grade. The student's grade
book is read once and saved in data/incompletes/ with the scores you type, as
a record you can reopen. The math is in weighted_grade.py.

What each assignment is for this student:

- graded: has a score in Canvas, and that score counts.
- missing: nothing turned in. Left out until "Fill missing with 0" is on.
- turned_in: turned in but not graded (or partly graded). Left out, and never
  filled with 0, so ungraded work can't become a zero unnoticed.
- not_due: due later than now. Left out, and never filled with 0.
- excused: left out, like in Canvas.

A score you type always wins. Unpublished assignments, ones not assigned to
the student, and ones that don't count toward the final grade aren't listed.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from .transfer import load_plan as load_record, parse_number, save_plan as save_record  # noqa: F401
from .weighted_grade import counted_score, weighted_average

RECORD_ID = re.compile(r"^\d{8}_\d{6}$")
MAX_PERCENT = 200  # room for extra credit, while catching a typo like 755
MAX_POINTS_ON_ZERO = 1000  # an assignment out of 0 points is all extra credit


# ---------- reading Canvas ----------

def student_choices(enrollments: list[dict]) -> list[dict]:
    """One entry per student, by last name. A student who left the class is
    marked, unless they're also still in it (they changed sections)."""
    students: dict[int, dict] = {}
    for e in enrollments:
        user, left = e["user"], e.get("enrollment_state") != "active"
        if user["id"] in students and left:
            continue
        students[user["id"]] = {"id": user["id"], "name": user["name"],
                                "sortable_name": user.get("sortable_name") or user["name"], "left": left}
    return sorted(students.values(), key=lambda s: s["sortable_name"].lower())


def canvas_grades(enrollments: list[dict]) -> dict:
    """Canvas's own grade, as your gradebook shows it: "current" leaves blanks
    out, "with_zeros" counts them as 0. "override" is a final grade typed over
    it in the gradebook, if there is one. "left" means the student is no longer
    in the class, and Canvas may have stopped updating their grade back then."""
    first = sorted(enrollments, key=lambda e: e.get("enrollment_state") != "active")
    g = first[0].get("grades") or {} if first else {}
    current, zeros = g.get("unposted_current_score"), g.get("unposted_final_score")
    return {"current": g.get("current_score") if current is None else current,
            "with_zeros": g.get("final_score") if zeros is None else zeros,
            "override": g.get("override_score"),
            "left": bool(first) and first[0].get("enrollment_state") != "active"}


def _state(s: dict, due: datetime | None, now: datetime) -> str:
    if s.get("excused"):
        return "excused"
    if s.get("workflow_state") == "pending_review":
        return "turned_in"
    if s.get("score") is not None:
        return "graded"
    if s.get("submitted_at"):
        return "turned_in"
    return "not_due" if due and due > now else "missing"


def build_record(canvas, course: dict, period: dict | None, user_id: int, user_name: str,
                 now: datetime | None = None) -> dict:
    """The student's grade book for one semester (period), or for the whole
    course if it has no grading periods. Reads Canvas, changes nothing."""
    now = now or datetime.now().astimezone()
    period_id = int(period["id"]) if period else None
    submissions = {s["assignment_id"]: s for s in canvas.student_submissions(course["id"], user_id)
                   if period_id is None or int(s.get("grading_period_id") or 0) == period_id}
    groups, rows = [], []
    for group in canvas.list_assignment_groups(course["id"]):
        in_group = []
        for a in group.get("assignments", []):
            s = submissions.get(a["id"])
            if (s is None or not a.get("published", True) or a.get("omit_from_final_grade")
                    or a.get("grading_type") == "not_graded"):
                continue
            due_at = s.get("cached_due_date") or a.get("due_at")  # this student's own due date
            due = datetime.fromisoformat(due_at.replace("Z", "+00:00")) if due_at else None
            state = _state(s, due, now)
            in_group.append({
                "assignment_id": a["id"], "name": a["name"].strip(), "group_id": group["id"],
                "due": due.astimezone().date().isoformat() if due else None, "points": a.get("points_possible") or 0,
                "state": state, "canvas_score": s.get("score") if state == "graded" else None, "override": None,
            })
        weight = group.get("group_weight") or 0
        if in_group or weight:
            groups.append({"id": group["id"], "name": group["name"], "weight": weight, "percent": None,
                           "drops": bool(group.get("rules"))})
        rows += sorted(in_group, key=lambda r: (r["due"] is None, r["due"] or "", r["name"]))
    grades = canvas_grades(canvas.student_enrollments(course["id"], period_id, user_id))
    created = datetime.now().isoformat(timespec="seconds")
    return {"created": created, "updated": created, "course_id": course["id"], "course_name": course["name"],
            "term": (course.get("term") or {}).get("name"), "period": period["title"] if period else None,
            "user_id": user_id, "user_name": user_name, "canvas": grades, "fill_missing": False,
            "groups": groups, "rows": rows}


# ---------- your changes and the result ----------

def rows_in(record: dict, group: dict) -> list[dict]:
    return [r for r in record["rows"] if r["group_id"] == group["id"]]


def takes_percent(record: dict, group: dict) -> bool:
    """A group that's part of the grade but has no assignments worth points
    this semester. There's no row to type a score in, so it gets a percent box."""
    return group["weight"] > 0 and not any(r["points"] for r in rows_in(record, group))


def result(record: dict) -> dict:
    """The recalculated grade and each group's percent (see weighted_grade.py)."""
    answer = weighted_average([
        {"weight": g["weight"], "percent": g["percent"],
         "scores": [(counted_score(r["canvas_score"], r["override"], r["state"] == "missing", record["fill_missing"]),
                     r["points"]) for r in rows_in(record, g)]}
        for g in record["groups"]])
    for g, r in zip(record["groups"], answer["groups"]):
        r.update(id=g["id"], name=g["name"], weight=g["weight"])
    answer["left_out"] = [f"{r['name']} ({r['weight']:g}%)" for r in answer["groups"]
                          if r["weight"] > 0 and r["percent"] is None]
    return answer


def apply_edits(record: dict, form) -> list[str]:
    """Puts your typed scores into the record. Returns the names of the boxes
    that aren't right, and then changes nothing. An empty box means no override."""
    edits, wrong = [], []
    for row in record["rows"]:
        box = f"score_{row['assignment_id']}"
        most = row["points"] * MAX_PERCENT / 100 or MAX_POINTS_ON_ZERO
        edits.append((row, "override", box, most))
    for g in record["groups"]:
        if takes_percent(record, g):
            edits.append((g, "percent", f"percent_{g['id']}", MAX_PERCENT))
    values = []
    for _, _, box, most in edits:
        text = (form.get(box) or "").strip()
        values.append(parse_number(text, most) if text else None)
        if text and values[-1] is None:
            wrong.append(box)
    if wrong:
        return wrong
    for (thing, key, _, _), value in zip(edits, values):
        thing[key] = value
    record["fill_missing"] = form.get("fill_missing") == "1"
    record["updated"] = datetime.now().isoformat(timespec="seconds")
    return []


# ---------- saved records ----------

def record_path(incompletes_dir: Path, record_id: str) -> Path:
    return incompletes_dir / f"{record_id}.json"


def list_records(incompletes_dir: Path) -> list[tuple[str, dict]]:
    """(id, record) for every saved calculation, newest first."""
    return [(p.stem, load_record(p)) for p in sorted(incompletes_dir.glob("*.json"), reverse=True)]
