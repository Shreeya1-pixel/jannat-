"""Helper plug-ins. Only outreach is fully implemented; others are stubs."""

from __future__ import annotations

from typing import Any, Protocol


class HelperPlugin(Protocol):
    name: str
    implemented: bool

    def describe(self) -> dict[str, Any]: ...


class OutreachHelper:
    name = "outreach"
    implemented = True

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "implemented": True,
            "summary": "CSV contacts → personalised drafts → owner approval → send → track replies",
        }


class ScheduleFollowUpHelper:
    name = "schedule_followup"
    implemented = False

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "implemented": False,
            "summary": "Stub: propose times and draft a calendar invite for a follow-up meeting.",
            "status": "plugin interface only — not built for this demo",
        }


class DraftReportHelper:
    name = "draft_report"
    implemented = False

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "implemented": False,
            "summary": "Stub: draft a short report from meeting notes for owner edit.",
            "status": "plugin interface only — not built for this demo",
        }


HELPERS: list[HelperPlugin] = [
    OutreachHelper(),
    ScheduleFollowUpHelper(),
    DraftReportHelper(),
]


def list_helpers() -> list[dict[str, Any]]:
    return [h.describe() for h in HELPERS]