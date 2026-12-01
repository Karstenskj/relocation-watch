"""Fletter fundene til nytårsturen til nytaar.json og noter i Markdown.

Brug:
  python3 scripts/build_nytaar.py <dk>/resultat.json <norden>/resultat.json ... \
      [--out nytaar.json] [--md noter/2026-11-nytaar-research.md] \
      [--planer planer.json] [--praktisk praktisk.json] [--planb planb.json]

Hver fil har nøglerne muligheder, droppet og unge_siger. Mappens navn (dk, norden, tyskland,
oest, saer, ekstra, rt-syd, rt-dkde, rt2 og rt3-*) bliver til området. Felterne normaliseres, besparelsen regnes ud, hvor både
normalpris og pris findes, dubletter fjernes, og kilder og tidspunkter bevares. Sætninger med
interne ord eller navne fjernes, og kun links med http eller https beholdes.
Planer, praktisk og plan B er valgfrie filer, der renses på samme måde og lægges ind under
deres egne nøgler. Mangler en fil, springes den over.
Alle tider i output og i synlig tekst er dansk tid (Europe/Copenhagen). Tider med en anden tidszone
omregnes, og beløb i en valuta, som udbyderen kun viste på grund af stedet for tjekket, bliver til kroner.
Kun standardbiblioteket. Rører ikke data.json.
"""
import argparse, functools, json, math, os, pathlib, re, sys, zoneinfo
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def overslag_pp(tekst):
    """Første samlede beløb pr. person i regnestykket. Kun et overslag, aldrig en datopris."""
    t = tekst or ""
    if re.search(r"transport alene|overnatning(?:en)? (?:er )?(?:ukendt|ikke set)|(?:samlet\s*|total)pris(?:en)? (?:er )?ukendt|ingen samlet pris", t, re.I):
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
           "rt-syd": "Roadtrip Sverige og Norge", "rt-dkde": "Roadtrip Danmark og Tyskland", "rt2": "Roadtrip, flere forslag",
           "rt3-skaane": "Roadtrip Skåne og Blekinge", "rt3-vestsverige": "Roadtrip Vestsverige og Småland", "rt3-oestdk": "Roadtrip Østdanmark",
           "rt3-jylland": "Roadtrip Jylland", "rt3-tyskland": "Roadtrip Nordtyskland", "feb": "Roadtrip 23. til 31. januar"}
TYPER = ("roadtrip", "hytte", "by", "natur", "krydstogt", "retreat", "sommerhus")
TILBUD_PCT = 30   # så meget under normalprisen tæller som et tilbud langt under normalpris
MAAL_PP = 2000    # målet pr. person for hele turen
# Normalprisen dækker kun en del af turen (fx overfarten), ikke samme vare som prisen. Den står som ukendt.
NORMAL_UKENDT = {"vikingline-helsingfors-nytaar", "tallink-stockholm-helsinki-nytaar", "fjordline-aalborg-nytaar"}
KBH = ZoneInfo("Europe/Copenhagen")   # alle tider i output og på siden er dansk tid
MDR_KORT = ["jan.", "feb.", "mar.", "apr.", "maj", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "dec."]
VALUTA_OK = {"DKK", "EUR", "SEK", "NOK", "PLN", "CZK", "GBP", "USD", "CHF", "ISK", "HUF"}   # turens egne valutaer
KURS = re.compile(r"\bECB\b[^()]*?\btil (\d+(?:[.,]\d+)?) kr\.? pr\.? ([A-Z]{3})\b")   # kildens egen omregning af en anden valuta
KURSER = {}   # anden valuta til kroner, samlet af byg() fra kildernes egne omregninger

# Sætninger med disse ord kommer ikke med. Siden er offentlig.
FORBUDT = re.compile(
    r"agent|brief|\bjson\b|\.(?:json|py|md|sh)\b|applescript|stifter|softwarefirma"
    r"|\b\d{1,3}[ -]?år(?:ig(?:e|t)?)?\b|\b(?:ung|ungdom)\s+\d{1,2}\b"
    r"|\bhjaelp|\bfork(?:_|\b)|\bdel [1-5]\b|\b[a-zæøå]+_[a-zæøå0-9_]+\b|\bhovedopgave",
    re.I)
LINK = re.compile(r"https?://\S+")


@functools.cache
def private_ord(sti):
    """Ekstra ord fra en lokal fil, aldrig fra repoet."""
    ord_ = [x.strip() for x in pathlib.Path(sti).read_text(encoding="utf-8").splitlines() if x.strip()]
    return re.compile("|".join(re.escape(x) for x in ord_), re.I) if ord_ else None


def privat(s):
    sti = os.environ.get("NYTAAR_PRIVATE_WORDS")
    rx = private_ord(sti) if sti else None
    return bool(rx and rx.search(LINK.sub(" ", s)))

SAETNING = re.compile(r'(?<=[.!?])\s+(?=[A-ZÆØÅÄÖÜ"(])')
TS = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?(?:\.\d+)?(?:\s*(Z|[+-]\d{2}:?\d{2}))?")
# Tider med tidszone i fri tekst, fx "2026-11-29T04:37:11Z", "2026-11-29 15:57 XXXX", "29.11 kl. 15.44 XXXX", "15.50 XXXX",
# "00:10 XXXX 30.11", "15.38 til 16.06 XXXX" og "15.51 (XX-tid 29.11)", hvor XXXX er en tidszones forkortelse.
# En gentagelse lige efter, fx "(03:57 dansk tid)", fjernes, når tiden er omregnet.
TID_TEKST = re.compile(
    r"(?:(?P<y>\d{4})-(?P<mo>\d{2})-(?P<d>\d{2})[T ]|(?P<dd>\d{1,2})\.(?P<dm>\d{1,2})\.?(?P<dy>\d{4})?\s+)?"
    r"(?:[Kk]l\.?\s*)?(?P<h>\d{1,2})[:.](?P<mi>\d{2})(?:[:.]\d{2}(?:\.\d+)?)?"
    r"(?:(?P<sep>\s*[-–—]\s*|\s+til\s+(?:kl\.?\s*)?)(?P<h2>\d{1,2})[:.](?P<mi2>\d{2})(?:[:.]\d{2}(?:\.\d+)?)?)?"
    r"(?:(?P<off>Z|[+-]\d{2}:?\d{2})\b|\s*(?P<fork>[A-Z]{3,5})\b|\s*\((?P<land>[A-Z]{2})-tid\s+(?P<ld>\d{1,2})\.(?P<lm>\d{1,2})\.?\))"
    r"(?:\s+(?P<ed>\d{1,2})\.(?P<em>\d{1,2})(?!\d)(?=[,;)]|\.?$|\.\s+[A-ZÆØÅ]))?"
    r"(?P<igen>\s*\([^()]*?(?:dansk tid|lokal tid|\bCES?T\b)[^()]*\)|,\s*kl\.?\s*\d{1,2}[.:]\d{2}\s*dansk tid(?:\s+\d{1,2}\.\d{1,2}(?!\d))?)?")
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


