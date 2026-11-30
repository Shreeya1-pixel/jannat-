"""Demo team roster: name → email / Slack user ID (sample_data/members.json)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import ROOT

MEMBERS_PATH = ROOT / "sample_data" / "members.json"


@lru_cache(maxsize=1)
def load_roster() -> dict[str, Any]:
    if not MEMBERS_PATH.exists():
        return {"main_channel": "#team-followthrough", "members": []}
    return json.loads(MEMBERS_PATH.read_text(encoding="utf-8"))


def main_channel() -> str:
    return str(load_roster().get("main_channel") or "#team-followthrough")


def members() -> list[dict[str, str]]:
    return list(load_roster().get("members") or [])


def resolve_member(name_or_email: str) -> dict[str, str] | None:
    key = (name_or_email or "").strip().lower()
    if not key:
        return None
    for m in members():
        if m.get("name", "").lower() == key:
            return m
        if m.get("email", "").lower() == key:
            return m
        if key.split("@")[0] and m.get("name", "").lower().startswith(key.split("@")[0]):
            return m
    # first-name match
    first = key.split()[0] if key else ""
    for m in members():
        if m.get("name", "").lower().split()[0] == first:
            return m
    return None


def email_to_slack_map() -> dict[str, str]:
    return {
        m["email"]: m["slack_user_id"]
        for m in members()
        if m.get("email") and m.get("slack_user_id") and not str(m["slack_user_id"]).endswith("_DEMO")
    }


def slack_id_for(name_or_email: str) -> str | None:
    m = resolve_member(name_or_email)
    if not m:
        return None
    uid = m.get("slack_user_id") or ""
    if not uid or uid.endswith("_DEMO"):
        return None  # placeholder — force channel/@mention or outbox until real IDs set
    return uid


def display_roster() -> list[dict[str, str]]:
    return [
        {
            "name": m.get("name", ""),
            "email": m.get("email", ""),
            "slack_user_id": m.get("slack_user_id", ""),
            "role": m.get("role", ""),
            "ready": bool(m.get("slack_user_id") and not str(m["slack_user_id"]).endswith("_DEMO")),
        }
        for m in members()
    ]
