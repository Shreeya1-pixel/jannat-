"""Real Slack delivery: incoming webhook + Bot API (chat.postMessage / users.lookupByEmail)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.config import OUTBOX_DIR, settings
from app.models import AppSetting


def _stamp() -> str:
    return datetime.utcnow().strftime("%Y%m%dT%H%M%S%f")


def _outbox(kind: str, payload: str) -> str:
    path = OUTBOX_DIR / f"slack_{kind}_{_stamp()}.txt"
    path.write_text(payload, encoding="utf-8")
    return f"outbox:{path.name}"


def get_slack_config(db: Session | None = None) -> dict[str, str]:
    """Merge env defaults with DB settings + members.json email map."""
    from app.services.members import email_to_slack_map, main_channel

    roster_map = email_to_slack_map()
    env_map: dict[str, str] = {}
    try:
        env_map = json.loads(settings.slack_email_map or "{}")
    except json.JSONDecodeError:
        env_map = {}
    merged = {**roster_map, **env_map}

    cfg = {
        "webhook_url": settings.slack_webhook_url or "",
        "bot_token": settings.slack_bot_token or "",
        "default_channel": settings.slack_default_channel or main_channel(),
        "email_map": json.dumps(merged),
    }
    if db is not None:
        for row in db.query(AppSetting).filter(AppSetting.key.like("slack_%")).all():
            key = row.key.removeprefix("slack_")
            if key in cfg and row.value:
                cfg[key] = row.value
        # Re-merge members into whatever email_map is stored
        try:
            stored = json.loads(cfg["email_map"] or "{}")
        except json.JSONDecodeError:
            stored = {}
        cfg["email_map"] = json.dumps({**roster_map, **stored})
    return cfg


def save_slack_config(db: Session, data: dict[str, str]) -> dict[str, str]:
    allowed = {"webhook_url", "bot_token", "default_channel", "email_map"}
    for k, v in data.items():
        if k not in allowed:
            continue
        row = db.query(AppSetting).filter(AppSetting.key == f"slack_{k}").one_or_none()
        if row is None:
            row = AppSetting(key=f"slack_{k}", value=v or "")
            db.add(row)
        else:
            row.value = v or ""
    db.commit()
    return get_slack_config(db)


def status(db: Session | None = None) -> dict[str, Any]:
    cfg = get_slack_config(db)
    return {
        "webhook_configured": bool(cfg["webhook_url"]),
        "bot_configured": bool(cfg["bot_token"].startswith("xoxb-")),
        "default_channel": cfg["default_channel"],
        "mode": (
            "bot+webhook"
            if cfg["bot_token"].startswith("xoxb-") and cfg["webhook_url"]
            else "bot"
            if cfg["bot_token"].startswith("xoxb-")
            else "webhook"
            if cfg["webhook_url"]
            else "outbox_only"
        ),
    }


def _email_to_user_id(token: str, email: str, email_map: str) -> str | None:
    try:
        mapping = json.loads(email_map or "{}")
        if email in mapping:
            return mapping[email]
    except json.JSONDecodeError:
        pass
    if not token.startswith("xoxb-") or not email:
        return None
    try:
        r = httpx.get(
            "https://slack.com/api/users.lookupByEmail",
            params={"email": email},
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
        data = r.json()
        if data.get("ok"):
            return data["user"]["id"]
    except Exception:  # noqa: BLE001
        return None
    return None


def post_webhook(webhook_url: str, text: str, blocks: list | None = None) -> dict:
    payload: dict[str, Any] = {"text": text}
    if blocks:
        payload["blocks"] = blocks
    _outbox("webhook", json.dumps(payload, indent=2))
    if not webhook_url:
        return {"ok": False, "via": "outbox", "error": "no_webhook"}
    r = httpx.post(webhook_url, json=payload, timeout=15)
    body = (r.text or "").strip()
    if r.status_code >= 400 or body not in {"ok", ""}:
        # Slack often returns plain errors like messages_tab_disabled
        err = body or f"http_{r.status_code}"
        hint = ""
        if "messages_tab_disabled" in err:
            hint = (
                " Webhook is pointed at the app Messages tab, not a channel. "
                "In Slack app → Incoming Webhooks → Add New Webhook → pick #followthrough or #general."
            )
        return {"ok": False, "via": "webhook", "error": err, "hint": hint.strip()}
    return {"ok": True, "via": "webhook", "response": body or "ok"}


def post_message(
    token: str,
    *,
    channel: str,
    text: str,
    blocks: list | None = None,
    thread_ts: str | None = None,
) -> dict:
    payload: dict[str, Any] = {"channel": channel, "text": text}
    if blocks:
        payload["blocks"] = blocks
    if thread_ts:
        payload["thread_ts"] = thread_ts
    _outbox("api", json.dumps(payload, indent=2))
    if not token.startswith("xoxb-"):
        return {"ok": False, "via": "outbox", "error": "no_bot_token"}
    r = httpx.post(
        "https://slack.com/api/chat.postMessage",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
        json=payload,
        timeout=15,
    )
    data = r.json()
    if not data.get("ok"):
        return {"ok": False, "via": "api", "error": data.get("error", "unknown")}
    return {"ok": True, "via": "api", "ts": data.get("ts"), "channel": data.get("channel")}


def open_dm(token: str, user_id: str) -> dict:
    """Open (or reuse) a 1:1 DM between the FollowThrough bot and a user."""
    _outbox("open_dm", json.dumps({"users": user_id}))
    if not token.startswith("xoxb-") or not user_id:
        return {"ok": False, "error": "no_bot_token_or_user"}
    r = httpx.post(
        "https://slack.com/api/conversations.open",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
        json={"users": user_id},
        timeout=15,
    )
    data = r.json()
    if not data.get("ok"):
        return {"ok": False, "error": data.get("error", "unknown")}
    ch = (data.get("channel") or {}).get("id")
    return {"ok": True, "channel": ch}


def _person_label(to_email: str, owner_name: str = "") -> str:
    from app.services.members import resolve_member

    m = resolve_member(owner_name or to_email)
    if m:
        return m.get("name") or owner_name or to_email
    if owner_name:
        return owner_name
    return (to_email or "teammate").split("@")[0].title()


def _thread_key(owner: str) -> str:
    return f"slack_thread::{_person_label('', owner).lower()}"


def _get_setting(db: Session | None, key: str) -> str:
    if db is None:
        return ""
    row = db.query(AppSetting).filter(AppSetting.key == key).one_or_none()
    return row.value if row else ""


def _set_setting(db: Session | None, key: str, value: str) -> None:
    if db is None:
        return
    row = db.query(AppSetting).filter(AppSetting.key == key).one_or_none()
    if row is None:
        db.add(AppSetting(key=key, value=value))
    else:
        row.value = value
    db.commit()


def task_blocks(
    *,
    subject: str,
    body: str,
    accept_url: str | None = None,
    decline_url: str | None = None,
    done_url: str | None = None,
    blocked_url: str | None = None,
    help_url: str | None = None,
) -> list[dict]:
    blocks: list[dict] = [
        {"type": "header", "text": {"type": "plain_text", "text": subject[:140]}},
        {"type": "section", "text": {"type": "mrkdwn", "text": body[:2900]}},
    ]
    elements = []
    if accept_url:
        elements.append(
            {"type": "button", "text": {"type": "plain_text", "text": "Accept"}, "url": accept_url, "style": "primary"}
        )
    if decline_url:
        elements.append(
            {"type": "button", "text": {"type": "plain_text", "text": "Decline"}, "url": decline_url}
        )
    if done_url:
        elements.append(
            {"type": "button", "text": {"type": "plain_text", "text": "Done"}, "url": done_url, "style": "primary"}
        )
    if blocked_url:
        elements.append(
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Need more time"},
                "url": blocked_url,
            }
        )
    if help_url:
        elements.append(
            {"type": "button", "text": {"type": "plain_text", "text": "Help me with this"}, "url": help_url}
        )
    # Slack allows max 5 buttons per actions block
    if elements:
        blocks.append({"type": "actions", "elements": elements[:5]})
    return blocks


def resolve_user_id(db: Session | None, name_or_email: str) -> str | None:
    from app.services.members import slack_id_for

    uid = slack_id_for(name_or_email)
    if uid:
        return uid
    cfg = get_slack_config(db)
    return _email_to_user_id(cfg["bot_token"], name_or_email, cfg["email_map"])


def post_channel_summary(
    db: Session | None,
    *,
    title: str,
    ownership: list[dict[str, Any]],
) -> dict:
    """Post all tasks to #team-followthrough (or configured main channel)."""
    from app.services.members import main_channel

    cfg = get_slack_config(db)
    channel = cfg["default_channel"] or main_channel()
    lines = [f"*FollowThrough — {title}*", "", "*Tasks approved:*"]
    for o in ownership:
        owner = o.get("owner_name") or "?"
        uid = resolve_user_id(db, o.get("owner_email") or owner)
        mention = f"<@{uid}>" if uid else f"*{owner}*"
        due = o.get("deadline") or "TBD"
        lines.append(f"• {mention} — {o.get('title', '')[:80]} _(due {due})_")
    text = "\n".join(lines)
    if cfg["bot_token"].startswith("xoxb-"):
        return post_message(cfg["bot_token"], channel=channel, text=text)
    if cfg["webhook_url"]:
        return post_webhook(cfg["webhook_url"], text)
    _outbox("channel_summary", text)
    return {"ok": False, "via": "outbox", "error": "slack_not_connected", "preview": text}