def datospan(t):
    """Et datointerval for opholdet omkring nytår, med eller uden årstal."""
    dag = r"(\d{1,2})\.(\d{1,2})(?:\.(20\d{2}))?\.?"
    m = re.search(dag + r"\s*(?:til|[-–—])\s*" + dag, t or "")
    if not m:
        return None
    d, md, y, d2, md2, y2 = m.groups()
    try:
        a = datetime(int(y or (2027 if int(md) < 6 else 2026)), int(md), int(d))
        b = datetime(int(y2 or (a.year + (int(md2) < int(md)))), int(md2), int(d2))
        return (a, b) if b > a else None
    except ValueError:
        return None


def er_ledig(t, naetter=None):
    """Et led begynder med ledig. Ved blandet ledighed skal intervallet dække opholdets nætter."""
    t = (t or "").strip()
    led = re.findall(r"(?:^|[,;]\s*)(ledig(?!hed)[^,;]*)", t, re.I)
    if not led:
        return False
    if not re.search(r"\b(?:optaget|udsolgt|utilgængelig|bokat|ej tillgängligt)|\bikke ledig(?!hed)", t, re.I):
        return True
    ophold = datospan(naetter)
    optagne = re.findall(r"\b(?:optaget|udsolgt|utilgængelig|bokat|ej tillgängligt|ikke ledig(?!hed))\b(.*?)(?=\b(?:ledig(?!hed)|optaget|udsolgt|utilgængelig|bokat|ej tillgängligt|ikke ledig(?!hed))\b|$)", t, re.I)
    if ophold and any((span := datospan(s)) and span[0] < ophold[1] and ophold[0] < span[1] for s in optagne):
        return False
    return bool(ophold and any((span := datospan(s)) and span[0] <= ophold[0] and span[1] >= ophold[1] for s in led))


def ledig_status(o):
    """'bekraeftet', når ledigheden er set i udbyderens egen kalender, 'tredjepart', når den kun er set hos fx Hostelworld."""
    if not er_ledig(o.get("ledighed"), o.get("naetter")):
        return None
    return "tredjepart" if re.search(r"tredjepart", o.get("kilde") or "", re.I) else "bekraeftet"


def forbudt(s):
    """Interne ord og lokale private ord i synlig tekst. Adresser bevares."""
    return bool(FORBUDT.search(LINK.sub(" ", s)) or privat(s))


@functools.cache
def forkortelser():
    """Tidszoners forkortelser i tz-databasen med deres afstand til UTC, fx CET. Kun forkortelser med én betydning."""
    fundne = {}
    for navn in zoneinfo.available_timezones():
        try:
            z = ZoneInfo(navn)
        except (KeyError, ValueError, OSError):
            continue
        for md in (1, 7):
            d = datetime(2026, md, 15, 12, tzinfo=z)
            fundne.setdefault(d.tzname(), set()).add(d.utcoffset())
    return {k: v.pop() for k, v in fundne.items() if re.fullmatch(r"[A-Z]{3,5}", k or "") and len(v) == 1}


@functools.cache
def landezoner():
    """Landekode til tidszone fra tz-databasens zone.tab, første zone pr. land. Til tider som '15.51 (XX-tid 29.11)'."""
    for rod in zoneinfo.TZPATH:
        try:
            linjer = pathlib.Path(rod, "zone.tab").read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        ud = {}
        for d in (l.split("\t") for l in linjer if not l.startswith("#")):
            if len(d) >= 3:
                ud.setdefault(d[0], d[2])
        return ud
    return {}


def zone(z):
    """Tidszone fra 'Z', '+01:00', '+0100', en forkortelse som CET eller 'dansk tid'. None, hvis den ikke kendes."""
    z = (z or "").strip()
    if z.lower() == "dansk tid":
        return KBH
    if z in forkortelser():
        return timezone(forkortelser()[z])
    m = re.fullmatch(r"Z|([+-])(\d{2}):?(\d{2})", z)
    if not m or (m[1] and (int(m[2]) > 14 or m[3] not in ("00", "30", "45"))):   # fx et tidsrum som 15:46-15:47
        return None
    return timezone.utc if z == "Z" else timezone((-1 if m[1] == "-" else 1) * timedelta(hours=int(m[2]), minutes=int(m[3])))


def vis_tid(d, dato=True):
    """Dansk tid som '29. nov. kl. 12.10', eller kun 'kl. 12.10'."""
    d = (datetime.fromisoformat(d) if isinstance(d, str) else d).astimezone(KBH)
    return (f"{d.day}. {MDR_KORT[d.month - 1]} " if dato else "") + f"kl. {d:%H.%M}"


def _dansk(m):
    """En tid med tidszone fra TID_TEKST i dansk tid. Kan den ikke omregnes, bliver teksten stående."""
    g = m.groupdict()
    if g["land"]:
        tz = ZoneInfo(landezoner()[g["land"]]) if g["land"] in landezoner() else None
    else:
        tz = zone(g["off"] or g["fork"])
    if not tz:
        return m.group(0)
    if g["y"]:
        y, mo, d = int(g["y"]), int(g["mo"]), int(g["d"])
    elif g["dd"] or g["ld"] or g["ed"]:
        d, mo = int(g["dd"] or g["ld"] or g["ed"]), int(g["dm"] or g["lm"] or g["em"])
        y = int(g["dy"] or datetime.now(KBH).year)
    else:   # kun klokkeslæt, så kun klokkeslæt i dansk tid
        nu = datetime.now(KBH)
        y, mo, d = nu.year, nu.month, nu.day
    try:
        t = datetime(y, mo, d, int(g["h"]), int(g["mi"]), tzinfo=tz)
        t2 = datetime(y, mo, d, int(g["h2"]), int(g["mi2"]), tzinfo=tz) if g["h2"] else None
    except ValueError:
        return m.group(0)
    ud = vis_tid(t, bool(g["y"] or g["dd"] or g["ld"] or g["ed"]))
    if t2:
        ud += (" til " if "til" in g["sep"] else "-") + f"{t2.astimezone(KBH):%H.%M}"
    fremmed = t.utcoffset() != t.astimezone(KBH).utcoffset()
    return ud + ("" if fremmed else g["igen"] or "")


