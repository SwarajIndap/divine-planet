"""Vimshottari dasha: Mahadasha, Antardasha and Pratyantardasha periods."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .constants import DASHA_ORDER, DASHA_YEARS, NAK_SPAN, YEAR_DAYS


def _nak(moon_lon):
    idx = min(26, int((moon_lon % 360) / NAK_SPAN))
    return idx, (moon_lon % 360) - idx * NAK_SPAN


def _subperiods(lord: str, start: datetime, total_years: float, tz: ZoneInfo, clip_from=None):
    """Divide a period of `lord` lasting total_years proportionally, starting with the same lord."""
    out, cursor = [], start
    i0 = DASHA_ORDER.index(lord)
    for j in range(9):
        sub = DASHA_ORDER[(i0 + j) % 9]
        yrs = total_years * DASHA_YEARS[sub] / 120.0
        end = cursor + timedelta(days=yrs * YEAR_DAYS)
        if clip_from is None or end > clip_from:
            s = max(cursor, clip_from) if clip_from else cursor
            out.append({"lord": sub, "start": s.astimezone(tz).date().isoformat(),
                        "end": end.astimezone(tz).date().isoformat(),
                        "start_utc": s.isoformat(), "end_utc": end.isoformat(),
                        "_years": yrs})
        cursor = end
    return out


def vimshottari(birth_utc: datetime, moon_lon: float, tz_name: str) -> dict:
    tz = ZoneInfo(tz_name)
    idx, within = _nak(moon_lon)
    lord = DASHA_ORDER[idx % 9]
    frac = within / NAK_SPAN
    balance = DASHA_YEARS[lord] * (1 - frac)
    elapsed = DASHA_YEARS[lord] - balance
    # The first Mahadasha's theoretical start lies before birth.
    theoretical_start = birth_utc - timedelta(days=elapsed * YEAR_DAYS)
    mds, cursor = [], theoretical_start
    i0 = DASHA_ORDER.index(lord)
    for i in range(10):   # 10 covers the full 120-year life span after birth
        md = DASHA_ORDER[(i0 + i) % 9]
        yrs = DASHA_YEARS[md]
        end = cursor + timedelta(days=yrs * YEAR_DAYS)
        shown_start = max(cursor, birth_utc)
        ads = _subperiods(md, cursor, yrs, tz, clip_from=birth_utc if i == 0 else None)
        for a in ads:
            a.pop("_years", None)
        mds.append({"lord": md, "start": shown_start.astimezone(tz).date().isoformat(),
                    "end": end.astimezone(tz).date().isoformat(),
                    "start_utc": shown_start.isoformat(), "end_utc": end.isoformat(),
                    "theoretical_start_utc": cursor.isoformat(),
                    "years": round((end - shown_start).days / YEAR_DAYS, 4),
                    "balance_at_birth": i == 0, "antardashas": ads})
        cursor = end
    return {"system": "Vimshottari (120 years, 365.25-day year)",
            "birth_nakshatra_lord": lord,
            "balance_years_at_birth": round(balance, 8),
            "elapsed_years_in_first_dasha": round(elapsed, 8),
            "mahadashas": mds}


def current_periods(dasha: dict, tz_name: str, at: datetime | None = None) -> dict:
    """Running Mahadasha, Antardasha and Pratyantardasha at `at` (default: now)."""
    at = at or datetime.now(timezone.utc)
    tz = ZoneInfo(tz_name)
    for md in dasha["mahadashas"]:
        if datetime.fromisoformat(md["start_utc"]) <= at < datetime.fromisoformat(md["end_utc"]):
            md_total = DASHA_YEARS[md["lord"]]
            ad_cursor = datetime.fromisoformat(md["theoretical_start_utc"])
            i0 = DASHA_ORDER.index(md["lord"])
            for j in range(9):
                ad = DASHA_ORDER[(i0 + j) % 9]
                ad_years = md_total * DASHA_YEARS[ad] / 120.0
                ad_end = ad_cursor + timedelta(days=ad_years * YEAR_DAYS)
                if ad_cursor <= at < ad_end:
                    pds = _subperiods(ad, ad_cursor, ad_years, tz)
                    pd = next((p for p in pds if datetime.fromisoformat(p["start_utc"]) <= at
                               < datetime.fromisoformat(p["end_utc"])), None)
                    for p in pds:
                        p.pop("_years", None)
                    return {"mahadasha": md["lord"], "mahadasha_start": md["start"], "mahadasha_end": md["end"],
                            "antardasha": ad,
                            "antardasha_start": ad_cursor.astimezone(tz).date().isoformat(),
                            "antardasha_end": ad_end.astimezone(tz).date().isoformat(),
                            "pratyantardasha": pd["lord"] if pd else None,
                            "pratyantardasha_start": pd["start"] if pd else None,
                            "pratyantardasha_end": pd["end"] if pd else None,
                            "pratyantardashas": pds,
                            "as_of": at.astimezone(tz).date().isoformat()}
                ad_cursor = ad_end
    return {"mahadasha": None, "antardasha": None, "pratyantardasha": None,
            "as_of": at.astimezone(tz).date().isoformat()}
