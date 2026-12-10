"""Astrologer contact, paid packages (Razorpay) and video-call rooms (Jitsi Meet).

Configuration comes from environment variables so secrets never sit in the code:
  ASTROLOGER_NAME, ASTROLOGER_PHONE (digits with country code), ASTROLOGER_EMAIL
  RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET   (from the Razorpay dashboard; test keys start with rzp_test_)
Payments are only marked paid after the Razorpay signature is verified on the server.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "payments.db"
_lock = threading.Lock()

# Prices are fixed on the server; the browser only sends a package id.
PACKAGES = {
    "kundli_pdf": {"title": "Detailed Kundli & Dasha Report", "inr": 1},
    "match_report": {"title": "Ashtakoota Compatibility Report", "inr": 299},
    "video_ticket": {"title": "Video Call Ticket (one call)", "inr": 1500},
}


def contact() -> dict:
    phone = os.environ.get("ASTROLOGER_PHONE", "919702618727").lstrip("+").replace(" ", "")
    return {"name": os.environ.get("ASTROLOGER_NAME", "Santosh Indap"),
            "phone_digits": phone,
            "phone_display": f"+{phone[:2]} {phone[2:]}" if phone.startswith("91") else f"+{phone}",
            "email": os.environ.get("ASTROLOGER_EMAIL", ""),
            "payments_enabled": bool(os.environ.get("RAZORPAY_KEY_ID") and os.environ.get("RAZORPAY_KEY_SECRET")),
            "packages": [{"id": k, **v} for k, v in PACKAGES.items()]}


def _conn():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS payments (order_id TEXT PRIMARY KEY, package_id TEXT, amount_paise INTEGER,"
              " customer TEXT, status TEXT, payment_id TEXT, created TEXT, paid TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tickets (order_id TEXT PRIMARY KEY, token_hash TEXT UNIQUE, state TEXT,"
              " room TEXT, issued TEXT, started TEXT, ended TEXT)")
    return c


def create_order(body: dict) -> dict:
    key_id, secret = os.environ.get("RAZORPAY_KEY_ID"), os.environ.get("RAZORPAY_KEY_SECRET")
    if not (key_id and secret):
        raise ValueError("Online payment is not set up yet. Please contact the astrologer by WhatsApp or phone.")
    pkg = PACKAGES.get(body.get("package_id", ""))
    if not pkg:
        raise ValueError("Unknown package.")
    customer = str(body.get("name") or "Guest")[:80]
    payload = {"amount": pkg["inr"] * 100, "currency": "INR",
               "receipt": "dp_" + secrets.token_hex(6), "notes": {"package": body["package_id"], "customer": customer}}
    auth = base64.b64encode(f"{key_id}:{secret}".encode()).decode()
    req = urllib.request.Request("https://api.razorpay.com/v1/orders", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Basic {auth}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            order = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ValueError(f"Payment gateway error {e.code}: {e.read().decode(errors='ignore')[:200]}")
    except urllib.error.URLError as e:
        raise ValueError(f"Could not reach the payment gateway: {e.reason}")
    with _lock, _conn() as c:
        c.execute("INSERT INTO payments VALUES (?,?,?,?,?,?,?,?)",
                  (order["id"], body["package_id"], payload["amount"], customer, "created", None,
                   datetime.now(timezone.utc).isoformat(), None))
    return {"order_id": order["id"], "amount": payload["amount"], "currency": "INR", "key_id": key_id,
            "title": pkg["title"], "astrologer": contact()["name"]}


def verify_payment(body: dict) -> dict:
    secret = os.environ.get("RAZORPAY_KEY_SECRET")
    if not secret:
        raise ValueError("Online payment is not set up.")
    oid, pid, sig = (body.get(k, "") for k in ("razorpay_order_id", "razorpay_payment_id", "razorpay_signature"))
    expected = hmac.new(secret.encode(), f"{oid}|{pid}".encode(), hashlib.sha256).hexdigest()
    if not (oid and pid and sig and hmac.compare_digest(expected, sig)):
        raise ValueError("Payment could not be verified. If money was deducted, contact the astrologer with your bank reference.")
    with _lock, _conn() as c:
        n = c.execute("UPDATE payments SET status='paid', payment_id=?, paid=? WHERE order_id=?",
                      (pid, datetime.now(timezone.utc).isoformat(), oid)).rowcount
        row = c.execute("SELECT package_id, amount_paise FROM payments WHERE order_id=?", (oid,)).fetchone()
    if not n:
        raise ValueError("Unknown order.")
    out = {"verified": True, "order_id": oid, "payment_id": pid,
           "package": PACKAGES[row[0]]["title"], "amount_inr": row[1] / 100}
    if row[0] == "video_ticket":
        out["ticket"] = _issue_ticket(oid)
    return out


# HQ-TICKET-V1: one paid ticket = one video call. The ticket is used up when the call ends.
TICKET_MAX_MIN = 90  # a call that is never ended closes itself after this many minutes


def _now():
    return datetime.now(timezone.utc)


def _hash(tok: str) -> str:
    return hashlib.sha256(("dp-ticket:" + str(tok)).encode()).hexdigest()


def _issue_ticket(oid: str):
    """Create the ticket for a paid order once. The secret token is returned only this one time."""
    tok = secrets.token_urlsafe(24)
    with _lock, _conn() as c:
        if c.execute("SELECT 1 FROM tickets WHERE order_id=?", (oid,)).fetchone():
            return None
        c.execute("INSERT INTO tickets VALUES (?,?,?,?,?,?,?)",
                  (oid, _hash(tok), "unused", None, _now().isoformat(), None, None))
    return tok


def _load(c, token):
    row = c.execute("SELECT order_id, state, room, started FROM tickets WHERE token_hash=?",
                    (_hash(token or ""),)).fetchone()
    if not row:
        raise ValueError("A video call ticket is required (1 ticket = 1 call = Rs 1500). Please buy a ticket first.")
    oid, state, room, started = row
    if state == "active" and started:
        age = (_now() - datetime.fromisoformat(started)).total_seconds() / 60.0
        if age > TICKET_MAX_MIN:
            c.execute("UPDATE tickets SET state='used', ended=? WHERE order_id=?", (_now().isoformat(), oid))
            state = "used"
    return oid, state, room, started


def _remaining(started):
    if not started:
        return TICKET_MAX_MIN
    left = TICKET_MAX_MIN - (_now() - datetime.fromisoformat(started)).total_seconds() / 60.0
    return max(0, int(left))


_USED = "This ticket has already been used. Please buy a new ticket to make another video call."


def video_room(body: dict) -> dict:
    """Start (or rejoin) the call that this ticket paid for. A used ticket never opens a room."""
    with _lock, _conn() as c:
        oid, state, room, started = _load(c, (body or {}).get("ticket"))
        if state == "used":
            raise ValueError(_USED)
        if state == "unused":
            room = "DivinePlanet-" + secrets.token_urlsafe(9).replace("_", "").replace("-", "")
            started = _now().isoformat()
            c.execute("UPDATE tickets SET state='active', room=?, started=? WHERE order_id=?", (room, started, oid))
    return {"state": "active", "room_name": room, "join_url": f"https://meet.jit.si/{room}",
            "minutes_left": _remaining(started),
            "note": "Send this link to the astrologer on WhatsApp so they can join the same room."}


def video_end(body: dict) -> dict:
    """End the call: the ticket is used up for good."""
    with _lock, _conn() as c:
        oid, state, room, started = _load(c, (body or {}).get("ticket"))
        c.execute("UPDATE tickets SET state='used', ended=? WHERE order_id=? AND state!='used'",
                  (_now().isoformat(), oid))
    return {"state": "used"}


def video_status(body: dict) -> dict:
    with _lock, _conn() as c:
        oid, state, room, started = _load(c, (body or {}).get("ticket"))
    out = {"state": state}
    if state == "active":
        out.update(room_name=room, join_url=f"https://meet.jit.si/{room}", minutes_left=_remaining(started))
    return out