def kroner(s):
    """Beløb i en valuta, som udbyderen kun viste på grund af stedet for tjekket, i kroner med kildens egen kurs (ECB)."""
    kurser = {**KURSER, **{k: tal(v) for v, k in KURS.findall(s) if k not in VALUTA_OK}}
    if not kurser:
        return s
    koder = "|".join(map(re.escape, kurser))
    s = re.sub(rf"\bvist i (?:{koder})\b[^()]*", "omregnet fra udbyderens pris", s)
    s, n = re.subn(rf"\b(\d[\d.]*(?:,\d+)?)\s*({koder})\b(\.?)", lambda m: f"{kr(tal(m[1]) * kurser[m[2]])} kr.", s)
    s = KURS.sub(lambda m: "omregnet fra udbyderens pris" if m[2] in kurser else m.group(), s)
    return s + (" Kronebeløb er omregnet fra udbyderens pris." if n and "omregnet fra udbyderens pris" not in s else "")


def rens(s):
    """Tekst klar til siden. Tider med tidszone i dansk tid, beløb i fremmed valuta i kroner, tankestreger væk og
    sætninger med interne eller private ord væk. Tider uden zone vises med kildens klokkeslæt."""
    if s is None or isinstance(s, (dict, list)):
        return None
    s = re.sub(r"\s+", " ", str(s)).strip()
    # Adresser bevares ordret, også når de indeholder datoer eller lokale private ord.
    links = []
    def gem(m):
        adresse = m.group().rstrip(".,;:!?")
        links.append(adresse)
        return f"\x00{len(links) - 1}\x00" + m.group()[len(adresse):]
    s = LINK.sub(gem, s)
    s = kroner(TID_TEKST.sub(_dansk, s))
    s = TS.sub(lambda m: vis_tid(tid(m.group()) or datetime.fromisoformat(m.group()).replace(tzinfo=KBH)), s)
    s = re.sub(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b", lambda m: m[1] + "." + m[2] + ("." + m[3] if m[3] else ""), s)
    s = re.sub(r"\bnull\b", "ukendt", s, flags=re.I)
    s = re.sub(r"\s+[–—]\s+", ", ", s)
    s = re.sub(r"(?<=\d)\s*[–—]\s*(?=\d)", "-", s).replace("—", "-").replace("–", "-")
    s = re.sub(r"(\w):s\b", r"\1's", s)
    s = s.replace(":", ", ")
    if forbudt(s):
        s = " ".join(p for p in SAETNING.split(s) if not forbudt(p))
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"\x00(\d+)\x00", lambda m: links[int(m[1])], s) or None


def url(v):
    if not isinstance(v, str):
        return None
    v = v.strip().replace(" ", "%20")
    return v if re.match(r"https?://[^\s\"'<>]+$", v, re.I) and not re.search(r"(?:%20)?;(?:%20)?https?", v, re.I) else None


def urls(v):
    """Del sammenkædede adresser uden at dele semikolon i en enkelt adresse."""
    return [u for x in re.split(r"\s*;\s*(?=https?://)|%20;%20(?=https?://)", v or "", flags=re.I) if (u := url(x))]


def fund_id(v):
    return re.sub(r"[^a-z0-9-]+", "-", str(v).lower()).strip("-") or "fund"


def rens_alt(v, k=""):
    """Planer, praktisk og plan B. Links med url(), id som fundenes, tidsstempler som ISO, tekst med rens() og linjeskift bevaret.
    Feltet agent er internt og kommer ikke med."""
    if isinstance(v, dict):
        ud = {str(n): rens_alt(x, str(n)) for n, x in v.items() if str(n) != "agent"}
        ekstra = []
        for n, x in v.items():
            if isinstance(x, str) and (n in ("url", "kilde", "booking_url") or n.endswith("_url")):
                links = urls(x)
                if links:
                    ud[n] = links[0]
                    ekstra += links[1:]
        if ekstra:
            ud["kilder"] = list(dict.fromkeys(lst(ud.get("kilder")) + ekstra))
        if str(v.get("valuta") or "").upper() not in VALUTA_OK | {""}:
            ud["valuta"] = "DKK" if v.get("pris_dkk_for_to") is not None else None
            ud["pris_total"] = v.get("pris_dkk_for_to")
        return ud
    if isinstance(v, list):
        return [y for y in (rens_alt(x, k) for x in v) if y not in (None, "", [], {})]
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v if math.isfinite(v) else None
    s = str(v)
    if k == "id":
        return fund_id(s)
    if k == "url" or k.endswith("_url") or re.fullmatch(r"\s*https?://\S+\s*", s):
        return url(s)
    if TS.fullmatch(s.strip()) and tid(s):
        return tid(s)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(rens(x) or "" for x in s.splitlines())).strip() or None


def bilag(sti, nogle):
    """Læs en valgfri fil. Mangler den, eller kan den ikke læses, springes den over."""
    try:
        v = json.loads(pathlib.Path(sti).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"Springer over {sti}: {e}", file=sys.stderr)
        return None
    if isinstance(v, dict) and nogle in v:   # fx {"planer": [...]}
        v = v[nogle]
    return rens_alt(v)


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
    """ISO-tid i dansk tid, eller None, hvis teksten ikke har en tydelig tid med zone (forskydning, forkortelse eller dansk tid)."""
    s = str(v or "")
    m = TS.search(s)
    if not m:
        return None
    z = m.group(5) or re.match(r"\s*\(?\s*([A-Z]{3,5}\b|[Dd]ansk tid)?", s[m.end():]).group(1)
    tz = zone(z) if z else None
    if not tz:
        return None
    try:
        d = datetime.fromisoformat(f"{m.group(1)}T{int(m.group(2)):02d}:{m.group(3)}:{m.group(4) or '00'}").replace(tzinfo=tz)
    except ValueError:
        return None
    return d.astimezone(KBH).isoformat()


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
        links = urls(k)
        links = list(dict.fromkeys(links + [u for x in lst(obj.get("kilder")) for u in urls(x)]))
        return {"tekst": rens(obj.get("tekst")), "kilde": links[0] if links else None,
                "kilder": links[1:], "kilde_tekst": None if links else rens(k)}
    return {"tekst": rens(obj), "kilde": None, "kilde_tekst": None}


