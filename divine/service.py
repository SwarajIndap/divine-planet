"""High-level operations used by the HTTP routes and the report page."""
from __future__ import annotations

from datetime import datetime, timezone

from . import engine, interpret, matching, svgcharts, transits
from .dasha import current_periods
from .vargas import VARGAS


def full_chart(data: dict) -> dict:
    chart = engine.calculate_chart(data)
    if chart["settings"]["ayanamsa"]=="krishnamurti" and chart["settings"]["house_system"]=="P":
        from .personal import nirdesh
        chart=dict(chart,nd={k:nirdesh(chart,k)[0] for k in ("en","mr")})
    tz = chart["input"]["timezone"]
    cur = current_periods(chart["dasha"], tz)
    tr = transits.gochara(chart)
    natal = interpret.natal_readings(chart)
    return {
        "chart": chart,
        "current_dasha": cur,
        "transits": tr,
        "sade_sati": transits.sade_sati_periods(chart),
        "readings": natal,
        "life_areas": interpret.life_areas(chart, natal, cur, tr),
        "dasha_readings": [interpret.dasha_reading(chart, cur["mahadasha"], "Mahadasha"),
                           interpret.dasha_reading(chart, cur["antardasha"], "Antardasha")] if cur.get("mahadasha") else [],
        "svg": {"north": svgcharts.north_indian(chart, "D1"), "south": svgcharts.south_indian(chart, "D1")},
        "vargas": {k: {"name": v[0], "use": v[1]} for k, v in VARGAS.items()},
        "disclaimer": interpret.DISCLAIMER,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
    }


def varga_svg(data: dict) -> dict:
    chart = engine.calculate_chart(data)
    code = (data.get("varga") or "D1").upper()
    if code not in VARGAS:
        raise ValueError(f"Unknown divisional chart {code}.")
    return {"varga": code, "name": VARGAS[code][0], "use": VARGAS[code][1],
            "north": svgcharts.north_indian(chart, code), "south": svgcharts.south_indian(chart, code),
            "placements": [{"planet": p["name"], "sign": engine.SIGNS[p["vargas"][code]]} for p in chart["planets"]]
            + [{"planet": "Ascendant", "sign": engine.SIGNS[chart["ascendant"]["vargas"][code]]}]}


def forecast(data: dict) -> dict:
    chart = engine.calculate_chart(data)
    kind = (data.get("kind") or "daily").lower()
    if kind == "daily":
        out = interpret.daily_forecast(chart, data.get("date"))
    elif kind in ("weekly", "monthly", "yearly"):
        out = interpret.period_forecast(chart, kind, data.get("date"))
    else:
        raise ValueError("kind must be daily, weekly, monthly or yearly.")
    out["disclaimer"] = interpret.DISCLAIMER
    return out


def match(body: dict) -> dict:
    a = engine.calculate_chart(body.get("groom") or body.get("person_a") or {})
    b = engine.calculate_chart(body.get("bride") or body.get("person_b") or {})
    return matching.ashtakoota(a, b)
