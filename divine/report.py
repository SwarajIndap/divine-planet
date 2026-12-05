"""Printable horoscope report (use the browser's Print → Save as PDF)."""
from __future__ import annotations

from html import escape as e

from . import svgcharts
from .service import full_chart


def _rows(items, cols):
    return "".join("<tr>" + "".join(f"<td>{e(str(i.get(c, '')))}</td>" for c in cols) + "</tr>" for i in items)


def render(data: dict) -> str:
    f = full_chart(data)
    ch = f["chart"]
    inp = ch["input"]
    who = e(inp.get("name") or "Horoscope")
    planets = "".join(
        f"<tr><td>{p['name']}</td><td>{e(p['sign'])}</td><td>{p['degree_in_sign']}</td><td>{p['house']}</td>"
        f"<td>{p['nakshatra']} {p['pada']}</td><td>{p['dignity']}</td>"
        f"<td>{'R' if p['retrograde'] and p['name'] not in ('Rahu','Ketu') else ''}{' C' if p['combust'] else ''}</td></tr>"
        for p in ch["planets"])
    md = "".join(f"<tr><td>{m['lord']}</td><td>{m['start']}</td><td>{m['end']}</td></tr>"
                 for m in ch["dasha"]["mahadashas"])
    readings = f["readings"]
    pl = "".join(f"<li><b>{e(x['planet'])} — {e(x['verdict'])}.</b> {e(x['text'])} <i>Basis: {e(x['basis'])}.</i></li>"
                 for x in readings["planets"])
    areas = "".join(
        f"<h4>{e(a['area'])}: {e(a['natal_promise'])}</h4><ul>"
        + "".join(f"<li>{e(x)}</li>" for x in a["factors"] + a["timing_now"]) + "</ul>" for a in f["life_areas"])
    yogas = "".join(f"<li><b>{e(y['name'])}</b>: {e(y['rule'])} {e(y['effect'])} <i>({e(y['source'])})</i></li>"
                    for y in ch["yogas"]) or "<li>None of the checked yogas are formed.</li>"
    doshas = "".join(f"<li><b>{e(d['name'])}: {e(d['severity'])}</b>. {e(d['detail'])}</li>" for d in ch["doshas"])
    ss = "".join(f"<li>{s['start']} to {s['end']}{' (current)' if s['current'] else ''}</li>" for s in f["sade_sati"])
    cur = f["current_dasha"]
    dr = "".join(f"<li><b>{e(x['level'])} {e(x['lord'])} — {e(x['verdict'])}.</b> {e(x['text'])} "
                 f"<i>Basis: {e(x['basis'])}</i></li>" for x in f["dasha_readings"])
    pan = ch["panchang"]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{who} — Divine Planet report</title>
<style>
body{{font:14px/1.5 Georgia,serif;color:#1f2937;max-width:900px;margin:24px auto;padding:0 16px;background:#fff}}
h1{{color:#b45309;margin-bottom:0}} h2{{border-bottom:2px solid #f59e0b;padding-bottom:4px;margin-top:28px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} td,th{{border:1px solid #e5e7eb;padding:4px 6px;text-align:left}}
th{{background:#fef3c7}} .charts{{display:flex;gap:16px;flex-wrap:wrap}} .charts>div{{flex:1;min-width:260px;text-align:center}}
svg{{width:100%;max-width:340px;color:#1f2937}} .muted{{color:#6b7280;font-size:12px}}
.print{{background:#d97706;color:#fff;border:0;padding:8px 16px;border-radius:6px;cursor:pointer;font-size:14px}}
@media print{{.print{{display:none}} h2{{break-after:avoid}} .charts{{break-inside:avoid}}}}
</style></head><body>
<button class="print" onclick="window.print()">Print / Save as PDF</button>
<h1>{who}</h1>
<p>{e(inp['local_datetime'].replace('T', ' '))} ({e(inp['timezone'])}) · {e(inp.get('place') or '')}
 {inp['latitude']:.4f}, {inp['longitude']:.4f}<br><span class="muted">{e(ch['settings']['ayanamsa_name'])} ayanamsa
 {ch['ayanamsa_degrees']:.4f}° · {e(ch['settings']['node'])} node · {e(ch['engine'])} · {e(ch['ephemeris_source'])}</span></p>
<h2>Birth charts</h2><div class="charts">
<div><b>Rashi (D1)</b>{f['svg']['north']}</div><div><b>Navamsa (D9)</b>{svgcharts.north_indian(ch, 'D9')}</div>
<div><b>Dasamsa (D10)</b>{svgcharts.north_indian(ch, 'D10')}</div><div><b>Rashi, South Indian</b>{f['svg']['south']}</div></div>
<h2>Planetary positions</h2>
<table><tr><th>Planet</th><th>Sign</th><th>Degree</th><th>House</th><th>Nakshatra</th><th>Dignity</th><th>R/C</th></tr>
<tr><td>Ascendant</td><td>{e(ch['ascendant']['sign'])}</td><td>{ch['ascendant']['degree_in_sign']}</td><td>1</td>
<td>{ch['ascendant']['nakshatra']} {ch['ascendant']['pada']}</td><td></td><td></td></tr>{planets}</table>
<h2>Birth Panchang</h2><p>{pan['tithi']} · {pan['nakshatra']} · {pan['yoga']} yoga · {pan['karana']} karana · {pan['vara']}</p>
<h2>Core reading</h2>
<p><b>{e(readings['ascendant']['title'])}.</b> {e(readings['ascendant']['text'])}</p>
<p><b>{e(readings['moon']['title'])}.</b> {e(readings['moon']['text'])}</p>
<p><b>{e(readings['lagna_lord']['title'])}.</b> {e(readings['lagna_lord']['text'])}</p>
<h3>Planets in houses</h3><ul>{pl}</ul>
<h2>Life areas</h2>{areas}
<h2>Yogas</h2><ul>{yogas}</ul>
<h2>Doshas</h2><ul>{doshas}</ul>
<h2>Vimshottari Dasha</h2>
<p>Running now: <b>{cur.get('mahadasha')}</b> Mahadasha ({cur.get('mahadasha_start')} → {cur.get('mahadasha_end')}),
<b>{cur.get('antardasha')}</b> Antardasha (to {cur.get('antardasha_end')}),
<b>{cur.get('pratyantardasha')}</b> Pratyantardasha (to {cur.get('pratyantardasha_end')}).</p><ul>{dr}</ul>
<table><tr><th>Mahadasha</th><th>From</th><th>To</th></tr>{md}</table>
<h2>Sade Sati periods</h2><ul>{ss or '<li>None in range.</li>'}</ul>
<p>Current Saturn status: {e(f['transits']['saturn_status'])}</p>
<p class="muted">{e(f['disclaimer'])} Generated {e(f['generated_utc'][:16].replace('T', ' '))} UTC by Divine Planet.</p>
</body></html>"""
