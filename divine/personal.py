"""Person-specific almanac and KP tables. All calculations use UTC instants."""
from datetime import date, datetime, timedelta
from functools import lru_cache
from html import escape
import swisseph as swe
from . import constants as C, engine as E, transits, dasha, panchang, matching

# Ghatak Chakra, rashi order, extended month/yoga/karana convention:
# https://kaalakshi.ai/jyotish/ghatak-chakra
GHAT = [
("Kartik",1,6,9,0,"Bava",1,0),("Margashirsha",5,5,12,6,"Shakuni",4,5),
("Ashadha",2,0,14,18,"Chatushpada",3,10),("Pausha",2,2,16,12,"Naga",1,4),
("Jyeshtha",3,5,18,7,"Bava",1,9),("Bhadrapada",5,5,21,22,"Kaulava",1,2),
("Magha",4,3,23,23,"Taitila",4,8),("Ashwin",1,4,26,16,"Gara",1,1),
("Shravana",3,4,1,14,"Taitila",1,11),("Vaishakha",4,1,3,26,"Shakuni",4,4),
("Chaitra",3,3,5,9,"Kimstughna",3,8),("Phalguna",5,4,8,14,"Chatushpada",4,10)]
PHASE={12:"Sade Sati · rising",1:"Sade Sati · peak",2:"Sade Sati · setting",
       4:"Small Panoti · fourth",8:"Small Panoti · eighth"}

