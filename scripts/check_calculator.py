"""Checks the Incomplete Calculator: reading a CSV, matching it to the groups,
the grade, and the token way in.

Nobody in here is real, nothing contacts Canvas, and everything is saved in a
temporary folder. Run from this folder:

    %USERPROFILE%\\incomplete_calculator_python\\Scripts\\python scripts\\check_calculator.py
"""

from __future__ import annotations

import html
import io
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from calculator import canvas_read, token_store  # noqa: E402
from calculator.app import create_app  # noqa: E402
from calculator.canvas_read import CanvasError, CanvasReader, school_address  # noqa: E402

failures = 0


def check(label: str, ok: bool) -> None:
    global failures
    print(("PASS  " if ok else "FAIL  ") + label)
    if not ok:
        failures += 1


def assignment(a_id, name, points=10.0, **more) -> dict:
    return {"id": a_id, "name": name, "points_possible": points, "grading_type": "points", "published": True,
            "omit_from_final_grade": False, "due_at": "2025-10-10T06:59:00Z", "secure_params": "SECRET-CODE",
            "description": "<p>[brackets] and \"quotes\"</p>", **more}


GROUPS = [
    {"id": 1, "name": " Homework ", "group_weight": 20.0, "rules": {}, "assignments": [
        assignment(10, "HW 1 (Review)"), assignment(11, "HW 2, blank"), assignment(12, "HW 3 excused"),
        assignment(13, "HW 4 letter"), assignment(14, "HW 5 later", due_at="2099-01-01T00:00:00Z"),
        assignment(16, "HW practice", omit_from_final_grade=True), assignment(17, "HW spring"),
        assignment(18, "HW not theirs")]},
    {"id": 2, "name": "Tests", "group_weight": 70.0, "rules": {}, "assignments": [
        assignment(20, "Test 1", 50.0), assignment(21, "Test 2 blank", 50.0)]},
    {"id": 3, "name": "Final Exam", "group_weight": 10.0, "rules": {}, "assignments": []},
]
TEXT = json.dumps(GROUPS)
HEAD = ('Student,ID,SIS User ID,SIS Login ID,Section,HW 1 (Review) (10),"HW 2, blank (11)",HW 3 excused (12),HW 4 letter (13),'
        "HW 5 later (14),HW practice (16),HW not theirs (18),Test 1 (20),Test 2 blank (21){extra},"
        "Homework Current Score (Fall),Homework Unposted Current Score (Fall),"
        "Current Score (Fall),Unposted Current Score (Fall),Final Score (Fall),Unposted Final Score (Fall),Current Grade (Fall)")
# 9/10 and 40/50 at weights 20 and 70: (18 + 56) / 0.9 = 82.22. The 55.55 is Canvas's whole-year Homework, which isn't used.
PAT = '"Example, Pat",7,S7,pat@example.invalid,Sec 1,9.00,,EX,B+,,0.00,N/A,40.00,{extra},55.55,55.55,{total},{total},41.11,41.11,B-'
SAM = '"Sample, Sam",8,S8,sam@example.invalid,Sec 1,,,,,,,,,{extra},,,,,0.00,0.00,'
TEST = '"Student, Test",99,,x,Sec 1,10.00,,,,,,,50.00,{extra},,,100.00,100.00,50.00,50.00,A'


def gradebook(total="82.22", extra_head="", extra="", manual=True) -> str:
    lines = [HEAD.format(extra=extra_head)]
    width = HEAD.count(",") - 1 + (1 if extra_head else 0)  # one comma in the heading is inside quotes
    if manual:  # this row is only there when an assignment is posted by hand
        lines.append("," * 5 + "Manual Posting" + "," * (width - 5))
    lines.append("    Points Possible,,,,,10,10,10,10,10,10,10,50,50" + ("," if extra_head else "")
                 + ",(read only)" * 7)
    lines += [row.format(total=total, extra="," + extra if extra_head else "") for row in (PAT, SAM, TEST)]
    return "\n".join(lines) + "\n"


class PretendCanvas:
    """Stands in for CanvasReader. It can't post: there's nothing here to do it."""

    asked = []

    def __init__(self, address, token):
        self.asked.append((address, token))
        if token == "wrong":
            raise CanvasError("Canvas didn't accept that token.")

    def list_taught_courses(self):
        return ([{"id": 501, "name": "Unweighted", "apply_assignment_group_weights": False}],
                [{"id": 500, "name": "Last Year Math", "apply_assignment_group_weights": True, "term": {"name": "2025/2026"}}])

    def list_grading_periods(self, course_id):
        return [{"id": "254", "title": "Fall", "start_date": "2025-08-12T07:00:00Z"},
                {"id": "255", "title": "Spring", "start_date": "2026-01-05T08:00:00Z"}]

    def student_enrollments(self, course_id, period_id=None, user_id=None):
        return [{"enrollment_state": "active", "user": {"id": 7, "name": "Pat Example", "sortable_name": "Example, Pat"},
                 "grades": {"unposted_current_score": 82.22, "unposted_final_score": 41.11}}]

    def list_assignment_groups(self, course_id):
        return GROUPS

    def student_submissions(self, course_id, user_id):
        def one(a_id, score=None, period=254):
            return {"assignment_id": a_id, "score": score, "grading_period_id": period, "submitted_at": None,
                    "excused": False, "cached_due_date": "2025-10-10T06:59:00Z"}
        return [one(10, 9.0), one(11), one(17, 1.0, 255), one(20, 40.0), one(21)]


