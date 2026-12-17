"""The calculator's pages. Runs only on this computer.

Two ways in: your own Canvas token, or a gradebook CSV plus the assignment
groups text. After that everything is the same (incomplete.py), and nothing
can be sent to Canvas.
"""

from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, abort, redirect, render_template, request, url_for

from . import token_store
from .canvas_read import CanvasError, CanvasReader, school_address
from .gradebook_file import FileError, GradebookFile
from .incomplete import (
    RECORD_ID, apply_edits, build_record, list_records, load_record, record_path, result, rows_in, save_record,
    student_choices, takes_percent,
)

MAX_UPLOAD = 60 * 1024 * 1024  # the groups text holds every assignment's instructions, so it can be long


def create_app(data_dir: Path, reader=CanvasReader) -> Flask:
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=MAX_UPLOAD, MAX_FORM_MEMORY_SIZE=MAX_UPLOAD)
    records_dir, token_file = data_dir / "calculations", data_dir / "canvas_token"
    app.login = token_store.load(token_file)  # (address, token), or None
    app.classes = {}  # the CSV being used, {key: (GradebookFile, class name)}; never saved

    @app.before_request
    def this_computer_only():
        # Another website open in the browser can't read or change anything here.
        if urlparse(f"//{request.host}").hostname not in ("127.0.0.1", "localhost"):
            abort(403)
        if request.method == "POST":
            origin = request.headers.get("Origin") or request.headers.get("Referer")
            if not origin or urlparse(origin).netloc != request.host:
                abort(403)

    @app.template_filter("clock")
    def clock(value: str) -> str:
        at = datetime.fromisoformat(value)
        return f"{at:%a %b} {at.day}, " + at.strftime("%I:%M %p").lstrip("0").lower()

    def save_new(record: dict):
        at = datetime.now()
        while record_path(records_dir, f"{at:%Y%m%d_%H%M%S}").exists():
            at += timedelta(seconds=1)
        record_id = f"{at:%Y%m%d_%H%M%S}"
        save_record(record_path(records_dir, record_id), record)
        return redirect(url_for("table", record_id=record_id))

    @app.get("/")
    def home():
        saved = [(record_id, r, result(r)["total"]) for record_id, r in list_records(records_dir)]
        return render_template("home.html", saved=saved)

    # ---------- with a Canvas token ----------

    @app.route("/canvas", methods=["GET", "POST"])
    def canvas_start():
        page = {"address": "", "current": [], "finished": [], "course": None, "students": [], "periods": [],
                "picked_period": request.form.get("period"), "error": None}
        action = request.form.get("action")
        if action == "forget":
            app.login = None
            token_store.forget(token_file)
            return redirect(url_for("canvas_start"))
        try:
            if action == "connect":
                page["address"] = request.form.get("address", "").strip()
                address, token = school_address(page["address"]), request.form.get("token", "").strip()
                if not address:
                    raise CanvasError("That isn't a web address. It looks like yourschool.instructure.com.")
                if not re.fullmatch(r"[\x21-\x7e]+", token):
                    raise CanvasError("Paste your Canvas token.")
                reader(address, token).list_taught_courses()  # an error here means it isn't kept
                app.login = (address, token)
                if request.form.get("remember"):
                    token_store.save(token_file, address, token)
                return redirect(url_for("canvas_start"))
            if app.login:
                answer = canvas_step(page, reader(*app.login))
                if answer:
                    return answer
        except CanvasError as e:
            page["error"] = str(e)
        return render_template("canvas_start.html", connected=app.login and app.login[0],
                               remembered=token_file.exists(), **page)

    def canvas_step(page: dict, canvas):
        """Fills in the page's menus. Once a student is picked, reads their
        grade book and returns its page."""
        page["current"], page["finished"] = canvas.list_taught_courses()
        course_id = request.values.get("course", type=int)
        if not course_id:
            return None
        course = page["course"] = next((c for c in page["current"] + page["finished"] if c["id"] == course_id), None)
        if course is None:
            abort(404)
        if not course.get("apply_assignment_group_weights"):
            raise CanvasError("This class doesn't weight its assignment groups, so there's no weighted average to work out.")
        page["students"] = students = student_choices(canvas.student_enrollments(course_id))
        page["periods"] = periods = canvas.list_grading_periods(course_id)
        if not students:
            raise CanvasError("This class has no students.")
        if not page["picked_period"] and periods:
            # Start on the latest semester that has begun.
            today = datetime.now().astimezone()
            begun = [p for p in periods if p.get("start_date")
                     and datetime.fromisoformat(p["start_date"].replace("Z", "+00:00")) <= today]
            page["picked_period"] = str((begun or periods[:1])[-1]["id"])
        if request.method != "POST":
            return None
        user_id = request.form.get("student", type=int)
        name = next((s["name"] for s in students if s["id"] == user_id), None)
        period = next((p for p in periods if str(p["id"]) == page["picked_period"]), None)
        if name is None:
            raise CanvasError("Pick a student.")
        if periods and period is None:
            raise CanvasError("Pick a semester.")
        return save_new(build_record(canvas, course, period, user_id, name))

    # ---------- with a CSV ----------

    @app.route("/csv", methods=["GET", "POST"])
    def csv_start():
        error, groups_text = None, request.form.get("groups", "")
        if request.method == "POST":
            file = request.files.get("gradebook")
            try:
                if not file or not file.filename:
                    raise FileError("Pick the gradebook CSV.")
                book = GradebookFile(file.read(), groups_text)
            except FileError as e:
                error = str(e)
            else:
                name = re.sub(r"^.*?Grades-|\.csv$", "", file.filename).replace("_", " ").strip() or "Class"
                key = secrets.token_hex(8)
                app.classes = {key: (book, name)}  # only the latest one is kept
                return redirect(url_for("csv_student", key=key))
        return render_template("csv_start.html", error=error, groups_text=groups_text)

    @app.route("/csv/<key>", methods=["GET", "POST"])
    def csv_student(key):
        if key not in app.classes:  # the program was closed since
            return redirect(url_for("csv_start"))
        book, name = app.classes[key]
        students, error = student_choices(book.student_enrollments()), None
        if request.method == "POST":
            student = next((s for s in students if s["id"] == request.form.get("student", type=int)), None)
            if student:
                return save_new(csv_record(book, name, student))
            error = "Pick a student."
        return render_template("csv_student.html", name=name, semester=book.semester, students=students, error=error)

    def csv_record(book: GradebookFile, name: str, student: dict) -> dict:
        record = build_record(book, {"id": None, "name": name}, None, student["id"], student["name"])
        worked_out, exported = result(record)["total"], record["canvas"]["current"]
        if None in (worked_out, exported):
            agrees = worked_out is exported
        else:
            agrees = abs(worked_out - exported) < 0.015
        record.update(source="csv", period=book.semester, unknown=book.unknown,
                      mismatch=None if agrees else {"worked_out": worked_out, "exported": exported})
        return record

    # ---------- the calculation ----------

    @app.route("/calculation/<record_id>", methods=["GET", "POST"])
    def table(record_id):
        path = record_path(records_dir, record_id)
        if not RECORD_ID.match(record_id) or not path.is_file():
            abort(404)
        record = load_record(path)
        if request.method == "POST":
            action = request.form.get("action")
            if action == "delete":
                path.unlink()
                return redirect(url_for("home"))
            if action != "save":
                abort(400)
            wrong = apply_edits(record, request.form)
            if not wrong:
                save_record(path, record)
            return {"wrong": wrong, **result(record)}
        return render_template("table.html", record=record, result=result(record), rows_in=rows_in,
                               takes_percent=takes_percent, missing=sum(r["state"] == "missing" for r in record["rows"]))

    return app