def hierarchy(lon):
    units = round((lon % 360)*3600,6) % 1296000
    star, offset = divmod(units,48000)
    seq = C.DASHA_ORDER
    i = int(star)%9
    result = [C.SIGN_LORDS[int(units//108000)],seq[i]]
    size = 48000
    for _ in range(2):
        for j in range(9):
            k=(i+j)%9
            width=size*C.DASHA_YEARS[seq[k]]/120
            if offset < width or j==8:
                result.append(seq[k])
                i,size=k,width
                break
            offset-=width
    return result

def kp(data):
    c=E.calculate_chart(dict(data,ayanamsa="krishnamurti",house_system="P"))
    cusps=c["bhava_cusps"]
    with E.LOCK:
        E.set_ayanamsa("krishnamurti")
        for name,body in zip(("Uranus","Neptune","Pluto"),(swe.URANUS,swe.NEPTUNE,swe.PLUTO)):
            x=E.body_position(c["julian_day_ut"],body)[0]
            h=next(i+1 for i,a in enumerate(cusps)
                   if (x-a["longitude"])%360 < (cusps[(i+1)%12]["longitude"]-a["longitude"])%360)
            c["planets"].append(dict(name=name,longitude=x,bhava=h))
    planets={p["name"]:p for p in c["planets"]}
    rulers=[hierarchy(a["longitude"])[0] for a in cusps]
    def owner(n):
        if n in ("Rahu","Ketu"):
            return C.SIGN_LORDS[E.sign_of(planets[n]["longitude"])]
        return n
    def detail(n):
        owned=[str(i+1) for i,r in enumerate(rulers) if r==owner(n)]
        return f'{n} · {planets[n]["bhava"]} / {",".join(owned) or "–"}'
    def row(n,p):
        x=p["longitude"]
        return [n,C.SIGN_SHORT[E.sign_of(x)]+" "+E.dms(x%30),*[detail(k) for k in hierarchy(x)]]
    houses=[row(i+1,p) for i,p in enumerate(cusps)]
    rows=[row(n+" · "+str(p["bhava"]),p) for n,p in planets.items()]
    links=[]
    for i,r in enumerate(rulers,1):
        occ=[n for n,p in planets.items() if p["bhava"]==i]
        def stars(names):
            return [n for n,p in planets.items() if hierarchy(p["longitude"])[1] in names]
        links.append(list(dict.fromkeys(stars(occ)+occ+stars([r])+[r])))
    return houses,rows,links,rulers

def windows(jd,ay):
    @lru_cache(None)
    def values(t):
        with E.LOCK:
            E.set_ayanamsa(ay)
            m=E.body_position(t,swe.MOON)[0]
            s=E.body_position(t,swe.SUN)[0]
        return (int(m//30),int((m-s)%360/12),int(m/C.NAK_SPAN),
                int((m+s)%360/C.NAK_SPAN),int((m-s)%360/6))
    def edge(t,i,d):
        v=values(t)[i]
        a=t
        for _ in range(36):
            b=a+d/8
            if values(b)[i]!=v:
                for _ in range(23):
                    mid=(a+b)/2
                    if values(mid)[i]==v: a=mid
                    else: b=mid
                return max(a,b)
            a=b
        raise ValueError("Panchang boundary unavailable.")
    labels=[C.SIGNS,C.TITHIS,C.NAKSHATRAS,C.YOGAS,
            [C.FIXED_KARANAS.get(k,C.MOVING_KARANAS[(k-1)%7]) for k in range(60)]]
    for i,n in enumerate(("Rashi","Tithi","Nakshatra","Yoga","Karana")):
        a,b=edge(jd,i,-1),edge(jd,i,1)
        for flag,x,y,t in [(-1,edge(a-.00001,i,-1),a,a-.00001),(0,a,b,jd),
                           (1,b,edge(b+.00001,i,1),b+.00001)]:
            yield n,labels[i][values(t)[i]],x,y,flag

@lru_cache(24)
def saturn(start,ay,moon):
    end=start+120*C.YEAR_DAYS
    with E.LOCK:
        E.set_ayanamsa(ay)
        sign=E.sign_of(E.body_position(start,swe.SATURN)[0])
    rows=[]
    for t,new,_ in transits._sign_series("Saturn",start,end,ay,2)+[(end,None,None)]:
        h=(sign-moon)%12+1
        if h in PHASE: rows.append((PHASE[h],start,t))
        start,sign=t,new
    return rows

def table(headers,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+escape(x)+'</th>' for x in headers.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr'+(' class="hit"' if flag else '')+'>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row,flag in rows)+'</tbody></table></div>'


def nirdesh(c,lang="en"):

    names=C.GRAHAS[:9]

    short=dict(zip(
        names,
        (
          "Su Mo Ma Me Ju Ve Sa Ra Ke"
          if lang=="en"
          else "रवि चंद्र मं बुध गुरु शुक्र शनि राहु केतु"
        ).split()
    ))

    P={
        p["name"]:p
        for p in c["planets"]
        if p["name"] in names
    }

    H=[
        hierarchy(b["longitude"])
        for b in c["bhava_cusps"]
    ]

    K={
        n:hierarchy(p["longitude"])
        for n,p in P.items()
    }

    def houses(n):

        owner=(
          K[n][0]
          if n in ("Rahu","Ketu")
          else n
        )

        occupied={P[n]["bhava"]}

        owned={
            i+1
            for i,v in enumerate(H)
            if v[0]==owner
        }

        return occupied|owned

    links=[]

    for i in range(1,13):

        linked=[]

        for n in names:

            star=K[n][1]

            relevant=houses(n)|houses(star)

            if i in relevant:
                linked.append(n)

        links.append(linked)

    xy=[(440,220),(220,80),(86,220),(220,440),(86,660),(220,800),
        (440,660),(660,800),(794,660),(660,440),(794,220),(660,80)]

    signs=("Ari Tau Gem Can Leo Vir Lib Sco Sag Cap Aqu Pis"
           if lang=="en"
           else "मेष वृष मिथु कर्क सिंह कन्या तूळ वृश्चि धनु मकर कुंभ मीन").split()

    if lang=="hi":
        signs[6]="तुला"

    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 928" role="img" aria-label="KP" style="display:block;width:100%;min-width:600px;margin:auto"><rect width="880" height="928" rx="12" fill="#101329"/><path d="M440 6L874 440L440 874L6 440Z" fill="#191d39"/><path d="M6 6H874V874H6Z M6 6L874 874M874 6L6 874M440 6L874 440L440 874L6 440Z" fill="none" stroke="#c7a46b" stroke-width="1.5"/>']

    def label(x,y,t,size,color):
        out.append(f'<text x="{x}" y="{y+6}" text-anchor="middle" style="font:600 {size}px system-ui;fill:{color}">{t}</text>')

    for i,(x,y) in enumerate(xy):

        sign=signs[int(c["bhava_cusps"][i]["longitude"]//30)%12]

        group=links[i]

        top=y-13*((len(group)+1)//2)-2
        top=max(30,min(top,818-26*((len(group)-1)//2)))

        house="H" if lang=="en" else "भाव "

        label(
            x-26,top,
            f"{house}{i+1} · {sign}",
            17 if lang=="en" else 15,
            "#ffda91"
        )

        out.append(f'<ellipse cx="{x+43}" cy="{top}" rx="23" ry="15" fill="#282338" stroke="#dbb87b" stroke-width="1.5"/>')

        label(x+43,top,short[H[i][2]],16,"#ffdb96")

        for j,n in enumerate(group):

            dx=0 if j==len(group)-1 and j%2==0 else (
                34 if j%2 else -34
            )

            label(
                x+dx,
                top+33+26*(j//2),
                f'{short[n]} {int(P[n]["longitude"]%30)}°',
                17,
                "#f5f5ff"
            )

    key={
        "en":"H = House   ·   Sign at cusp   ·   Circled planet = Cusp sub-lord",
        "mr":"भाव क्रमांक   ·   भावारंभाची रास   ·   वर्तुळातील ग्रह = भावाचा उपस्वामी",
        "hi":"भाव संख्या   ·   भावारंभ की राशि   ·   घेरे में ग्रह = भाव का उपस्वामी"
    }

    label(440,900,key.get(lang,key["en"]),17,"#e5c890")

    return "".join(out)+"</svg>",links


STYLE="""<style>
body{color:#24314a;background:#fffcf5;font:15px/1.5 system-ui;margin:0 auto;padding:3%;max-width:1050px}
h1,h2{font-family:Georgia,serif;line-height:1.25;color:#542540}h2{margin-top:1.6em;border-top:1px solid #d9c8a9;padding-top:14px}
small{color:#715638}article{border-left:4px solid #bd843a;background:#f8edd8;padding:12px 18px;margin:16px 0}
.scroll{overflow:auto;margin:12px 0}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:8px;border-bottom:1px solid #e5dac8;white-space:nowrap}
th{background:#39263d;color:white}tr.hit{background:#ffe5aa;font-weight:bold}
svg{display:block;width:100%;min-width:540px;max-width:790px;margin:auto}
@media print{body{font-size:10pt;padding:0}.scroll{overflow:visible}td,th{font-size:8pt;padding:4px;white-space:normal}tr,svg,article{break-inside:avoid}h2,h3{break-after:avoid}*{print-color-adjust:exact}svg{min-width:0}}
</style>"""

ACTIONS=["Set one personal priority and leave room to adjust it.",
"Review a shared expense or talk through a family plan.",
"Follow up on a message or practise a skill.",
"Set aside time for a home project or a family conversation.",
"Return to a creative project or revise something you are learning.",
"Break a recurring task into manageable steps.",
"Clarify expectations with a partner before committing.",
"Revisit a shared responsibility and check what has changed.",
"Explore a course or seek a mentor’s perspective.",
"Prepare a work sample or ask for feedback on a career goal.",
"Reach out to a friend or collaborator about a common goal.",
"Protect time for rest and review upcoming expenses."]

def report(data):
    c=E.calculate_chart(data)
    inp=c["input"]
    tz=E.zone(inp["timezone"])
    birth=datetime.fromisoformat(inp["utc"])
    if not isinstance(data.get("reading_date"),str):
        raise ValueError("Choose a reading date.")
    day=date.fromisoformat(data["reading_date"])
    at=E.local_to_utc(day.isoformat()+"T12:00",inp["timezone"])
    if day==birth.astimezone(tz).date(): at=max(at,birth)
    if not birth<=at<birth+timedelta(days=120*C.YEAR_DAYS):
        raise ValueError("Choose a date from birth to just before age 120.")
    def fmt(t):
        return t.astimezone(tz).strftime("%d %b %Y %H:%M:%S")
    def stamp(t): return fmt(E.jd_to_utc(t))
    def interval(p):
        a,b=[datetime.fromisoformat(p[k+"_utc"]) for k in ("start","end")]
        return [p["lord"],fmt(a),fmt(b)],a<=at<b
    ds=c["dasha"]
    cur=dasha.current_periods(ds,inp["timezone"],at)
    tr=transits.gochara(c,at)
    m=c["moon"]
    r,n=m["sign_index"],m["nakshatra_index"]
    ay=c["settings"]["ayanamsa"]
    pc=c["panchang"]
    parts=[STYLE,'<small>DIVINE PLANET &nbsp; / &nbsp; वैयक्तिक कुंडली</small>',
           '<h1>'+escape(inp["name"] or "Personal Kundli")+'</h1>',
           escape(" · ".join([fmt(birth),inp["timezone"],inp["place"],str(inp["latitude"]),str(inp["longitude"])])),
           '<p>'+escape(f'{c["settings"]["ayanamsa_name"]} · {c["settings"]["node"]} node · {c["ephemeris_source"]}')+'</p>',
           f'<b>Lagna</b> {c["ascendant"]["sign"]} · <b>Moon</b> {m["sign"]} · {m["nakshatra"]} {m["pada"]}',
           f'<article><b>Reading for {fmt(at)} · local birth time zone</b><h3>{cur["mahadasha"]} → {cur["antardasha"]} → {cur["pratyantardasha"]}</h3>']
    for level in ("mahadasha","antardasha"):
        lord=cur[level]
        h=E.planet(c,lord)["house"]
        parts.append(f'<p>{lord} {level} falls in natal whole-sign house {h}. {ACTIONS[h-1]}</p>')
    for g in tr["planets"]:
        if g["name"] in ("Moon","Jupiter","Saturn"):
            h=g["house_from_moon"]
            tone={"Favourable":"may bring an opening","Unfavourable":"may require patience"}.get(g["status"],"may bring an opening with delays")
            parts.append(f'<p><b>{g["name"]}</b> in {g["sign"]}, house {h} from your Moon, {tone}. {ACTIONS[h-1]}</p>')
    parts+=['<small>Traditional astrological interpretation for reflection. Events are not guaranteed. Gold marks the active interval.</small></article>',
            '<h2>01 &nbsp; जन्म पंचांग · Birth Panchang</h2>',
            table("Factor|Value|Starts locally|Ends locally", [([k,v,stamp(x),stamp(y)],flag==0) for k,v,x,y,flag in windows(c["julian_day_ut"],ay)]),
            '<h3>अवकहडा चक्र · Avakhada</h3>']
    av=[pc["vara"],pc["yoga"],pc["karana"],C.VARNA_NAMES[C.VARNA_BY_SIGN[r]],
        C.VASHYA_NAMES[matching.vashya_class(m)],["Fire","Earth","Air","Water"][r%4],
        C.YONI[n],C.GANA[n],C.NADI[n]]
    parts.append(table("Factor|Birth value",[(pair,False) for pair in zip("Vara Yoga Karana Varna Vashya Tattva Yoni Gana Nadi".split(),av)]))
    month,t,w,star,y,k,pr,moon=GHAT[r]
    parts+=['<h3>घात चक्र · Ghat Chakra</h3><small>Traditional reference by natal Moon sign. Conventions vary.</small>',
            table("Month|Tithis|Day|Star|Yoga|Karana|Prahar|Moon", [([month,f"{t}, {t+5}, {t+10}",C.WEEKDAYS[w],C.NAKSHATRAS[star],C.YOGAS[y],k,pr,C.SIGNS[moon]],False)]),
            ]
    if ay=="krishnamurti" or not data.get("ayanamsa"):
        parts+=[
                '<h2>02 &nbsp; के.पी. निर्देशक कुंडली · KP significators</h2>',
                '<p>Krishnamurti ayanamsa · Placidus cusps. Gold circles mark cusp sub-lords. Repeated planets indicate house links.</p>']
        try:
            houses,rows,links,rulers=kp(data)
            model=E.calculate_chart(dict(data,ayanamsa="krishnamurti",house_system="P"))
            drawing,links=nirdesh(model,data.get("language","en"))
            parts+=['<div class="scroll">'+drawing+'</div>',
                    '<small>'+escape(" · ".join(C.GRAHA_ABBR.get(p,p[:2])+" "+p for p in C.GRAHAS+["Uranus","Neptune","Pluto"]))+'</small>',
                    table("House|Sign lord|Significators", [([i+1,rulers[i],", ".join(a)],False) for i,a in enumerate(links)]),
                    '<h3>भाव संधी · Cusp lords</h3><p>Each lord is followed by its occupied house / ruled houses. Nodes use their sign lord for rulership.</p>',
                    table("Cusp|Position|Sign lord|Star lord|Sub lord|Sub-sub lord",[(x,False) for x in houses]),
                    '<h3>ग्रह · Planetary lords</h3>',
                    table("Planet · house|Position|Sign lord|Star lord|Sub lord|Sub-sub lord",[(x,False) for x in rows])]
        except swe.Error:
            parts.append("Placidus calculation unavailable at this location.")
        else:
            active=[cur[k] for k in ("mahadasha","antardasha","pratyantardasha")]
            overlaps=[(i,[n for n in active if n in group]) for i,group in enumerate(links,1)]
            shared=[(h,list(dict.fromkeys(names))) for h,names in overlaps if len(set(names))>=2]
            parts.append('<h3>KP themes for '+day.isoformat()+'</h3><p>Using the active Vimshottari lords from your main chart, these KP houses connect to at least two distinct lords. This is a simple overlap rule for reflection.</p>')
            if not shared:
                parts.append("No shared house under this rule.")
            for h,names in shared:
                parts.append(f'<p><b>House {h} · {", ".join(names)}</b> — {ACTIONS[h-1]}</p>')
    else:
        parts.append('<h2>02 · D1 / D9 · '+escape(c["settings"]["ayanamsa_name"])+'</h2>')
        parts.append(table("Planet|Sign|Degree|House|Nakshatra|D9", [([p["name"],p["sign"],p["degree_in_sign"],p["house"],p["nakshatra"]+" "+str(p["pada"]),C.SIGNS[p["vargas"]["D9"]]],False) for p in c["planets"]]))
    parts+=['<h2>03 &nbsp; साडेसाती व लहान पनोती · Saturn</h2>',escape(tr["saturn_status"]),
            '<p>From birth through 120 years. Repeated phases reflect sign re-entry during retrograde motion.</p>',
            table("Phase|From|Until",[([s,stamp(a),stamp(b)],a<=E.julian_day(at)<b) for s,a,b in saturn(c["julian_day_ut"],ay,r)]),
            '<h2>04 &nbsp; विंशोत्तरी महादशा · Vimshottari</h2>',
            f'<p>Birth balance · {ds["birth_nakshatra_lord"]} {ds["balance_years_at_birth"]:.5f} years. A year is 365.25 days. End times belong to the next period.</p>',
            table("Mahadasha|From|Until",[interval(p) for p in ds["mahadashas"]]),
            '<h3>प्रत्यंतरदशा · Within the selected Antardasha</h3>',
            table("Lord|From|Until",[interval(p) for p in cur["pratyantardashas"]])]
    for md in ds["mahadashas"]:
        parts.append('<h3>'+md["lord"]+' · '+md["start"]+' — '+md["end"]+'</h3>')
        parts.append(table("Antardasha|From|Until",[interval(p) for p in md["antardashas"]]))
    return {"html":"".join(parts)}

