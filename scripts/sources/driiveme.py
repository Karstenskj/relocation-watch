"""DriiveMe, hele den offentlige liste over 1 euro-ture, side for side.

Listen på /en-GB/component/transport-list?page=N kan læses uden login. Der er 20 kort pr. side,
og den kan ikke filtreres på land uden login, så hele listen bladres igennem skånsomt: højst
60 kald inklusive robots.txt, mindst 2 sekunder mellem kaldene, og vi stopper ved første tomme side.

Første side har også kortdata (POIS_TRANSPORTS) med koordinater og et link til hvert opslag. De
andre sider har ingen kortdata og intet opslagsnummer, så id'et bygges altid af rute, datoer og bil,
og et opslag beholder sit id, når det rykker fra side 2 til side 1. Koordinaterne bruges kun til at
springe ture over, der helt sikkert ligger langt fra Danmark. Ukendte stednavne fra listen kommer
kun på listen over ukendte navne, hvis koordinaten ligger nær Danmark, så de mange små franske byer
ikke fylder den. Selve vurderingen sker som for alle andre kilder med ends() og stedlisten.
Opslagssiden kræver login, så den læses ikke. Svarer DriiveMe med en HTTP-fejl (fx 429 for mange
kald), stopper kilden, og de gamle opslag beholdes til næste kørsel.

Aldersgrænsen kan ikke bekræftes. DriiveMe's lejevilkår (GB, sep. 2023) siger, at den afhænger af
udlejer og biltype, så hvert opslag får «Tjek alder og kørekortsår».
"""
import datetime
import html as H
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import common
from common import assess, build_deal, da, ends, money, slug
from source_reader import SourceReader

SOURCE = "driiveme-auto"
LABEL = "DriiveMe"
BASE = "https://www.driiveme.com"
LIST = BASE + "/en-GB/component/transport-list?page={}"
MAX_CALLS = 60          # inklusive robots.txt
PAUSE = 5.0             # sekunder mellem kald til samme vært (DriiveMe svarede 429 ved tæt læsning)
CHECK_AGE = "Tjek alder og kørekortsår"
CURRENCIES = {"€": "EUR", "£": "GBP", "CHF": "CHF", "kr": "DKK"}
# En tur kan kun ligge inden for 300 km af Danmark (uden Bornholm), hvis en ende er inde i denne
# kasse. Danmark spænder ca. 54,6 til 57,8 grader nord og 8,1 til 12,7 grader øst. Kassen har god
# margen, så den aldrig sorterer et sted i zonen fra. Alt indenfor vurderes med stedlisten.
BOX = (51.0, 61.5, 1.5, 20.0)
LABELS_DA = {"More than 24h": "Bilen kan beholdes mere end 24 timer"}

LAST_OTHER = None
LAST_TOTAL = 0
LAST_PAGES = 0
LAST_CALLS = 0
PARTIAL = None


def _text(s):
    return re.sub(r"\s+", " ", H.unescape(s or "")).strip()


def _date(s):
    day, month, year = s.split("/")
    return datetime.date(int(year), int(month), int(day)).isoformat()


def _place(block, cls):
    """Bynavnet på kortet og adressens by fra title, fx ('Marseille (Nord)', '13450 Grans')."""
    m = re.search(rf'<span class="{cls}">\s*<span([^>]*)>([^<]*)</span>', block)
    if not m:
        return None, None
    title = re.search(r'title="([^"]*)"', m[1])
    return _text(m[2]) or None, _text(title[1]) if title else ""


def parse_cards(page):
    """Alle kort på én side. Tom liste, hvis siden er DriiveMe's tomme side."""
    parts = re.split(r'<div class="block-trajet filtr-item">', page)[1:]
    rows = []
    for block in parts:
        frm, frm_title = _place(block, "departure")
        to, to_title = _place(block, "arrival")
        valid = re.search(r"Valid between (\d{2}/\d{2}/\d{4}) and (\d{2}/\d{2}/\d{4})", block)
        if not (frm and to and valid):
            raise ValueError("Et kort hos DriiveMe mangler rute eller datoer")
        options = [_text(t) for t in re.findall(r'class="item"[^>]*title="([^"]*)"', block)]
        price = re.search(r'class="price">([^<]*)<', block)
        vehicle = re.search(r'cell-vehicle">.*?<img[^>]*?alt="([^"]*)"', block, re.S)
        kind = re.search(r'name="filterVehiculeValue" value="([^"]*)"', block)
        until = re.search(r"Offer ends on<br/?>\s*(\d{2}/\d{2}/\d{4})(?:\s+(\d{2}:\d{2}))?", block)
        rows.append({
            "from": frm, "fromTitle": frm_title, "to": to, "toTitle": to_title,
            "validFrom": _date(valid[1]), "validTo": _date(valid[2]),
            "labels": [_text(x) for x in re.findall(r'class="label label-[a-z]+"[^>]*>([^<]*)<', block)],
            "options": options,
            "price": _text(price[1]) if price else None,
            "vehicle": _text(vehicle[1]) if vehicle else None,
            "kind": _text(kind[1]) if kind else None,
            "offerEnds": (f"{_date(until[1])} {until[2] or ''}".strip() if until else None),
        })
    if not rows and "list-trajet-has-more" not in page:
        raise ValueError("DriiveMe viste hverken tilbudskort eller den tomme side")
    return rows


