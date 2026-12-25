from datetime import datetime, timedelta, timezone

import swisseph as swe
from devserver import Blueprint, jsonify, request

bp = Blueprint("horoscope_api", __name__)
from astro_extra import _ay_mode, _locked
IST = timezone(timedelta(hours=5, minutes=30))

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
         "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
NAKS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
        "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
        "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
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


@bp.route("/api/daily-horoscope", methods=["GET"])
@_locked
def daily():
    try:
        swe.set_sid_mode(_ay_mode())
        now = datetime.now(IST)
        noon = now.replace(hour=12, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        jd = swe.julday(noon.year, noon.month, noon.day, noon.hour + noon.minute / 60.0)
        res = swe.calc_ut(jd, swe.MOON, swe.FLG_MOSEPH | swe.FLG_SIDEREAL)
        xx = res[0] if isinstance(res[0], (tuple, list)) else res
        lon = xx[0] % 360
        ms = int(lon // 30) % 12
        nk = NAKS[int(lon / (360.0 / 27)) % 27]
        signs = []
        for i, name in enumerate(SIGNS):
            h = (ms - i) % 12 + 1
            tone, text = READ[h]
            signs.append({"sign": name, "house": h, "tone": tone, "text": text})
        return jsonify(ok=True, date=now.strftime("%A, %d %B %Y"), moon_sign=SIGNS[ms],
                       nakshatra=nk, colour=COLOURS[now.weekday()], signs=signs)
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500