def notify_slack(
    db: Session | None,
    *,
    to_email: str,
    subject: str,
    body: str,
    accept_url: str | None = None,
    decline_url: str | None = None,
    done_url: str | None = None,
    blocked_url: str | None = None,
    help_url: str | None = None,
    force_channel: bool = False,
    owner_name: str = "",
) -> dict:
    """Deliver to a *separate* chat per person when possible.

    Priority:
      1. Bot DM (conversations.open → chat.postMessage) — real separate chats
      2. Bot channel thread rooted per person
      3. Webhook with a clear “FollowThrough → Name” separator (one channel, labeled chats)
    """
    cfg = get_slack_config(db)
    person = _person_label(to_email, owner_name)
    chat_subject = f"FollowThrough → {person}"
    blocks = task_blocks(
        subject=chat_subject if not subject.startswith("FollowThrough") else subject[:140],
        body=f"*{subject}*\n{body}" if subject else body,
        accept_url=accept_url,
        decline_url=decline_url,
        done_url=done_url,
        blocked_url=blocked_url,
        help_url=help_url,
    )
    results: dict[str, Any] = {"email": to_email, "person": person}

    user_id = resolve_user_id(db, to_email) or resolve_user_id(db, owner_name or "")
    token = cfg["bot_token"]

    # --- Real separate DMs ---
    if token.startswith("xoxb-") and user_id and not force_channel:
        opened = open_dm(token, user_id)
        if opened.get("ok") and opened.get("channel"):
            results["dm"] = post_message(
                token,
                channel=opened["channel"],
                text=f"*{chat_subject}*\n*{subject}*\n{body}",
                blocks=blocks,
            )
            results["via"] = "dm"
            return results
        results["open_dm_error"] = opened.get("error")

    # --- Bot: per-person thread in the main channel ---
    if token.startswith("xoxb-"):
        channel = cfg["default_channel"] or "#team-followthrough"
        key = _thread_key(person)
        thread_ts = _get_setting(db, key)
        mention = f"<@{user_id}> " if user_id else ""
        if not thread_ts:
            root = post_message(
                token,
                channel=channel,
                text=f"💬 *{chat_subject}*\n_{mention}Personal task thread — replies stay here._",
            )
            if root.get("ok") and root.get("ts"):
                thread_ts = root["ts"]
                _set_setting(db, key, thread_ts)
                results["thread_root"] = root
        results["thread"] = post_message(
            token,
            channel=channel,
            text=f"{mention}*{subject}*\n{body}",
            blocks=blocks,
            thread_ts=thread_ts,
        )
        results["via"] = "thread"
        return results

    # --- Webhook-only: labeled “chats” in one channel (no real DMs without bot token) ---
    if cfg["webhook_url"]:
        link_lines = []
        if accept_url:
            link_lines.append(f"Accept: {accept_url}")
        if decline_url:
            link_lines.append(f"Decline: {decline_url}")
        if done_url:
            link_lines.append(f"Done: {done_url}")
        if blocked_url:
            link_lines.append(f"Need more time: {blocked_url}")
        if help_url:
            link_lines.append(f"Help: {help_url}")
        msg = (
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"💬 *FollowThrough → {person}*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"*{subject}*\n{body}"
        )
        if link_lines:
            msg += "\n\n" + "\n".join(link_lines)
        results["webhook"] = post_webhook(cfg["webhook_url"], msg, blocks=None)
        results["via"] = "webhook_labeled"
        results["hint"] = (
            "Add a Bot Token (xoxb-) + real Slack user IDs in members.json "
            "to get real separate DMs under Apps → FollowThrough."
        )
        return results

    results["fallback"] = {"ok": False, "via": "outbox", "error": "slack_not_connected"}
    _outbox("unsent", f"TO: {person} <{to_email}>\nSUBJECT: {subject}\n\n{body}")
    return results


def test_connection(db: Session) -> dict:
    cfg = get_slack_config(db)
    text = (
        "FollowThrough is connected. You’ll get task assignments and deadline reminders here.\n"
        f"_Test at {datetime.utcnow().isoformat()}Z_"
    )
    out: dict[str, Any] = {"config": status(db)}
    if cfg["bot_token"].startswith("xoxb-"):
        out["bot"] = post_message(
            cfg["bot_token"],
            channel=cfg["default_channel"] or "#general",
            text=text,
            blocks=task_blocks(subject="FollowThrough connected", body=text),
        )
    if cfg["webhook_url"]:
        # Incoming webhooks: plain text is most reliable
        out["webhook"] = post_webhook(cfg["webhook_url"], text, blocks=None)
        if not out["webhook"].get("ok"):
            out["error"] = out["webhook"].get("error")
            out["hint"] = out["webhook"].get("hint")
    if not cfg["bot_token"].startswith("xoxb-") and not cfg["webhook_url"]:
        out["error"] = "Add a Bot Token (xoxb-…) and/or Incoming Webhook URL first."
        _outbox("test", text)
    return out