class Screen:
    def __init__(self, folder: Path):
        self.folder, self.app = folder, create_app(folder, reader=PretendCanvas)
        self.web = self.app.test_client()

    def post(self, url, origin="http://localhost", **data):
        return self.web.post(url, data=data, headers={"Origin": origin}, content_type="multipart/form-data")

    def text(self, url) -> str:
        return flat(self.web.get(url))

    def upload(self, csv_text, groups=TEXT, filename="2026-01-01T0900_Grades-Math_2.csv"):
        content = csv_text if isinstance(csv_text, bytes) else csv_text.encode("utf-8")
        return self.post("/csv", gradebook=(io.BytesIO(content), filename), groups=groups)

    def calculation(self, csv_text, groups=TEXT, student=7) -> tuple[str, dict]:
        url = self.post(self.upload(csv_text, groups).location, student=student).location
        return url, self.record(url)

    def record(self, url) -> dict:
        return json.loads((self.folder / "calculations" / (url.rsplit("/", 1)[1] + ".json")).read_text(encoding="utf-8"))

    def save(self, url, **boxes) -> dict:
        return self.post(url, action="save", **boxes).get_json()


def flat(response) -> str:
    return re.sub(r"\s+", " ", html.unescape(response.get_data(as_text=True)))


with tempfile.TemporaryDirectory() as t:
    s = Screen(Path(t))

    print("A CSV")
    answer = s.upload(gradebook())
    page = s.text(answer.location)
    check("it shows the class, the semester, and both students, but not Canvas's test student",
          all(x in page for x in ("Math 2", "Fall", "Example, Pat", "Sample, Sam")) and "Student, Test" not in page)
    check("picking nobody asks again", "Pick a student." in flat(s.post(answer.location, student="")))
    url, record = s.calculation(gradebook())
    states = {r["assignment_id"]: (r["state"], r["canvas_score"]) for r in record["rows"]}
    check("scores are matched by number, and a comma or brackets in a name don't matter",
          states[10] == ("graded", 9.0) and states[20] == ("graded", 40.0))
    check("blank, excused, later, and unreadable are told apart",
          [states[i][0] for i in (11, 12, 13, 14, 21)] == ["missing", "excused", "turned_in", "not_due", "missing"])
    check("left out: doesn't count toward the grade, not given to them, not in this semester", not states.keys() & {16, 17, 18})
    page = s.text(url)
    check("before changes it's 82.22, the same as Canvas, with no mismatch warning",
          page.count("82.22%") == 2 and "Before any changes" not in page)
    check("it warns that blanks could be ungraded work", "Check the blanks in Canvas" in page and "Fill blanks with 0 (2)" in page)
    check("the group percent is worked out, not taken from the CSV's whole-year column", "90.00%" in page and "55.55" not in page)
    check("filling blanks with 0 gives 41.11", s.save(url, fill_missing="1")["total"] == 41.11)
    # 19/20 homework, 40/100 tests, 80% final: 19 + 28 + 8 = 55
    check("typed scores and a typed final give 55", s.save(url, fill_missing="1", score_11="10", percent_3="80")["total"] == 55)
    check("a typo is refused and nothing changes",
          s.save(url, score_11="1o")["wrong"] == ["score_11"] and s.record(url)["groups"][2]["percent"] == 80)
    check("a student with nothing scored has no grade and no warning",
          (lambda r: r["mismatch"] is None and r["canvas"]["current"] is None)(s.calculation(gradebook(), student=8)[1]))

    print("\nWarnings")
    check("a total that doesn't match the CSV's is pointed out",
          "work out to 82.22%, but the CSV says 85.00%" in s.text(s.calculation(gradebook(total="85.00"))[0]))
    check("an assignment the groups page doesn't have is named",
          "New Quiz (77)" in s.text(s.calculation(gradebook(extra_head=",New Quiz (77)", extra="5.00"))[0]))
    rules = json.dumps([{**GROUPS[0], "rules": {"drop_lowest": 1}}, *GROUPS[1:]])
    check("a drop-lowest rule is pointed out", "drops some scores in Homework" in s.text(s.calculation(gradebook(), rules)[0]))
    whole = re.sub(r" \(Fall\)", "", gradebook())
    check("a CSV that names no semester is pointed out", "doesn't name a semester" in s.text(s.upload(whole).location))

    print("\nOther shapes of the same files")
    same = s.calculation(gradebook())[1]["rows"]
    semicolons = "\n".join(";".join(re.sub(r"^(\d+)\.(\d+)$", r"\1,\2", c) for c in row)
                           for row in __import__("csv").reader(io.StringIO(gradebook())))
    check("semicolons and decimal commas", s.calculation(semicolons)[1]["rows"] == same)
    check("Windows line endings and a hidden mark at the start (Excel)",
          s.calculation(b"\xef\xbb\xbf" + gradebook().replace("\n", "\r\n").encode())[1]["rows"] == same)
    check("no Manual Posting row", s.calculation(gradebook(manual=False))[1]["rows"] == same)
    check("Chrome's Pretty-print label copied along", s.calculation(gradebook(), "Pretty-print\n" + json.dumps(GROUPS, indent=2))[1]["rows"] == same)
    long = json.dumps([{**GROUPS[0], "assignments": [{**a, "description": "x" * 400_000} for a in GROUPS[0]["assignments"]]}, *GROUPS[1:]])
    check(f"very long assignment instructions ({len(long) / 1e6:.0f} million characters)", s.calculation(gradebook(), long)[1]["rows"] == same)

    print("\nWrong files")
    for label, csv_text, groups, says in (
            ("half of the text", gradebook(), TEXT[:-40], "isn't complete"),
            ("something else pasted", gradebook(), "hello", "isn't complete"),
            ("a different class", gradebook(), re.sub(r'"id": (\d\d),', r'"id": 9\1,', TEXT), "different classes"),
            ("a class without weights", gradebook(), re.sub(r'"group_weight": [\d.]+', '"group_weight": 0', TEXT), "doesn't weight"),
            ("not a gradebook", "a,b\n1,2\n", TEXT, "isn't a Canvas gradebook"),
            ("an empty file", "", TEXT, "isn't a Canvas gradebook"),
            ("no students", "\n".join(gradebook().splitlines()[:3]), TEXT, "no students")):
        check(label, says in flat(s.upload(csv_text, groups)))

    print("\nWhat's saved")
    saved = "".join(p.read_text(encoding="utf-8") for p in (Path(t) / "calculations").glob("*.json"))
    check("Canvas's internal codes and other students aren't",
          "SECRET-CODE" not in saved and "Example" in saved and "example.invalid" not in saved)
    check("the home page lists it, and Delete removes it",
          "Pat Example" in s.text("/") and s.post(url, action="delete").status_code == 302 and s.web.get(url).status_code == 404)

    print("\nA Canvas token")
    token_file = Path(t) / "canvas_token"
    check("a wrong token isn't kept", "didn't accept" in flat(s.post("/canvas", action="connect", address="x.example.com", token="wrong"))
          and s.app.login is None)
    s.post("/canvas", action="connect", address="http://x.example.com/courses/5", token="pretend-token")
    check("a good one is, with a secure address, and not in a file",
          s.app.login == ("https://x.example.com", "pretend-token") and not token_file.exists())
    page = s.text("/canvas?course=500")
    check("the page has the class, semesters, and students, and never the token",
          all(x in page for x in ("Last Year Math", "Fall", "Example, Pat")) and "pretend-token" not in page)
    check("a class without weights is explained", "doesn't weight" in s.text("/canvas?course=501"))
    live = s.post("/canvas", course=500, period="254", student=7).location
    check("the live class gives the same grades as the CSV: 82.22, then 41.11",
          s.save(live, fill_missing="0")["total"] == 82.22 and s.save(live, fill_missing="1")["total"] == 41.11)
    check("it says Missing, not Blank", "Missing</span>" in s.text(live) and "The CSV" not in s.text(live))
    s.post("/canvas", action="connect", address="x.example.com", token="pretend-token", remember="1")
    check("Remember saves it locked, and it's there next time",
          b"pretend" not in token_file.read_bytes() and Screen(Path(t)).app.login == ("https://x.example.com", "pretend-token"))
    s.post("/canvas", action="forget")
    check("Forget removes it", not token_file.exists() and s.app.login is None and token_store.load(token_file) is None)

    print("\nOther websites")
    check("can't send anything here", s.post("/canvas", origin="https://evil.example", action="forget").status_code == 403)
    check("can't read anything here", s.web.get("/", headers={"Host": "evil.example:5017"}).status_code == 403)

print("\nTalking to Canvas")
check("addresses", [school_address(x) for x in ("My.School.com/courses/1", "http://a.b", "nope", "https://[")]
      == ["https://my.school.com", "https://a.b", None, None])
check("there's no code that could change Canvas",
      not re.search(r"\.(put|post|delete|patch|request)\(", Path(canvas_read.__file__).read_text(encoding="utf-8")))


class Answer:
    status_code = 200

    def __init__(self, items, after=None):
        self.items, self.links = items, {"next": {"url": after}} if after else {}

    def json(self):
        return self.items


def pages(*answers):
    canvas, left = CanvasReader("https://a.b", "t"), list(answers)
    canvas._session.get = lambda *a, **k: left.pop(0)
    return canvas


check("long answers are read to the end", pages(Answer([1], "https://a.b/2"), Answer([2])).list_assignment_groups(1) == [1, 2])
try:
    pages(Answer([1], "https://a.b.evil.example/2"), Answer([2])).list_assignment_groups(1)
    check("a link to another website isn't followed", False)
except CanvasError:
    check("a link to another website isn't followed", True)

print(f"\n{'All checks passed.' if not failures else f'{failures} check(s) FAILED.'}")
sys.exit(1 if failures else 0)