def alle_links(v, ud):
    if isinstance(v, dict):
        for x in v.values():
            alle_links(x, ud)
    elif isinstance(v, list):
        for x in v:
            alle_links(x, ud)
    elif isinstance(v, str):
        for m in re.findall(r"https?://[^\s\"'<>),;]+", v.replace("%20;%20", " ; ")):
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


def prisgrundlag(m, ov):
    """Kildens eksplicitte valg, ellers rutens nætter og den billigste overnatning med pris."""
    def billigste(xs):
        return min(xs, key=lambda o: o["pris_dkk_for_to"] if o["pris_dkk_for_to"] is not None else float("inf"))
    if "prisgrundlag" in m:
        valg = m["prisgrundlag"]
        if not isinstance(valg, list) or not valg or any(type(i) is not int or not 0 <= i < len(ov) for i in valg):
            raise ValueError("Ugyldigt prisgrundlag for " + str(m.get("id")))
        return [ov[i] for i in dict.fromkeys(valg)]
    stop = [span for s in lst(m.get("rute")) if isinstance(s, dict) and (span := datospan(s.get("naetter")))]
    stop = sorted(set(stop))
    if len(stop) > 1 and all(a[1] <= b[0] for a, b in zip(stop, stop[1:])):
        grupper = [[o for o in ov if datospan(o["naetter"]) == span] for span in stop]
        if all(grupper):
            return [billigste(xs) for xs in grupper]
        return []
    kandidater = ov
    tekst = m.get("regnestykke") or ""
    indledning = re.match(r"^\d{1,2}\.\d{1,2}(?:\.20\d{2})?\.?\s*(?:til|[-–—])\s*\d{1,2}\.\d{1,2}(?:\.20\d{2})?", tekst)
    span = stop[0] if len(stop) == 1 else datospan(indledning[0]) if indledning else None
    antal = re.match(r"(\d+) nætter\b", tekst)
    samme_datoer = [o for o in kandidater if (s := datospan(o["naetter"])) and
                   (s == span if span else antal and (s[1] - s[0]).days == int(antal[1]))]
    if span or antal:
        kandidater = samme_datoer
    return [billigste(kandidater)] if kandidater else []


# Hele ord og kendte bøjninger. Fx må 'søge' ikke blive til sø og 'måske' ikke til ski.
AKTIVITETER = [
    ("sauna", "Sauna og vinterbad", r"sauna(?:en|er|n)?|bastu(?:n)?|badstu(?:e|en)?|vinterbad(?:ning|et)?|vinterbading|kallbad(?:hus)?|eisbaden"),
    ("hav", "Hav og strand", r"hav(?:et)?|strand(?:en|e|er)?|kyst(?:en|er)?|kust(?:en)?|k[üu]ste|meer|ostsee|nordsee|østersøen|östersjön"),
    ("natur", "Vandring og natur", r"vandretur(?:e|en)?|vandring|vandra|tursti(?:er)?|fottur(?:er)?|wanderweg(?:e)?|wandern|nationalpark(?:en|er)?|natur(?:en|område|reservat|park)?"),
    ("soe-skov", "Sø og skov", r"sø(?:en|er)?|sj[øö](?:en|n|ar)?|see|seen|skov(?:en|e)?|skog(?:en|ar)?|wald|w[äa]lder"),
    ("ski", "Ski og sne", r"ski|skil[øö]b|skitur(?:er)?|skifahren|skid[åa]kning|langrend|langrenn|langlauf|sk[øö]jte(?:r|bane|banen|løb)?|skridsko(?:r)?|schlittschuh(?:laufen)?|sne|sn[øö]|schnee"),
    ("by-mad", "By og mad", r"byliv|bytur|storby|stadsliv|stadtbummel|madmarked(?:er)?|streetfood|restaurant(?:er|en|s)?|restaurang(?:er)?|café(?:er)?|kaf[eé](?:er)?|gastronomi|middag(?:en)?|buffet|nytårsmiddag"),
    ("kultur", "Kultur og museer", r"kultur|museum|museer|museet|museen|kunstmuseum|galleri(?:er)?|galerie|udstilling(?:er)?|utst[äa]llning(?:ar)?|ausstellung(?:en)?|koncert(?:er)?|konsert(?:er)?|konzert(?:e)?"),
    ("fest", "Fest og nytårsliv", r"fest(?:en|er)?|fyrværkeri|fyrverkeri|feuerwerk|silvester|nytårsliv|nytårsfest|nyårsfest|nyttårsfest|nedtælling(?:er)?|party"),
]
RO_ORD = r"arbejdsro|ro til arbejde|roligt|rolig|stilhed|stille|lugn(?:t)?|arbetsro|ruhig|ruhe"


def aktiviteter(f, januar=False):
    """Kun indholdstekst, aldrig links, priser, åbningstider eller stedets navn alene."""
    tekster_ = [f.get("pitch"), f.get("ro_tekst"), (f.get("nytaar") or {}).get("tekst")]
    tekster_ += [o.get(k) for o in f.get("oplevelser", []) for k in ("navn", "tekst")]
    # En nægtet eller lukket aktivitet er ikke noget, man kan lave.
    led = [s.strip() for t in tekster_ if t for s in re.split(r"[.!?;\n]|\bmen\b|\baber\b", LINK.sub(" ", t), flags=re.I)]

    def nævnt(ordliste):
        for s in led:
            for hit in re.finditer(r"\b(?:" + ordliste + r")\b", s, re.I):
                før, efter = s[:hit.start()], s[hit.end():]
                if re.search(r"\b(?:ingen?|intet|ikke|uden|uten|utan|inte|ej|kein\w*|ohne|nicht)\b(?:\s+\w+){0,3}\s*$", før, re.I):
                    continue
                if re.search(r"^\s+(?:(?:er|är|ist)\s+)?(?:lukket|st[äa]ngd|stengt|geschlossen|ikke tilgængelig)\b", efter, re.I):
                    continue
                return True
        return False

    valg = [(id_, navn_) for id_, navn_, ord_ in AKTIVITETER if not (januar and id_ == "fest") and nævnt(ord_)]
    if not valg and nævnt(RO_ORD):
        valg = [("arbejde-ro", "Kun arbejde og ro")]
    return [x[0] for x in valg], [x[1] for x in valg]


