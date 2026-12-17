"""Reads Canvas with a teacher's own token. It can only read: there is no code
here that changes anything in Canvas."""

from __future__ import annotations

import re
from urllib.parse import urlparse

import requests


class CanvasError(RuntimeError):
    """The message is shown on the page, in plain words."""


def school_address(text: str) -> str | None:
    """"myschool.instructure.com/courses/12" becomes
    "https://myschool.instructure.com". None if it isn't a web address.
    Always https, so the token is never sent unprotected."""
    text = text.strip()
    try:
        host = urlparse(text if "://" in text else f"https://{text}").hostname or ""
    except ValueError:
        return None
    return f"https://{host}" if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host) else None


class CanvasReader:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url
        self._session = requests.Session()
        self._session.headers["Authorization"] = f"Bearer {token}"

    def _get(self, url: str, params: dict | None = None) -> requests.Response:
        try:
            resp = self._session.get(url, params=params, timeout=60)
        except requests.RequestException:
            raise CanvasError(f"Couldn't reach {self.base_url}. Check the address and your internet.") from None
        if resp.status_code == 401:
            raise CanvasError("Canvas didn't accept that token. It may have been mistyped, deleted, or expired.")
        if resp.status_code != 200:
            raise CanvasError(f"Canvas answered with an error ({resp.status_code}). Try again in a minute.")
        return resp

    def _json(self, resp: requests.Response):
        try:
            return resp.json()
        except ValueError:
            raise CanvasError(f"{self.base_url} doesn't look like a Canvas address.") from None

    def _list(self, path: str, params: dict) -> list[dict]:
        """Every page of a long answer. Only follows links back to the same Canvas."""
        resp = self._get(f"{self.base_url}/api/v1{path}", {"per_page": 100, **params})
        found = []
        while True:
            found += self._json(resp)
            url = resp.links.get("next", {}).get("url")
            if not url:
                return found
            if not url.startswith(self.base_url + "/"):
                raise CanvasError("Canvas sent a link to another website, so reading stopped.")
            resp = self._get(url)

    def list_taught_courses(self) -> tuple[list[dict], list[dict]]:
        """(current, finished) courses you teach, each with its term."""
        return tuple(self._list("/courses", {"enrollment_type": "teacher", "enrollment_state": state,
                                             "include[]": "term"}) for state in ("active", "completed"))

    def list_grading_periods(self, course_id: int) -> list[dict]:
        """The course's semesters, oldest first. Empty if it has none."""
        answer = self._json(self._get(f"{self.base_url}/api/v1/courses/{course_id}/grading_periods"))
        return sorted(answer.get("grading_periods", []), key=lambda p: p.get("start_date") or "")

    def list_assignment_groups(self, course_id: int) -> list[dict]:
        return self._list(f"/courses/{course_id}/assignment_groups", {"include[]": "assignments"})

    def student_enrollments(self, course_id: int, period_id: int | None = None, user_id: int | None = None) -> list[dict]:
        """Student enrollments with Canvas's own grade for that semester (or
        the whole course), including students who left and finished courses."""
        params = {"type[]": "StudentEnrollment", "state[]": ["active", "completed", "inactive"]}
        if period_id is not None:
            params["grading_period_id"] = period_id
        if user_id is not None:
            params["user_id"] = user_id
        return self._list(f"/courses/{course_id}/enrollments", params)

    def student_submissions(self, course_id: int, user_id: int) -> list[dict]:
        return self._list(f"/courses/{course_id}/students/submissions", {"student_ids[]": user_id})
