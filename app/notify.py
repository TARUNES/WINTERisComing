"""Technician notification.

Default MODE is 'mock': we store the message in whatsapp_log and print it.
Set ENABLE_WHATSAPP=true plus Twilio creds in the environment to send for real.

PRODUCTION would use the WhatsApp Business API / Twilio with delivery receipts,
templated messages and opt-in handling. The real-send block below is a clearly
marked stub so no network call happens during the demo.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime


def send_whatsapp(conn: sqlite3.Connection, to: str, recipient_name: str, body: str) -> dict:
    enabled = os.environ.get("ENABLE_WHATSAPP", "false").lower() == "true"
    mode = "live" if enabled else "mock"

    if enabled:
        # --- REAL INTEGRATION HOOK (not exercised in the demo) -------------
        # from twilio.rest import Client
        # client = Client(os.environ["TWILIO_ACCOUNT_SID"],
        #                 os.environ["TWILIO_AUTH_TOKEN"])
        # client.messages.create(
        #     from_=f"whatsapp:{os.environ['TWILIO_WHATSAPP_FROM']}",
        #     to=f"whatsapp:{to}", body=body)
        # -------------------------------------------------------------------
        pass

    created = datetime.now().isoformat(timespec="seconds")
    cur = conn.execute(
        'INSERT INTO whatsapp_log (created_at, "to", recipient_name, body, mode) '
        "VALUES (?,?,?,?,?)",
        (created, to, recipient_name, body, mode),
    )
    conn.commit()
    print(f"[WhatsApp:{mode}] -> {recipient_name} {to}: {body}")
    return {"id": cur.lastrowid, "to": to, "recipient_name": recipient_name,
            "body": body, "mode": mode, "created_at": created}
