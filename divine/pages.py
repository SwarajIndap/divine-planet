"""Policy pages (privacy, terms, refunds, contact). Texts are plain-language defaults:
the astrologer should read them and adjust anything that does not match how the business really works."""
from __future__ import annotations

from html import escape as e

from . import consult

UPDATED = "December 2026"

STYLE = """<style>
body{margin:0;background:#030610;color:#e5e7eb;font:16px/1.7 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:780px;margin:0 auto;padding:24px 18px 60px}
a{color:#fbbf24} h1{font:700 1.8rem Georgia,serif;color:#f59e0b;margin:.4em 0 .1em}
h2{font-size:1.1rem;color:#fbbf24;margin:1.6em 0 .3em} p,li{color:#cbd5e1} .m{color:#94a3b8;font-size:.9rem}
nav a{margin-right:14px;font-size:.9rem} .box{border:1px solid rgba(251,191,36,.3);border-radius:12px;padding:14px 18px;background:rgba(8,13,28,.7)}
</style>"""

NAV = ('<nav><a href="/">&larr; Home</a><a href="/privacy">Privacy</a><a href="/terms">Terms</a>'
       '<a href="/refund">Refunds</a><a href="/contact">Contact</a></nav>')


def _page(title: str, body: str) -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{e(title)} | Divine Planet</title>{STYLE}</head>'
            f'<body><main>{NAV}<h1>{e(title)}</h1><p class="m">Last updated: {UPDATED}</p>{body}</main></body></html>')


def _c():
    c = consult.contact()
    phone = f'phone/WhatsApp {e(c["phone_display"])}'
    mail = (f'email <a href="mailto:{e(c["email"])}">{e(c["email"])}</a> or {phone}') if c["email"] else phone
    return c, mail


def privacy() -> str:
    c, mail = _c()
    return _page("Privacy Policy", f"""
<p>Divine Planet ("we") provides Vedic astrology calculations, readings and consultations with {e(c['name'])}.
This page explains what information we handle and why.</p>
<h2>What we collect</h2>
<ul><li><b>Birth details you type:</b> name, date, time and place of birth. They are used only to calculate your chart and readings.</li>
<li><b>Payment records:</b> when you buy a report or session we keep the package, the amount, an order ID and a payment ID. We never see or store your card, UPI or bank details; they are handled by Razorpay.</li>
<li><b>Messages you send us</b> by phone, WhatsApp or email.</li></ul>
<h2>Where your details live</h2>
<ul><li>Google sign-in is required for Kundli tools and shopping. We use Firebase to keep your Google account ID, name, email, last sign-in time, birth form drafts, saved birth profiles, settings, cart and wishlist. The site displays your Google profile photo when available.</li>
<li>Generating a Kundli saves its birth details so you can reopen it on another device. Use Profiles to remove a saved Kundli. The current draft is separate. Clear the form fields to update the draft or contact us for account deletion.</li>
<li>We use a sign-in cookie for up to five days. Sign out after using a shared device. Razorpay receives your order and delivery details at checkout.</li></ul>
<h2>Other services involved</h2>
<ul><li><b>Razorpay</b> processes payments under its own privacy policy.</li><li><b>Google Firebase</b> provides sign-in and stores your saved profiles if you sign in, under Google's privacy policy.</li>
<li><b>Jitsi Meet</b> (meet.jit.si) hosts video calls. The room link is shared only with you and the astrologer.</li>
<li><b>WhatsApp</b> is used if you choose to message or call us there.</li>
<li><b>AI answers</b> (only when switched on): your question and the calculated chart data are sent to an AI provider to write the answer.</li></ul>
<h2>What we do not do</h2>
<p>We do not sell your details and do not show advertising. We do not use tracking cookies.</p>
<h2>Your choices</h2>
<p>You can ask us to delete any record we hold about you (for example a payment record, which we may have to keep for accounting). Contact: {mail}.</p>
<h2>Children</h2><p>The service is meant for adults. Please do not enter a child's details without a parent or guardian's consent.</p>""")


def terms() -> str:
    c, mail = _c()
    return _page("Terms and Conditions", f"""
<div class="box"><p><b>Astrology is a traditional belief system.</b> Readings apply classical Jyotish rules to calculated
planet positions. They are interpretations, not scientifically established predictions, and not medical, legal, financial or
safety advice. Do not make major decisions about health, money or the law based only on a reading.</p></div>
<h2>Using the service</h2>
<ul><li>You must give correct birth details. Results depend on the exact date, time and place; wrong inputs give wrong charts.</li>
<li>The free tools are provided "as is". We try to keep calculations accurate but cannot guarantee any outcome or prediction.</li>
<li>Do not misuse the site, attempt to break it or copy its content for resale.</li></ul>
<h2>Paid reports and consultations</h2>
<ul><li>Prices are shown in Indian rupees (INR) before you pay. Payment is taken securely by Razorpay.</li>
<li>Consultations are given by {e(c['name'])}. Time slots are agreed by phone or WhatsApp after payment.</li>
<li>Refunds follow our <a href="/refund">Refund and Cancellation Policy</a>.</li></ul>
<h2>Responsibility</h2>
<p>To the extent allowed by law, we are not liable for decisions you take or losses arising from using readings.
These terms are governed by the laws of India.</p>
<h2>Contact</h2><p>{mail}.</p>""")


def refund() -> str:
    c, mail = _c()
    return _page("Refund and Cancellation Policy", f"""
<h2>Digital reports</h2>
<p>Reports are produced instantly from your birth details, so they cannot be returned once delivered. We will refund you in full if:</p>
<ul><li>the report was not delivered or the payment page failed after money was taken,</li>
<li>you were charged more than once for the same order, or</li>
<li>the report has a technical fault that we cannot correct within 7 days.</li></ul>
<h2>Consultations</h2>
<ul><li><b>Cancel or reschedule</b> at least 24 hours before the session: free rescheduling, or a full refund.</li>
<li><b>Astrologer unable to attend:</b> new time of your choice, or a full refund.</li>
<li><b>Missed by you</b> without notice: no refund, but we will try to reschedule once.</li></ul>
<h2>How to ask</h2>
<p>Contact us within 7 days with your name and Payment ID: {mail}.</p>
<h2>How refunds are paid</h2>
<p>Approved refunds go back to the original payment method within 5 to 7 working days (bank timelines may vary).</p>""")


def contact() -> str:
    c, mail = _c()
    wa = f"https://wa.me/{c['phone_digits']}"
    email_line = f'<br>Email: <a href="mailto:{e(c["email"])}">{e(c["email"])}</a>' if c["email"] else ""
    return _page("Contact", f"""
<div class="box"><p><b>{e(c['name'])}</b><br>Vedic astrologer</p>
<p>Phone: <a href="tel:+{e(c['phone_digits'])}">{e(c['phone_display'])}</a><br>
WhatsApp: <a href="{e(wa)}">{e(c['phone_display'])}</a>{email_line}</p>
<p class="m">Please include your name and Payment ID when writing about an order.</p></div>
<p>Website: Divine Planet. Services: Kundli and Dasha reports, Ashtakoota matching reports and one-to-one consultations.</p>""")


PAGES = {"privacy": privacy, "terms": terms, "refund": refund, "contact": contact}
