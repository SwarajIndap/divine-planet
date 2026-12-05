"""Astronomical core: Swiss Ephemeris wrapper and natal-chart computation."""
from __future__ import annotations

import copy
import os
import threading
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe

from .constants import (GRAHAS, NAK_LORDS, NAK_SPAN, NAKSHATRAS, SIGNS)
from .vargas import VARGAS

ROOT = Path(__file__).resolve().parent.parent
swe.set_ephe_path(os.environ.get("SE_EPHE_PATH", str(ROOT / "ephe")))

# set_sid_mode is global state inside the C library; the threaded server must not
# interleave two calculations that use different ayanamsas.
LOCK = threading.RLock()

AYANAMSAS = {
    "lahiri": (swe.SIDM_LAHIRI, "Lahiri / Chitrapaksha"),
    "raman": (swe.SIDM_RAMAN, "B. V. Raman"),
    "krishnamurti": (swe.SIDM_KRISHNAMURTI, "Krishnamurti (KP)"),
}
HOUSE_SYSTEMS = {"W": "Whole sign", "P": "Placidus", "S": "Sripati", "E": "Equal"}
NODES = {"mean": swe.MEAN_NODE, "true": swe.TRUE_NODE}
BODIES = [("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS), ("Mercury", swe.MERCURY),
          ("Jupiter", swe.JUPITER), ("Venus", swe.VENUS), ("Saturn", swe.SATURN)]


# ------------------------------------------------------------------ time helpers
def zone(tz_name: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
        raise ValueError(f"Unknown IANA time zone: {tz_name}") from exc


def local_to_utc(local_iso: str, tz_name: str) -> datetime:
    tz = zone(tz_name)
    try:
        local = datetime.fromisoformat(local_iso)
    except (ValueError, TypeError) as exc:
        raise ValueError("Birth date/time must be ISO format YYYY-MM-DDTHH:MM[:SS].") from exc
    if local.tzinfo is not None:
        raise ValueError("Send local_datetime without a UTC offset and supply timezone separately.")
    aware = local.replace(tzinfo=tz, fold=0)
    if aware.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) != local:
        raise ValueError("This local time does not exist because of a daylight-saving clock change.")
    if aware.utcoffset() != local.replace(tzinfo=tz, fold=1).utcoffset():
        raise ValueError("This local time is ambiguous because clocks were set back. "
                         "Use a time outside the repeated hour.")
    return aware.astimezone(timezone.utc)


def julian_day(dt_utc: datetime) -> float:
    dt_utc = dt_utc.astimezone(timezone.utc)
    hour = dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600 + dt_utc.microsecond / 3.6e9
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, hour, swe.GREG_CAL)


def jd_to_utc(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd, swe.GREG_CAL)
    return datetime(y, m, d, tzinfo=timezone.utc) + timedelta(seconds=round(h * 3600))


def norm(x: float) -> float:
    return x % 360.0


def dms(deg: float) -> str:
    d = int(deg)
    m_f = (deg - d) * 60
    m = int(m_f)
    s = (m_f - m) * 60
    return f"{d:02d}° {m:02d}' {s:04.1f}\""


