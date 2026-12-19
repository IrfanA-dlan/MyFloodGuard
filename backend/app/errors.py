"""Application-level API errors."""

from __future__ import annotations


class ApiFieldError(Exception):
    """A 422 error whose detail list matches FastAPI's validation shape.

    Each item is ``{"field": <name>, "message": <human readable>}`` so the
    frontend can attach messages to the matching form field.
    """

    def __init__(self, detail: list[dict[str, str]]) -> None:
        super().__init__("; ".join(item["message"] for item in detail))
        self.detail = detail
