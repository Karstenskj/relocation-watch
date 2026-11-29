"""Fletter fundene til nytårsturen til nytaar.json og noter i Markdown.

Brug:
  python3 scripts/build_nytaar.py <dk>/resultat.json <norden>/resultat.json ... \
      [--out nytaar.json] [--md noter/2026-11-nytaar-research.md]

Hver fil har nøglerne muligheder, droppet og unge_siger. Mappens navn (dk, norden, tyskland,
oest, saer, ekstra, rt-syd, rt-dkde) bliver til området. Felterne normaliseres, besparelsen regnes ud, hvor både
normalpris og pris findes, dubletter fjernes, og kilder og tidspunkter bevares. Sætninger med
interne ord eller navne fjernes, og kun links med http eller https beholdes.
Kun standardbiblioteket. Rører ikke data.json.
"""
import argparse, json, pathlib, re, sys
from datetime import datetime, timezone


def overslag_pp(tekst):
    """Første 'x kr. pr. person' i et regnestykke, som Codex og agenterne skrev. Kun et overslag, aldrig en datopris."""
    t = tekst or ""
    if re.search(r"overnatning ukendt", t, re.I):
        return None
    m = re.search(r"([\d.,]+)\s*(?:DKK|kr\.?)\s*pr\. person", t)
    if not m:
        return None
    x = m[1].rstrip(".,")
    if "," in x:
        x = x.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", x):
        x = x.replace(".", "")
    try:
        v = float(x)
    except ValueError:
        return None
    return int(round(v)) if 100 <= v <= 20000 else None

OMRAADE = {"dk": "Danmark", "norden": "Norden", "tyskland": "Tyskland", "oest": "Østeuropa", "saer": "Særlige ture", "ekstra": "Ekstra fund",
           "rt-syd": "Roadtrip Sverige og Norge", "rt-dkde": "Roadtrip Danmark og Tyskland", "rt2": "Roadtrip, flere forslag"}
TYPER = ("roadtrip", "hytte", "by", "natur", "krydstogt", "retreat", "sommerhus")
TILBUD_PCT = 30   # så meget under normalprisen tæller som et tilbud langt under normalpris
MAAL_PP = 2000    # målet pr. person for hele turen

# Sætninger med disse ord kommer ikke med. Siden er offentlig.
FORBUDT = re.compile(
    r"agent|brief|\bjson\b|\.(?:json|py|md|sh)\b|karsten|frederik|helena|claude|applescript|stifter|softwarefirma"
    r"|\b\d{1,3}[ -]?år(?:ig(?:e|t)?)?\b|\b(?:ung|ungdom)\s+\d{1,2}\b"
    r"|\bhjaelp|\bfork(?:_|\b)|\bdel [1-5]\b|\b[a-zæøå]+_[a-zæøå0-9_]+\b|\bhovedopgave|\bnz maskintid",
    re.I)
SAETNING = re.compile(r'(?<=[.!?])\s+(?=[A-ZÆØÅÄÖÜ"(])')
TS = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?")
ZONER = {"NZDT": "+13:00", "NZST": "+12:00", "CEST": "+02:00", "CET": "+01:00", "DANSK TID": "+01:00"}
MDR = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "maj": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dec": 12}
FRIST_ORD = re.compile(r"udløb\w*|book(?:es)? senest|bestil(?:les)? senest|købes senest|frist|gælder til|gyldig til|kampagnen slutter|tilbuddet slutter"
                       r"|(?:rabat|tilbud|kampagne|black \w+|udsalg)[^.]*\btil og med\b", re.I)
USIKKER = re.compile(r"uvist|ikke bekræftet|ikke set|kan ikke ses|tjek selv", re.I)
PLADS = re.compile(r"ledig|plads|kahyt|værelse|koden|udsolgt|seng", re.I)
HASTER = re.compile(r"\b(\d+|få|sidste)\s+(?:\w+\s+)?(værelse|værelser|plads|pladser|seng|senge|kahyt\w*|billet\w*)\s+tilbage|\bkun \d+ tilbage|næsten udsolgt", re.I)
HUSK = [
    ("Frister og tilbud der udløber", FRIST_ORD),
    ("Lukket mellem jul og nytår", re.compile(r"lukket|julelukning|juleåbning|ikke åbent|closed", re.I)),
    ("Fyrværkeri", re.compile(r"fyrværkeri\w*.*\b(forbud\w*|forbudt|må ikke|regler|tilladt|bøde\w*|zone\w*|kun fra|kun mellem|kun sælges|sælges kun|må kun)|\b(forbud\w*|forbudt|må ikke|regler|tilladt|bøde\w*)\b.*fyrværkeri", re.I)),
    ("Medlemskab", re.compile(r"medlem\w*|membership|hi-kort|hostelling international", re.I)),
    ("Spærredage og betingelser", re.compile(r"spærre\w*|blackout|ikke gyldig|gælder ikke|undtaget|mindst \d+ nætter|minimum \d+ nætter|minimumsophold|ikke-refunderbar|depositum", re.I)),
]


