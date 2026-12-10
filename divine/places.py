"""Global place search with Google Maps-style autocomplete and local fallback."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

_CACHE: dict[str, list[dict[str, Any]]] = {}

try:
    import importlib.util as _ilu
    from pathlib import Path as _Path
    _bkp = _Path(__file__).with_suffix(".py.backup")
    if _bkp.exists():
        _spec = _ilu.spec_from_file_location("_places_backup", str(_bkp))
        if _spec and _spec.loader:
            _mod = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(_mod)
            _LOCAL_SEARCH = getattr(_mod, "search", None)
        else:
            _LOCAL_SEARCH = None
    else:
        _LOCAL_SEARCH = None
except Exception:
    _LOCAL_SEARCH = None


def _resolve_tz(lat: float, lon: float, country_code: str = "") -> str:
    cc = (country_code or "").upper()
    if cc == "IN":
        return "Asia/Kolkata"
    if cc == "NP":
        return "Asia/Kathmandu"
    if cc == "LK":
        return "Asia/Colombo"
    if cc == "AE":
        return "Asia/Dubai"
    if cc == "GB":
        return "Europe/London"
    try:
        from timezonefinder import TimezoneFinder  # type: ignore
        tz = TimezoneFinder().timezone_at(lng=lon, lat=lat)
        if tz:
            return tz
    except Exception:
        pass
    offset = round(lon / 15.0)
    if offset == 0:
        return "UTC"
    sign = "-" if offset > 0 else "+"
    return f"Etc/GMT{sign}{abs(offset)}"


def _format_photon(feat: dict[str, Any]) -> dict[str, Any] | None:
    props = feat.get("properties") or {}
    geom = feat.get("geometry") or {}
    coords = geom.get("coordinates") or []
    if len(coords) < 2:
        return None
    lon, lat = float(coords[0]), float(coords[1])

    name = (
        props.get("name")
        or props.get("city")
        or props.get("town")
        or props.get("village")
        or props.get("suburb")
        or ""
    )
    if not name:
        return None

    parts = [name]
    for key in ("district", "county", "state", "country"):
        val = props.get(key)
        if val and val not in parts:
            parts.append(val)

    label = ", ".join(parts)
    sub = ", ".join(parts[1:]) if len(parts) > 1 else ""
    cc = props.get("countrycode", "")
    tz = _resolve_tz(lat, lon, cc)
    return {
        "name": label,
        "label": label,
        "title": name,
        "subtitle": sub,
        "city": name,
        "state": props.get("state", ""),
        "country": props.get("country", ""),
        "lat": round(lat, 5),
        "lon": round(lon, 5),
        "tz": tz,
        "timezone": tz,
    }


def _search_photon(q: str, limit: int = 10) -> list[dict[str, Any]]:
    url = (
        "https://photon.komoot.io/api/?"
        + urllib.parse.urlencode({"q": q, "limit": limit, "lang": "en"})
    )
    req = urllib.request.Request(url, headers={"User-Agent": "DivinePlanetAstro/1.0"})
    with urllib.request.urlopen(req, timeout=4) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for feat in data.get("features") or []:
        item = _format_photon(feat)
        if item and item["name"] not in seen:
            seen.add(item["name"])
            results.append(item)
    return results


def _search_nominatim(q: str, limit: int = 8) -> list[dict[str, Any]]:
    url = (
        "https://nominatim.openstreetmap.org/search?"
        + urllib.parse.urlencode({
            "q": q,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": limit,
            "accept-language": "en",
        })
    )
    req = urllib.request.Request(
        url, headers={"User-Agent": "DivinePlanetAstro/1.0 (contact@divineplanet.in)"}
    )
    with urllib.request.urlopen(req, timeout=4) as resp:
        rows = json.loads(resp.read().decode("utf-8"))
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for r in rows or []:
        lat = float(r["lat"])
        lon = float(r["lon"])
        addr = r.get("address") or {}
        cc = addr.get("country_code", "")
        primary = (
            addr.get("city")
            or addr.get("town")
            or addr.get("village")
            or addr.get("suburb")
            or r.get("name", "")
        )
        parts = [p for p in [primary, addr.get("state_district"), addr.get("state"), addr.get("country")] if p]
        dedup_parts: list[str] = []
        for p in parts:
            if p not in dedup_parts:
                dedup_parts.append(p)
        label = ", ".join(dedup_parts) if dedup_parts else r.get("display_name", "")
        if not label or label in seen:
            continue
        seen.add(label)
        tz = _resolve_tz(lat, lon, cc)
        results.append({
            "name": label,
            "label": label,
            "title": dedup_parts[0] if dedup_parts else label,
            "subtitle": ", ".join(dedup_parts[1:]) if len(dedup_parts) > 1 else "",
            "city": primary,
            "state": addr.get("state", ""),
            "country": addr.get("country", ""),
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "tz": tz,
            "timezone": tz,
        })
    return results


def search(q: str) -> list[dict[str, Any]]:
    query = (q or "").strip()
    if len(query) < 2:
        return []

    cache_key = query.lower()
    if cache_key in _CACHE:
        return _CACHE[cache_key]

    results: list[dict[str, Any]] = []
    try:
        results = _search_photon(query, limit=10)
    except Exception:
        results = []

    if not results:
        try:
            results = _search_nominatim(query, limit=8)
        except Exception:
            results = []

    if not results and callable(_LOCAL_SEARCH):
        try:
            results = _LOCAL_SEARCH(query) or []
        except Exception:
            results = []

    if results:
        if len(_CACHE) > 500:
            _CACHE.clear()
        _CACHE[cache_key] = results

    return results