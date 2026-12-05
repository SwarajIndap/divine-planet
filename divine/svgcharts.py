"""North Indian and South Indian chart drawings as standalone SVG strings."""
from __future__ import annotations

from html import escape

from .constants import GRAHA_ABBR, SIGN_SHORT

STYLE = ("<style>.ln{stroke:currentColor;stroke-width:1.4;fill:none;opacity:.75}"
         ".sg{font:600 11px system-ui,sans-serif;fill:currentColor;opacity:.55}"
         ".pl{font:600 13px system-ui,sans-serif;fill:currentColor}"
         ".rt{font:500 10px system-ui,sans-serif;fill:currentColor;opacity:.7}"
         ".as{font:700 11px system-ui,sans-serif;fill:#d97706}</style>")


def _placements(chart: dict, varga: str) -> tuple[int, dict[int, list[str]]]:
    """Return (ascendant sign, {sign: [labels]}) for the given varga."""
    asc = chart["ascendant"]["vargas"][varga]
    by_sign: dict[int, list[str]] = {}
    for p in chart["planets"]:
        s = p["vargas"][varga]
        lbl = GRAHA_ABBR[p["name"]]
        if p["retrograde"] and p["name"] not in ("Rahu", "Ketu"):
            lbl += "℞"
        if varga == "D1":
            lbl += f" {int(p['longitude'] % 30)}°"
        by_sign.setdefault(s, []).append(lbl)
    return asc, by_sign


def _stack(x, y, labels, size=13):
    out = []
    y0 = y - (len(labels) - 1) * size / 2
    for i, l in enumerate(labels):
        out.append(f'<text class="pl" x="{x}" y="{y0 + i * size:.1f}" text-anchor="middle" '
                   f'dominant-baseline="middle">{escape(l)}</text>')
    return "".join(out)


def north_indian(chart: dict, varga: str = "D1", title: str = "") -> str:
    asc, by_sign = _placements(chart, varga)
    lines = ('<rect class="ln" x="2" y="2" width="396" height="396"/>'
             '<line class="ln" x1="2" y1="2" x2="398" y2="398"/><line class="ln" x1="398" y1="2" x2="2" y2="398"/>'
             '<polygon class="ln" points="200,2 398,200 200,398 2,200"/>')
    # Planet label centres and sign-number anchors for houses 1..12 (counter-clockwise from top).
    centres = {1: (200, 105), 2: (100, 45), 3: (45, 100), 4: (105, 200), 5: (45, 300), 6: (100, 355),
               7: (200, 295), 8: (300, 355), 9: (355, 300), 10: (295, 200), 11: (355, 100), 12: (300, 45)}
    nums = {1: (200, 180), 2: (100, 88), 3: (88, 100), 4: (180, 200), 5: (88, 300), 6: (100, 312),
            7: (200, 220), 8: (300, 312), 9: (312, 300), 10: (220, 200), 11: (312, 100), 12: (300, 88)}
    parts = [lines]
    for h in range(1, 13):
        sign = (asc + h - 1) % 12
        nx, ny = nums[h]
        parts.append(f'<text class="sg" x="{nx}" y="{ny}" text-anchor="middle" dominant-baseline="middle">{sign + 1}</text>')
        labels = by_sign.get(sign, [])
        if h == 1:
            labels = ["Asc"] + labels
        cx, cy = centres[h]
        parts.append(_stack(cx, cy, labels, 12 if h in (2, 3, 5, 6, 8, 9, 11, 12) else 13))
    t = f'<title>{escape(title or "North Indian chart " + varga)}</title>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" class="chart-svg">'
            f'{t}{STYLE}{"".join(parts)}</svg>')


def south_indian(chart: dict, varga: str = "D1", title: str = "") -> str:
    asc, by_sign = _placements(chart, varga)
    cell = 100
    pos = {11: (0, 0), 0: (1, 0), 1: (2, 0), 2: (3, 0), 3: (3, 1), 4: (3, 2),
           5: (3, 3), 6: (2, 3), 7: (1, 3), 8: (0, 3), 9: (0, 2), 10: (0, 1)}
    parts = ['<rect class="ln" x="2" y="2" width="396" height="396"/>']
    for s, (c, r) in pos.items():
        x, y = c * cell, r * cell
        parts.append(f'<rect class="ln" x="{x + 2}" y="{y + 2}" width="{cell - 4 if c in (0, 3) else cell}" '
                     f'height="{cell - 4 if r in (0, 3) else cell}" style="opacity:.35"/>')
        parts.append(f'<text class="sg" x="{x + 8}" y="{y + 16}">{SIGN_SHORT[s]}</text>')
        labels = by_sign.get(s, [])
        if s == asc:
            parts.append(f'<line class="ln" x1="{x + 2}" y1="{y + 30}" x2="{x + 30}" y2="{y + 2}" style="stroke:#d97706;opacity:1"/>')
            parts.append(f'<text class="as" x="{x + cell - 8}" y="{y + 16}" text-anchor="end">Asc</text>')
        parts.append(_stack(x + cell / 2, y + cell / 2 + 8, labels, 13))
    parts.append(f'<text class="sg" x="200" y="190" text-anchor="middle" style="font-size:14px">{escape(varga)}</text>')
    parts.append('<text class="rt" x="200" y="212" text-anchor="middle">South Indian</text>')
    t = f'<title>{escape(title or "South Indian chart " + varga)}</title>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" class="chart-svg">'
            f'{t}{STYLE}{"".join(parts)}</svg>')
