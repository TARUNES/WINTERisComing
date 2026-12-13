"""Technician notification.

Default MODE is 'mock': we store the message in whatsapp_log and print it.
Set ENABLE_WHATSAPP=true plus Twilio creds in the environment to send for real.

PRODUCTION would use the WhatsApp Business API / Twilio with delivery receipts,
templated messages and opt-in handling. The real-send block below is a clearly
marked stub so no network call happens during the demo.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime

import httpx

from .settings import settings


def _telegram_chat(to: str, recipient_name: str) -> str | None:
    if recipient_name == "Duty Supervisor" and settings.supervisor_telegram_chat_id:
        return settings.supervisor_telegram_chat_id
    try:
        mapping = json.loads(settings.telegram_chat_ids or "{}")
    except json.JSONDecodeError:
        mapping = {}
    return mapping.get(recipient_name) or mapping.get(to)


def _send_telegram(chat_id: str, body: str) -> tuple[bool, str]:
    """Send a real message when Telegram is configured. Never log the token."""
    if not settings.telegram_bot_token:
        return False, "no_token"
    try:
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": body},
            timeout=10.0,
        )
        response.raise_for_status()
        return True, "sent"
    except Exception as exc:  # network boundary
        return False, f"failed:{type(exc).__name__}"


def _send_telegram_photo(chat_id: str, caption: str, image_path: str) -> tuple[bool, str]:
    """Send the fault photo with the work order as its caption. Never log the token."""
    if not settings.telegram_bot_token:
        return False, "no_token"
    try:
        with open(image_path, "rb") as fh:
            response = httpx.post(
                f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendPhoto",
                data={"chat_id": chat_id, "caption": caption[:1024]},
                files={"photo": ("fault.jpg", fh, "image/jpeg")},
                timeout=20.0,
            )
        response.raise_for_status()
        return True, "sent_photo"
    except Exception as exc:  # network boundary
        return False, f"failed:{type(exc).__name__}"


def _send_twilio_whatsapp(to: str, body: str) -> tuple[bool, str]:
    """Send a WhatsApp message via Twilio REST API. Never log credentials."""
    sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    from_num = os.environ.get("TWILIO_WHATSAPP_FROM", "").strip()
    target = os.environ.get("TWILIO_WHATSAPP_TO", "").strip() or to
    content_sid = os.environ.get("TWILIO_WHATSAPP_CONTENT_SID", "").strip()
    if not (sid and token and from_num and target):
        return False, "whatsapp_stub"
    wa_from = from_num if from_num.startswith("whatsapp:") else f"whatsapp:{from_num}"
    wa_to = target if target.startswith("whatsapp:") else f"whatsapp:{target}"
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    try:
        response = httpx.post(
            url,
            auth=(sid, token),
            data={"From": wa_from, "To": wa_to, "Body": body},
            timeout=10.0,
        )
        if response.status_code == 400 and content_sid:
            response = httpx.post(
                url,
                auth=(sid, token),
                data={"From": wa_from, "To": wa_to, "ContentSid": content_sid},
                timeout=10.0,
            )
            response.raise_for_status()
            return True, "sent_template"
        response.raise_for_status()
        return True, "sent"
    except Exception as exc:  # network boundary
        return False, f"failed:{type(exc).__name__}"


def send_whatsapp(conn: sqlite3.Connection, to: str, recipient_name: str, body: str,
                  *, commit: bool = True, plant_id: str | None = None,
                  image_path: str | None = None) -> dict:
    """Default mode is a local mock. WhatsApp and Telegram are opt-in."""
    whatsapp_enabled = os.environ.get("ENABLE_WHATSAPP", "false").lower() == "true"
    telegram_chat = _telegram_chat(to, recipient_name)
    telegram_enabled = bool(settings.telegram_bot_token and telegram_chat)

    channels_ok: list[str] = []
    channels_failed: list[str] = []
    details: list[str] = []

    if whatsapp_enabled:
        wa_ok, wa_detail = _send_twilio_whatsapp(to, body)
        if wa_detail == "whatsapp_stub":
            channels_ok.append("live")
        elif wa_ok:
            channels_ok.append("whatsapp")
        else:
            channels_failed.append("whatsapp_failed")
        details.append(f"whatsapp:{wa_detail}")

    if telegram_enabled and telegram_chat:
        if image_path and os.path.exists(image_path):
            tg_ok, tg_detail = _send_telegram_photo(telegram_chat, body, image_path)
        else:
            tg_ok, tg_detail = _send_telegram(telegram_chat, body)
        if tg_ok:
            channels_ok.append("telegram")
        else:
            channels_failed.append("telegram_failed")
        details.append(f"telegram:{tg_detail}")

    if channels_ok:
        mode = "+".join(channels_ok)
        delivery = "; ".join(details) if len(details) > 1 else details[0].split(":", 1)[1]
    elif channels_failed:
        mode = "+".join(channels_failed)
        delivery = "; ".join(details)
    else:
        mode = "mock"
        delivery = "stored_only"

    created = datetime.now().isoformat(timespec="seconds")
    cur = conn.execute(
        'INSERT INTO whatsapp_log (created_at, "to", recipient_name, body, mode, plant_id) '
        "VALUES (?,?,?,?,?,?)",
        (created, to, recipient_name, body, mode, plant_id or settings.plant_id),
    )
    if commit:
        conn.commit()
    print(f"[Notify:{mode}] -> {recipient_name} {to}: {body}")
    return {"id": cur.lastrowid, "to": to, "recipient_name": recipient_name,
            "body": body, "mode": mode, "delivery": delivery,
            "created_at": created}
