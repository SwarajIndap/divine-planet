"""Panchang: Tithi, Nakshatra, Yoga, Karana, Vara; daily sunrise-based almanac."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .constants import (FIXED_KARANAS, MOVING_KARANAS, NAK_SPAN, TITHIS, VARA_LORDS,
                        WEEKDAYS, YOGAS)
from . import engine


def limbs(moon_lon: float, sun_lon: float) -> dict:
    elong = (moon_lon - sun_lon) % 360
    t = min(29, int(elong / 12))
    k = min(59, int(elong / 6))
    karana = FIXED_KARANAS.get(k) or MOVING_KARANAS[(k - 1) % 7]
    nk = engine.nak_of(moon_lon)
    return {"tithi": TITHIS[t], "tithi_index": t + 1, "paksha": "Shukla" if t < 15 else "Krishna",
            "nakshatra": nk["nakshatra"], "nakshatra_index": nk["index"], "pada": nk["pada"],
            "yoga": YOGAS[min(26, int(((moon_lon + sun_lon) % 360) / NAK_SPAN))],
            "karana": karana, "elongation_degrees": round(elong, 6)}


def vedic_weekday(dt_utc: datetime, tz_name: str, lat: float, lon: float) -> tuple[str, bool]:
    """Vara runs sunrise to sunrise. Returns (weekday, born_before_sunrise)."""
    local = dt_utc.astimezone(engine.zone(tz_name))
    try:
        rise_jd, _ = engine.sunrise_sunset(local.date(), tz_name, lat, lon)
        before = engine.julian_day(dt_utc) < rise_jd
    except ValueError:
        before = False
    day = local.date() - timedelta(days=1) if before else local.date()
    return WEEKDAYS[day.weekday()], before


def birth_panchang(jd, moon_lon, sun_lon, dt_utc, tz_name, lat, lon) -> dict:
    out = limbs(moon_lon, sun_lon)
    vara, before = vedic_weekday(dt_utc, tz_name, lat, lon)
    out["vara"] = vara
    out["vara_lord"] = VARA_LORDS[vara]
    out["civil_weekday"] = WEEKDAYS[dt_utc.astimezone(engine.zone(tz_name)).weekday()]
    out["note"] = ("Limbs are evaluated at the birth moment. Vara follows the Vedic day (sunrise to sunrise)"
                   + ("; birth was before local sunrise, so the previous weekday applies." if before else "."))
    return out


def _fmt(dt):
    return dt.strftime("%I:%M %p")


def _end_of_limb(jd_start: float, kind: str, ayanamsa="lahiri", limit_days=2.0):
    """Find when the current tithi/nakshatra/yoga ends (bisection on a 1-hour scan)."""
    def value(jd):
        p = engine.positions(jd, ayanamsa)
        m, s = p["Moon"][0], p["Sun"][0]
        if kind == "tithi":
            return int(((m - s) % 360) / 12)
        if kind == "nakshatra":
            return int(m / NAK_SPAN)
        return int(((m + s) % 360) / NAK_SPAN)
    v0 = value(jd_start)
    step, jd = 1 / 24, jd_start
    while jd - jd_start < limit_days:
        nxt = jd + step
        if value(nxt) != v0:
            lo, hi = jd, nxt
            for _ in range(20):
                mid = (lo + hi) / 2
                if value(mid) == v0:
                    lo = mid
                else:
                    hi = mid
            return hi
        jd = nxt
    return None


def daily_panchang(data: dict) -> dict:
    date_text, tz_name = data.get("date"), data.get("timezone")
    if not date_text or not tz_name:
        raise ValueError("date and timezone are required.")
    lat, lon = engine.validate_geo(data)
    ay = engine.parse_settings(data)["ayanamsa"]
    try:
        local_date = datetime.fromisoformat(date_text).date()
    except ValueError as exc:
        raise ValueError("Use a valid YYYY-MM-DD date.") from exc
    tz = engine.zone(tz_name)
    rise_jd, set_jd = engine.sunrise_sunset(local_date, tz_name, lat, lon)
    next_rise_jd, _ = engine.sunrise_sunset(local_date + timedelta(days=1), tz_name, lat, lon)
    rise, sset = engine.jd_to_utc(rise_jd), engine.jd_to_utc(set_jd)
    day_s = (set_jd - rise_jd) * 86400
    night_s = (next_rise_jd - set_jd) * 86400
    sun_idx = (local_date.weekday() + 1) % 7          # Sunday = 0

    def seg(start, length, n):
        a = start + timedelta(seconds=(n - 1) * length)
        return f"{_fmt(a.astimezone(tz))} – {_fmt((a + timedelta(seconds=length)).astimezone(tz))}"

    eighth = day_s / 8
    rahu = seg(rise, eighth, [8, 2, 7, 5, 6, 4, 3][sun_idx])
    yama = seg(rise, eighth, [5, 4, 3, 2, 1, 7, 6][sun_idx])
    gulika = seg(rise, eighth, [7, 6, 5, 4, 3, 2, 1][sun_idx])
    muh = day_s / 15
    abhijit = seg(rise, muh, 8)
    # Brahma Muhurta: the 14th of 15 night muhurtas (two muhurtas before sunrise).
    night_muh = night_s / 15
    next_rise = engine.jd_to_utc(next_rise_jd)
    bm_start = next_rise - timedelta(seconds=2 * night_muh)
    brahma = f"{_fmt(bm_start.astimezone(tz))} – {_fmt((bm_start + timedelta(seconds=night_muh)).astimezone(tz))} (next morning)"

    p = engine.positions(rise_jd, ay)
    out = limbs(p["Moon"][0], p["Sun"][0])
    vara = WEEKDAYS[local_date.weekday()]
    out.update({"vara": vara, "vara_lord": VARA_LORDS[vara],
                "moon_sign": engine.SIGNS[engine.sign_of(p["Moon"][0])],
                "sun_sign": engine.SIGNS[engine.sign_of(p["Sun"][0])]})
    for kind in ("tithi", "nakshatra", "yoga"):
        end = _end_of_limb(rise_jd, kind, ay)
        out[f"{kind}_ends"] = (engine.jd_to_utc(end).astimezone(tz).strftime("%d %b %I:%M %p")
                               if end else None)
    return {
        "date": date_text, "timezone": tz_name, "latitude": lat, "longitude": lon,
        "sunrise": _fmt(rise.astimezone(tz)), "sunset": _fmt(sset.astimezone(tz)),
        "day_length": str(timedelta(seconds=round(day_s))),
        "rahu_kalam": rahu, "yamaganda": yama, "gulika_kalam": gulika,
        "abhijit_muhurta": abhijit if vara != "Wednesday" else abhijit + " (traditionally avoided on Wednesday)",
        "brahma_muhurta": brahma,
        "panchang_at_sunrise": out,
        "method_note": ("Limbs are evaluated at local sunrise (upper limb, standard refraction), with end times "
                        "found by search. Rahu Kalam, Yamaganda and Gulika divide daylight into eight weekday-"
                        "dependent parts; Abhijit is the 8th of 15 day muhurtas; Brahma Muhurta is the 14th of "
                        "15 night muhurtas."),
    }
