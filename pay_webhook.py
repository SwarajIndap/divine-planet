import hashlib, hmac, json, os, smtplib, threading
from email.message import EmailMessage
from flask import Blueprint, jsonify, request

bp = Blueprint("pay_webhook", __name__)
_seen = set()


def _send(subject, body):
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    user = os.environ.get("SMTP_USER", "")
    pw = os.environ.get("SMTP_PASS", "")
    to = os.environ.get("NOTIFY_EMAIL", user)
    if not (user and pw and to):
        print("[webhook] email not configured. Payment:", subject)
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to
        msg.set_content(body)
        with smtplib.SMTP_SSL(host, port, timeout=20) as s:
            s.login(user, pw)
            s.send_message(msg)
    except Exception as e:
        print("[webhook] email failed:", e)


@bp.route("/api/pay/webhook", methods=["POST"])
def webhook():
    secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
    raw = request.get_data()
    sig = request.headers.get("X-Razorpay-Signature", "")
    good = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    if not secret or not hmac.compare_digest(good, sig):
        return jsonify(ok=False), 400
    try:
        ev = json.loads(raw)
    except ValueError:
        return jsonify(ok=False), 400
    if ev.get("event") in ("order.paid", "payment.captured"):
        pl = ev.get("payload") or {}
        pay = (pl.get("payment") or {}).get("entity") or {}
        order = (pl.get("order") or {}).get("entity") or {}
        pid = pay.get("id", "")
        if pid and pid in _seen:
            return jsonify(ok=True)
        if pid:
            _seen.add(pid)
        notes = order.get("notes") or pay.get("notes") or {}
        amt = (pay.get("amount") or order.get("amount_paid") or 0) / 100.0
        body = ("New paid order on Divine Planet\n\n"
                "Report: %s\nCustomer name: %s\nAmount: Rs %.2f\nPayment ID: %s\nOrder ID: %s\n"
                "Customer email: %s\nCustomer phone: %s\n\n"
                "Next step: ask for birth details and deliver the report.\n") % (
                    notes.get("item", "-"), notes.get("customer", "-"), amt, pid or "-",
                    pay.get("order_id") or order.get("id", "-"),
                    pay.get("email", "-"), pay.get("contact", "-"))
        threading.Thread(target=_send, args=("New order: Rs %.0f - %s" % (amt, notes.get("item", "report")), body),
                         daemon=True).start()
    return jsonify(ok=True)
