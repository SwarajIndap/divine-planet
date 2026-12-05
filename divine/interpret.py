"""Rule-based readings. Every statement carries the chart factor and the classical principle behind it.

Nothing here is free text invented per user: each reading is assembled from named rules applied to
calculated positions, so the same chart always yields the same reading and each line can be audited.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import engine
from .analysis import DIGNITY_SCORE, house_lord
from .constants import (DASHA_ORDER, DUSTHANA, GOCHARA_GOOD, GRAHAS, HOUSE_MEANINGS, HOUSE_SHORT, KARAKATVA,
                        KENDRA, NAKSHATRAS, NATURAL_BENEFICS, NATURAL_MALEFICS, SIGN_LORDS, SIGN_TRAITS,
                        SIGNS, TARA_NAMES, TRIKONA, UPACHAYA)
from .dasha import current_periods
from .transits import events, gochara

DISCLAIMER = ("Readings apply classical Jyotish rules to calculated positions. They describe traditional "
              "interpretations, not scientifically established predictions, and are not medical, legal or "
              "financial advice.")

LABELS = {2: "Strongly supportive", 1: "Supportive", 0: "Mixed", -1: "Challenging", -2: "Strongly challenging"}


def _label(score: float) -> str:
    return LABELS[max(-2, min(2, round(score)))]


def _P(chart):
    return {p["name"]: p for p in chart["planets"]}


def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ------------------------------------------------------------------ planet in house
def placement_score(p: dict, waxing_moon: bool) -> tuple[float, list[str]]:
    n, h = p["name"], p["house"]
    benefic = n in NATURAL_BENEFICS and not (n == "Moon" and not waxing_moon)
    why, s = [], 0.0
    if h == 11:
        s += 1; why.append("every planet gives gains in the 11th")
    elif benefic and h in KENDRA | TRIKONA:
        s += 1; why.append("a natural benefic in a kendra/trikona strengthens the house")
    elif not benefic and h in UPACHAYA:
        s += 1; why.append("a natural malefic in an upachaya house (3, 6, 10, 11) gives good results")
    elif benefic and h in DUSTHANA:
        s -= 1; why.append("a benefic in a dusthana (6, 8, 12) loses strength")
    elif not benefic and h in {8, 12}:
        s -= 1; why.append("a malefic in the 8th or 12th tends to cause difficulty")
    elif not benefic and h in KENDRA | TRIKONA:
        why.append("a malefic in a kendra/trikona gives strength with friction")
    d = DIGNITY_SCORE.get(p.get("dignity", "—"), 0)
    if d >= 1.5:
        s += 1; why.append(f"{p['dignity'].lower()} placement adds strength")
    elif d <= -2:
        s -= 1; why.append("debilitation weakens the planet")
    if p.get("combust"):
        s -= 0.5; why.append("combustion by the Sun weakens it")
    return s, why


def natal_readings(chart: dict) -> dict:
    P = _P(chart)
    asc = chart["ascendant"]["sign_index"]
    waxing = chart["moon"].get("waxing", True)
    out = {"ascendant": {
        "title": f"Ascendant (Lagna): {SIGNS[asc]}",
        "text": f"A {engine.SIGNS[asc].split(' ')[0]} Ascendant is a {['movable', 'fixed', 'dual'][asc % 3]} sign "
                f"ruled by {SIGN_LORDS[asc]}. It is traditionally associated with {SIGN_TRAITS[asc]}.",
        "basis": "Lagna sign significations (BPHS; Saravali)"}}
    ms = chart["moon"]["sign_index"]
    out["moon"] = {
        "title": f"Moon sign (Rashi): {SIGNS[ms]}, {chart['moon']['nakshatra']} pada {chart['moon']['pada']}",
        "text": f"The Moon describes the mind. In {SIGNS[ms].split(' ')[0]} it colours the temperament with "
                f"{SIGN_TRAITS[ms]}. The Moon is {'waxing' if waxing else 'waning'}"
                f"{', which classical texts count as benefic' if waxing else ', which classical texts count as weaker'}.",
        "basis": "Chandra Lagna principle (BPHS); Paksha Bala"}
    lagna_lord = SIGN_LORDS[asc]
    ll = P[lagna_lord]
    out["lagna_lord"] = {
        "title": f"Lagna lord {lagna_lord} in the {_ord(ll['house'])} house",
        "text": f"The chart's ruler sits in the house of {HOUSE_MEANINGS[ll['house']]}, so life direction is "
                f"pulled toward these matters. Placement: {ll['dignity'].lower()}"
                f"{', combust' if ll['combust'] else ''}.",
        "basis": "Lagnesha placement (BPHS bhava-phala chapters)"}
    planets = []
    for n in GRAHAS:
        p = P[n]
        s, why = placement_score(p, waxing)
        planets.append({
            "planet": n, "house": p["house"], "sign": p["sign"], "verdict": _label(s),
            "text": f"{n} ({KARAKATVA[n]}) in the {_ord(p['house'])} house of {HOUSE_MEANINGS[p['house']]}.",
            "basis": "; ".join(why) if why else "neutral placement by the general rules",
            "rule_source": "Bhava-phala principles (BPHS; Phaladeepika ch. 8)"})
    out["planets"] = planets
    lords = []
    for h in range(1, 13):
        lord = house_lord(h, asc)
        lp = P[lord]
        placed = lp["house"]
        s = 0.0
        why = []
        if placed in KENDRA | TRIKONA:
            s += 1; why.append("lord in a kendra/trikona prospers the house")
        elif placed in DUSTHANA and h not in DUSTHANA:
            s -= 1; why.append("lord in a dusthana obstructs the house")
        elif placed in DUSTHANA and h in DUSTHANA:
            s += 0.5; why.append("dusthana lord in a dusthana (Viparita principle)")
        if placed == h:
            s += 1; why.append("lord in its own house protects it")
        d = DIGNITY_SCORE.get(lp["dignity"], 0)
        if d >= 1.5:
            s += 0.5; why.append(f"lord is {lp['dignity'].lower()}")
        elif d <= -2:
            s -= 1; why.append("lord is debilitated")
        lords.append({"house": h, "lord": lord, "placed_in": placed, "verdict": _label(s),
                      "text": f"Lord of the {_ord(h)} ({HOUSE_SHORT[h]}) is {lord}, placed in the {_ord(placed)} "
                              f"({HOUSE_SHORT[placed]}): {HOUSE_SHORT[h]} matters are linked with "
                              f"{HOUSE_MEANINGS[placed]}.",
                      "basis": "; ".join(why) or "neutral by the general rules",
                      "rule_source": "Bhavesha-phala (BPHS ch. 24)"})
    out["house_lords"] = lords
    return out


# ------------------------------------------------------------------ life areas
AREAS = [
    ("Career & status", [10], ["Sun", "Saturn"]),
    ("Wealth & income", [2, 11], ["Jupiter"]),
    ("Marriage & partnership", [7], ["Venus"]),
    ("Health & vitality", [1, 6], ["Sun"]),
    ("Education & intellect", [4, 5], ["Mercury", "Jupiter"]),
    ("Children", [5], ["Jupiter"]),
    ("Home & property", [4], ["Mars"]),
    ("Fortune, travel & abroad", [9, 12], ["Jupiter", "Rahu"]),
]


def life_areas(chart: dict, natal: dict, current: dict, transit: dict) -> list[dict]:
    P = _P(chart)
    asc = chart["ascendant"]["sign_index"]
    lords = {x["house"]: x for x in natal["house_lords"]}
    pl = {x["planet"]: x for x in natal["planets"]}
    tr = {x["name"]: x for x in transit["planets"]}
    out = []
    for title, houses, karakas in AREAS:
        score, points = 0.0, []
        for h in houses:
            l = lords[h]
            v = {"Strongly supportive": 2, "Supportive": 1, "Mixed": 0, "Challenging": -1,
                 "Strongly challenging": -2}[l["verdict"]]
            score += v
            points.append(f"{_ord(h)} lord {l['lord']} in the {_ord(l['placed_in'])}: {l['verdict'].lower()} "
                          f"({l['basis']}).")
            occ = [p["name"] for p in chart["planets"] if p["house"] == h]
            for o in occ:
                ov = {"Strongly supportive": 1, "Supportive": 0.5, "Mixed": 0, "Challenging": -0.5,
                      "Strongly challenging": -1}[pl[o]["verdict"]]
                score += ov
                points.append(f"{o} occupies the {_ord(h)}: {pl[o]['verdict'].lower()}.")
        for k in karakas:
            d = P[k]["dignity"]
            if DIGNITY_SCORE.get(d, 0) >= 1.5:
                score += 0.5; points.append(f"Significator {k} is {d.lower()}.")
            elif DIGNITY_SCORE.get(d, 0) <= -2:
                score -= 0.5; points.append(f"Significator {k} is debilitated.")
        natal_label = _label(score / max(1, len(houses)))
        timing = []
        if current.get("mahadasha"):
            for role, lord in (("Mahadasha", current["mahadasha"]), ("Antardasha", current["antardasha"])):
                linked = [h for h in houses if h in P[lord]["houses_owned"] or P[lord]["house"] == h]
                if linked:
                    timing.append(f"{role} lord {lord} rules or occupies house {', '.join(map(str, linked))}: "
                                  f"these matters are active now (dasha activation, BPHS).")
        for slow in ("Jupiter", "Saturn"):
            t = tr[slow]
            if t["house_from_lagna"] in houses or t["house_from_moon"] in houses:
                effect = ("supports and expands" if slow == "Jupiter" else "brings pressure, duty and delay to")
                timing.append(f"Transit {slow} in {t['sign']} {effect} this area "
                              f"({_ord(t['house_from_lagna'])} from Lagna, {_ord(t['house_from_moon'])} from Moon).")
        out.append({"area": title, "houses": houses, "natal_promise": natal_label,
                    "factors": points, "timing_now": timing or ["No major dasha or slow-transit trigger at present."]})
    return out


# ------------------------------------------------------------------ dasha results
def dasha_reading(chart: dict, lord: str, level: str) -> dict:
    P = _P(chart)
    p = P[lord]
    s, why = placement_score(p, chart["moon"].get("waxing", True))
    fn = p["functional_nature"]
    if fn == "Yogakaraka":
        s += 1.5
    elif fn == "Functional benefic":
        s += 1
    elif fn == "Functional malefic":
        s -= 1
    owned = p["houses_owned"]
    if lord in ("Rahu", "Ketu"):
        disp = SIGN_LORDS[p["sign_index"]]
        owned_txt = f"as a node it acts for its sign lord {disp} (lord of {', '.join(map(str, P[disp]['houses_owned']))})"
    else:
        owned_txt = f"it rules house(s) {', '.join(map(str, owned))}" if owned else ""
    themes = [HOUSE_SHORT[p["house"]]] + [HOUSE_SHORT[h] for h in owned]
    return {
        "level": level, "lord": lord, "verdict": _label(s),
        "text": (f"{lord} {level}: {lord} signifies {KARAKATVA[lord]}; it sits in the {_ord(p['house'])} house and "
                 f"{owned_txt}. Expect focus on {', '.join(dict.fromkeys(themes))}."),
        "basis": f"{fn} ({p['functional_reason']})" + ("; " + "; ".join(why) if why else ""),
        "rule_source": "Dasha-phala: results follow the lord's lordship, placement and strength (BPHS ch. 47+)"}


# ------------------------------------------------------------------ forecasts
def _moon_day(chart, d, tz_name, lat, lon):
    """Moon and Tara at local sunrise of date d (or local noon if no sunrise)."""
    try:
        jd, _ = engine.sunrise_sunset(d, tz_name, lat, lon)
    except ValueError:
        jd = engine.julian_day(datetime(d.year, d.month, d.day, 12, tzinfo=engine.zone(tz_name)))
    pos = engine.positions(jd, chart["settings"]["ayanamsa"], chart["settings"]["node"])
    m = pos["Moon"][0]
    h = ((engine.sign_of(m) - chart["moon"]["sign_index"]) % 12) + 1
    nk = engine.nak_of(m)["index"]
    tara = (((nk - chart["moon"]["nakshatra_index"]) % 27) % 9) + 1
    return pos, h, nk, tara


def daily_forecast(chart: dict, day: str | None, tz_name: str | None = None,
                   lat: float | None = None, lon: float | None = None) -> dict:
    tz_name = tz_name or chart["input"]["timezone"]
    lat = chart["input"]["latitude"] if lat is None else lat
    lon = chart["input"]["longitude"] if lon is None else lon
    tz = engine.zone(tz_name)
    d = datetime.fromisoformat(day).date() if day else datetime.now(tz).date()
    pos, h, nk, tara = _moon_day(chart, d, tz_name, lat, lon)
    chandra_good = h in GOCHARA_GOOD["Moon"]
    tara_good = tara in {2, 4, 6, 8, 9}
    score = (1 if chandra_good else -1) + (1 if tara_good else (-1 if tara in {3, 5, 7} else 0))
    notes = [
        {"factor": f"Moon transits the {_ord(h)} from your Moon ({HOUSE_SHORT[h]})",
         "effect": "favourable" if chandra_good else "unfavourable",
         "basis": "Chandra Gochara: Moon is good in 1, 3, 6, 7, 10, 11 from the natal Moon (Phaladeepika ch. 26)"},
        {"factor": f"Day nakshatra {NAKSHATRAS[nk]} is {TARA_NAMES[tara-1]} Tara from your birth star",
         "effect": "favourable" if tara_good else ("unfavourable" if tara in {3, 5, 7} else "mixed"),
         "basis": "Tara Bala: 3rd (Vipat), 5th (Pratyak) and 7th (Naidhana) are adverse (Muhurta Chintamani)"},
    ]
    if h == 8:
        notes.append({"factor": "Chandrashtama", "effect": "unfavourable",
                      "basis": "Moon in the 8th from the natal Moon: avoid new starts (Muhurta tradition)"})
        score -= 1
    cur = current_periods(chart["dasha"], chart["input"]["timezone"],
                          datetime(d.year, d.month, d.day, 12, tzinfo=tz))
    return {"date": d.isoformat(), "overall": _label(score / 1.5), "factors": notes,
            "running_dasha": f"{cur.get('mahadasha')} / {cur.get('antardasha')} / {cur.get('pratyantardasha')}",
            "moon_sign_today": SIGNS[engine.sign_of(pos["Moon"][0])],
            "guidance": ("A good day to start important work." if score >= 2 else
                         "Routine work goes smoothly; weigh big decisions." if score >= 0 else
                         "Better for routine tasks, review and rest than new beginnings."),
            "basis_note": "Daily results combine Chandra Bala and Tara Bala, the two classical daily strength tests."}


def period_forecast(chart: dict, kind: str, start: str | None = None) -> dict:
    tz_name = chart["input"]["timezone"]
    tz = engine.zone(tz_name)
    s = datetime.fromisoformat(start).date() if start else datetime.now(tz).date()
    days = {"weekly": 7, "monthly": 30, "yearly": 365}[kind]
    start_dt = datetime(s.year, s.month, s.day, tzinfo=tz)
    end_dt = start_dt + timedelta(days=days)
    mid = start_dt + timedelta(days=days / 2)
    tr = gochara(chart, mid.astimezone(timezone.utc))
    cur = current_periods(chart["dasha"], tz_name, mid.astimezone(timezone.utc))
    highlights = []
    fast = ("Sun", "Mercury", "Venus", "Mars") if kind != "yearly" else ()
    slow = ("Jupiter", "Saturn", "Rahu", "Ketu")
    for t in tr["planets"]:
        if t["name"] in fast + slow:
            highlights.append({"planet": t["name"], "sign": t["sign"], "house_from_moon": t["house_from_moon"],
                               "status": t["status"],
                               "text": f"{t['name']} transits your {_ord(t['house_from_moon'])} from Moon "
                                       f"({HOUSE_SHORT[t['house_from_moon']]}): {t['status'].lower()}."
                                       + (f" Obstructed by {', '.join(t['vedha_by'])}." if t["vedha_by"] else "")})
    good_days, caution_days = [], []
    if kind in ("weekly", "monthly"):
        lat, lon = chart["input"]["latitude"], chart["input"]["longitude"]
        for i in range(days):
            d = s + timedelta(days=i)
            _, h, nk, tara = _moon_day(chart, d, tz_name, lat, lon)
            sc = (1 if h in GOCHARA_GOOD["Moon"] else -1) + (1 if tara in {2, 4, 6, 8, 9} else -1 if tara in {3, 5, 7} else 0)
            if h == 8:
                sc -= 1
            if sc >= 2:
                good_days.append(d.isoformat())
            elif sc <= -2:
                caution_days.append(d.isoformat() + (" (Chandrashtama)" if h == 8 else ""))
    ev = events(start_dt.astimezone(timezone.utc), end_dt.astimezone(timezone.utc), tz_name,
                chart["settings"]["ayanamsa"])
    if kind == "yearly":   # keep the year view to the planets that shape it
        ev = [x for x in ev if x["planet"] in ("Mars", "Jupiter", "Saturn", "Rahu", "Ketu")]
    dasha_parts = []
    if cur.get("mahadasha"):
        dasha_parts.append(dasha_reading(chart, cur["mahadasha"], "Mahadasha"))
        dasha_parts.append(dasha_reading(chart, cur["antardasha"], "Antardasha"))
        if kind != "yearly" and cur.get("pratyantardasha"):
            dasha_parts.append(dasha_reading(chart, cur["pratyantardasha"], "Pratyantardasha"))
    sc = sum({"Favourable": 1, "Favourable but obstructed (Vedha)": 0, "Unfavourable": -1}[h["status"]]
             for h in highlights if h["planet"] in slow)
    sc += sum({"Strongly supportive": 2, "Supportive": 1, "Mixed": 0, "Challenging": -1,
               "Strongly challenging": -2}[x["verdict"]] for x in dasha_parts[:2])
    return {"kind": kind, "from": s.isoformat(), "to": (s + timedelta(days=days - 1)).isoformat(),
            "overall": _label(sc / 3), "dasha": dasha_parts, "transits": highlights,
            "saturn_status": tr["saturn_status"], "good_days": good_days, "caution_days": caution_days,
            "events": ev,
            "basis_note": "Period results weigh the running dasha lords (BPHS dasha-phala) with transits from "
                          "the natal Moon including Vedha (Phaladeepika ch. 26). Transits are sampled at mid-period."}
