import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import swisseph as swe
from devserver import Blueprint, jsonify, request

from astro_extra import SIGNS, _calc, _jd, _nak, _parse_local, build_chart, _ay_mode, _locked

bp = Blueprint("site_extra", __name__)

MANGLIK_HOUSES = (1, 2, 4, 7, 8, 12)
KENDRA = (1, 4, 7, 10)
PM = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya", "Saturn": "Shasha"}


def _lon(row):
    m = re.match(r"(\d+)\D+(\d+)", row["deg"])
    return SIGNS.index(row["sign"]) * 30 + int(m.group(1)) + int(m.group(2)) / 60.0


def analyse(rows):
    P = {r["name"]: r for r in rows}
    sg = {n: SIGNS.index(r["sign"]) for n, r in P.items()}
    lon = {n: _lon(r) for n, r in P.items()}
    out = []

    # Manglik dosha
    from_l = P["Mars"]["house"]
    from_m = (sg["Mars"] - sg["Moon"]) % 12 + 1
    hit = []
    if from_l in MANGLIK_HOUSES:
        hit.append("house %d from the Lagna" % from_l)
    if from_m in MANGLIK_HOUSES:
        hit.append("house %d from the Moon" % from_m)
    note = ("Mars is in " + " and in ".join(hit) + ".") if hit else \
        "Mars is not in houses 1, 2, 4, 7, 8 or 12 from the Lagna or the Moon."
    if hit and sg["Mars"] in (0, 7, 9):
        note += " Mars is in its own or exalted sign, which many astrologers treat as reducing this dosha."
    out.append({"kind": "dosha", "name": "Manglik Dosha", "present": bool(hit), "note": note})

    # Kaal Sarp dosha
    r = lon["Rahu"]
    rel = [(lon[n] - r) % 360 for n in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    ks = all(0 < x < 180 for x in rel) or all(180 < x < 360 for x in rel)
    out.append({"kind": "dosha", "name": "Kaal Sarp Dosha", "present": ks,
                "note": "All seven planets lie on one side of the Rahu-Ketu axis." if ks
                else "The seven planets lie on both sides of the Rahu-Ketu axis."})

    # Gajakesari
    h = (sg["Jupiter"] - sg["Moon"]) % 12 + 1
    out.append({"kind": "yoga", "name": "Gajakesari Yoga", "present": h in KENDRA,
                "note": "Jupiter is in house %d from the Moon (a kendra). Often linked with reputation, wisdom and support." % h})

    # Budhaditya
    out.append({"kind": "yoga", "name": "Budhaditya Yoga", "present": sg["Sun"] == sg["Mercury"],
                "note": "Sun and Mercury are together in %s. Often linked with intelligence and communication." % P["Sun"]["sign"]})

    # Chandra-Mangal
    out.append({"kind": "yoga", "name": "Chandra-Mangal Yoga", "present": sg["Moon"] == sg["Mars"],
                "note": "Moon and Mars are together in %s. Often linked with drive and earning ability." % P["Moon"]["sign"]})

    # Pancha Mahapurusha
    for pl, nm in PM.items():
        row = P[pl]
        ok = row["dignity"] in ("Own sign", "Exalted") and row["house"] in KENDRA
        out.append({"kind": "yoga", "name": nm + " Yoga", "present": ok,
                    "note": "%s is %s in %s, in house %d (a kendra)." % (pl, row["dignity"].lower(), row["sign"], row["house"])})
    return out


@bp.route("/api/yogas", methods=["POST"])
@_locked
def yogas():
    try:
        d = request.get_json(force=True)
        dt = _parse_local(d["date"], d["time"], d.get("tz") or "Asia/Kolkata")
        chart = build_chart(_jd(dt), float(d["lat"]), float(d["lon"]))
        return jsonify(ok=True, items=analyse(chart["planets"]), moon_sign=chart["moon_sign_name"])
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400


READ = {
    1: ("Favourable", "The Moon is over your sign. Energy and confidence are up. A good day to start things and be seen."),
    2: ("Mixed", "Attention turns to money and speech. Watch spending and say less in arguments."),
    3: ("Favourable", "Effort and courage pay off. Good for calls, short trips and getting work done."),
    4: ("Challenging", "The mind turns to home and comfort and can feel restless. Rest and avoid big decisions."),
    5: ("Mixed", "Creative and romantic mood, but choices can be impulsive. Good for study, careful with speculation."),
    6: ("Favourable", "Good for clearing tasks, health routines and handling rivals. Hard work goes well."),
    7: ("Favourable", "Partnerships and meetings go well. A good day for agreements and time with a partner."),
    8: ("Challenging", "You may feel sensitive or easily upset. Postpone risky decisions and keep plans simple."),
    9: ("Mixed", "Thoughts turn to the future, teachers and elders. Good for learning, travel plans may slip."),
    10: ("Favourable", "Career gets a boost. Good for important work, recognition and taking responsibility."),
    11: ("Favourable", "Gains and support from friends. A good day for networking and finishing goals."),
    12: ("Challenging", "Expenses and tiredness are likely. Rest well, avoid overspending and keep a low profile."),
}
COLOURS = ["White", "Red", "Green", "Yellow", "Pink or white", "Blue or black", "Orange or gold"]


@bp.route("/api/horoscope", methods=["GET"])
@_locked
def horoscope():
    try:
        swe.set_sid_mode(_ay_mode())
        now = datetime.now(ZoneInfo("Asia/Kolkata"))
        noon = now.replace(hour=12, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        lon, _ = _calc(_jd(noon), swe.MOON)
        ms = int(lon // 30) % 12
        nk, pada = _nak(lon)
        signs = []
        for i, name in enumerate(SIGNS):
            h = (ms - i) % 12 + 1
            tone, text = READ[h]
            signs.append({"sign": name, "house": h, "tone": tone, "text": text})
        return jsonify(ok=True, date=now.strftime("%A, %d %B %Y"), moon_sign=SIGNS[ms],
                       nakshatra=nk, colour=COLOURS[now.weekday()], signs=signs)
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500