def rens(s):
    """Tekst klar til siden. Tankestreger væk, sætninger med interne ord væk."""
    if s is None or isinstance(s, (dict, list)):
        return None
    s = re.sub(r"\s+", " ", str(s)).strip()
    s = re.sub(r"\s+[–—]\s+", ", ", s)
    s = re.sub(r"(?<=\d)\s*[–—]\s*(?=\d)", "-", s).replace("—", "-").replace("–", "-")
    s = re.sub(r"(\w):s\b", r"\1's", s)
    s = re.sub(r"https?://[^\s]+|\b\d{1,2}:\d{2}\b|:", lambda m: ", " if m.group() == ":" else m.group(), s)
    if FORBUDT.search(s):
        s = " ".join(p for p in SAETNING.split(s) if not FORBUDT.search(p))
    return re.sub(r"\s+", " ", s).strip() or None


def url(v):
    if not isinstance(v, str):
        return None
    v = v.strip().replace(" ", "%20")
    return v if re.match(r"https?://[^\s\"'<>]+$", v, re.I) and not re.search(r"karsten|frederik|helena", v, re.I) else None


def tal(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"\d[\d . ]*(?:,\d+)?", str(v))
    if not m:
        return None
    t = m.group(0).replace(" ", "").replace(" ", "").rstrip(".")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def heltal(v):
    n = tal(v)
    return None if n is None else int(round(n))


def tid(v):
    """ISO-tid med tidszone, eller None, hvis teksten ikke har en tydelig tid med zone."""
    s = str(v or "")
    m = TS.search(s)
    if not m:
        return None
    off = m.group(5)
    if not off:
        z = re.match(r"\s*\(?\s*(NZDT|NZST|CEST|CET|dansk tid)\b", s[m.end():], re.I)
        if not z:
            return None
        off = ZONER[z.group(1).upper()]
    off = "+00:00" if off == "Z" else off
    if ":" not in off:
        off = off[:3] + ":" + off[3:]
    if int(off[1:3]) > 14 or off[-2:] not in ("00", "30", "45"):   # fx et tidsrum som 15:46-15:47
        return None
    try:
        return datetime.fromisoformat(f"{m.group(1)}T{int(m.group(2)):02d}:{m.group(3)}:{m.group(4) or '00'}{off}").isoformat()
    except ValueError:
        return None


