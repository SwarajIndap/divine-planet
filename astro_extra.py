"""Extra Vedic calculations: planet table + Sade Sati. Needs pyswisseph + tzdata."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import swisseph as swe
from devserver import Blueprint, jsonify, request

bp = Blueprint("astro_extra", __name__)

import functools as _ft
from divine import engine as _eng


def _ay_key():
    key = "lahiri"
    try:
        body = request.get_json(silent=True) or {}
        key = body.get("ayanamsa") or request.args.get("ay") or "lahiri"
    except Exception:
        pass
    key = str(key).lower()
    return key if key in _eng.AYANAMSAS else "lahiri"


def _ay_mode():
    return _eng.AYANAMSAS[_ay_key()][0]


def _locked(fn):
    """swe.set_sid_mode is global: hold the engine lock so threads never mix ayanamsas."""
    @_ft.wraps(fn)
    def wrapper(*a, **k):
        with _eng.LOCK:
            return fn(*a, **k)
    return wrapper

FLAGS = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
         "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus",
         "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
NAKS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
        "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
        "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
        "Revati"]
BODIES = [("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS),
          ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER),
          ("Venus", swe.VENUS), ("Saturn", swe.SATURN), ("Rahu", swe.MEAN_NODE)]
EXALT = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3,
         "Venus": 11, "Saturn": 6}
OWN = {"Sun": (4,), "Moon": (3,), "Mars": (0, 7), "Mercury": (2, 5),
       "Jupiter": (8, 11), "Venus": (1, 6), "Saturn": (9, 10)}
COMBUST = {"Moon": 12, "Mars": 17, "Mercury": 14, "Jupiter": 11,
           "Venus": 10, "Saturn": 15}


def _calc(jd, body):
    res = swe.calc_ut(jd, body, FLAGS)
    xx = res[0] if isinstance(res[0], (tuple, list)) else res
    return xx[0], xx[3]          # longitude, daily speed


def _jd(dt):
    h = dt.hour + dt.minute / 60 + dt.second / 3600 + dt.microsecond / 3.6e9
    return swe.julday(dt.year, dt.month, dt.day, h)


def _parse_local(date_s, time_s, tz_s):
    fmt = "%Y-%m-%d %H:%M:%S" if time_s.count(":") == 2 else "%Y-%m-%d %H:%M"
    local = datetime.strptime(date_s + " " + time_s, fmt)
    return local.replace(tzinfo=ZoneInfo(tz_s)).astimezone(timezone.utc)


def _dms(x):
    d = int(x)
    m = int((x - d) * 60)
    return "%d\u00b0%02d'" % (d, m)


def _nak(lon):
    span = 360.0 / 27
    i = int(lon / span) % 27
    pada = int((lon % span) / (span / 4)) + 1
    return NAKS[i], pada


def _dignity(name, sign):
    if name in EXALT:
        if EXALT[name] == sign:
            return "Exalted"
        if (EXALT[name] + 6) % 12 == sign:
            return "Debilitated"
    if sign in OWN.get(name, ()):
        return "Own sign"
    return ""


def build_chart(jd, lat, lon):
    swe.set_sid_mode(_ay_mode())
    _, ascmc = swe.houses_ex(jd, lat, lon, b"W", swe.FLG_SIDEREAL)
    asc = ascmc[0] % 360
    asc_sign = int(asc // 30)

    pos = {n: _calc(jd, b) for n, b in BODIES}
    pos["Ketu"] = ((pos["Rahu"][0] + 180) % 360, pos["Rahu"][1])
    sun_lon = pos["Sun"][0]

    def ruled(name):
        return [h for h in range(1, 13)
                if LORDS[(asc_sign + h - 1) % 12] == name]

    nk, pd = _nak(asc)
    rows = [{"name": "Ascendant", "sign": SIGNS[asc_sign], "deg": _dms(asc % 30),
             "nakshatra": nk, "pada": pd, "house": 1, "retro": False,
             "combust": False, "dignity": "", "rules": []}]
    for name in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus",
                 "Saturn", "Rahu", "Ketu"]:
        lng, spd = pos[name]
        sign = int(lng // 30)
        retro = spd < 0 or name in ("Rahu", "Ketu")
        combust = False
        if name in COMBUST:
            d = abs(lng - sun_lon)
            d = min(d, 360 - d)
            lim = COMBUST[name]
            if name == "Mercury" and retro:
                lim = 12
            if name == "Venus" and retro:
                lim = 8
            combust = d < lim
        nk, pd = _nak(lng)
        rows.append({"name": name, "sign": SIGNS[sign], "deg": _dms(lng % 30),
                     "nakshatra": nk, "pada": pd,
                     "house": (sign - asc_sign) % 12 + 1,
                     "retro": retro, "combust": combust,
                     "dignity": _dignity(name, sign) if name not in ("Rahu", "Ketu") else "",
                     "rules": ["H%d" % h for h in ruled(name)]})
    return {"planets": rows, "moon_sign": int(pos["Moon"][0] // 30),
            "moon_sign_name": SIGNS[int(pos["Moon"][0] // 30)]}


def _sat_sign(jd):
    return int(_calc(jd, swe.SATURN)[0] // 30) % 12


def _d(jd):
    y, m, d, _ = swe.revjul(jd)
    return "%04d-%02d-%02d" % (y, m, d)


def sade_sati(moon_sign, now_jd):
    swe.set_sid_mode(_ay_mode())
    start, end, step = now_jd - 365.25 * 35, now_jd + 365.25 * 35, 3.0

    samples, jd = [], start
    while jd <= end:
        samples.append((jd, _sat_sign(jd)))
        jd += step

    bounds = []
    for (j0, s0), (j1, s1) in zip(samples, samples[1:]):
        if s0 != s1:
            lo, hi = j0, j1
            while hi - lo > 0.5:
                mid = (lo + hi) / 2
                if _sat_sign(mid) == s0:
                    lo = mid
                else:
                    hi = mid
            bounds.append((hi, s1))

    intervals, cs, csign = [], start, samples[0][1]
    for jdc, ns in bounds:
        intervals.append((cs, jdc, csign))
        cs, csign = jdc, ns
    intervals.append((cs, end, csign))

    def phase(sign):
        return {11: 1, 0: 2, 1: 3}.get((sign - moon_sign) % 12, 0)

    groups = []
    for s, e, sg in intervals:
        p = phase(sg)
        if p == 0:
            continue
        if groups and s - groups[-1]["end"] < 400:
            groups[-1]["end"] = e
            groups[-1]["parts"].append((p, s, e))
        else:
            groups.append({"start": s, "end": e, "parts": [(p, s, e)]})

    cycles = []
    for g in groups:
        phs = []
        for p in (1, 2, 3):
            parts = [x for x in g["parts"] if x[0] == p]
            if parts:
                ps = min(x[1] for x in parts)
                pe = max(x[2] for x in parts)
                phs.append({"phase": p,
                            "sign": SIGNS[(moon_sign + p - 2) % 12],
                            "start": None if ps <= start + 1 else _d(ps),
                            "end": None if pe >= end - 1 else _d(pe)})
        cycles.append({"start": None if g["start"] <= start + 1 else _d(g["start"]),
                       "end": None if g["end"] >= end - 1 else _d(g["end"]),
                       "current": g["start"] <= now_jd <= g["end"],
                       "phases": phs})

    sat_now = _sat_sign(now_jd)
    rel = (sat_now - moon_sign) % 12
    dhaiya = ""
    if rel == 3:
        dhaiya = "Kantaka Shani (Saturn in 4th from Moon)"
    elif rel == 7:
        dhaiya = "Ashtama Shani (Saturn in 8th from Moon)"
    return {"active": phase(sat_now) > 0, "phase": phase(sat_now),
            "saturn_sign": SIGNS[sat_now], "dhaiya": dhaiya, "cycles": cycles}


@bp.route("/api/astro-extra", methods=["POST"])
@_locked
def astro_extra():
    try:
        d = request.get_json(force=True)
        dt = _parse_local(d["date"], d["time"], d.get("tz") or "Asia/Kolkata")
        chart = build_chart(_jd(dt), float(d["lat"]), float(d["lon"]))
        ss = sade_sati(chart["moon_sign"], _jd(datetime.now(timezone.utc)))
        return jsonify(ok=True, chart=chart, sade_sati=ss, ayanamsa=_eng.AYANAMSAS[_ay_key()][1])
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 400