def normalisér(m, omr, hold_tid, nu=None):
    by = rens(m.get("by"))
    fid = fund_id(m.get("id") or rens(m.get("titel")) or "fund")
    pris, normal = heltal(m.get("samlet_pris_pr_person_dkk")), heltal(m.get("normalpris_pr_person_dkk"))
    if fid in NORMAL_UKENDT or (normal is not None and pris is not None and normal < pris):
        normal = None   # normalprisen dækker ikke samme vare som prisen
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
        # En pris i en valuta, som udbyderen kun viste på grund af stedet for tjekket, vises ikke. Kronerne står i pris_dkk_for_to.
        fremmed = str(o.get("valuta") or "").strip().upper() not in VALUTA_OK | {""}
        ov.append({"navn": rens(o.get("navn")), "url": url(o.get("url")), "booking_url": url(o.get("booking_url")),
                   "vaerelse": rens(o.get("vaerelse")), "naetter": rens(o.get("naetter")),
                   "pris_total": None if fremmed else tal(o.get("pris_total")), "valuta": None if fremmed else rens(o.get("valuta")),
                   "pris_dkk_for_to": for2, "pris_dkk_pp": None if for2 is None else int(round(for2 / 2)),
                   "ledighed": rens(o.get("ledighed")) or "ikke set", "tjekket": rens(o.get("tjekket")),
                   "tjekket_iso": tid(o.get("tjekket")), "kilde": rens(o.get("kilde")), "telefon": rens(o.get("telefon")),
                   "adresse": rens(o.get("adresse")), "note": rens(o.get("note")), "by": by})
        ov[-1]["ledig_status"] = ledig_status(ov[-1])
    ov = unik(ov, lambda o: (o["navn"], o["naetter"], o["booking_url"], o["pris_dkk_for_to"]))
    # Alternativer giver ikke et billigere ophold et bedre mærke. Flere rutestop kræver ledighed ved alle stop.
    grundlag = prisgrundlag(m, ov)
    bekr = bool(grundlag) and all(o["ledig_status"] == "bekraeftet" for o in grundlag)
    tredjepart = bool(grundlag) and all(o["ledig_status"] for o in grundlag) and not bekr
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
        "id": fid,
        "titel": rens(m.get("titel")) or by or "Uden titel", "land": land(m.get("land")),
        "by": by, "lat": lat, "lon": lon, "type": typ, "omraade": OMRAADE.get(omr, omr.capitalize()),
        "pitch": rens(m.get("pitch")), "hvorfor_billigt": rens(m.get("hvorfor_billigt")),
        "pris_pp": pris, "pris_est": None if pris is not None else overslag_pp(rens(m.get("regnestykke"))), "normal_pp": normal, "besparelse_pp": besp, "besparelse_pct": pct,
        "tilbud": bool(pct and pct >= TILBUD_PCT), "under_maal": pris is not None and pris <= MAAL_PP,
        "vurdering": None if v is None else max(1, min(10, int(round(v)))),
        "nytaar": kilde(m.get("nytaar")), "nytaarsdag": kilde(m.get("nytaarsdag")),
        "lockin": {"tekst": rens(lockin.get("tekst")), "steder": [s for s in steder if s["navn"]]},
        "oplevelser": opl, "overnatning": ov, "transport": tr,
        "ledig": bekr, "ledig_tredjepart": tredjepart,
        "kortophold": bekr and any("kortophold" in o["ledighed"].lower() for o in grundlag),
        "prisgrundlag": [ov.index(o) for o in grundlag],
        "ledig_tjekket_iso": min((o["tjekket_iso"] for o in grundlag if o["tjekket_iso"]), key=datetime.fromisoformat, default=None),
        "ledig_tjekket": next((o["tjekket"] for o in grundlag if o["tjekket"]), None),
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
    f["aktiviteter"], f["aktivitet_navne"] = aktiviteter(f, januar=omr == "feb")
    f["frist"], f["frist_tekst"] = frist_af(m)
    if not f["frist_tekst"]:
        # Den tidligste frist, der ikke er passeret, ud fra sætninger som "book senest 30. nov."
        kandidater = []
        for t in [f["hvorfor_billigt"], f["regnestykke"], f["pitch"]] + [x["note"] for x in ov + tr]:
            for s_ in SAETNING.split(t or ""):
                hit = FRIST_ORD.search(s_)
                if hit:
                    kandidater.append((dato(s_[hit.start():]) or dato(s_), s_))
        idag = (nu or datetime.now(timezone.utc)).astimezone(KBH).strftime("%Y-%m-%d")
        fremtid = sorted(k for k in kandidater if k[0] and k[0] >= idag)
        valgt = fremtid[0] if fremtid else next((k for k in kandidater if not k[0]), None)
        if valgt:
            f["frist"], f["frist_tekst"] = valgt
    # Et tilbud, hvor ledigheden ikke er bekræftet i udbyderens egen kalender, skal tjekkes af læseren selv.
    f["tjek_selv"] = m.get("tjek_selv") is True or tredjepart or ((f["tilbud"] or typ in ("roadtrip", "hytte"))
        and (pris is None or not ov or any(o["ledig_status"] != "bekraeftet" for o in ov)))
    f["tjek_noter"] = [x for x in f["ulemper"] if USIKKER.search(x) and PLADS.search(x)][:3] if f["tjek_selv"] else []
    if f["tjek_selv"] and not f["tjek_noter"]:
        f["tjek_noter"] = ["Ledigheden er ikke set." if not ov else next((
            "Set ledig hos tredjepart, ikke i udbyderens egen kalender." if o["ledig_status"] else o["ledighed"]
            for o in ov if o["ledig_status"] != "bekraeftet"), "Samlet pris er ikke set.")]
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
    elif f.get("pris_est") is not None:
        dele.append(f"Overslag ca. {kr(f['pris_est'])} kr. pr. person.")
    else:
        dele.append("Samlet pris pr. person er ukendt.")
    grund = f["hvorfor_billigt"] or f["pitch"]
    if grund:
        dele.append(SAETNING.split(grund)[0])
    if f["vurdering"] is not None:
        dele.append(f"Vurderet {f['vurdering']} ud af 10.")
    return " ".join(d if re.search(r"[.!?][)\"']?$", d) else d + "." for d in dele if d)   # hver del slutter med punktum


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
    return f"{d.day}. {MDR_KORT[d.month - 1]}"