def parse_pois(page):
    """Koordinater og opslagsnummer pr. kort fra sidens kortdata, i samme rækkefølge som kortene."""
    m = re.search(r"POIS_TRANSPORTS\s*=\s*(\[.*?\]);\s*</script>", page, re.S)
    if not m:
        return []
    out = []
    for item in json.loads(m[1]):
        tip = (item.get("a") or {}).get("tooltip") or ""
        href = re.search(r'href="([^"]*-details-(\d+)\.html)"', tip)
        names = re.search(r'<span class="gray">(.*?)<br>(.*?)</span>', tip, re.S)
        out.append({
            "a": (item["a"].get("lat"), item["a"].get("lng")),
            "b": ((item.get("b") or {}).get("lat"), (item.get("b") or {}).get("lng")),
            "url": BASE + href[1] if href else None, "key": href[2] if href else None,
            "names": (_text(names[1]), _text(names[2])) if names else None,
        })
    return out


def attach(rows, pois):
    """Kortdata til hvert kort. Passer de kort for kort, bruges rækkefølgen.

    Ellers matches kun ruter, der står én gang på siden både i kortene og i kortdata, så et
    opslag aldrig får et andet opslags nummer. Resten vurderes på navnene alene.
    """
    if len(pois) == len(rows) and all(p["names"] == (r["from"], r["to"]) for p, r in zip(pois, rows)):
        return pois
    names = [(r["from"], r["to"]) for r in rows]
    found = {}
    for p in pois:
        found.setdefault(p["names"], []).append(p)
    return [found[n][0] if names.count(n) == 1 and len(found.get(n, [])) == 1 else None for n in names]


def in_box(point):
    lat, lng = point if point else (None, None)
    if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
        return True             # ingen koordinat, så stedlisten må afgøre det
    return BOX[0] <= lat <= BOX[1] and BOX[2] <= lng <= BOX[3]


def _town(title):
    """'60730 Sainte-Geneviève' -> 'Sainte-Geneviève'."""
    return re.sub(r"^\s*(?:[A-Z]{1,3}-)?\d{3,6}\s+", "", title or "").strip()


def _known(name):
    return bool(name) and (common.is_dk_city(name) or common.locate(name) is not None)


def resolve(label, title, near):
    """Det navn, stedlisten kender: først DriiveMe's bynavn, så adressens by.

    Ukendte navne kommer kun på listen over ukendte stednavne, hvis stedet kan ligge i zonen.
    """
    before = set(common.UNKNOWN)
    name = next((n for n in (label, _town(title)) if _known(n)), None)
    common.UNKNOWN.clear()
    common.UNKNOWN.update(before)
    if name is None and near:
        common.UNKNOWN.add(label)
    return name


def row_key(row):
    """Samme id på alle sider: rute, gyldighed og bil."""
    return slug(f"{row['from']}-{row['to']}-{row['validFrom']}-{row['validTo']}-{row['vehicle']}")


def money_parts(text):
    if not text:
        return None, None
    m = re.search(r"\d+(?:[.,]\d+)?", text)
    cur = next((c for s, c in CURRENCIES.items() if s in text), None)
    return (float(m[0].replace(",", ".")) if m else None), cur


