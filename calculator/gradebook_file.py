"""Reads a class from two things a teacher can get without a token:

- the CSV that Canvas's gradebook exports, which has the students and scores
- the text of the assignment groups page, which has the groups, the weights,
  and which assignments are in each group

They're matched by Canvas's own assignment numbers, which are in both. Nothing
is matched by name and nothing is guessed.

GradebookFile answers the same questions the real Canvas does, so incomplete.py
handles a CSV and a live Canvas class with the same code.

The CSV's "Homework Current Score (Fall)" columns are ignored on purpose:
Canvas fills those in for the whole year even when the file is for one semester.
Its "Current Score (Fall)" total is for the semester, and the app compares its
own answer with that.
"""

from __future__ import annotations

import csv
import io
import json
import re

TOTAL = re.compile(r"^((?:Unposted )?(?:Current|Final)|Override) Score(?: \((.+)\))?$")
GROUP_TOTAL = re.compile(r"(Current|Final|Override) (Score|Points|Grade) \(\d+\)$")  # a semester named like "2026"
NUMBERED = re.compile(r"\((\d+)\)$")
KEEP = ("id", "name", "points_possible", "published", "omit_from_final_grade", "grading_type", "due_at")


class FileError(ValueError):
    """The message is shown on the page, in plain words."""


def read_groups(text: str) -> list[dict]:
    """The groups from the copied text. Keeps only what the grade needs; the
    rest, like Canvas's internal codes, is dropped here."""
    start, end = text.find("["), text.rfind("]")
    try:
        groups = [{"id": g["id"], "name": g["name"].strip(), "group_weight": g.get("group_weight") or 0,
                   "rules": g.get("rules") or {}, "assignments": [{k: a[k] for k in KEEP} for a in g["assignments"]]}
                  for g in json.loads(text[start:end + 1])]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise FileError("The pasted text isn't complete. On the groups page, press Ctrl+A to select everything, "
                        "then Ctrl+C, and paste it again.") from None
    if not groups:
        raise FileError("The pasted text has no assignment groups in it.")
    if not sum(g["group_weight"] for g in groups):
        raise FileError("This class doesn't weight its assignment groups, so there's no weighted average to work out.")
    return groups


class GradebookFile:
    """One class. Kept only while the program is open; only the student you
    pick is saved."""

    def __init__(self, csv_bytes: bytes, groups_text: str):
        self.groups = read_groups(groups_text)
        try:
            text = csv_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = csv_bytes.decode("cp1252", errors="replace")  # re-saved by Excel
        self._comma = text.startswith("Student;")  # Canvas can export with ; and decimal commas
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=";" if self._comma else ","))
        head = [h.strip() for h in rows[0]] if rows else []
        if head[:1] != ["Student"] or "ID" not in head:
            raise FileError("That file isn't a Canvas gradebook export. Pick the CSV that Canvas's Export button saved.")

        self._totals, self.semester, columns = {}, None, {}
        for i, title in enumerate(head):
            if m := TOTAL.match(title):
                self._totals[m[1]] = i
                self.semester = m[2] or self.semester
            elif not GROUP_TOTAL.search(title) and (m := NUMBERED.search(title)):
                columns[int(m[1])] = i
        known = {a["id"] for g in self.groups for a in g["assignments"]}
        self._columns = {a_id: i for a_id, i in columns.items() if a_id in known}
        self.unknown = [head[i] for a_id, i in columns.items() if a_id not in known]
        if not self._columns:
            raise FileError("The CSV and the pasted text are from different classes. Get both from the same class.")

        self._students = {}
        for row in rows[1:]:
            user_id = row[head.index("ID")].strip() if len(row) == len(head) else ""
            if user_id.isdigit() and row[0].strip() not in ("Student, Test", "Test Student"):
                self._students[int(user_id)] = row
        if not self._students:
            raise FileError("That CSV has no students in it.")

    def _number(self, cell: str) -> float | None:
        cell = cell.strip()
        if self._comma:
            cell = cell.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", cell):  # 1,050.00
            cell = cell.replace(",", "")
        return float(cell) if re.fullmatch(r"-?\d+(\.\d+)?", cell) else None

    # ---------- the same questions the real Canvas answers ----------

    def list_assignment_groups(self, course_id=None) -> list[dict]:
        return self.groups

    def student_submissions(self, course_id, user_id: int) -> list[dict]:
        found = []
        for a_id, i in self._columns.items():
            cell = self._students[user_id][i].strip()
            if cell == "N/A":  # not given to this student
                continue
            score = self._number(cell)
            # Something that isn't a number, like a letter, is shown but never counted or filled with 0.
            found.append({"assignment_id": a_id, "score": score, "excused": cell == "EX",
                          "submitted_at": "unreadable" if cell and score is None else None})
        return found

    def student_enrollments(self, course_id=None, period_id=None, user_id: int | None = None) -> list[dict]:
        return [self._enrollment(uid, row) for uid, row in self._students.items() if user_id in (None, uid)]

    def _enrollment(self, uid: int, row: list[str]) -> dict:
        def total(name):
            return self._number(row[self._totals[name]]) if name in self._totals else None

        last, _, first = row[0].strip().partition(", ")
        return {"enrollment_state": "active",
                "user": {"id": uid, "name": f"{first} {last}".strip(), "sortable_name": row[0].strip()},
                "grades": {"current_score": total("Current"), "unposted_current_score": total("Unposted Current"),
                           "final_score": total("Final"), "unposted_final_score": total("Unposted Final"),
                           "override_score": total("Override")}}
