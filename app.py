from __future__ import annotations

from datetime import datetime, timezone, timedelta
from pathlib import Path
import os
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from flask import Flask, jsonify, render_template, request
import swisseph as swe

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

swe.set_sid_mode(swe.SIDM_LAHIRI)
DEFAULT_EPHE_PATH = Path(__file__).resolve().parent / "ephe"
swe.set_ephe_path(os.environ.get("SE_EPHE_PATH", str(DEFAULT_EPHE_PATH)))

SIGNS = [
    "Aries (Mesha)", "Taurus (Vrishabha)", "Gemini (Mithuna)",
    "Cancer (Karka)", "Leo (Simha)", "Virgo (Kanya)",
    "Libra (Tula)", "Scorpio (Vrischika)", "Sagittarius (Dhanu)",
    "Capricorn (Makara)", "Aquarius (Kumbha)", "Pisces (Meena)"
]
SIGN_SHORT = [
    "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
    "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"
]
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha",
    "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha",
    "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati"
]
DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = dict(zip(DASHA_ORDER, [7, 20, 6, 10, 7, 18, 16, 19, 17]))
NAK_LORDS = [DASHA_ORDER[i % 9] for i in range(27)]
NAK_SPAN = 360.0 / 27.0
YEAR_DAYS = 365.25

PLANETS = [
    ("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS),
    ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER),
    ("Venus", swe.VENUS), ("Saturn", swe.SATURN),
    ("Rahu", swe.MEAN_NODE)
]

TITHIS = [
    "Shukla Pratipada", "Shukla Dwitiya", "Shukla Tritiya", "Shukla Chaturthi",
    "Shukla Panchami", "Shukla Shashthi", "Shukla Saptami", "Shukla Ashtami",
    "Shukla Navami", "Shukla Dashami", "Shukla Ekadashi", "Shukla Dwadashi",
    "Shukla Trayodashi", "Shukla Chaturdashi", "Purnima",
    "Krishna Pratipada", "Krishna Dwitiya", "Krishna Tritiya", "Krishna Chaturthi",
    "Krishna Panchami", "Krishna Shashthi", "Krishna Saptami", "Krishna Ashtami",
    "Krishna Navami", "Krishna Dashami", "Krishna Ekadashi", "Krishna Dwadashi",
    "Krishna Trayodashi", "Krishna Chaturdashi", "Amavasya"
]
YOGAS = [
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha",
    "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti"
]
MOVING_KARANAS = ["Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"]
FIXED_KARANAS = {0: "Kimstughna", 57: "Shakuni", 58: "Chatushpada", 59: "Naga"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

VARNA_BY_SIGN = [1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0]
VASHYA_CLASS = [1, 1, 0, 2, 1, 0, 0, 3, 1, 2, 2, 2]
VASHYA_MATRIX = [
    [2, 0.5, 0.5, 1],
    [0.5, 2, 2, 2],
    [0.5, 2, 2, 2],
    [1, 2, 2, 2]
]
TARA_FAVOURABLE = {1, 2, 4, 6, 8, 9}
SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"
]
FRIENDSHIP = [
    [5, 5, 5, 4, 5, 0, 0],
    [5, 5, 4, 1, 4, 0.5, 0.5],
    [5, 4, 5, 0.5, 5, 3, 0.5],
    [4, 1, 0.5, 5, 0.5, 5, 4],
    [5, 4, 5, 0.5, 5, 0.5, 3],
    [0, 0.5, 3, 5, 0.5, 5, 5],
    [0, 0.5, 0.5, 4, 3, 5, 5]
]
FRIEND_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
GANA = [
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya",
    "Deva", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya",
    "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa",
    "Manushya", "Manushya", "Deva"
]
NADI = [
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya",
    "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya"
]
YONI = [
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep",
    "Cat", "Rat", "Rat", "Cow", "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer",
    "Deer", "Dog", "Monkey", "Mongoose", "Monkey", "Lion", "Horse",
    "Lion", "Cow", "Elephant"
]
YONI_ORDER = [
    "Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat",
    "Cow", "Buffalo", "Tiger", "Deer", "Monkey", "Mongoose", "Lion"
]
YONI_MATRIX = [
    [4, 2, 3, 2, 2, 2, 2, 3, 0, 1, 3, 2, 2, 1],
    [2, 4, 3, 2, 2, 2, 2, 2, 3, 2, 2, 3, 2, 0],
    [3, 3, 4, 3, 2, 3, 1, 3, 3, 1, 3, 0, 3, 1],
    [2, 2, 3, 4, 2, 2, 1, 1, 2, 2, 2, 2, 0, 2],
    [2, 2, 2, 2, 4, 1, 1, 2, 2, 1, 0, 2, 2, 1],
    [2, 2, 3, 2, 1, 4, 0, 2, 2, 1, 2, 2, 2, 1],
    [2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 2, 1],
    [3, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 3, 1],
    [0, 3, 3, 2, 2, 2, 2, 3, 4, 1, 2, 2, 2, 3],
    [1, 2, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 2],
    [3, 2, 3, 2, 0, 2, 2, 3, 2, 1, 4, 2, 2, 2],
    [2, 3, 0, 2, 2, 2, 2, 2, 2, 1, 2, 4, 2, 2],
    [2, 2, 3, 0, 2, 2, 2, 3, 2, 2, 2, 2, 4, 2],
    [1, 0, 1, 2, 1, 1, 1, 1, 3, 2, 2, 2, 2, 4]
]
YONI_INDEX = {name: i for i, name in enumerate(YONI_ORDER)}
GANA_INDEX = {"Deva": 0, "Manushya": 1, "Rakshasa": 2}
GANA_MATRIX = [[6, 5, 1], [6, 6, 0], [0, 0, 6]]