def tjek_tekst(f):
    return "Bekræft pris og ledighed hos udbyderen" if f.get("ledig") else "Tjek selv, om der er plads"


def todo(f):
    ud = []
    grundlag = [f["overnatning"][i] for i in f["prisgrundlag"]]
    hoved = next((o["booking_url"] or o["url"] for o in grundlag if o["booking_url"] or o["url"]), None) or (f["kilder"] or [None])[0]
    if f["tjek_selv"]:
        ud.append({"tekst": tjek_tekst(f), "url": hoved, "haster": True, "tjek_selv": True,
                   "note": " ".join(x.rstrip(".") + "." for x in f["tjek_noter"])})
    if f["frist"] and f["frist_tekst"]:
        ud.append({"tekst": f"Book senest {kort_dato(f['frist'])}", "url": hoved, "haster": True, "note": f["frist_tekst"]})
    hast = lambda s: bool(HASTER.search(s or ""))
    for o in grundlag:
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
                    primaer = link or f["nytaar"]["kilde"] or (f["kilder"] or [None])[0]
                    flere = next((k.get("kilder", []) for k in (f["nytaar"], f["nytaarsdag"]) if k["kilde"] == primaer), [])
                    ud.append({"emne": emne, "tekst": s, "sted": f["titel"], "url": primaer, "kilder": flere})
    for x in ekstra:
        d = x if isinstance(x, dict) else {"tekst": x}
        t = rens(d.get("tekst") or d.get("navn"))
        if t:
            links = urls(d.get("url") or d.get("kilde"))
            links = list(dict.fromkeys(links + [u for x in lst(d.get("kilder")) for u in urls(x)]))
            ud.append({"emne": rens(d.get("emne")) or "Andet", "tekst": t, "sted": rens(d.get("sted")),
                       "url": links[0] if links else None, "kilder": links[1:]})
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
    """Optagne ture og ture langt over målet bagerst. Ellers bekræftet ledige først, derefter ro med bevis,
    oplevelse, kildebelagt nytårsliv og kendt totalpris, i den rækkefølge.

    Kildebelagt liv er et forslag, ikke en garanti for ledige pladser.
    Gamle fund uden dokumenteret ro bliver reserve.
    """
    ny = f["nytaar"]
    liv = bool(ny["kilde"] and any(
        re.search(r"fest|fyrværkeri|middag|menu|arrangement|nytårsskål|fællesskab|koncert|nedtælling|\bdj\b", s, re.I)
        and not re.search(r"ikke bekræftet|ingen bekræftet|intet.*bekræftet|ingen.*(?:fest|fyrværkeri)|ikke opfylder|forbudt", s, re.I)
        for s in SAETNING.split(ny["tekst"] or "")))
    return (optaget(f) or langt_over_maal(f), not f.get("ledig"),
            -(f["ro"] or 0) if f["ro_tekst"] else 0, -(f["oplevelse_score"] or 0), -int(liv),
            f["pris_pp"] if f["pris_pp"] is not None else float("inf"), -f["score"], f["id"])


def langt_over_maal(f):
    """Kendt pris eller overslag mere end 25 % over målet pr. person."""
    p = pris_eller_overslag(f)
    return p is not None and p > MAAL_PP * 1.25


def optaget(f):
    """Alle opholdene er optaget eller udsolgt ifølge udbyderens egen kalender. 'ikke ledighed' tæller ikke."""
    ov = f.get("overnatning") or []
    return bool(ov) and all(not er_ledig(o.get("ledighed"), o.get("naetter")) and re.search(r"\b(?:optaget|udsolgt|utilgængelig)|\bikke ledig(?!hed)",
                                                                           o.get("ledighed") or "", re.I) for o in ov)


def pris_eller_overslag(f):
    return f["pris_pp"] if f["pris_pp"] is not None else f.get("pris_est")


def bedste(fund, n=3):
    """Højst ét bud pr. by og type i rækkefølgen fra prioritet(). Optagne ture og ture langt over målet kommer sidst."""
    ud, set_ = [], set()
    for f in sorted(fund, key=prioritet):
        k = ((f["by"] or f["id"]).lower(), f["type"])
        if k not in set_:
            set_.add(k)
            ud.append(f["id"])
        if len(ud) == n:
            break
    return ud


def vask(v):
    """Sidste sikring før udskrivning. ISO-tider bliver dansk tid, og tekst med spor af stedet for tjekket renses igen."""
    if isinstance(v, dict):
        return {k: vask(x) for k, x in v.items()}
    if isinstance(v, list):
        return [y for y in map(vask, v) if y is not None]
    if not isinstance(v, str):
        return v
    if TS.fullmatch(v.strip()):
        return tid(v) or v
    return ("\n".join(rens(x) or "" for x in v.splitlines()).strip() or None) if privat(v) else v