def dato(v):
    s = str(v or "")
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    m = re.search(r"\b(\d{1,2})\.\s*(\d{1,2})\.\s*(20\d\d)\b", s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m = re.search(r"\b(\d{1,2})\.\s*(jan|feb|mar|apr|maj|jun|jul|aug|sep|okt|nov|dec)[a-z]*\.?\s*(20\d\d)?", s, re.I)
    if m:
        mdr = MDR[m.group(2).lower()]
        return f"{m.group(3) or (2027 if mdr < 6 else 2026)}-{mdr:02d}-{int(m.group(1)):02d}"
    return None


def kr(n):
    return "ukendt" if n is None else f"{n:,.0f}".replace(",", ".")


def lst(v):
    if isinstance(v, list):
        return v
    return [] if v in (None, "") else [v]


def tekster(v):
    return [t for t in (rens(x) for x in lst(v)) if t]


def score10(v):
    n = tal(v)
    return None if n is None or not -float("inf") < n < float("inf") else max(1, min(10, int(round(n))))


def positivt(v):
    n = tal(v)
    return n if n is not None and 0 <= n < float("inf") else None


def biltal(m):
    if not isinstance(m, dict):
        return None
    felter = ("km_i_alt", "braendstof_dkk", "broer_faerger_dkk", "parkering_dkk")
    b = {k: positivt(m.get(k)) for k in felter}
    # Budgetter og bompenge må ikke forsvinde eller blive til bekræftede priser.
    for k in ("broer_faerger_budget_dkk", "norske_bompenge_dkk"):
        if k in m:
            b[k] = positivt(m[k])
    b["note"] = rens(m.get("note"))
    udgifter = [b[k] for k in felter[1:]] + ([b["norske_bompenge_dkk"]] if "norske_bompenge_dkk" in b else [])
    b["i_alt_dkk"] = round(sum(udgifter), 2) if all(x is not None for x in udgifter) else None
    b["pr_person_dkk"] = round(b["i_alt_dkk"] / 2, 2) if b["i_alt_dkk"] is not None else None
    return b


def kilde(obj):
    """Tekst og kilde fra et felt som {"tekst": ..., "kilde": ...} eller en ren tekst."""
    if isinstance(obj, dict):
        k = obj.get("kilde") or obj.get("url")
        return {"tekst": rens(obj.get("tekst")), "kilde": url(k), "kilde_tekst": None if url(k) else rens(k)}
    return {"tekst": rens(obj), "kilde": None, "kilde_tekst": None}


def alle_links(v, ud):
    if isinstance(v, dict):
        for x in v.values():
            alle_links(x, ud)
    elif isinstance(v, list):
        for x in v:
            alle_links(x, ud)
    elif isinstance(v, str):
        for m in re.findall(r"https?://[^\s\"'<>),;]+", v):
            u = url(m.rstrip("."))
            if u and u not in ud:
                ud.append(u)
    return ud


def unik(items, key):
    set_, ud = set(), []
    for x in items:
        k = key(x)
        if k in set_:
            continue
        set_.add(k)
        ud.append(x)
    return ud


def sted(d, by):
    return {"navn": rens(d.get("navn")), "url": url(d.get("url")), "aabent": rens(d.get("aabent_29_31_dec") or d.get("aabent")),
            "pris": rens(d.get("pris")), "adresse": rens(d.get("adresse")), "by": by}


LANDE = {"DANMARK": "DK", "SVERIGE": "SE", "NORGE": "NO", "TYSKLAND": "DE", "POLEN": "PL", "TJEKKIET": "CZ",
         "ESTLAND": "EE", "LETLAND": "LV", "LITAUEN": "LT", "FINLAND": "FI", "HOLLAND": "NL", "ØSTRIG": "AT"}


def land(v):
    t = (rens(v) or "").upper()
    return LANDE.get(t, t if len(t) <= 3 else rens(v)) or None


def frist_af(d):
    for k, v in (d or {}).items():
        if isinstance(v, (str, int)) and re.search(r"frist|udloeb|udløb|gyldig|deadline|senest|tilbud_til", k, re.I):
            return dato(v), rens(v)
    return None, None


def normalisér(m, omr, hold_tid, nu=None):
    by = rens(m.get("by"))
    pris, normal = heltal(m.get("samlet_pris_pr_person_dkk")), heltal(m.get("normalpris_pr_person_dkk"))
    besp = normal - pris if pris is not None and normal and normal > pris >= 0 else None
    pct = int(round(100 * besp / normal)) if besp else None
    typ = str(m.get("type") or "").lower()
    typ = next((t for t in TYPER if t in typ), "andet")
    lat, lon = tal(m.get("lat")), tal(m.get("lon"))
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        lat = lon = None
    v = tal(m.get("vurdering"))
    lockin = m.get("lockin") if isinstance(m.get("lockin"), dict) else {"tekst": m.get("lockin")}
    steder = [sted(s, by) for s in lst(lockin.get("steder") or m.get("lockin_steder")) if isinstance(s, dict)]
    ov = []
    for o in lst(m.get("overnatning")):
        if not isinstance(o, dict):
            continue
        for2 = heltal(o.get("pris_dkk_for_to"))
        ov.append({"navn": rens(o.get("navn")), "url": url(o.get("url")), "booking_url": url(o.get("booking_url")),
                   "vaerelse": rens(o.get("vaerelse")), "naetter": rens(o.get("naetter")),
                   "pris_total": tal(o.get("pris_total")), "valuta": rens(o.get("valuta")),
                   "pris_dkk_for_to": for2, "pris_dkk_pp": None if for2 is None else int(round(for2 / 2)),
                   "ledighed": rens(o.get("ledighed")) or "ikke set", "tjekket": rens(o.get("tjekket")),
                   "tjekket_iso": tid(o.get("tjekket")), "kilde": rens(o.get("kilde")), "telefon": rens(o.get("telefon")),
                   "adresse": rens(o.get("adresse")), "note": rens(o.get("note")), "by": by})
    ov = unik(ov, lambda o: (o["navn"], o["naetter"], o["booking_url"], o["pris_dkk_for_to"]))
    tr = []
    for t in lst(m.get("transport")):
        if not isinstance(t, dict):
            continue
        for2 = heltal(t.get("pris_for_to_tur_retur_dkk"))
        tr.append({"maade": rens(t.get("maade")), "straekning": rens(t.get("straekning")), "afgang": rens(t.get("afgang")),
                   "pris_for_to": for2, "pris_pp": None if for2 is None else int(round(for2 / 2)), "url": url(t.get("url")),
                   "tjekket": rens(t.get("tjekket")), "tjekket_iso": tid(t.get("tjekket")), "note": rens(t.get("note"))})
    tr = unik(tr, lambda t: (t["maade"], t["straekning"], t["pris_for_to"], t["url"]))
    opl = [{"navn": rens(o.get("navn")), "tekst": rens(o.get("tekst")), "pris": rens(o.get("pris")),
            "aabent": rens(o.get("aabent")), "url": url(o.get("url")), "adresse": rens(o.get("adresse")), "by": by}
           for o in lst(m.get("oplevelser")) if isinstance(o, dict)]
    opl = unik([o for o in opl if o["navn"] or o["tekst"]], lambda o: (o["navn"] or o["tekst"]).lower())
    tider = [t for t in [tid(m.get("tjekket"))] + [x["tjekket_iso"] for x in ov + tr] if t] or ([hold_tid] if hold_tid else [])
    f = {
        "id": re.sub(r"[^a-z0-9-]+", "-", str(m.get("id") or rens(m.get("titel")) or "fund").lower()).strip("-") or "fund",
        "titel": rens(m.get("titel")) or by or "Uden titel", "land": land(m.get("land")),
        "by": by, "lat": lat, "lon": lon, "type": typ, "omraade": OMRAADE.get(omr, omr.capitalize()),
        "pitch": rens(m.get("pitch")), "hvorfor_billigt": rens(m.get("hvorfor_billigt")),
        "pris_pp": pris, "pris_est": None if pris is not None else overslag_pp(rens(m.get("regnestykke"))), "normal_pp": normal, "besparelse_pp": besp, "besparelse_pct": pct,
        "tilbud": bool(pct and pct >= TILBUD_PCT), "under_maal": pris is not None and pris <= MAAL_PP,
        "vurdering": None if v is None else max(1, min(10, int(round(v)))),
        "nytaar": kilde(m.get("nytaar")), "nytaarsdag": kilde(m.get("nytaarsdag")),
        "lockin": {"tekst": rens(lockin.get("tekst")), "steder": [s for s in steder if s["navn"]]},
        "oplevelser": opl, "overnatning": ov, "transport": tr,
        "rute": [{"sted": rens(s.get("sted")), "naetter": rens(s.get("naetter")),
                  "koretid_fra_forrige": rens(s.get("koretid_fra_forrige")), "km": positivt(s.get("km")),
                  "hvorfor": rens(s.get("hvorfor"))}
                 for s in lst(m.get("rute")) if isinstance(s, dict) and rens(s.get("sted"))],
        "ro": score10(m.get("ro")), "ro_tekst": rens(m.get("ro_tekst")),
        "oplevelse_score": score10(m.get("oplevelse_score")), "bil": biltal(m.get("bil")),
        "regnestykke": rens(m.get("regnestykke")), "fordele": tekster(m.get("fordele")), "ulemper": tekster(m.get("ulemper")),
        "kilder": alle_links(m, []), "tjekket_iso": max(tider, key=lambda t: datetime.fromisoformat(t)) if tider else None,
        "tjekket_tekst": None if tider else rens(m.get("tjekket")),
    }
    f["frist"], f["frist_tekst"] = frist_af(m)
    if not f["frist_tekst"]:
        # Den tidligste frist, der ikke er passeret, ud fra sætninger som "book senest 30. nov."
        kandidater = []
        for t in [f["hvorfor_billigt"], f["regnestykke"], f["pitch"]] + [x["note"] for x in ov + tr]:
            for s_ in SAETNING.split(t or ""):
                hit = FRIST_ORD.search(s_)
                if hit:
                    kandidater.append((dato(s_[hit.start():]) or dato(s_), s_))
        idag = (nu or datetime.now()).strftime("%Y-%m-%d")
        fremtid = sorted(k for k in kandidater if k[0] and k[0] >= idag)
        valgt = fremtid[0] if fremtid else next((k for k in kandidater if not k[0]), None)
        if valgt:
            f["frist"], f["frist_tekst"] = valgt
    # Et tilbud, hvor ledigheden ikke er set, skal tjekkes af læseren selv.
    f["tjek_selv"] = m.get("tjek_selv") is True or ((f["tilbud"] or typ in ("roadtrip", "hytte"))
        and (pris is None or not ov or any(not (o["ledighed"] or "").lower().startswith("ledig") for o in ov)))
    f["tjek_noter"] = [x for x in f["ulemper"] if USIKKER.search(x) and PLADS.search(x)][:3] if f["tjek_selv"] else []
    if f["tjek_selv"] and not f["tjek_noter"]:
        f["tjek_noter"] = ["Ledigheden er ikke set." if not ov else next((o["ledighed"] for o in ov if not (o["ledighed"] or "").lower().startswith("ledig")), "Samlet pris er ikke set.")]
    s = f["vurdering"] if f["vurdering"] is not None else 5
    s += min(pct or 0, 80) / 16
    s += -3 if pris is None else (1 if pris <= MAAL_PP else 0)
    f["score"] = round(s, 2)
    return f


def begrundelse(f):
    dele = []
    if f["ro"] is not None and f["ro_tekst"]:
        dele += [f"Ro til arbejde {f['ro']} af 10.", f["ro_tekst"]]
    if f["oplevelse_score"] is not None:
        dele.append(f"Oplevelse {f['oplevelse_score']} af 10.")
    if f["besparelse_pp"]:
        dele.append(f"Ca. {kr(f['pris_pp'])} kr. pr. person mod normalt {kr(f['normal_pp'])} kr., altså {f['besparelse_pct']} % under normalprisen.")
    elif f["pris_pp"] is not None:
        dele.append(f"Ca. {kr(f['pris_pp'])} kr. pr. person for hele turen.")
    else:
        dele.append("Samlet pris pr. person er ukendt.")
    grund = f["hvorfor_billigt"] or f["pitch"]
    if grund:
        dele.append(SAETNING.split(grund)[0])
    if f["vurdering"] is not None:
        dele.append(f"Vurderet {f['vurdering']} ud af 10.")
    return " ".join(dele)


KAT = ["Egen bil", "Flyttebil", "Tog", "Bus", "Færge", "Fly", "Andet"]


def kategori(t):
    s = " ".join(x for x in (t.get("maade"), t.get("straekning")) if x)
    for navn, rx in [("Egen bil", r"egen bil|\bbil\b|bilen|kørsel|brændstof|benzin|diesel"),
                     ("Flyttebil", r"flyttebil|relocation|imoova|roadsurfer"),
                     ("Fly", r"\bfly\b|flyet|fly ud|lufthavn|\bSAS\b|norwegian|ryanair|easyjet|wizz|airbaltic|lufthansa|eurowings"),
                     ("Færge", r"færge|ferry|stena|dfds|scandlines|color line|tallink|silja|viking|fjord line|krydstogt|cruise|tt-line|finnlines|polferries|unity line|skib"),
                     ("Bus", r"\bbus|flixbus|bussen|vy buss|nettbuss"),
                     ("Tog", r"tog\b|toget|train|\bDSB\b|\bSJ\b|\bDB\b|\bICE?\b|øresundståg|snälltåget|nightjet|regionaltog|\bvy\b|tåg")]:
        if re.search(rx, s, re.I):
            return navn
    return "Andet"


def kort_dato(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day}. {list(MDR)[d.month - 1]}."


def todo(f):
    ud = []
    hoved = next((o["booking_url"] or o["url"] for o in f["overnatning"] if o["booking_url"] or o["url"]), None) or (f["kilder"] or [None])[0]
    if f["tjek_selv"]:
        ud.append({"tekst": "Tjek selv, om der er plads", "url": hoved, "haster": True, "tjek_selv": True,
                   "note": " ".join(x.rstrip(".") + "." for x in f["tjek_noter"])})
    if f["frist"] and f["frist_tekst"]:
        ud.append({"tekst": f"Book senest {kort_dato(f['frist'])}", "url": hoved, "haster": True, "note": f["frist_tekst"]})
    hast = lambda s: bool(HASTER.search(s or ""))
    ledige = [o for o in f["overnatning"] if not (o["ledighed"] or "").lower().startswith("udsolgt")]
    o = next((o for o in ledige if (o["ledighed"] or "").lower().startswith("ledig")), ledige[0] if ledige else None)
    if o:
        ud.append({"tekst": f"Overnatning, {o['navn'] or 'stedet'}" + (f", {o['naetter']}" if o["naetter"] else ""),
                   "url": o["booking_url"] or o["url"], "haster": hast(o["ledighed"]), "note": o["ledighed"]})
    for t in f["transport"]:
        if kategori(t) == "Egen bil" and not re.search(r"færge|ferry|scandlines|stena|book", (t["note"] or "") + (t["maade"] or ""), re.I):
            continue
        ud.append({"tekst": (t["maade"] or "Transport") + (f", {t['straekning']}" if t["straekning"] else ""),
                   "url": t["url"], "haster": hast(t["note"]), "note": t["afgang"]})
    for x in f["oplevelser"]:
        if re.search(r"\bbook|forudbestil|reserv", " ".join(filter(None, [x["tekst"], x["pris"], x["aabent"]])), re.I):
            ud.append({"tekst": f"Oplevelse, {x['navn']}", "url": x["url"], "haster": False, "note": x["aabent"]})
    for i, t in enumerate(ud):
        t["tekst"] = t["tekst"][:1].upper() + t["tekst"][1:]
        t.setdefault("tjek_selv", False)
        t.update({"id": f"{f['id']}-{i}", "fund_id": f["id"], "fund": f["titel"], "frist": f["frist"], "frist_tekst": f["frist_tekst"]})
    return ud


def husk(fund, ekstra):
    ud = []
    for f in fund:
        felter = [(f["lockin"]["tekst"], None)] + [(f"{s['navn']}, {s['aabent']}", s["url"]) for s in f["lockin"]["steder"] if s["aabent"]]
        felter += [(f["nytaar"]["tekst"], f["nytaar"]["kilde"]), (f["nytaarsdag"]["tekst"], f["nytaarsdag"]["kilde"]),
                   (f["hvorfor_billigt"], None), (f["regnestykke"], None)]
        felter += [(x, None) for x in f["ulemper"]] + [(o["note"], o["booking_url"] or o["url"]) for o in f["overnatning"]]
        felter += [(f"{x['navn']}, {x['aabent']}", x["url"]) for x in f["oplevelser"] if x["aabent"]]
        felter += [(t["note"], t["url"]) for t in f["transport"]] + [(x, None) for x in f["fordele"]]
        for tekst, link in felter:
            for s in SAETNING.split(tekst or ""):
                emne = next((n for n, rx in HUSK if rx.search(s)), None)
                if emne:
                    ud.append({"emne": emne, "tekst": s, "sted": f["titel"], "url": link or f["nytaar"]["kilde"] or (f["kilder"] or [None])[0]})
    for x in ekstra:
        d = x if isinstance(x, dict) else {"tekst": x}
        t = rens(d.get("tekst") or d.get("navn"))
        if t:
            ud.append({"emne": rens(d.get("emne")) or "Andet", "tekst": t, "sted": rens(d.get("sted")), "url": url(d.get("url") or d.get("kilde"))})
    ud = unik(ud, lambda x: x["tekst"].lower())
    orden = [n for n, _ in HUSK] + ["Andet"]
    ud.sort(key=lambda x: orden.index(x["emne"]) if x["emne"] in orden else len(orden))
    taelle, kort = {}, []
    for x in ud:
        taelle[x["emne"]] = taelle.get(x["emne"], 0) + 1
        if taelle[x["emne"]] <= 12:
            kort.append(x)
    return kort


def prioritet(f):
    """Ro med bevis, oplevelse, kildebelagt nytårsliv og kendt totalpris, i den rækkefølge.

    Kildebelagt liv er et forslag, ikke en garanti for ledige pladser.
    Gamle fund uden dokumenteret ro bliver reserve.
    """
    ny = f["nytaar"]
    liv = bool(ny["kilde"] and any(
        re.search(r"fest|fyrværkeri|middag|menu|arrangement|nytårsskål|fællesskab|koncert|nedtælling|\bdj\b", s, re.I)
        and not re.search(r"ikke bekræftet|ingen bekræftet|intet.*bekræftet|ingen.*(?:fest|fyrværkeri)|ikke opfylder|forbudt", s, re.I)
        for s in SAETNING.split(ny["tekst"] or "")))
    return (-(f["ro"] or 0) if f["ro_tekst"] else 0, -(f["oplevelse_score"] or 0), -int(liv),
            f["pris_pp"] if f["pris_pp"] is not None else float("inf"), -f["score"], f["id"])


def langt_over_maal(f):
    """Kendt pris eller overslag mere end 25 % over målet pr. person."""
    p = f["pris_pp"] if f["pris_pp"] is not None else f.get("pris_est")
    return p is not None and p > MAAL_PP * 1.25


def optaget(f):
    """Alle opholdene er optaget eller udsolgt ifølge udbyderens egen kalender."""
    ov = f.get("overnatning") or []
    return bool(ov) and all(re.search(r"optaget|udsolgt|ikke ledig|utilgængelig", o.get("ledighed") or "", re.I) for o in ov)


def bedste(fund, n=3):
    """Højst ét bud pr. by og type, valgt efter arbejdsro først. Optagne ture og ture langt over målet kommer sidst."""
    ud, set_ = [], set()
    ordnet = sorted(fund, key=prioritet)
    bagerst = lambda x: optaget(x) or langt_over_maal(x)
    for f in [x for x in ordnet if not bagerst(x)] + [x for x in ordnet if bagerst(x)]:
        k = ((f["by"] or f["id"]).lower(), f["type"])
        if k not in set_:
            set_.add(k)
            ud.append(f["id"])
        if len(ud) == n:
            break
    return ud


def byg(stier, nu=None):
    nu = nu or datetime.now(timezone.utc).astimezone()
    fund, droppet, unge, ekstra, hold = [], [], [], [], []
    for sti in stier:
        p = pathlib.Path(sti)
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"Springer over {p}: {e}", file=sys.stderr)
            hold.append({"omraade": OMRAADE.get(p.parent.name, p.parent.name), "fundet": False, "antal": 0, "tjekket_iso": None})
            continue
        if isinstance(d, list):
            d = {"muligheder": d}
        omr = p.parent.name if p.parent.name in OMRAADE else str(d.get("agent") or p.parent.name)
        hold_tid = tid(d.get("tjekket"))
        ms = [normalisér(m, omr, hold_tid, nu) for m in lst(d.get("muligheder")) if isinstance(m, dict)]
        fund += ms
        hold.append({"omraade": OMRAADE.get(omr, omr.capitalize()), "fundet": True, "antal": len(ms), "tjekket_iso": hold_tid})
        for x in lst(d.get("droppet")):
            x = x if isinstance(x, dict) else {"navn": x}
            if rens(x.get("navn")) or rens(x.get("grund")):
                droppet.append({"navn": rens(x.get("navn")) or "Uden navn", "grund": rens(x.get("grund")), "omraade": OMRAADE.get(omr, omr)})
        for x in lst(d.get("unge_siger")):
            if isinstance(x, dict) and rens(x.get("tekst")):
                unge.append({"kilde": rens(x.get("kilde")), "url": url(x.get("url")), "tekst": rens(x.get("tekst"))})
        for u in lst(d.get("reddit_tjek_selv")):
            if url(u):
                unge.append({"kilde": "Reddit", "url": url(u), "tekst": "Søgning på Reddit. Reddit afviser automatisk læsning, så tjek selv."})
        ekstra += lst(d.get("faldgruber")) + lst(d.get("husk"))
    # Dubletter: samme id, eller samme by og samme første overnatning. Den bedste udgave bliver.
    fund.sort(key=lambda f: (prioritet(f), -len(f["kilder"])))
    set_, rene, dubletter = {}, [], 0
    for f in fund:
        nogler = {("id", f["id"]), ("tt", (f["by"] or "").lower(), f["titel"].lower())}
        if f["overnatning"] and f["overnatning"][0]["navn"]:
            nogler.add(("ov", (f["by"] or "").lower(), f["overnatning"][0]["navn"].lower(), f["overnatning"][0]["naetter"],
                        tuple((s["sted"], s["naetter"]) for s in f["rute"])))
        if any(k in set_ for k in nogler):
            dubletter += 1
            continue
        for k in nogler:
            set_[k] = f["id"]
        rene.append(f)
    fund = sorted(rene, key=prioritet)
    brugte = set()
    for f in fund:
        i, base = 2, f["id"]
        while f["id"] in brugte:
            f["id"], i = f"{base}-{i}", i + 1
        brugte.add(f["id"])
        f["begrundelse"] = begrundelse(f)
    transport = []
    for f in fund:
        for t in f["transport"]:
            transport.append(dict(t, kategori=kategori(t), fund_id=f["id"], fund=f["titel"]))
    transport.sort(key=lambda t: (KAT.index(t["kategori"]), t["pris_pp"] if t["pris_pp"] is not None else 9e9))
    todos = [t for f in fund for t in todo(f)]
    tider = [f["tjekket_iso"] for f in fund if f["tjekket_iso"]] + [h["tjekket_iso"] for h in hold if h["tjekket_iso"]]
    tider = sorted((t for t in tider if datetime.fromisoformat(t) <= nu), key=datetime.fromisoformat)   # intet er tjekket i fremtiden
    med_pris = [f for f in fund if f["pris_pp"] is not None]
    billigst = min(med_pris, key=lambda f: f["pris_pp"]) if med_pris else None
    stoerst = max((f for f in fund if f["besparelse_pp"]), key=lambda f: f["besparelse_pp"], default=None)
    return {
        "bygget": nu.isoformat(timespec="seconds"),
        "tilbud_pct": TILBUD_PCT, "maal_pp": MAAL_PP,
        "noegletal": {
            "antal": len(fund), "antal_tilbud": sum(f["tilbud"] for f in fund), "dubletter_fjernet": dubletter,
            "billigst": billigst and {"pris_pp": billigst["pris_pp"], "id": billigst["id"], "titel": billigst["titel"]},
            "stoerst": stoerst and {"besparelse_pp": stoerst["besparelse_pp"], "pct": stoerst["besparelse_pct"], "id": stoerst["id"], "titel": stoerst["titel"]},
            "tjekket_fra": tider[0] if tider else None, "tjekket_til": tider[-1] if tider else None,
        },
        "omraader": hold,
        "bedste": bedste(fund),
        "fund": fund,
        "transport": transport,
        "todo": todos,
        "husk": husk(fund, ekstra),
        "unge_siger": unik(unge, lambda x: (x["url"], x["tekst"])),
        "droppet": unik(droppet, lambda x: x["navn"].lower()),
    }