def _local_to_utc(local_iso: str, tz_name: str) -> datetime:
    try:
        zone = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unknown IANA time zone: {tz_name}") from exc
    try:
        local = datetime.fromisoformat(local_iso)
    except ValueError as exc:
        raise ValueError("Birth date/time must be ISO format YYYY-MM-DDTHH:MM:SS.") from exc
    if local.tzinfo is not None:
        raise ValueError("Send local_datetime without a UTC offset and supply timezone separately.")
    aware = local.replace(tzinfo=zone, fold=0)
    roundtrip = aware.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
    if roundtrip != local:
        raise ValueError("This local time is invalid because of a daylight-saving clock change.")
    alternate = local.replace(tzinfo=zone, fold=1)
    if aware.utcoffset() != alternate.utcoffset():
        raise ValueError("This local time is ambiguous because clocks change.")
    return aware.astimezone(timezone.utc)


def _julian_day(dt_utc: datetime) -> float:
    hour = dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600 + dt_utc.microsecond / 3.6e9
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, hour, swe.GREG_CAL)


def _norm(x: float) -> float:
    return x % 360.0


def _sign_data(longitude: float) -> dict:
    longitude = _norm(longitude)
    sign = int(longitude // 30)
    deg = longitude % 30
    d = int(deg)
    m_float = (deg - d) * 60
    m = int(m_float)
    sec = (m_float - m) * 60
    return {
        "index": sign,
        "sign": SIGNS[sign],
        "sign_short": SIGN_SHORT[sign],
        "degree_in_sign": f"{d:02d}° {m:02d}' {sec:04.1f}\"",
        "longitude": round(longitude, 8)
    }


def _nak_data(longitude: float) -> dict:
    x = _norm(longitude)
    idx = min(26, int(x / NAK_SPAN))
    within = x - idx * NAK_SPAN
    pada = min(4, int(within / (NAK_SPAN / 4)) + 1)
    return {
        "index": idx,
        "nakshatra": NAKSHATRAS[idx],
        "pada": pada,
        "lord": NAK_LORDS[idx],
        "progress_degrees": round(within, 8)
    }


def _planet(jd_ut: float, name: str, body: int) -> tuple[dict, float]:
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    xx, retflags = swe.calc_ut(jd_ut, body, flags)
    lon, speed = xx[0], xx[3]
    sign = _sign_data(lon)
    nak = _nak_data(lon)
    eph_source = "Swiss Ephemeris files" if (retflags & swe.FLG_SWIEPH) else "Moshier analytical fallback (built into Swiss Ephemeris)"
    return ({
        "name": name,
        "ephemeris_source": eph_source,
        **{k: v for k, v in sign.items() if k != "index"},
        "sign_index": sign["index"],
        "nakshatra": nak["nakshatra"],
        "nakshatra_index": nak["index"],
        "pada": nak["pada"],
        "nakshatra_lord": nak["lord"],
        "retrograde": speed < 0,
        "longitude_speed_deg_per_day": round(speed, 8)
    }, lon)


def _d9_sign(longitude: float) -> str:
    sign = int(_norm(longitude) // 30)
    part = int((_norm(longitude) % 30) // (30 / 9))
    modality = sign % 3
    start = sign if modality == 0 else (sign + 8) % 12 if modality == 1 else (sign + 4) % 12
    return SIGNS[(start + part) % 12]


def _panchang(jd_ut: float, moon_lon: float, sun_lon: float, local_dt: datetime) -> dict:
    elong = _norm(moon_lon - sun_lon)
    tithi_idx = min(29, int(elong / 12))
    yoga_idx = min(26, int(_norm(moon_lon + sun_lon) / NAK_SPAN))
    karana_idx = min(59, int(elong / 6))
    karana = FIXED_KARANAS[karana_idx] if karana_idx in FIXED_KARANAS else MOVING_KARANAS[(karana_idx - 1) % 7]
    nak = _nak_data(moon_lon)
    return {
        "tithi": TITHIS[tithi_idx],
        "tithi_index": tithi_idx + 1,
        "paksha": "Shukla" if tithi_idx < 15 else "Krishna",
        "nakshatra": nak["nakshatra"],
        "pada": nak["pada"],
        "yoga": YOGAS[yoga_idx],
        "karana": karana,
        "vara": WEEKDAYS[local_dt.weekday()],
        "elongation_degrees": round(elong, 8),
        "note": "Evaluated at the entered birth moment. Vara reflects civil midnight-to-midnight weekday rather than sunrise-to-sunrise Vedic day."
    }


def _make_dasha(birth_utc: datetime, moon_lon: float, tz_name: str) -> dict:
    nak = _nak_data(moon_lon)
    lord = nak["lord"]
    lord_years = DASHA_YEARS[lord]
    elapsed_fraction = nak["progress_degrees"] / NAK_SPAN
    remaining_years = lord_years * (1 - elapsed_fraction)
    elapsed_years = lord_years - remaining_years
    birth_start = birth_utc - timedelta(days=elapsed_years * YEAR_DAYS)
    cursor = birth_utc
    mahadashas = []
    start_idx = DASHA_ORDER.index(lord)
    for i in range(9):
        current_lord = DASHA_ORDER[(start_idx + i) % 9]
        years = remaining_years if i == 0 else DASHA_YEARS[current_lord]
        start = cursor if i > 0 else birth_utc
        end = start + timedelta(days=years * YEAR_DAYS)
        mahadashas.append({
            "lord": current_lord,
            "start": start.astimezone(ZoneInfo(tz_name)).date().isoformat(),
            "end": end.astimezone(ZoneInfo(tz_name)).date().isoformat(),
            "start_utc": start.isoformat(),
            "end_utc": end.isoformat(),
            "years": round(years, 4),
            "balance_at_birth": i == 0
        })
        cursor = end

    now = datetime.now(timezone.utc)
    current = next(
        (d for d in mahadashas if datetime.fromisoformat(d["start_utc"]) <= now < datetime.fromisoformat(d["end_utc"])),
        None
    )
    current_antardashas = []
    if current:
        md_lord = current["lord"]
        md_start = birth_start if current["balance_at_birth"] else datetime.fromisoformat(current["start_utc"])
        md_total_years = DASHA_YEARS[md_lord]
        md_end = md_start + timedelta(days=md_total_years * YEAR_DAYS)
        md_cursor = md_start
        md_idx = DASHA_ORDER.index(md_lord)
        for j in range(9):
            ad_lord = DASHA_ORDER[(md_idx + j) % 9]
            ad_years = md_total_years * DASHA_YEARS[ad_lord] / 120.0
            ad_end = md_cursor + timedelta(days=ad_years * YEAR_DAYS)
            if ad_end > birth_utc and md_cursor < md_end:
                current_antardashas.append({
                    "lord": ad_lord,
                    "start": max(md_cursor, birth_utc).astimezone(ZoneInfo(tz_name)).date().isoformat(),
                    "end": ad_end.astimezone(ZoneInfo(tz_name)).date().isoformat(),
                    "active": md_cursor <= now < ad_end
                })
            md_cursor = ad_end
    return {
        "birth_nakshatra_lord": lord,
        "balance_years_at_birth": round(remaining_years, 4),
        "elapsed_years_in_first_dasha": round(elapsed_years, 4),
        "mahadashas": mahadashas,
        "current_mahadasha": current["lord"] if current else None,
        "current_antardashas": current_antardashas
    }


def _validate_geo(data: dict) -> tuple[float, float]:
    try:
        lat, lon = float(data["latitude"]), float(data["longitude"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Latitude and longitude are required as decimal degrees.")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude must be -90..90 and longitude -180..180.")
    return lat, lon


def calculate_chart(data: dict) -> dict:
    if not data.get("local_datetime") or not data.get("timezone"):
        raise ValueError("local_datetime and timezone are required.")
    lat, lon = _validate_geo(data)
    dt_utc = _local_to_utc(data["local_datetime"], data["timezone"])
    jd = _julian_day(dt_utc)
    swe.set_sid_mode(swe.SIDM_LAHIRI)

    planets, longitudes = [], {}
    for name, body in PLANETS:
        item, longitude = _planet(jd, name, body)
        planets.append(item)
        longitudes[name] = longitude
    rahu_lon = longitudes["Rahu"]
    ketu_lon = _norm(rahu_lon + 180)
    ketu_item, _ = _planet(jd, "Ketu", swe.MEAN_NODE)
    ketu_item.update(_sign_data(ketu_lon))
    ketu_item["name"] = "Ketu"
    ketu_item["longitude"] = round(ketu_lon, 8)
    ketu_item["sign_index"] = int(ketu_lon // 30)
    ketu_nak = _nak_data(ketu_lon)
    ketu_item.update({
        "nakshatra": ketu_nak["nakshatra"],
        "nakshatra_index": ketu_nak["index"],
        "pada": ketu_nak["pada"],
        "nakshatra_lord": ketu_nak["lord"],
        "retrograde": True,
        "longitude_speed_deg_per_day": None
    })
    planets.append(ketu_item)

    _, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL)
    asc_lon = _norm(ascmc[0])
    asc = _sign_data(asc_lon)
    asc_nak = _nak_data(asc_lon)
    ascendant = {
        **{k: v for k, v in asc.items() if k != "index"},
        "sign_index": asc["index"],
        "nakshatra": asc_nak["nakshatra"],
        "pada": asc_nak["pada"]
    }
    for p in planets:
        p["house"] = ((p["sign_index"] - asc["index"]) % 12) + 1
        p["navamsa_sign"] = _d9_sign(p["longitude"])

    sun_lon, moon_lon = longitudes["Sun"], longitudes["Moon"]
    local_dt = dt_utc.astimezone(ZoneInfo(data["timezone"]))
    dasha = _make_dasha(dt_utc, moon_lon, data["timezone"])
    moon_sign = _sign_data(moon_lon)
    moon_nak = _nak_data(moon_lon)
    moon_summary = {
        "sign": moon_sign["sign"],
        "sign_short": moon_sign["sign_short"],
        "longitude": moon_sign["longitude"],
        "degree_in_sign": moon_sign["degree_in_sign"],
        "sign_index": moon_sign["index"],
        "nakshatra": moon_nak["nakshatra"],
        "nakshatra_index": moon_nak["index"],
        "pada": moon_nak["pada"],
        "lord": moon_nak["lord"],
        "progress_degrees": moon_nak["progress_degrees"]
    }
    return {
        "engine": f"Swiss Ephemeris {swe.version}",
        "sign_names": SIGNS,
        "sign_short": SIGN_SHORT,
        "ephemeris_source": planets[0]["ephemeris_source"],
        "input": {
            "local_datetime": data["local_datetime"],
            "timezone": data["timezone"],
            "latitude": lat,
            "longitude": lon,
            "place": data.get("place", "")
        },
        "julian_day_ut": round(jd, 8),
        "ayanamsa_degrees": round(swe.get_ayanamsa_ut(jd), 8),
        "ascendant": ascendant,
        "moon": moon_summary,
        "planets": planets,
        "panchang": _panchang(jd, moon_lon, sun_lon, local_dt),
        "dasha": dasha
    }


def _ashtakoota(a: dict, b: dict) -> dict:
    na, nb = a["moon"]["nakshatra_index"], b["moon"]["nakshatra_index"]
    ra, rb = a["moon"]["sign_index"], b["moon"]["sign_index"]
    va, vb = VARNA_BY_SIGN[ra], VARNA_BY_SIGN[rb]
    varna = 1 if va <= vb else 0

    def vashya_class(moon):
        sign = moon["sign_index"]
        degree = moon["longitude"] % 30.0
        if sign == 8:
            return 0 if degree < 15.0 else 1
        if sign == 9:
            return 1 if degree < 15.0 else 2
        return VASHYA_CLASS[sign]

    ca, cb = vashya_class(a["moon"]), vashya_class(b["moon"])
    vashya = VASHYA_MATRIX[cb][ca]

    tara_ba = ((na - nb) % 27) + 1
    tara_ab = ((nb - na) % 27) + 1
    tara1 = ((tara_ba - 1) % 9) + 1
    tara2 = ((tara_ab - 1) % 9) + 1
    tara = 3 if tara1 in TARA_FAVOURABLE and tara2 in TARA_FAVOURABLE else 1.5 if (tara1 in TARA_FAVOURABLE or tara2 in TARA_FAVOURABLE) else 0

    ya, yb = YONI_INDEX[YONI[na]], YONI_INDEX[YONI[nb]]
    yoni = YONI_MATRIX[yb][ya]

    lord_a, lord_b = SIGN_LORDS[ra], SIGN_LORDS[rb]
    ia, ib = FRIEND_ORDER.index(lord_a), FRIEND_ORDER.index(lord_b)
    maitri = FRIENDSHIP[ib][ia]

    ga, gb = GANA_INDEX[GANA[na]], GANA_INDEX[GANA[nb]]
    gana = GANA_MATRIX[gb][ga]

    distance = (ra - rb) % 12 + 1
    opposite = (rb - ra) % 12 + 1
    bad_pairs = ({2, 12}, {5, 9}, {6, 8})
    bhakoot = 0 if any(distance in pair and opposite in pair for pair in bad_pairs) else 7

    nadi = 0 if NADI[na] == NADI[nb] else 8
    rows = [
        ("Varna", varna, 1, "Work & spiritual temperament compatibility"),
        ("Vashya", vashya, 2, "Mutual attraction & harmony"),
        ("Tara / Dina", tara, 3, "Birth-star destiny & well-being"),
        ("Yoni", yoni, 4, "Physical & emotional intimacy compatibility"),
        ("Graha Maitri", maitri, 5, "Planetary friendship of Moon lords"),
        ("Gana", gana, 6, "Deva / Manushya / Rakshasa temperament"),
        ("Bhakoot", bhakoot, 7, "Moon-sign relative house placement"),
        ("Nadi", nadi, 8, "Adi / Madhya / Antya constitution")
    ]
    return {
        "total": round(sum(x[1] for x in rows), 1),
        "kootas": [{"name": n, "points": p, "maximum": m, "rule": r} for n, p, m, r in rows],
        "person_a": {"moon": a["moon"]},
        "person_b": {"moon": b["moon"]}
    }


def _jd_to_utc(jd: float) -> datetime:
    year, month, day, hour = swe.revjul(jd, swe.GREG_CAL)
    whole_seconds = round(hour * 3600)
    return datetime(year, month, day, tzinfo=timezone.utc) + timedelta(seconds=whole_seconds)


def calculate_daily_panchang(data: dict) -> dict:
    date_text = data.get("date")
    tz_name = data.get("timezone")
    if not date_text or not tz_name:
        raise ValueError("date and timezone are required.")
    lat, lon = _validate_geo(data)
    try:
        local_date = datetime.fromisoformat(date_text).date()
        zone = ZoneInfo(tz_name)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError("Use a valid YYYY-MM-DD date and IANA time zone.") from exc
    local_midnight = datetime(local_date.year, local_date.month, local_date.day, tzinfo=zone)
    jd_midnight = _julian_day(local_midnight.astimezone(timezone.utc))
    geopos = (lon, lat, 0.0)
    rise_flag, rise_data = swe.rise_trans(jd_midnight, swe.SUN, swe.CALC_RISE, geopos, 1013.25, 15.0, swe.FLG_SWIEPH)
    set_flag, set_data = swe.rise_trans(jd_midnight, swe.SUN, swe.CALC_SET, geopos, 1013.25, 15.0, swe.FLG_SWIEPH)
    if rise_flag < 0 or set_flag < 0:
        raise ValueError("Sunrise/sunset could not be calculated for this date and location.")
    rise_jd, set_jd = rise_data[0], set_data[0]
    rise_utc, set_utc = _jd_to_utc(rise_jd), _jd_to_utc(set_jd)
    rise_local, set_local = rise_utc.astimezone(zone), set_utc.astimezone(zone)
    day_seconds = (set_jd - rise_jd) * 86400.0
    if day_seconds <= 0:
        raise ValueError("Invalid sunrise/sunset interval for this location and date.")

    rahu_segment_by_weekday = [8, 2, 7, 5, 6, 4, 3]
    sunday_index = (local_date.weekday() + 1) % 7
    rahu_segment = rahu_segment_by_weekday[sunday_index]
    segment_seconds = day_seconds / 8.0
    rahu_start = rise_utc + timedelta(seconds=(rahu_segment - 1) * segment_seconds)
    rahu_end = rahu_start + timedelta(seconds=segment_seconds)

    muhurta_seconds = day_seconds / 15.0
    abhijit_start = rise_utc + timedelta(seconds=7 * muhurta_seconds)
    abhijit_end = abhijit_start + timedelta(seconds=muhurta_seconds)

    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
    sun = swe.calc_ut(rise_jd, swe.SUN, flags)[0][0]
    moon = swe.calc_ut(rise_jd, swe.MOON, flags)[0][0]
    panchang = _panchang(rise_jd, moon, sun, rise_local)
    panchang["note"] = "Tithi, Nakshatra, Yoga and Karana are evaluated at calculated local sunrise."
    fmt = lambda dt: dt.strftime("%I:%M %p")
    return {
        "date": date_text,
        "timezone": tz_name,
        "latitude": lat,
        "longitude": lon,
        "sunrise": fmt(rise_local),
        "sunset": fmt(set_local),
        "rahu_kalam": f"{fmt(rahu_start.astimezone(zone))} – {fmt(rahu_end.astimezone(zone))}",
        "abhijit_muhurta": f"{fmt(abhijit_start.astimezone(zone))} – {fmt(abhijit_end.astimezone(zone))}",
        "day_length": str(timedelta(seconds=round(day_seconds))),
        "panchang_at_sunrise": panchang
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "engine": f"Swiss Ephemeris {swe.version}", "ayanamsa": "Lahiri/Chitrapaksha"})


@app.post("/api/panchang")
def panchang_api():
    try:
        return jsonify(calculate_daily_panchang(request.get_json(force=True) or {}))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/api/chart")
def chart_api():
    try:
        return jsonify(calculate_chart(request.get_json(force=True) or {}))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/api/matching")
def matching_api():
    try:
        body = request.get_json(force=True) or {}
        a = calculate_chart(body.get("person_a") or {})
        b = calculate_chart(body.get("person_b") or {})
        return jsonify(_ashtakoota(a, b))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400



import base64 as _b64
import hashlib as _hashlib
import hmac as _hmac
import json as _json
import urllib.parse as _urlparse
import urllib.request as _urlreq
import uuid as _uuid

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
VIDEO_ROOM_BASE = os.environ.get("VIDEO_ROOM_BASE", "https://meet.jit.si")

CONSULTATION_PACKAGES = {
"kundli_pdf": {"title": "Detailed Kundli & Dasha Report", "amount_inr": 19900, "display": "INR 199"},
"match_report": {"title": "Ashtakoota Compatibility Report", "amount_inr": 29900, "display": "INR 299"},
"video_30": {"title": "30-Min Live Astrologer Video Call", "amount_inr": 79900, "display": "INR 799"},
}


def _create_razorpay_order(amount_paise: int, receipt: str, notes: dict) -> dict:
if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
    return {
        "provider": "demo",
        "order_id": f"order_demo_{_uuid.uuid4().hex[:12]}",
        "amount": amount_paise,
        "currency": "INR",
        "key_id": "",
        "receipt": receipt,
        "notes": notes,
    }
payload = _json.dumps({
    "amount": amount_paise,
    "currency": "INR",
    "receipt": receipt,
    "notes": notes,
}).encode("utf-8")
req = _urlreq.Request(
    "https://api.razorpay.com/v1/orders",
    data=payload,
    method="POST",
    headers={"Content-Type": "application/json"},
)
token = _b64.b64encode(f"{RAZORPAY_KEY_ID}:{RAZORPAY_KEY_SECRET}".encode()).decode()
req.add_header("Authorization", f"Basic {token}")
with _urlreq.urlopen(req, timeout=15) as resp:
    raw = _json.loads(resp.read().decode("utf-8"))
return {
    "provider": "razorpay",
    "order_id": raw["id"],
    "amount": raw["amount"],
    "currency": raw["currency"],
    "key_id": RAZORPAY_KEY_ID,
    "receipt": receipt,
    "notes": notes,
}


@app.get("/api/packages")
def packages_api():
return jsonify({"packages": CONSULTATION_PACKAGES})


@app.post("/api/payments/create-order")
def create_order_api():
try:
    body = request.get_json(force=True) or {}
    pkg_id = body.get("package_id", "kundli_pdf")
    pkg = CONSULTATION_PACKAGES.get(pkg_id)
    if not pkg:
        raise ValueError("Invalid consultation or report package.")
    receipt = f"dp_{_uuid.uuid4().hex[:10]}"
    order = _create_razorpay_order(
        pkg["amount_inr"],
        receipt,
        {"package_id": pkg_id, "user_name": str(body.get("name", ""))[:80]},
    )
    order["package_title"] = pkg["title"]
    order["display_price"] = pkg["display"]
    return jsonify(order)
except Exception as exc:
    return jsonify({"error": str(exc)}), 400


@app.post("/api/payments/verify")
def verify_payment_api():
try:
    body = request.get_json(force=True) or {}
    if body.get("provider") == "demo":
        return jsonify({"verified": True, "mode": "demo", "payment_id": f"pay_demo_{_uuid.uuid4().hex[:10]}"})
    order_id = body.get("razorpay_order_id", "")
    payment_id = body.get("razorpay_payment_id", "")
    signature = body.get("razorpay_signature", "")
    if not RAZORPAY_KEY_SECRET:
        raise ValueError("RAZORPAY_KEY_SECRET is not configured on the server.")
    msg = f"{order_id}|{payment_id}".encode("utf-8")
    expected = _hmac.new(RAZORPAY_KEY_SECRET.encode("utf-8"), msg, _hashlib.sha256).hexdigest()
    if not _hmac.compare_digest(expected, signature):
        raise ValueError("Payment signature verification failed.")
    return jsonify({"verified": True, "mode": "razorpay", "payment_id": payment_id})
except Exception as exc:
    return jsonify({"error": str(exc)}), 400


@app.post("/api/consultations/video-session")
def create_video_session_api():
try:
    body = request.get_json(force=True) or {}
    astrologer = (body.get("astrologer") or "Acharya V. Kulkarni").strip()
    client_name = (body.get("client_name") or "Guest").strip()
    slot = (body.get("slot") or "Next Available Slot").strip()
    room_code = f"DivinePlanet-{_uuid.uuid4().hex[:8]}"
    safe_room = _urlparse.quote(room_code)
    base = VIDEO_ROOM_BASE.rstrip("/")
    join_url = f"{base}/{safe_room}"
    return jsonify({
        "session_id": f"vid_{_uuid.uuid4().hex[:10]}",
        "room_code": room_code,
        "astrologer": astrologer,
        "client_name": client_name,
        "slot": slot,
        "join_url": join_url,
        "status": "ready",
    })
except Exception as exc:
    return jsonify({"error": str(exc)}), 400
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
