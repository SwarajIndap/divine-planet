import io

def rd(p):
    t = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    return t.replace("\r\n", "\n"), crlf

def wr(p, t, crlf):
    if crlf:
        t = t.replace("\n", "\r\n")
    io.open(p, "w", encoding="utf-8", newline="").write(t)

def rep(t, old, new, label):
    assert t.count(old) == 1, "anchor missing or repeated: " + label
    return t.replace(old, new)

t, crlf = rd("divine/consult.py")
if "HQ-TICKET-V1" not in t:
    t = rep(t, '"video_30": {"title": "30-minute Video Consultation", "inr": 799},',
            '"video_ticket": {"title": "Video Call Ticket (one call)", "inr": 1500},', "pkg")
    t = rep(t, '''" customer TEXT, status TEXT, payment_id TEXT, created TEXT, paid TEXT)")
    return c''',
            '''" customer TEXT, status TEXT, payment_id TEXT, created TEXT, paid TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tickets (order_id TEXT PRIMARY KEY, token_hash TEXT UNIQUE, state TEXT,"
              " room TEXT, issued TEXT, started TEXT, ended TEXT)")
    return c''', "conn")
    t = rep(t, '''    if not n:
        raise ValueError("Unknown order.")
    return {"verified": True, "order_id": oid, "payment_id": pid,
            "package": PACKAGES[row[0]]["title"], "amount_inr": row[1] / 100}''',
            '''    if not n:
        raise ValueError("Unknown order.")
    out = {"verified": True, "order_id": oid, "payment_id": pid,
           "package": PACKAGES[row[0]]["title"], "amount_inr": row[1] / 100}
    if row[0] == "video_ticket":
        out["ticket"] = _issue_ticket(oid)
    return out''', "verify")
    i = t.index("def video_room(body: dict) -> dict:")
    t = t[:i] + '''# HQ-TICKET-V1: one paid ticket = one video call. The ticket is used up when the call ends.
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
'''
    wr("divine/consult.py", t, crlf)

t, crlf = rd("app.py")
if "/api/video/end" not in t:
    t = rep(t, '''    return _api(lambda: consult.video_room(request.get_json()))
''', '''    return _api(lambda: consult.video_room(request.get_json()))


@app.post("/api/video/end")
def video_end_api():
    return _api(lambda: consult.video_end(request.get_json()))


@app.post("/api/video/status")
def video_status_api():
    return _api(lambda: consult.video_status(request.get_json()))
''', "app")
    wr("app.py", t, crlf)

