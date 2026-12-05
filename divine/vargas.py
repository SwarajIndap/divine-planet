"""Parashari divisional charts (vargas), following BPHS Ch. 6 rules.

Each function takes a sidereal longitude and returns a sign index 0..11.
"""
from __future__ import annotations


def _parts(lon: float, n: int) -> tuple[int, int, float]:
    lon = lon % 360.0
    sign = int(lon // 30)
    deg = lon % 30.0
    part = min(n - 1, int(deg / (30.0 / n)))
    return sign, part, deg


def _odd(sign: int) -> bool:          # Aries, Gemini ... are odd (index even)
    return sign % 2 == 0


def _modality(sign: int) -> int:      # 0 movable, 1 fixed, 2 dual
    return sign % 3


def d1(lon):
    return int((lon % 360) // 30)


def d2(lon):  # Hora: odd sign 0-15 Sun (Leo), 15-30 Moon (Cancer); even sign reversed
    sign, part, _ = _parts(lon, 2)
    if _odd(sign):
        return 4 if part == 0 else 3
    return 3 if part == 0 else 4


def d3(lon):  # Drekkana: same, 5th, 9th
    sign, part, _ = _parts(lon, 3)
    return (sign + 4 * part) % 12


def d4(lon):  # Chaturthamsa: same, 4th, 7th, 10th
    sign, part, _ = _parts(lon, 4)
    return (sign + 3 * part) % 12


def d7(lon):  # Saptamsa: odd from same sign, even from 7th
    sign, part, _ = _parts(lon, 7)
    start = sign if _odd(sign) else (sign + 6) % 12
    return (start + part) % 12


def d9(lon):  # Navamsa: movable same, fixed 9th, dual 5th
    sign, part, _ = _parts(lon, 9)
    start = [sign, (sign + 8) % 12, (sign + 4) % 12][_modality(sign)]
    return (start + part) % 12


def d10(lon):  # Dasamsa: odd from same, even from 9th
    sign, part, _ = _parts(lon, 10)
    start = sign if _odd(sign) else (sign + 8) % 12
    return (start + part) % 12


def d12(lon):  # Dwadasamsa: from same sign
    sign, part, _ = _parts(lon, 12)
    return (sign + part) % 12


def d16(lon):  # Shodasamsa: movable Aries, fixed Leo, dual Sagittarius
    sign, part, _ = _parts(lon, 16)
    return ([0, 4, 8][_modality(sign)] + part) % 12


def d20(lon):  # Vimsamsa: movable Aries, fixed Sagittarius, dual Leo
    sign, part, _ = _parts(lon, 20)
    return ([0, 8, 4][_modality(sign)] + part) % 12


def d24(lon):  # Chaturvimsamsa: odd from Leo, even from Cancer
    sign, part, _ = _parts(lon, 24)
    return ((4 if _odd(sign) else 3) + part) % 12


def d27(lon):  # Bhamsa: fire Aries, earth Cancer, air Libra, water Capricorn
    sign, part, _ = _parts(lon, 27)
    return ([0, 3, 6, 9][sign % 4] + part) % 12


def d30(lon):  # Trimsamsa: unequal parts
    sign, _, deg = _parts(lon, 1)
    if _odd(sign):
        table = [(5, 0), (10, 10), (18, 8), (25, 2), (30, 6)]   # Mars, Saturn, Jupiter, Mercury, Venus
    else:
        table = [(5, 1), (12, 5), (20, 11), (25, 9), (30, 7)]   # Venus, Mercury, Jupiter, Saturn, Mars
    for limit, result in table:
        if deg < limit:
            return result
    return table[-1][1]


def d40(lon):  # Khavedamsa: odd from Aries, even from Libra
    sign, part, _ = _parts(lon, 40)
    return ((0 if _odd(sign) else 6) + part) % 12


def d45(lon):  # Akshavedamsa: movable Aries, fixed Leo, dual Sagittarius
    sign, part, _ = _parts(lon, 45)
    return ([0, 4, 8][_modality(sign)] + part) % 12


def d60(lon):  # Shashtiamsa: counted from the sign itself
    sign, part, _ = _parts(lon, 60)
    return (sign + part) % 12


VARGAS = {
    "D1": ("Rashi", "body and overall life", d1),
    "D2": ("Hora", "wealth", d2),
    "D3": ("Drekkana", "siblings and courage", d3),
    "D4": ("Chaturthamsa", "property and fortune", d4),
    "D7": ("Saptamsa", "children", d7),
    "D9": ("Navamsa", "marriage and inner strength", d9),
    "D10": ("Dasamsa", "career", d10),
    "D12": ("Dwadasamsa", "parents", d12),
    "D16": ("Shodasamsa", "vehicles and comforts", d16),
    "D20": ("Vimsamsa", "spiritual practice", d20),
    "D24": ("Chaturvimsamsa", "learning", d24),
    "D27": ("Bhamsa", "strengths and weaknesses", d27),
    "D30": ("Trimsamsa", "misfortunes", d30),
    "D40": ("Khavedamsa", "maternal legacy", d40),
    "D45": ("Akshavedamsa", "paternal legacy and character", d45),
    "D60": ("Shashtiamsa", "past karma (needs an exact birth time)", d60),
}


def varga_sign(code: str, lon: float) -> int:
    return VARGAS[code][2](lon)
