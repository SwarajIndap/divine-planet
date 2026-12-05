"""Planet strength indicators, functional nature, yogas and doshas (natal, rule-based)."""
from __future__ import annotations

from .constants import (COMBUSTION_ORB, COMBUSTION_ORB_RETRO, DUSTHANA, EXALTATION, GRAHAS, KENDRA,
                        MOOLATRIKONA, NATURAL_ENEMIES, NATURAL_FRIENDS, OWN_SIGNS, SIGN_LORDS, SIGNS, TRIKONA)


def dignity(name: str, lon: float) -> str:
    if name not in EXALTATION:
        return "—"
    sign, deg = int(lon // 30) % 12, lon % 30
    ex = EXALTATION[name][0]
    if sign == ex:
        return "Exalted"
    if sign == (ex + 6) % 12:
        return "Debilitated"
    mt = MOOLATRIKONA[name]
    if sign == mt[0] and mt[1] <= deg < mt[2]:
        return "Moolatrikona"
    if sign in OWN_SIGNS[name]:
        return "Own sign"
    lord = SIGN_LORDS[sign]
    if lord in NATURAL_FRIENDS[name]:
        return "Friend's sign"
    if lord in NATURAL_ENEMIES[name]:
        return "Enemy's sign"
    return "Neutral sign"


DIGNITY_SCORE = {"Exalted": 2, "Moolatrikona": 1.5, "Own sign": 1.5, "Friend's sign": 0.5,
                 "Neutral sign": 0, "Enemy's sign": -0.5, "Debilitated": -2, "—": 0}


def houses_owned(planet: str, asc_sign: int) -> list[int]:
    return sorted(((s - asc_sign) % 12) + 1 for s in range(12) if SIGN_LORDS[s] == planet)


def house_lord(house: int, asc_sign: int) -> str:
    return SIGN_LORDS[(asc_sign + house - 1) % 12]


def functional_nature(planet: str, asc_sign: int) -> tuple[str, str]:
    """Functional benefic/malefic status by lordship from the Ascendant (Parashari principles)."""
    if planet in ("Rahu", "Ketu"):
        return "Depends on dispositor", "Nodes give results of their sign lord and conjunctions (BPHS)."
    owned = set(houses_owned(planet, asc_sign))
    kendra = owned & {4, 7, 10}
    trik = owned & {1, 5, 9}
    if kendra and (owned & {5, 9}):
        return "Yogakaraka", "Owns both a kendra and a trikona, the strongest functional benefic (BPHS)."
    if 1 in owned:
        return "Functional benefic", "Lagna lord is always auspicious for the native (BPHS)."
    if trik:
        return "Functional benefic", "Lords of trikonas (5th, 9th) are auspicious (BPHS)."
    if owned & {3, 6, 11}:
        return "Functional malefic", "Lords of the 3rd, 6th and 11th give troublesome results (BPHS)."
    if 8 in owned:
        return "Functional malefic", "The 8th lord is inauspicious unless it also rules the Ascendant (BPHS)."
    if kendra:
        return "Neutral (kendra lord)", "Kendra lordship neutralises natural nature (kendradhipati principle)."
    return "Neutral", "Lordship of the 2nd or 12th gives results according to association (BPHS)."


def _planet(chart, name):
    return next(p for p in chart["planets"] if p["name"] == name)


def annotate_chart(chart: dict) -> None:
    asc = chart["ascendant"]["sign_index"]
    sun_lon = _planet(chart, "Sun")["longitude"]
    moon_lon = _planet(chart, "Moon")["longitude"]
    waxing = ((moon_lon - sun_lon) % 360) < 180
    for p in chart["planets"]:
        p["dignity"] = dignity(p["name"], p["longitude"])
        p["houses_owned"] = houses_owned(p["name"], asc)
        nature, why = functional_nature(p["name"], asc)
        p["functional_nature"], p["functional_reason"] = nature, why
        combust = False
        if p["name"] in COMBUSTION_ORB:
            orb = (COMBUSTION_ORB_RETRO if p["retrograde"] else {}).get(p["name"], COMBUSTION_ORB[p["name"]])
            sep = abs(((p["longitude"] - sun_lon + 180) % 360) - 180)
            combust = sep < orb
        p["combust"] = combust
    chart["moon"]["waxing"] = waxing
    chart["yogas"] = find_yogas(chart)
    chart["doshas"] = find_doshas(chart)


def find_yogas(chart: dict) -> list[dict]:
    asc = chart["ascendant"]["sign_index"]
    P = {p["name"]: p for p in chart["planets"]}
    sign = {n: p["sign_index"] for n, p in P.items()}
    house = {n: p["house"] for n, p in P.items()}
    moon = sign["Moon"]
    rel = lambda n, ref: ((sign[n] - ref) % 12) + 1
    out = []

    def add(name, present, rule, source, effect):
        if present:
            out.append({"name": name, "rule": rule, "source": source, "effect": effect})

    add("Gajakesari Yoga", rel("Jupiter", moon) in KENDRA,
        f"Jupiter is in house {rel('Jupiter', moon)} from the Moon (a kendra).",
        "BPHS; Phaladeepika ch. 6",
        "Traditionally gives reputation, intelligence and the respect of others.")
    add("Budha-Aditya Yoga", sign["Sun"] == sign["Mercury"] and not P["Mercury"]["combust"],
        "Sun and Mercury occupy the same sign and Mercury is not combust.", "Classical (Parashari usage)",
        "Traditionally associated with intellect, communication skill and learning.")
    add("Chandra-Mangala Yoga", sign["Moon"] == sign["Mars"],
        "Moon and Mars occupy the same sign.", "Phaladeepika ch. 6",
        "Traditionally associated with earning through enterprise and trade.")
    for g, yname in [("Mars", "Ruchaka"), ("Mercury", "Bhadra"), ("Jupiter", "Hamsa"),
                     ("Venus", "Malavya"), ("Saturn", "Sasa")]:
        strong = P[g]["dignity"] in ("Exalted", "Own sign", "Moolatrikona")
        add(f"{yname} Yoga (Pancha Mahapurusha)", strong and house[g] in KENDRA,
            f"{g} is {P[g]['dignity'].lower()} in house {house[g]} (a kendra from the Ascendant).",
            "BPHS ch. 75; Phaladeepika ch. 6",
            f"A Mahapurusha yoga that strengthens the significations of {g}.")
    # Moon-based yogas (Sun and nodes excluded).
    others = [n for n in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    second = [n for n in others if rel(n, moon) == 2]
    twelfth = [n for n in others if rel(n, moon) == 12]
    add("Sunapha Yoga", bool(second) and not twelfth, f"{', '.join(second)} in the 2nd from the Moon.",
        "BPHS; Phaladeepika ch. 6", "Self-earned wealth and good standing.")
    add("Anapha Yoga", bool(twelfth) and not second, f"{', '.join(twelfth)} in the 12th from the Moon.",
        "BPHS; Phaladeepika ch. 6", "Good health, pleasant manners and comforts.")
    add("Durudhara Yoga", bool(second) and bool(twelfth),
        f"Planets on both sides of the Moon ({', '.join(second + twelfth)}).", "BPHS; Phaladeepika ch. 6",
        "Wealth, vehicles and generosity.")
    kendra_from_moon = [n for n in others if rel(n, moon) in KENDRA]
    kendra_from_lagna = [n for n in others if house[n] in KENDRA]
    kema = not second and not twelfth
    if kema:
        cancelled = bool(kendra_from_moon or kendra_from_lagna)
        out.append({"name": "Kemadruma Yoga" + (" (cancelled)" if cancelled else ""),
                    "rule": "No planet other than the Sun and nodes in the 2nd or 12th from the Moon."
                            + (f" Cancelled: {', '.join(sorted(set(kendra_from_moon + kendra_from_lagna)))} in a kendra."
                               if cancelled else ""),
                    "source": "BPHS; Phaladeepika ch. 6",
                    "effect": "Cancelled, so the classical adverse result is not applied." if cancelled
                    else "Traditionally indicates periods of struggle and lack of support; judge with the whole chart."})
    # Raja yoga: kendra lord conjunct trikona lord (by sign), different planets.
    kl = {n for n in SIGN_LORDS for h in (1, 4, 7, 10) if house_lord(h, asc) == n}
    tl = {n for n in SIGN_LORDS for h in (1, 5, 9) if house_lord(h, asc) == n}
    seen = set()
    for a in kl:
        for b in tl:
            if a != b and sign[a] == sign[b] and frozenset((a, b)) not in seen:
                seen.add(frozenset((a, b)))
                out.append({"name": "Raja Yoga (kendra-trikona lords)",
                            "rule": f"{a} (lord of {', '.join(map(str, houses_owned(a, asc)))}) and {b} (lord of "
                                    f"{', '.join(map(str, houses_owned(b, asc)))}) are together in {SIGNS[sign[a]]}.",
                            "source": "BPHS ch. 41", "effect": "Rise in status, authority and success, most visible "
                                                               "in the dashas of the planets involved."})
    for p in P.values():
        if p["name"] in ("Rahu", "Ketu"):
            continue
        h = p["houses_owned"]
        if set(h) & DUSTHANA and 1 not in h and p["house"] in DUSTHANA:
            out.append({"name": "Viparita Raja Yoga",
                        "rule": f"{p['name']}, lord of house(s) {', '.join(map(str, h))}, is placed in house {p['house']}.",
                        "source": "BPHS; Phaladeepika",
                        "effect": "Gains arising out of adversity, especially in this planet's dasha."})
    # Neecha Bhanga (one common condition): dispositor of debilitated planet in kendra from Lagna or Moon.
    for p in P.values():
        if p["dignity"] == "Debilitated":
            disp = SIGN_LORDS[p["sign_index"]]
            exl = next((n for n, (s, _) in EXALTATION.items() if s == p["sign_index"]), None)
            reasons = []
            for n in filter(None, {disp, exl}):
                if house[n] in KENDRA:
                    reasons.append(f"{n} in a kendra from the Ascendant")
                elif rel(n, moon) in KENDRA:
                    reasons.append(f"{n} in a kendra from the Moon")
            if reasons:
                out.append({"name": f"Neecha Bhanga ({p['name']})",
                            "rule": f"{p['name']} is debilitated, but {'; '.join(reasons)}.",
                            "source": "Phaladeepika ch. 7", "effect": "Debilitation is cancelled; the planet can "
                                                                      "give good results after early difficulty."})
    return out


def find_doshas(chart: dict) -> list[dict]:
    P = {p["name"]: p for p in chart["planets"]}
    asc = chart["ascendant"]["sign_index"]
    out = []
    mars = P["Mars"]
    bad = {1, 2, 4, 7, 8, 12}
    from_lagna = mars["house"]
    from_moon = ((mars["sign_index"] - P["Moon"]["sign_index"]) % 12) + 1
    from_venus = ((mars["sign_index"] - P["Venus"]["sign_index"]) % 12) + 1
    refs = [lbl for lbl, h in (("Ascendant", from_lagna), ("Moon", from_moon), ("Venus", from_venus)) if h in bad]
    cancels = []
    if mars["dignity"] in ("Own sign", "Exalted", "Moolatrikona"):
        cancels.append("Mars is in its own or exaltation sign")
    if P["Jupiter"]["sign_index"] == mars["sign_index"]:
        cancels.append("Jupiter is conjunct Mars")
    out.append({
        "name": "Mangal (Kuja) Dosha", "present": bool(refs),
        "severity": "None" if not refs else ("Cancelled" if cancels else ("Strong" if len(refs) >= 2 else "Mild")),
        "detail": (f"Mars is in house {from_lagna} from the Ascendant, {from_moon} from the Moon and {from_venus} from "
                   f"Venus. Houses 1, 2, 4, 7, 8 and 12 count."
                   + (f" Counted from: {', '.join(refs)}." if refs else " No reference point qualifies.")
                   + (f" Cancellation: {'; '.join(cancels)}." if refs and cancels else "")),
        "source": "Common Parashari usage; cancellation rules vary by school",
    })
    rahu, ketu = P["Rahu"]["longitude"], P["Ketu"]["longitude"]
    seven = [P[n]["longitude"] for n in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    side_a = all(0 < (x - rahu) % 360 < 180 for x in seven)
    side_b = all(0 < (x - ketu) % 360 < 180 for x in seven)
    ks = side_a or side_b
    out.append({"name": "Kaal Sarp Dosha", "present": ks, "severity": "Present" if ks else "None",
                "detail": ("All seven planets lie on one side of the Rahu–Ketu axis." if ks else
                           "Planets fall on both sides of the Rahu–Ketu axis."),
                "source": "Later tradition (not in BPHS); widely used in modern practice"})
    return out