t, crlf = rd("templates/index.html")
if "HQ-TICKET-V1" not in t:
    t = rep(t, '''      <p class="muted">Creates a private Jitsi Meet room. Send the link to the astrologer on WhatsApp so you both join the same room.</p>
      <div class="btnrow"><button class="primary" id="c-vid">Start video call</button><a class="btn" id="c-wa" target="_blank" rel="noopener noreferrer">WhatsApp chat</a></div>''',
    '''      <p class="muted">One ticket (&#8377;1500) = one video call. When the call ends the ticket is used up and a new ticket is needed for the next call. Creates a private Jitsi Meet room. Send the link to the astrologer on WhatsApp so you both join the same room.</p>
      <div class="btnrow"><button class="primary" id="c-vid-buy">Buy ticket &#8377;1500</button><button class="primary tk-off" id="c-vid">Start video call</button><button class="tk-off" id="c-vid-end">End call</button><a class="btn" id="c-wa" target="_blank" rel="noopener noreferrer">WhatsApp chat</a></div>''', "card")
    t = rep(t, '''      <p>Phone: <b id="c-phone"></b> <button id="c-copy" style="padding:2px 8px;font-size:.8rem">Copy</button></p>
      <div class="btnrow"><a class="btn primary" id="c-tel">Call now</a><a class="btn" id="c-wacall" target="_blank" rel="noopener noreferrer">WhatsApp call</a></div></div>''',
    '''      <p class="muted" id="c-locknote">Calls are available with an active video call ticket (&#8377;1500, one call per ticket).</p>
      <div id="c-callbox" class="tk-off"><p>Phone: <b id="c-phone"></b> <button id="c-copy" style="padding:2px 8px;font-size:.8rem">Copy</button></p>
      <div class="btnrow"><a class="btn primary" id="c-tel">Call now</a><a class="btn" id="c-wacall" target="_blank" rel="noopener noreferrer">WhatsApp call</a></div></div></div>''', "callcard")
    t = rep(t, '<section class="consult" aria-label="Consultations">', '<style>html body .tk-off,html body button.tk-off,html body button.primary.tk-off{display:none!important}</style>\n<section class="consult" aria-label="Consultations">', "css")
    t = rep(t, 'c.packages.map(p =>', 'c.packages.filter(p => p.id !== "video_ticket").map(p =>', "pkgs")
    a = t.index('$("#c-vid").onclick = async () => {')
    endmark = 'catch(e){ out.textContent = e.message; } };'
    b = t.index(endmark, a) + len(endmark)
    new = r'''/* HQ-TICKET-V1: 1 ticket (Rs 1500) = 1 video call; used up when the call ends */
const TK = {get(){ try { return localStorage.getItem("dp_vticket") || ""; } catch(e){ return ""; } },
  set(v){ try { v ? localStorage.setItem("dp_vticket", v) : localStorage.removeItem("dp_vticket"); } catch(e){} }};
function tkUI(mode){
  const sw = (id, on) => $(id).classList.toggle("tk-off", !on);
  sw("#c-vid-buy", mode === "none"); sw("#c-vid", mode === "ready"); sw("#c-vid-end", mode === "active");
  sw("#c-callbox", mode === "active"); sw("#c-locknote", mode !== "active");
}
function tkRoom(r){
  const out = $("#c-vid-out"); out.style.display = "block";
  const wa = CONTACT ? `https://wa.me/${CONTACT.phone_digits}` : "";
  const share = wa ? `${wa}?text=${encodeURIComponent("Namaste, please join my video consultation: " + r.join_url)}` : "";
  out.innerHTML = `<a href="${esc(r.join_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);font-weight:700">Join room</a>` +
    (share ? ` \u00b7 <a href="${esc(share)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent)">Send link on WhatsApp</a>` : "") +
    `<br><span class="muted">${esc(r.join_url)}</span><br><span class="muted">This ticket is for this call only. Press End call when you are finished.</span>`;
}
async function tkRefresh(){
  const t = TK.get(); if (!t){ tkUI("none"); return; }
  try { const s = await api("/api/video/status", {ticket: t});
    if (s.state === "unused") tkUI("ready");
    else if (s.state === "active"){ tkUI("active"); tkRoom(s); }
    else { TK.set(""); tkUI("none"); }
  } catch(e){ if (e instanceof TypeError){ tkUI("ready"); return; } TK.set(""); tkUI("none"); }
}
$("#c-vid-buy").onclick = async () => {
  const out = $("#c-vid-out"); out.style.display = "block";
  if (!CONTACT?.payments_enabled){
    out.innerHTML = `Online payment isn't set up yet. Please book on <a href="${$("#c-wa").href}" target="_blank" rel="noopener noreferrer" style="color:var(--accent)">WhatsApp</a>.`; return; }
  out.textContent = "Creating order\u2026"; $("#c-vid-buy").disabled = true;
  try {
    const name = $("#c-name").value.trim() || "Guest";
    const o = await api("/api/payments/create-order", {package_id: "video_ticket", name});
    await loadRazorpay();
    out.textContent = "Complete the payment in the Razorpay window.";
    new window.Razorpay({key: o.key_id, order_id: o.order_id, amount: o.amount, currency: o.currency, name: "Divine Planet",
      description: `${o.title} with ${o.astrologer}`, prefill: {name}, theme: {color: "#d97706"},
      modal: {ondismiss: () => { out.textContent = "Payment window closed. No money was taken."; }},
      handler: async resp => {
        try { const v = await api("/api/payments/verify", resp);
          if (v.ticket) TK.set(v.ticket);
          tkUI(TK.get() ? "ready" : "none");
          out.innerHTML = `Payment verified \u2713<br>Payment ID: <b>${esc(v.payment_id)}</b><br>` + (v.ticket ? "Your ticket is ready. Press Start video call." : "Keep this Payment ID and contact the astrologer.");
        } catch(e){ out.textContent = e.message; } }}).open();
  } catch(e){ out.textContent = e.message; } finally { $("#c-vid-buy").disabled = false; }
};
$("#c-vid").onclick = async () => {
  const out = $("#c-vid-out"); out.style.display = "block"; out.textContent = "Creating room\u2026";
  try { const r = await api("/api/consultations/video-session", {ticket: TK.get()}); tkUI("active"); tkRoom(r); }
  catch(e){ out.textContent = e.message; if (!(e instanceof TypeError) && /used|required/i.test(e.message)){ TK.set(""); tkUI("none"); } } };
$("#c-vid-end").onclick = async () => {
  if (!confirm("End this call? The ticket will be used up and you will need a new ticket for another call.")) return;
  try { await api("/api/video/end", {ticket: TK.get()}); } catch(e){}
  TK.set(""); tkUI("none");
  const out = $("#c-vid-out"); out.style.display = "block"; out.textContent = "Call ended. This ticket is used up. Buy a new ticket for another video call.";
};
tkRefresh();'''
    t = t[:a] + new + t[b:]
    wr("templates/index.html", t, crlf)
print("patch13 ok")