def sign_of(lon: float) -> int:
    return int(norm(lon) // 30)


def nak_of(lon: float) -> dict:
    x = norm(lon)
    idx = min(26, int(x / NAK_SPAN))
    within = x - idx * NAK_SPAN
    return {"index": idx, "nakshatra": NAKSHATRAS[idx],
            "pada": min(4, int(within / (NAK_SPAN / 4)) + 1),
            "lord": NAK_LORDS[idx], "progress_degrees": round(within, 8)}


# ------------------------------------------------------------------ ephemeris
def set_ayanamsa(key: str) -> None:
    if key not in AYANAMSAS:
        raise ValueError(f"Unknown ayanamsa '{key}'. Use one of: {', '.join(AYANAMSAS)}.")
    swe.set_sid_mode(AYANAMSAS[key][0])


def body_position(jd: float, body: int) -> tuple[float, float, int]:
    """Sidereal longitude, speed (deg/day) and return flags. Caller holds LOCK and set the ayanamsa."""
    xx, ret = swe.calc_ut(jd, body, swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED)
    return norm(xx[0]), xx[3], ret


def positions(jd: float, ayanamsa: str = "lahiri", node: str = "mean") -> dict:
    """Sidereal longitudes and speeds of the nine grahas at one instant."""
    with LOCK:
        set_ayanamsa(ayanamsa)
        out = {}
        for name, body in BODIES:
            lon, spd, _ = body_position(jd, body)
            out[name] = (lon, spd)
        rlon, rspd, _ = body_position(jd, NODES[node])
        out["Rahu"] = (rlon, rspd)
        out["Ketu"] = (norm(rlon + 180), rspd)
    return out


def sunrise_sunset(local_date, tz_name: str, lat: float, lon: float) -> tuple[float, float]:
    """Julian days (UT) of sunrise and sunset on a local calendar date (upper limb, standard refraction)."""
    tz = zone(tz_name)
    midnight = datetime(local_date.year, local_date.month, local_date.day, tzinfo=tz)
    jd0 = julian_day(midnight)
    geopos = (lon, lat, 0.0)
    with LOCK:
        r1, rise = swe.rise_trans(jd0, swe.SUN, swe.CALC_RISE, geopos, 1013.25, 15.0, swe.FLG_SWIEPH)
        r2, sset = swe.rise_trans(jd0, swe.SUN, swe.CALC_SET, geopos, 1013.25, 15.0, swe.FLG_SWIEPH)
    if r1 < 0 or r2 < 0:
        raise ValueError("Sunrise/sunset could not be calculated for this date and location "
                         "(the Sun may not rise or set there on this date).")
    return rise[0], sset[0]


# ------------------------------------------------------------------ validation
def parse_settings(data: dict) -> dict:
    ay = (data.get("ayanamsa") or "lahiri").lower()
    node = (data.get("node") or "mean").lower()
    hs = (data.get("house_system") or "W").upper()
    if ay not in AYANAMSAS:
        raise ValueError(f"ayanamsa must be one of {list(AYANAMSAS)}")
    if node not in NODES:
        raise ValueError("node must be 'mean' or 'true'")
    if hs not in HOUSE_SYSTEMS:
        raise ValueError(f"house_system must be one of {list(HOUSE_SYSTEMS)}")
    return {"ayanamsa": ay, "node": node, "house_system": hs}


def validate_geo(data: dict) -> tuple[float, float]:
    try:
        lat, lon = float(data["latitude"]), float(data["longitude"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Latitude and longitude are required as decimal degrees.")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude must be -90..90 and longitude -180..180.")
    if abs(lat) > 66.0:
        raise ValueError("Latitudes beyond 66° are not supported: houses and sunrise become undefined there.")
    return lat, lon


# ------------------------------------------------------------------ chart
def calculate_chart(data: dict) -> dict:
    if not data.get("local_datetime") or not data.get("timezone"):
        raise ValueError("local_datetime and timezone are required.")
    lat, lon = validate_geo(data)
    s = parse_settings(data)
    ldt = data["local_datetime"]
    if len(ldt) == 16:  # allow YYYY-MM-DDTHH:MM
        ldt += ":00"
    result = _chart_cached(ldt, data["timezone"], round(lat, 6), round(lon, 6),
                           s["ayanamsa"], s["node"], s["house_system"])
    result = copy.deepcopy(result)
    result["input"]["place"] = data.get("place", "")
    result["input"]["name"] = data.get("name", "")
    return result


@lru_cache(maxsize=512)
def _chart_cached(local_iso, tz_name, lat, lon, ayanamsa, node, hsys) -> dict:
    from .analysis import annotate_chart          # local import avoids a cycle
    from .dasha import vimshottari
    from .panchang import birth_panchang

    dt_utc = local_to_utc(local_iso, tz_name)
    jd = julian_day(dt_utc)
    with LOCK:
        set_ayanamsa(ayanamsa)
        raw = {}
        source = None
        for name, body in BODIES:
            plon, spd, ret = body_position(jd, body)
            raw[name] = (plon, spd)
            if source is None:
                source = ("Swiss Ephemeris data files" if ret & swe.FLG_SWIEPH
                          else "Moshier analytical ephemeris (built into Swiss Ephemeris)")
        rlon, rspd, _ = body_position(jd, NODES[node])
        raw["Rahu"] = (rlon, rspd)
        raw["Ketu"] = (norm(rlon + 180), rspd)
        cusps, ascmc = swe.houses_ex(jd, lat, lon, b"P" if hsys == "W" else hsys.encode(), swe.FLG_SIDEREAL)
        ayan_value = swe.get_ayanamsa_ut(jd)
    asc_lon = norm(ascmc[0])
    mc_lon = norm(ascmc[1])
    asc_sign = sign_of(asc_lon)
    cusp_list = [norm(c) for c in list(cusps)[-12:]]

    def bhava_of(x):
        if hsys == "W":
            return ((sign_of(x) - asc_sign) % 12) + 1
        for i in range(12):
            a, b = cusp_list[i], cusp_list[(i + 1) % 12]
            if (norm(x - a) < norm(b - a)):
                return i + 1
        return 12

    planets = []
    for name in GRAHAS:
        plon, spd = raw[name]
        nk = nak_of(plon)
        planets.append({
            "name": name, "longitude": round(plon, 8), "sign_index": sign_of(plon),
            "sign": SIGNS[sign_of(plon)], "degree_in_sign": dms(plon % 30),
            "nakshatra": nk["nakshatra"], "nakshatra_index": nk["index"], "pada": nk["pada"],
            "nakshatra_lord": nk["lord"],
            "retrograde": True if name in ("Rahu", "Ketu") and node == "mean" else spd < 0,
            "speed": round(spd, 6),
            "house": ((sign_of(plon) - asc_sign) % 12) + 1,
            "bhava": bhava_of(plon),
            "vargas": {code: v[2](plon) for code, v in VARGAS.items()},
        })
    ank = nak_of(asc_lon)
    ascendant = {"longitude": round(asc_lon, 8), "sign_index": asc_sign, "sign": SIGNS[asc_sign],
                 "degree_in_sign": dms(asc_lon % 30), "nakshatra": ank["nakshatra"], "pada": ank["pada"],
                 "nakshatra_lord": ank["lord"],
                 "vargas": {code: v[2](asc_lon) for code, v in VARGAS.items()}}
    moon_lon = raw["Moon"][0]
    mn = nak_of(moon_lon)
    moon = {"sign": SIGNS[sign_of(moon_lon)], "sign_index": sign_of(moon_lon),
            "longitude": round(moon_lon, 8), "degree_in_sign": dms(moon_lon % 30),
            "nakshatra": mn["nakshatra"], "nakshatra_index": mn["index"], "pada": mn["pada"],
            "lord": mn["lord"], "progress_degrees": mn["progress_degrees"]}

    chart = {
        "engine": f"Swiss Ephemeris {swe.version}",
        "ephemeris_source": source,
        "settings": {"ayanamsa": ayanamsa, "ayanamsa_name": AYANAMSAS[ayanamsa][1],
                     "node": node, "house_system": hsys, "house_system_name": HOUSE_SYSTEMS[hsys]},
        "input": {"local_datetime": local_iso, "timezone": tz_name, "latitude": lat, "longitude": lon,
                  "utc": dt_utc.isoformat()},
        "julian_day_ut": round(jd, 8),
        "ayanamsa_degrees": round(ayan_value, 8),
        "ascendant": ascendant,
        "midheaven": {"longitude": round(mc_lon, 8), "sign": SIGNS[sign_of(mc_lon)],
                      "degree_in_sign": dms(mc_lon % 30)},
        "bhava_cusps": None if hsys == "W" else [
            {"house": i + 1, "longitude": round(c, 6), "sign": SIGNS[sign_of(c)], "degree_in_sign": dms(c % 30)}
            for i, c in enumerate(cusp_list)],
        "moon": moon,
        "planets": planets,
        "sign_names": SIGNS,
    }
    chart["panchang"] = birth_panchang(jd, raw["Moon"][0], raw["Sun"][0], dt_utc, tz_name, lat, lon)
    chart["dasha"] = vimshottari(dt_utc, moon_lon, tz_name)
    annotate_chart(chart)
    return chart


def planet(chart: dict, name: str) -> dict:
    return next(p for p in chart["planets"] if p["name"] == name)