def deal_from(w, now, row, poi):
    near_a = in_box(poi["a"]) if poi else True
    near_b = in_box(poi["b"]) if poi else True
    if poi and not (near_a or near_b):
        return None
    frm = resolve(row["from"], row["fromTitle"], near_a and poi is not None)
    to = resolve(row["to"], row["toTitle"], near_b and poi is not None)
    wanted = set(common.UNKNOWN)
    e = ends(w, frm or row["from"], to or row["to"])
    common.UNKNOWN.intersection_update(wanted)    # ends() må ikke lægge navne til på egen hånd
    if not e["direction"]:
        return None

    hours = next((int(m[1]) for o in row["options"] for m in [re.match(r"(\d+) rental hours?", o)] if m), None)
    seats = next((int(m[1]) for o in row["options"] for m in [re.match(r"(\d+) seats?", o)] if m), None)
    extra = [o for o in row["options"] if not re.match(r"\d+ (?:rental hours?|seats?)$", o)]
    km = next((o for o in extra if re.search(r"\bkm\b|kilomet|mileage", o, re.I)), None)
    fuel = next((o for o in extra if re.search(r"fuel|petrol|diesel|tank", o, re.I)), None)
    extra = [o for o in extra if o not in (km, fuel)]
    days = math.ceil(hours / 24) if hours else None
    amount, cur = money_parts(row["price"])
    per_day = round(amount / (days or 1), 2) if amount is not None else None

    a = assess(w, row["validFrom"], row["validTo"], days, per_day, cur, e["direction"],
               zone=e["zone"], count=1)
    a["fitReason"] = a["fitReason"].replace("Tjek aldersgrænsen.", CHECK_AGE + ".")
    key = row_key(row)
    vf, vt = datetime.date.fromisoformat(row["validFrom"]), datetime.date.fromisoformat(row["validTo"])
    detail = f"Turen skal ligge mellem {da(vf)} og {da(vt)}."
    if hours:
        detail += f" Lejetid {hours} timer."
    if row["offerEnds"]:
        ends_on = datetime.date.fromisoformat(row["offerEnds"][:10])
        detail += f" Opslaget udløber {da(ends_on)}" + (f" kl. {row['offerEnds'][11:]}." if row["offerEnds"][11:] else ".")
    notes = ["Automatisk aflæst fra DriiveMe's offentlige liste. Opslaget og bookingen kræver login."]
    labels = [LABELS_DA.get(x, x) for x in row["labels"]]
    if labels:
        notes.append(". ".join(labels) + ".")
    if extra:
        notes.append("Står også på opslaget " + ", ".join(extra) + ".")
    if not km:
        notes.append("Kilometergrænsen står ikke på listen.")
    vehicle = row["vehicle"] or row["kind"] or "Bil"
    return build_deal(
        w, now, a, id=f"driiveme-{key}", source=SOURCE, provider="DriiveMe", platform=LABEL,
        url=(poi or {}).get("url") or LIST.format(1), vehicle=vehicle,
        vehicleType="van" if re.match(r"van|truck|utility", row["kind"] or vehicle, re.I) else "sedan",
        sleeps=None, canSleepIn=False, route=f"{row['from']} → {row['to']}",
        pickupCity=row["from"], dropoffCity=row["to"],
        pickupCountry=e["fromCountry"], dropoffCountry=e["toCountry"], days=days,
        price=(f"{money(amount, cur)} for hele turen" if cur else (row["price"] or "Pris ikke oplyst")),
        pricePerDay=per_day if cur else None, currency=cur,
        totalCost=(f"{money(amount, cur)} plus brændstof og vejafgift" if cur else None),
        fuel=fuel or "ikke inkluderet ifølge DriiveMe's lejevilkår", kmLimit=km,
        minAge=None, minAgeNote=CHECK_AGE + ". Ifølge DriiveMe's lejevilkår afhænger aldersgrænsen af udlejer og biltype.",
        licenseYears=None, youngDriverFee="ikke bekræftet",
        availability={"from": row["validFrom"], "to": row["validTo"],
                      "spaces": f"1 bil, {seats} sæder" if seats else "1 bil",
                      "confidence": "liste", "detail": detail},
        notes=" ".join(notes),
    )


def fetch_deals(w, now, reader=None):
    global LAST_OTHER, LAST_TOTAL, LAST_PAGES, LAST_CALLS, PARTIAL
    LAST_OTHER, LAST_TOTAL, LAST_PAGES, LAST_CALLS, PARTIAL = None, 0, 0, 0, None
    reader = reader or SourceReader(max_calls=MAX_CALLS, pause=PAUSE)
    out, seen, previous, page = [], set(), None, 0
    while True:
        page += 1
        if reader.calls >= reader.max_calls:
            PARTIAL = [f"stoppet efter {page - 1} sider ved kaldeloftet"]
            break
        try:
            html_page = reader.read(LIST.format(page))
        except RuntimeError:            # kaldeloftet nået midt i et genforsøg
            if page == 1:
                raise
            PARTIAL = [f"stoppet efter {page - 1} sider ved kaldeloftet"]
            break
        rows = parse_cards(html_page)
        if not rows:
            break
        LAST_PAGES = page
        pois = attach(rows, parse_pois(html_page))
        keys = [row_key(r) for r in rows]
        if keys == previous:
            raise ValueError("DriiveMe gav samme side igen, så listen bladres ikke rigtigt")
        previous = keys
        for row, poi, key in zip(rows, pois, keys):
            if key in seen:         # listen kan flytte sig, mens vi bladrer
                continue
            seen.add(key)
            deal = deal_from(w, now, row, poi)
            if deal:
                out.append(deal)
    LAST_TOTAL = len(seen)
    LAST_OTHER = LAST_TOTAL - len(out)
    LAST_CALLS = reader.calls
    return out


if __name__ == "__main__":
    from common import ROOT
    w = json.loads((ROOT / "data.json").read_text())["window"]
    for deal in fetch_deals(w, "test"):
        print(deal["fit"], "|", deal["route"], "|", deal["price"], "|", deal["fitReason"])
    print("opslag i alt", LAST_TOTAL, "| i zonen", LAST_TOTAL - LAST_OTHER, "| sider", LAST_PAGES,
          "| HTTP-kald", LAST_CALLS, "| delvist", PARTIAL)