def byg(stier, nu=None, bilag_stier=None):
    """bilag_stier er fx {"planer": sti, "praktisk": sti, "planb": sti}. Manglende filer springes over."""
    stier, nu = list(stier), (nu or datetime.now(timezone.utc)).astimezone(KBH)
    KURSER.clear()   # kildernes egne omregninger af en anden valuta, fx "omregnet med ECB 27.11 til 3,7 kr pr. XXX"
    for sti in stier + [s for s in (bilag_stier or {}).values() if s]:
        try:
            KURSER.update({k: tal(v) for v, k in KURS.findall(pathlib.Path(sti).read_text(encoding="utf-8")) if k not in VALUTA_OK})
        except OSError:
            pass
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
        omr = p.parent.name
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
    tider = [x["tjekket_iso"] for f in fund for x in f["overnatning"] + f["transport"] if x["tjekket_iso"]]
    tider = sorted((t for t in tider if datetime.fromisoformat(t) <= nu), key=datetime.fromisoformat)   # intet er tjekket i fremtiden
    # Billigste ledige tur, kun blandt bekræftet ledige, der ikke er optaget. Pris eller overslag.
    billigst = min((f for f in fund if f["ledig"] and not optaget(f) and pris_eller_overslag(f) is not None),
                   key=lambda f: (pris_eller_overslag(f), f["pris_pp"] is None), default=None)
    stoerst = max((f for f in fund if f["besparelse_pp"]), key=lambda f: f["besparelse_pp"], default=None)
    data = {
        "bygget": nu.isoformat(timespec="seconds"),
        "tilbud_pct": TILBUD_PCT, "maal_pp": MAAL_PP,
        "noegletal": {
            "antal": len(fund), "antal_tilbud": sum(f["tilbud"] for f in fund), "antal_ledige": sum(f["ledig"] for f in fund),
            "dubletter_fjernet": dubletter,
            "billigst": billigst and {"pris_pp": pris_eller_overslag(billigst), "overslag": billigst["pris_pp"] is None,
                                      "id": billigst["id"], "titel": billigst["titel"]},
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
    for nogle, sti in (bilag_stier or {}).items():
        v = bilag(sti, nogle) if sti else None
        if v is not None:
            data[nogle] = v
    ids = {f["id"] for f in fund}
    for p in data.get("planer") or []:
        if isinstance(p, dict) and p.get("id") not in ids:
            print(f"Plan uden fund med samme id: {p.get('id')}", file=sys.stderr)
    return vask(data)


def landnavn(kode):
    navne = {v: k.capitalize() for k, v in LANDE.items()}
    return " og ".join(navne.get(x, x) for x in re.split(r"[/,]\s*", kode or "") if x) or None


def stempel(iso):
    d = datetime.fromisoformat(iso).astimezone(KBH)
    return f"{d.day}. {MDR_KORT[d.month - 1]} {d.year} kl. {d:%H.%M}"


def ledig_maerke(f):
    """Mærket for ledighed. Kun udbyderens egen kalender giver 'Ledig ifølge kalender'."""
    if f.get("ledig"):
        return "Ledig ifølge kalender, kortophold skal aftales" if f.get("kortophold") else "Ledig ifølge kalender"
    return "Set ledig hos tredjepart" if f.get("ledig_tredjepart") else ""


def ledig_tekst(f):
    if not ledig_maerke(f):
        return ""
    return f"{ledig_maerke(f)}, tjekket {vis_tid(f['ledig_tjekket_iso']) if f.get('ledig_tjekket_iso') else f.get('ledig_tjekket') or 'uden oplyst tidspunkt'}."


def flad(v):
    """Tekst af en værdi fra planer, praktisk eller plan B."""
    if isinstance(v, dict):
        return ". ".join(flad(x) for x in v.values() if flad(x))
    if isinstance(v, list):
        return "; ".join(flad(x) for x in v if flad(x))
    if isinstance(v, str) and TS.fullmatch(v) and tid(v):
        return vis_tid(tid(v))
    if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):   # ren dato som '31. dec.'
        return kort_dato(v)
    return "" if v is None else f"{v:,.0f}".replace(",", ".") if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def md_bilag(data):
    L = []
    planer = [p for p in data.get("planer") or [] if isinstance(p, dict)]
    if planer:
        L += ["## Fire færdige planer", "", "Valgt blandt bekræftet ledige fund med dokumenteret arbejdsplads og pris nær målet.", ""]
        for p in planer:
            L += [f"### {flad(p.get('titel')) or p.get('id')}", "", flad(p.get("hvorfor")), ""]
            L += [f"- Nat for nat, {flad(n)}" for n in p.get("nat_for_nat") or []]
            L += [f"- Nytårsaften. {flad(p.get('nytaarsaften'))}"] if p.get("nytaarsaften") else []
            budget = [b for b in p.get("budget") or [] if isinstance(b, dict)]
            ukendte = [flad(b.get("post")) for b in budget if b.get("pr_person_dkk") is None]
            L += [f"- Budget, {flad(b.get('post'))}, " + ("pris ukendt." if b.get("pr_person_dkk") is None else f"{kr(b['pr_person_dkk'])} kr. pr. person.") for b in budget]
            if ukendte:
                kendt = sum(b["pr_person_dkk"] for b in budget if isinstance(b.get("pr_person_dkk"), (int, float)))
                L += [f"- Kendte udgifter ca. {kr(kendt)} kr. pr. person plus ukendte udgifter. " + ", ".join(ukendte) + "."]
            else:
                L += [f"- I alt {kr(p.get('i_alt_pr_person_dkk'))} kr. pr. person."]
            L += [f"- Book {i}. {flad(b)}" for i, b in enumerate(p.get("book") or [], 1)] + [f"- Forbehold. {flad(x)}" for x in p.get("forbehold") or []] + [""]
    b = data.get("planb")
    if isinstance(b, dict):
        L += ["## Plan B, flyttebil efter nytår", "", f"### {flad(b.get('titel'))}", "", flad(b.get("hvorfor")), "", f"- Datoer. {flad(b.get('datoer'))}"]
        L += [f"- Rute, {flad(x)}" for x in b.get("rute") or []] + [f"- Transport, {flad(x)}" for x in b.get("transport") or []]
        L += [f"- Camper. {flad(b.get('camper'))}"] + [f"- Budget, {flad(x)}" for x in b.get("budget") or []]
        L += [f"- I alt {flad(b.get('i_alt_pr_person_dkk')) or 'ukendt'} kr. pr. person."] + [f"- Forbehold. {flad(x)}" for x in b.get("forbehold") or []] + [""]
    pr = data.get("praktisk")
    if isinstance(pr, dict):
        L += ["## Praktisk for bilturen", ""]
        L += [f"- {flad(r.get('land'))}, {flad(r.get('emne'))}. {flad(r.get('tekst'))} Kilde {flad(r.get('kilde'))}, tjekket {flad(r.get('tjekket'))}."
              for r in pr.get("regler") or [] if isinstance(r, dict)]
        L += ["- Pakkeliste. " + "; ".join(flad(x) for x in pr.get("pakkeliste") or [])] if pr.get("pakkeliste") else []
        klok = lambda t: flad(t).replace(":", ".") or "ukendt"
        L += [f"- Dagslys, {flad(x.get('sted'))} {flad(x.get('dato'))}, sol op kl. {klok(x.get('solop'))} og ned kl. {klok(x.get('solned'))}."
              for x in pr.get("dagslys") or [] if isinstance(x, dict)]
        L += ([f"- Mad. {flad(pr.get('mad'))}"] if pr.get("mad") else []) + [""]
        if pr.get("beskeder"):
            L += ["## Beskeder til udlejere", ""]
            for x in pr["beskeder"]:
                if isinstance(x, dict):
                    L += [f"### {flad(x.get('sprog')).capitalize()}, {flad(x.get('emne'))}", "", flad(x.get("tekst")), ""]
    return L


def md(data):
    L = ["# Nytår 2026, alle fund", "",
         f"Bygget {stempel(data['bygget'])}. Alle tider er dansk tid. Intet er booket. Kendte priser og ledighed har tidspunkt ved fundet. Ukendte priser og ledighed står som ikke set. Bekræft hos udbyderen før booking. Kroner er omregnet med ECB's kurser fra 27. nov. 2026.",
         "", "Siden med filtre og stjerner ligger på https://karstenskj.github.io/relocation-watch/#nytaar", ""]
    by_id = {f["id"]: f for f in data["fund"]}
    L += ["## Bedste bud", "", "Bekræftet ledige først, derefter ro til arbejde, oplevelse, nytårsliv med kilde og samlet pris. Optagne ture og ture langt over målet står bagerst. Tidligere fund er reserve. Buddene kræver fortsat bekræftelse af pris og ledighed.", ""]
    for i, fid in enumerate(data["bedste"], 1):
        f = by_id[fid]
        L.append(f"{i}. {f['titel']}. {ledig_tekst(f)} {f['begrundelse']}".replace(".  ", ". ") + (f" {tjek_tekst(f)}. " + " ".join(f["tjek_noter"]) if f["tjek_selv"] else ""))
    L += [""] + md_bilag(data)
    L += [f"## Alle fund ({len(data['fund'])})", ""]
    link = lambda u, t="link": f"[{t}]({u})" if u else ""
    for f in data["fund"]:
        L += [f"### {f['titel']}", ""]
        L.append(f"- {', '.join(x for x in (f['by'], landnavn(f['land']), f['type'], f['omraade']) if x)}. Vurdering {f['vurdering'] or 'ukendt'} ud af 10.")
        if ledig_tekst(f):
            L.append(f"- {ledig_tekst(f)}")
        pris = f"{kr(f['pris_pp'])} kr." if f["pris_pp"] is not None else f"overslag ca. {kr(f['pris_est'])} kr." if f["pris_est"] is not None else "ukendt"
        L.append(f"- Pris pr. person {pris}, normalpris {kr(f['normal_pp'])}" + (" kr." if f["normal_pp"] is not None else "")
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
            L.append(f"- {tjek_tekst(f)}. " + " ".join(f["tjek_noter"]))
        for navn, v in [("Kort fortalt", f["pitch"]), ("Hvorfor billigt", f["hvorfor_billigt"]), ("Frist", f["frist_tekst"])]:
            if v:
                L.append(f"- {navn}. {v}")
        for navn, k in [("Nytårsaften", f["nytaar"]), ("Nytårsdag", f["nytaarsdag"])]:
            if k["tekst"]:
                L.append(f"- {navn}. {k['tekst']} " + " ".join(link(u, 'kilde') for u in [k['kilde']] + k.get('kilder', []) if u))
        if f["lockin"]["tekst"] or f["lockin"]["steder"]:
            L.append(f"- Arbejde. {f['lockin']['tekst'] or ''}".rstrip())
            for s in f["lockin"]["steder"]:
                L.append(f"  - {s['navn']}. Åbent 29. til 31. dec. {s['aabent'] or 'ukendt'}. Pris {s['pris'] or 'ukendt'}. {link(s['url'])}".rstrip())
        for o in f["oplevelser"]:
            L.append(f"- Oplevelse, {o['navn']}. {o['tekst'] or ''} Pris {o['pris'] or 'ukendt'}. Åbent {o['aabent'] or 'ukendt'}. {link(o['url'])}".rstrip())
        for o in f["overnatning"]:
            pris = f"{kr(o['pris_dkk_for_to'])} kr. for to" if o["pris_dkk_for_to"] is not None else "pris ukendt"
            L.append(f"- Overnatning, {o['navn']}, {o['naetter'] or 'nætter ukendt'}. {o['vaerelse'] or ''}. {pris}"
                     + (f" ({o['pris_total']:g} {o['valuta']})" if o["pris_total"] is not None and o["valuta"]
                        and not (o["valuta"] == "DKK" and o["pris_total"] == o["pris_dkk_for_to"]) else "")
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
        L.append(f"- {x['emne']}, {x['sted'] or ''}. {x['tekst']} " + " ".join(link(u, 'kilde') for u in [x['url']] + x.get('kilder', []) if u))
    L += ["", "## Det siger unge selv", ""]
    for x in data["unge_siger"]:
        L.append(f"- {x['kilde'] or 'Kilde'}. {x['tekst']} {link(x['url'])}".rstrip())
    L += ["", "## Fravalgt", ""]
    for x in data["droppet"]:
        L.append(f"- {x['navn']} ({x['omraade']}). {x['grund'] or 'Ingen grund skrevet.'}")
    L += ["", "## Tidligere rapport", "", "Arbejdsture i januar til marts, uden nytår. https://github.com/Karstenskj/ture/blob/main/noter/2026-11-billig-arbejdstur-jan-mar.md", ""]
    tekst = re.sub(r"\bukendt kr\.", "ukendt", "\n".join(l.rstrip() for l in L))
    return re.sub(r"\.\s+\.", ".", tekst)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("filer", nargs="*")
    rod = pathlib.Path(__file__).resolve().parent.parent
    ap.add_argument("--out", default=str(rod / "nytaar.json"))
    ap.add_argument("--md", default=None)
    for nogle in ("planer", "praktisk", "planb"):
        ap.add_argument(f"--{nogle}", default=str(rod / "nytaar-kilder" / f"{nogle}.json"))
    ap.add_argument("--biler", default=None)
    a = ap.parse_args(argv)
    filer = a.filer or [rod / "nytaar-kilder" / omr / "resultat.json" for omr in OMRAADE if omr != "feb"]
    data = byg(filer, bilag_stier={"planer": a.planer, "praktisk": a.praktisk, "planb": a.planb})
    if a.biler and pathlib.Path(a.biler).exists():
        data["biler"] = bilag(a.biler, "biler")
    pathlib.Path(a.out).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if a.md:
        pathlib.Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.md).write_text(md(data), encoding="utf-8")
    n = data["noegletal"]
    print(f"{n['antal']} fund ({n['antal_ledige']} bekræftet ledige, {n['antal_tilbud']} tilbud, {n['dubletter_fjernet']} dubletter fjernet), "
          f"{len(data['droppet'])} fravalgt, {len(data['todo'])} at booke"
          + "".join(f", {k} med" for k in ("planer", "praktisk", "planb") if k in data) + f". Skrev {a.out}")


if __name__ == "__main__":
    main()
