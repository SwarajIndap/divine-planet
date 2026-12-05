"""Ashtakoota (36-point Guna Milan) plus Manglik comparison."""
from __future__ import annotations

from .constants import (FRIEND_ORDER, FRIENDSHIP, GANA, GANA_INDEX, GANA_MATRIX, NADI, SIGN_LORDS,
                        TARA_FAVOURABLE, TARA_NAMES, VARNA_BY_SIGN, VARNA_NAMES, VASHYA_CLASS,
                        VASHYA_MATRIX, VASHYA_NAMES, YONI, YONI_INDEX, YONI_MATRIX)


def vashya_class(moon: dict) -> int:
    sign, deg = moon["sign_index"], moon["longitude"] % 30.0
    if sign == 8:   # Sagittarius: first half human, second half quadruped
        return 1 if deg < 15 else 0
    if sign == 9:   # Capricorn: first half quadruped, second half water
        return 0 if deg < 15 else 2
    return VASHYA_CLASS[sign]


def ashtakoota(groom: dict, bride: dict) -> dict:
    """groom and bride are chart dicts. Directional tables read groom = column, bride = row."""
    gm, bm = groom["moon"], bride["moon"]
    ng, nb = gm["nakshatra_index"], bm["nakshatra_index"]
    rg, rb = gm["sign_index"], bm["sign_index"]

    vg, vb = VARNA_BY_SIGN[rg], VARNA_BY_SIGN[rb]
    varna = 1 if vg <= vb else 0

    cg, cb = vashya_class(gm), vashya_class(bm)
    vashya = VASHYA_MATRIX[cg][cb]

    t1 = (((ng - nb) % 27) % 9) + 1      # bride's star -> groom's star
    t2 = (((nb - ng) % 27) % 9) + 1      # groom's star -> bride's star
    good = (t1 in TARA_FAVOURABLE) + (t2 in TARA_FAVOURABLE)
    tara = [0, 1.5, 3][good]

    yg, yb = YONI_INDEX[YONI[ng]], YONI_INDEX[YONI[nb]]
    yoni = YONI_MATRIX[yb][yg]

    lg, lb = SIGN_LORDS[rg], SIGN_LORDS[rb]
    maitri = FRIENDSHIP[FRIEND_ORDER.index(lb)][FRIEND_ORDER.index(lg)]

    gg, gb = GANA_INDEX[GANA[ng]], GANA_INDEX[GANA[nb]]
    gana = GANA_MATRIX[gb][gg]

    d1, d2 = (rg - rb) % 12 + 1, (rb - rg) % 12 + 1
    bad = any({d1, d2} == pair for pair in ({2, 12}, {5, 9}, {6, 8}))
    bhakoot = 0 if bad else 7

    same_nadi = NADI[ng] == NADI[nb]
    nadi = 0 if same_nadi else 8

    rows = [
        ("Varna", varna, 1, f"Groom {VARNA_NAMES[vg]}, bride {VARNA_NAMES[vb]}"),
        ("Vashya", vashya, 2, f"Groom {VASHYA_NAMES[cg]}, bride {VASHYA_NAMES[cb]}"),
        ("Tara / Dina", tara, 3, f"Counts give {TARA_NAMES[t1-1]} and {TARA_NAMES[t2-1]}; 3, 5, 7 are unfavourable"),
        ("Yoni", yoni, 4, f"Groom {YONI[ng]}, bride {YONI[nb]}"),
        ("Graha Maitri", maitri, 5, f"Moon-sign lords {lg} and {lb}"),
        ("Gana", gana, 6, f"Groom {GANA[ng]}, bride {GANA[nb]}"),
        ("Bhakoot", bhakoot, 7, f"Moon signs are {d1}/{d2} from each other; 2/12, 5/9, 6/8 score zero"),
        ("Nadi", nadi, 8, f"Groom {NADI[ng]}, bride {NADI[nb]}; the same Nadi scores zero"),
    ]
    total = round(sum(r[1] for r in rows), 1)
    exceptions = []
    if same_nadi:
        if ng == nb and gm["pada"] != bm["pada"]:
            exceptions.append("Nadi: same nakshatra but different padas, a commonly cited parihara.")
        elif rg == rb and ng != nb:
            exceptions.append("Nadi: same Moon sign with different nakshatras, a commonly cited parihara.")
    if bad and (lg == lb or FRIENDSHIP[FRIEND_ORDER.index(lb)][FRIEND_ORDER.index(lg)] >= 4):
        exceptions.append("Bhakoot: Moon-sign lords are the same or mutual friends, a commonly cited parihara.")
    if gana == 0 and (lg == lb or maitri >= 4):
        exceptions.append("Gana: Moon-sign lords are friendly, a commonly cited parihara.")

    def manglik(ch):
        d = next(x for x in ch["doshas"] if x["name"].startswith("Mangal"))
        return d["severity"]
    mg, mb = manglik(groom), manglik(bride)
    active = lambda s: s in ("Mild", "Strong")
    if active(mg) == active(mb):
        mang = "Balanced: both or neither have active Mangal Dosha (common rule)."
    else:
        mang = "Unbalanced: only one partner has active Mangal Dosha; traditionally examined further."
    verdict = ("Below 18: traditionally not recommended" if total < 18 else
               "18–24: acceptable" if total <= 24 else "25–32: good" if total <= 32 else "33–36: excellent")
    return {
        "method": "Ashtakoota 36-point convention (tables in FORMULAS.md; editions vary)",
        "total": total, "maximum": 36, "traditional_band": verdict,
        "kootas": [{"name": n, "points": p, "maximum": m, "detail": d} for n, p, m, d in rows],
        "exceptions_noted": exceptions,
        "manglik": {"groom": mg, "bride": mb, "assessment": mang},
        "groom": {"moon": gm, "name": groom["input"].get("name", "")},
        "bride": {"moon": bm, "name": bride["input"].get("name", "")},
        "note": ("Exceptions are listed, not added to the score. The total is a traditional convention, not a "
                 "scientific measure or a verdict on a relationship."),
    }