def landnavn(kode):
    navne = {v: k.capitalize() for k, v in LANDE.items()}
    return " og ".join(navne.get(x, x) for x in re.split(r"[/,]\s*", kode or "") if x) or None


def stempel(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day}. {list(MDR)[d.month - 1]}. {d.year} kl. {d:%H.%M}"


def md(data):
    L = ["# Nytår 2026, alle fund", "",
         f"Bygget {stempel(data['bygget'])}. Intet er booket. Kendte priser og ledighed har tidspunkt ved fundet. Ukendte priser og ledighed står som ikke set. Bekræft hos udbyderen før booking. Kroner er omregnet med ECB's kurser fra 27. nov. 2026.",
         "", "Siden med filtre og stjerner ligger på https://karstenskj.github.io/relocation-watch/#nytaar", ""]
    by_id = {f["id"]: f for f in data["fund"]}
    L += ["## Bedste bud", "", "Ro til arbejde først, derefter oplevelse, nytårsliv med kilde og samlet pris. Tidligere fund er reserve. Buddene kræver fortsat bekræftelse af pris og ledighed.", ""]
    for i, fid in enumerate(data["bedste"], 1):
        f = by_id[fid]
        L.append(f"{i}. {f['titel']}. {f['begrundelse']}" + (" Tjek selv, om der er plads. " + " ".join(f["tjek_noter"]) if f["tjek_selv"] else ""))
    L += ["", f"## Alle fund ({len(data['fund'])})", ""]
    link = lambda u, t="link": f"[{t}]({u})" if u else ""
    for f in data["fund"]:
        L += [f"### {f['titel']}", ""]
        L.append(f"- {', '.join(x for x in (f['by'], landnavn(f['land']), f['type'], f['omraade']) if x)}. Vurdering {f['vurdering'] or 'ukendt'} ud af 10.")
        L.append(f"- Pris pr. person {kr(f['pris_pp'])} kr., normalpris {kr(f['normal_pp'])}" + (" kr." if f["normal_pp"] is not None else "")
                 + (f", besparelse {kr(f['besparelse_pp'])} kr. ({f['besparelse_pct']} %)" if f["besparelse_pp"] else "") + ".")
        if f["ro"] is not None or f["ro_tekst"]:
            L.append(f"- Ro til arbejde {f['ro'] if f['ro'] is not None else 'ukendt'} af 10. {f['ro_tekst'] or 'Bevis ikke oplyst.'}")
        if f["oplevelse_score"] is not None:
            L.append(f"- Oplevelse {f['oplevelse_score']} af 10.")
        for s in f["rute"]:
            L.append(f"- Rutestop, {s['sted']}. Nætter eller besøg {s['naetter'] or 'ikke oplyst'}. Køretid fra forrige stop {s['koretid_fra_forrige'] or 'ikke oplyst'}. "
                     + (f"{kr(s['km'])} km. " if s['km'] is not None else "Afstand ikke oplyst. ") + (s['hvorfor'] or ''))
        if f["bil"]:
            b = f["bil"]
            L += [f"- Biloverslag for to. {kr(b['km_i_alt'])} km. Brændstof {kr(b['braendstof_dkk'])} kr. Broer og færger {kr(b['broer_faerger_dkk'])} kr. Parkering {kr(b['parkering_dkk'])} kr.",
                  f"- Bil i alt {kr(b['i_alt_dkk'])} kr. for to, {kr(b['pr_person_dkk'])} kr. pr. person. Ukendte udgifter tæller ikke som nul."]
            if "broer_faerger_budget_dkk" in b:
                L.append(f"- Særskilt budget til broer og færger {kr(b['broer_faerger_budget_dkk'])} kr. Datopris ikke set.")
            if "norske_bompenge_dkk" in b:
                L.append(f"- Norske bompenge {kr(b['norske_bompenge_dkk'])} kr.")
            if b["note"]:
                L.append(f"- Bilforbehold. {b['note']}")
        if f["tjek_selv"]:
            L.append("- Tjek selv, om der er plads. " + " ".join(f["tjek_noter"]))
        for navn, v in [("Kort fortalt", f["pitch"]), ("Hvorfor billigt", f["hvorfor_billigt"]), ("Frist", f["frist_tekst"])]:
            if v:
                L.append(f"- {navn}. {v}")
        for navn, k in [("Nytårsaften", f["nytaar"]), ("Nytårsdag", f["nytaarsdag"])]:
            if k["tekst"]:
                L.append(f"- {navn}. {k['tekst']} {link(k['kilde'], 'kilde')}".rstrip())
        if f["lockin"]["tekst"] or f["lockin"]["steder"]:
            L.append(f"- Arbejde. {f['lockin']['tekst'] or ''}".rstrip())
            for s in f["lockin"]["steder"]:
                L.append(f"  - {s['navn']}. Åbent 29. til 31. dec. {s['aabent'] or 'ukendt'}. Pris {s['pris'] or 'ukendt'}. {link(s['url'])}".rstrip())
        for o in f["oplevelser"]:
            L.append(f"- Oplevelse, {o['navn']}. {o['tekst'] or ''} Pris {o['pris'] or 'ukendt'}. Åbent {o['aabent'] or 'ukendt'}. {link(o['url'])}".rstrip())
        for o in f["overnatning"]:
            pris = f"{kr(o['pris_dkk_for_to'])} kr. for to" if o["pris_dkk_for_to"] is not None else "pris ukendt"
            L.append(f"- Overnatning, {o['navn']}, {o['naetter'] or 'nætter ukendt'}. {o['vaerelse'] or ''}. {pris}"
                     + (f" ({o['pris_total']:g} {o['valuta']})" if o["pris_total"] is not None and o["valuta"] else "")
                     + f". {o['ledighed']}. Tjekket {o['tjekket'] or 'ukendt'} på {o['kilde'] or 'ukendt kilde'}."
                     + (f" Telefon {o['telefon']}." if o["telefon"] else "") + (f" {o['note']}" if o["note"] else "")
                     + f" {link(o['booking_url'], 'book med datoer')} {link(o['url'], 'stedets side')}".rstrip())
        for t in f["transport"]:
            pris = f"{kr(t['pris_for_to'])} kr. for to tur retur" if t["pris_for_to"] is not None else "pris ukendt"
            L.append(f"- Transport, {', '.join(x for x in (t['maade'], t['straekning']) if x) or 'ukendt'}. {pris}. {t['afgang'] or ''} Tjekket {t['tjekket'] or 'ukendt'}."
                     + (f" {t['note']}" if t["note"] else "") + f" {link(t['url'])}".rstrip())
        if f["regnestykke"]:
            L.append(f"- Regnestykke. {f['regnestykke']}")
        L += [f"- Fordel. {x}" for x in f["fordele"]] + [f"- Ulempe. {x}" for x in f["ulemper"]]
        if f["kilder"]:
            L.append("- Kilder. " + ", ".join(link(u, re.sub(r"^https?://(www\.)?", "", u).split("/")[0]) for u in f["kilder"]))
        L.append("")
    L += ["## Transport samlet", ""]
    for t in data["transport"]:
        L.append(f"- {t['kategori']}, {t['fund']}. {', '.join(x for x in (t['maade'], t['straekning']) if x) or 'Ukendt'}. "
                 + (f"{kr(t['pris_for_to'])} kr. for to tur retur ({kr(t['pris_pp'])} kr. pr. person)" if t["pris_for_to"] is not None else "Pris ukendt")
                 + f". Tjekket {t['tjekket'] or 'ukendt'}. {link(t['url'])}".rstrip())
    L += ["", "Flyttebiler omkring nytår står på https://karstenskj.github.io/relocation-watch/", "", "## Husk", ""]
    for x in data["husk"]:
        L.append(f"- {x['emne']}, {x['sted'] or ''}. {x['tekst']} {link(x['url'], 'kilde')}".rstrip())
    L += ["", "## Det siger unge selv", ""]
    for x in data["unge_siger"]:
        L.append(f"- {x['kilde'] or 'Kilde'}. {x['tekst']} {link(x['url'])}".rstrip())
    L += ["", "## Fravalgt", ""]
    for x in data["droppet"]:
        L.append(f"- {x['navn']} ({x['omraade']}). {x['grund'] or 'Ingen grund skrevet.'}")
    L += ["", "## Tidligere rapport", "", "Arbejdsture i januar til marts, uden nytår. https://github.com/Karstenskj/ture/blob/main/noter/2026-11-billig-arbejdstur-jan-mar.md", ""]
    return re.sub(r"(?<!\.)\.\.(?!\.)", ".", "\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("filer", nargs="+")
    rod = pathlib.Path(__file__).resolve().parent.parent
    ap.add_argument("--out", default=str(rod / "nytaar.json"))
    ap.add_argument("--md", default=None)
    a = ap.parse_args(argv)
    data = byg(a.filer)
    pathlib.Path(a.out).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if a.md:
        pathlib.Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.md).write_text(md(data), encoding="utf-8")
    n = data["noegletal"]
    print(f"{n['antal']} fund ({n['antal_tilbud']} tilbud, {n['dubletter_fjernet']} dubletter fjernet), "
          f"{len(data['droppet'])} fravalgt, {len(data['todo'])} at booke. Skrev {a.out}")


if __name__ == "__main__":
    main()
