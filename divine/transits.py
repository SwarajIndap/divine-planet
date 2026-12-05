"""Gochara (transits) from the natal Moon with Vedha, sign-change events and Sade Sati periods."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import lru_cache

from . import engine
from .constants import GOCHARA_GOOD, GOCHARA_VEDHA, GRAHAS, HOUSE_SHORT, SIGNS, VEDHA_EXEMPT


def gochara(chart: dict, at: datetime | None = None) -> dict:
    at = at or datetime.now(timezone.utc)
    ay, node = chart["settings"]["ayanamsa"], chart["settings"]["node"]
    pos = engine.positions(engine.julian_day(at), ay, node)
    moon_sign = chart["moon"]["sign_index"]
    asc_sign = chart["ascendant"]["sign_index"]
    from_moon = {n: ((engine.sign_of(pos[n][0]) - moon_sign) % 12) + 1 for n in GRAHAS}
    rows = []
    for n in GRAHAS:
        lon, spd = pos[n]
        h = from_moon[n]
        good = h in GOCHARA_GOOD[n]
        vedha_by = []
        if good and h in GOCHARA_VEDHA[n]:
            vh = GOCHARA_VEDHA[n][h]
            vedha_by = [o for o in GRAHAS if o != n and from_moon[o] == vh
                        and frozenset({n, o}) not in VEDHA_EXEMPT and {n, o} != {"Rahu", "Ketu"}]
        status = ("Favourable" if good and not vedha_by else
                  "Favourable but obstructed (Vedha)" if good else "Unfavourable")
        rows.append({
            "name": n, "sign": SIGNS[engine.sign_of(lon)], "sign_index": engine.sign_of(lon),
            "degree_in_sign": engine.dms(lon % 30), "longitude": round(lon, 6),
            "nakshatra": engine.nak_of(lon)["nakshatra"],
            "retrograde": spd < 0 if n not in ("Rahu", "Ketu") else True,
            "house_from_moon": h, "house_from_lagna": ((engine.sign_of(lon) - asc_sign) % 12) + 1,
            "status": status, "vedha_by": vedha_by,
            "area": HOUSE_SHORT[h],
        })
    sat_h = from_moon["Saturn"]
    phase = {12: "Sade Sati — rising phase (Saturn in 12th from Moon)",
             1: "Sade Sati — peak phase (Saturn over the natal Moon sign)",
             2: "Sade Sati — setting phase (Saturn in 2nd from Moon)",
             4: "Ardha-ashtama / Kantaka Shani (Saturn in 4th from Moon)",
             8: "Ashtama Shani (Saturn in 8th from Moon)"}.get(sat_h)
    return {"as_of": at.isoformat(), "planets": rows, "saturn_status": phase or "No Sade Sati or Dhaiya now",
            "method": "Gochara from the natal Moon sign with Vedha (Phaladeepika ch. 26). Sun–Saturn and "
                      "Moon–Mercury do not obstruct each other."}


def _sign_series(body_name: str, jd_start: float, jd_end: float, ay: str, step: float):
    """Yield (jd, new_sign, old_sign) for each sign change of a body in [jd_start, jd_end]."""
    body = dict(engine.BODIES).get(body_name)
    def s_of(jd):
        if body_name in ("Rahu", "Ketu"):
            lon = engine.positions(jd, ay)[body_name][0]
        else:
            with engine.LOCK:
                engine.set_ayanamsa(ay)
                lon = engine.body_position(jd, body)[0]
        return engine.sign_of(lon)
    out = []
    jd, cur = jd_start, s_of(jd_start)
    while jd < jd_end:
        nxt = min(jd + step, jd_end)
        s = s_of(nxt)
        if s != cur:
            lo, hi = jd, nxt
            for _ in range(25):
                mid = (lo + hi) / 2
                if s_of(mid) == cur:
                    lo = mid
                else:
                    hi = mid
            out.append((hi, s, cur))
            cur = s
        jd = nxt
    return out


def events(start: datetime, end: datetime, tz_name: str, ay: str = "lahiri") -> list[dict]:
    """Sign ingresses and retrograde stations of the grahas between two instants."""
    tz = engine.zone(tz_name)
    j0, j1 = engine.julian_day(start), engine.julian_day(end)
    out = []
    steps = {"Sun": 1, "Moon": 0.25, "Mars": 1, "Mercury": 0.5, "Jupiter": 2, "Venus": 1, "Saturn": 3, "Rahu": 3}
    for n, st in steps.items():
        if n == "Moon":
            continue   # daily Moon changes are reported in the daily forecast instead
        for jd, new, old in _sign_series(n, j0, j1, ay, st):
            out.append({"date": engine.jd_to_utc(jd).astimezone(tz).strftime("%Y-%m-%d %H:%M"),
                        "planet": n, "event": f"enters {SIGNS[new]}", "sign_index": new})
            if n == "Rahu":
                out.append({"date": out[-1]["date"], "planet": "Ketu",
                            "event": f"enters {SIGNS[(new + 6) % 12]}", "sign_index": (new + 6) % 12})
    # retrograde stations
    for n in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        body = dict(engine.BODIES)[n]
        def spd(jd):
            with engine.LOCK:
                engine.set_ayanamsa(ay)
                return engine.body_position(jd, body)[1]
        jd, prev = j0, spd(j0)
        while jd < j1:
            nxt = min(jd + 1, j1)
            v = spd(nxt)
            if (v < 0) != (prev < 0):
                lo, hi = jd, nxt
                for _ in range(20):
                    mid = (lo + hi) / 2
                    if (spd(mid) < 0) == (prev < 0):
                        lo = mid
                    else:
                        hi = mid
                out.append({"date": engine.jd_to_utc(hi).astimezone(tz).strftime("%Y-%m-%d %H:%M"),
                            "planet": n, "event": "turns retrograde" if v < 0 else "turns direct"})
            prev, jd = v, nxt
    return sorted(out, key=lambda e: e["date"])


@lru_cache(maxsize=256)
def _saturn_ingresses(jd_birth: float, ay: str, years: int = 100):
    return _sign_series("Saturn", jd_birth - 3 * 365.25, jd_birth + years * 365.25, ay, 5)


def sade_sati_periods(chart: dict) -> list[dict]:
    """All Sade Sati spans (Saturn in 12th, 1st, 2nd from natal Moon) from birth to age ~100."""
    ay = chart["settings"]["ayanamsa"]
    jd_b = chart["julian_day_ut"]
    tz = engine.zone(chart["input"]["timezone"])
    moon = chart["moon"]["sign_index"]
    target = {(moon - 1) % 12, moon, (moon + 1) % 12}
    ingresses = _saturn_ingresses(jd_b, ay)
    # Build sign spans.
    start_jd = jd_b - 3 * 365.25
    with engine.LOCK:
        engine.set_ayanamsa(ay)
        first_sign = engine.sign_of(engine.body_position(start_jd, dict(engine.BODIES)["Saturn"])[0])
    spans, cur_s, cur_j = [], first_sign, start_jd
    for jd, new, _old in ingresses:
        spans.append((cur_j, jd, cur_s))
        cur_s, cur_j = new, jd
    spans.append((cur_j, jd_b + 100 * 365.25, cur_s))
    periods, open_p = [], None
    for a, b, s in spans:
        inside = s in target
        if inside and open_p is None:
            open_p = [a, b]
        elif inside:
            open_p[1] = b
        elif open_p is not None:
            # A short retrograde exit (< 1 year) does not end the period.
            if b - a < 365 and s in {(moon - 2) % 12, (moon + 2) % 12}:
                open_p[1] = b
                continue
            periods.append(open_p)
            open_p = None
    if open_p:
        periods.append(open_p)
    out = []
    now = engine.julian_day(datetime.now(timezone.utc))
    for a, b in periods:
        if b < jd_b:
            continue
        out.append({"start": engine.jd_to_utc(max(a, jd_b)).astimezone(tz).date().isoformat(),
                    "end": engine.jd_to_utc(b).astimezone(tz).date().isoformat()
                    if b < jd_b + 99.9 * 365.25 else "beyond range",
                    "started_before_birth": a < jd_b, "current": a <= now < b})
    return out
