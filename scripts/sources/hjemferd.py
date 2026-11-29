"""Hjemferds offentlige kort og indlejrede detaljer, uden login eller booking."""
import datetime
import re
from urllib.parse import urljoin

from common import assess, build_deal, d, ends
from source_reader import SourceReader
from sources.public_html import Document

SOURCE = "hjemferd-auto"
LABEL = "Hjemferd"
PAGE = "https://www.hjemferd.no/finn-bil"
LAST_TOTAL = LAST_ZONE = LAST_OTHER = None
LAST_CALLS = 0


def date(value):
    if not value:
        return None
    # Ingen udledning af år eller manglende datoer fra dags dato.
    return datetime.datetime.strptime(value.split()[0], "%d.%m.%Y").date().isoformat()


def parse(page):
    root = Document(page).root
    cards = root.find("article", "hf-car-card--public")
    if not cards:
        if re.search(r"\b0 biler\b", root.text()) and "Finn ledige biler" in root.text():
            return []
        raise ValueError("Hjemferds tilbudskort blev ikke fundet")
    details = {n.attrs["data-detail-id"]: n for n in root.find(cls="hf-detail")
               if n.attrs.get("data-detail-id")}
    rows = {}
    for card in cards:
        links = [n for n in card.find("a") if n.attrs.get("data-car-detail")]
        routes = card.find(cls="hf-car-card__route")
        if len(links) != 1 or len(routes) != 1:
            raise ValueError("Hjemferd mangler rute eller link")
        key = links[0].attrs["data-car-detail"]
        detail = details.get(key)
        if detail is None:
            raise ValueError("Hjemferd mangler detaljer til et kort")
        names = [n.text() for n in routes[0].find("span")]
        if len(names) != 2 or not all(names):
            raise ValueError("Hjemferd mangler en ruteende")
        facts = {}
        for dl in detail.find("dl", "hf-detail-facts"):
            for item in dl.find("div"):
                dt, dd = item.find("dt"), item.find("dd")
                if len(dt) == len(dd) == 1:
                    facts[dt[0].text()] = dd[0].attrs.get("data-age-display") or dd[0].text()
        age = facts.get("Aldersgrense", "")
        age_match = re.fullmatch(r"(\d+)\s*år", age)
        seats = facts.get("Antall seter", "")
        included = sorted({n.text() for n in detail.find(cls="hf-card-cost")})
        terms = " ".join(n.text() for n in detail.find(cls="hf-detail-terms"))
        fee = re.search(r"Gebyr ved manglende oppmøte:\s*([\d\s]+)\s*kr", terms)
        rows[key] = dict(id=key, frm=names[0], to=names[1],
                         url=urljoin(PAGE, links[0].attrs["href"]),
                         pf=date(facts.get("Ledig fra")), pt=date(facts.get("Må hentes før")),
                         license=facts.get("Førerkort") or None,
                         seats=int(seats) if seats.isdigit() else None,
                         min_age=int(age_match[1]) if age_match else None,
                         vehicle=facts.get("Biltype"), included=included,
                         no_show=int("".join(fee[1].split())) if fee else None)
    return list(rows.values())


def fetch_deals(w, now, reader=None):
    global LAST_TOTAL, LAST_ZONE, LAST_OTHER, LAST_CALLS
    LAST_TOTAL = LAST_ZONE = LAST_OTHER = None
    LAST_CALLS = 0
    reader = reader or SourceReader(max_calls=20)
    rows = parse(reader.read(PAGE))
    out = []
    for row in rows:
        e = ends(w, row["frm"], row["to"], "NO", "NO")
        if not e["direction"]:
            continue
        requirements = []
        if row["license"] != "B":
            requirements.append(f"Kræver kørekort {row['license']}, som skal bekræftes"
                                if row["license"] else "Kørekortskravet er ikke oplyst")
        if row["min_age"] is None:
            requirements.append("Alderskravet er ikke oplyst")
        requirements.append("Pris, lejetid og accept af dansk kørekort skal bekræftes")
        if row["seats"] is None:
            requirements.append("Antal sæder skal bekræftes")
        reason = ". ".join(requirements) + "."
        a = assess(w, row["pf"], row["pt"], None, None, None,
                   e["direction"], zone=e["zone"])
        # Kendte afvisningsgrunde bevares. Resten kræver bekræftelse.
        if row["min_age"] is not None and row["min_age"] > w["maxMinAge"]:
            a.update(fit="nej", fitReason="Alderskravet overstiger søgningens grænse. " + reason)
        elif row["seats"] is not None and row["seats"] < w["pax"]:
            a.update(fit="nej", fitReason="Bilen har for få sæder. " + reason)
        elif row["pt"] and d(row["pt"]) < d(w["pickupFrom"]) - datetime.timedelta(days=w.get("nearMissDays", 5)):
            a.update(fit="nej", fitReason="Afhentningsfristen ligger før søgevinduet. " + reason)
        elif row["pf"] and d(row["pf"]) > d(w["pickupTo"]) + datetime.timedelta(days=w.get("nearMissDays", 5)):
            a.update(fit="nej", fitReason="Tidligste afhentning ligger efter søgevinduet. " + reason)
        else:
            a.update(fit="ukendt", fitReason=reason)
        a.update(state="ukendt", plan=None,
                 yourPlan="Bekræft dato, pris, kørekort og lejetid hos udbyderen")
        costs = row["included"]
        fuel = ("Brændstof og strøm inkluderet" if "Drivstoff/strøm" in costs else
                "Kun brændstof eller strøm ved afhentning inkluderet" if "På tanken/strøm" in costs
                else "Brændstof og strøm ikke bekræftet")
        included = [fuel]
        if "Bompenger" in costs:
            included.append("Vejafgifter inkluderet")
        if "Ferjer" in costs:
            included.append("Færger inkluderet")
        notes = ". ".join(included) + ". Booking kræver konto og udbyderens godkendelse."
        if row["license"]:
            notes += f" Kræver kørekort {row['license']}."
        if row["seats"] is not None:
            notes += f" {row['seats']} sæder."
        if row["no_show"] is not None:
            notes += f" Gebyr ved udeblivelse {row['no_show']} kr. ifølge kilden."
        vehicle = {"Personbil": "Personbil", "El-bil": "Elbil", "SUV": "SUV", "Varebil": "Varevogn"}.get(row["vehicle"], "Køretøj")
        out.append(build_deal(
            w, now, a, id="hjemferd-" + row["id"], source=SOURCE, provider=LABEL,
            platform=LABEL, url=row["url"], vehicle=vehicle,
            vehicleType="van" if row["vehicle"] == "Varebil" else "sedan",
            route=f"{row['frm']} → {row['to']}", pickupCity=row["frm"], dropoffCity=row["to"],
            pickupCountry="NO", dropoffCountry="NO", seats=row["seats"],
            licenseClass=row["license"], minAge=row["min_age"], minAgeNote="Bekræft førerkrav hos udbyderen",
            price="Lejepris ikke bekræftet", pricePerDay=None, currency=None,
            days=None, totalCost="Lejepris, lejetid og øvrige udgifter skal bekræftes",
            fuel=fuel, notes=notes,
            availability={"from": row["pf"], "to": row["pt"], "spaces": "Ukendt",
                          "confidence": "liste, kræver udbyderens godkendelse",
                          "detail": (f"Ledig fra {row['pf'] or 'ukendt dato'}. "
                                     f"Skal hentes før {row['pt'] or 'ukendt dato'}. "
                                     "Lejetid og aflevering er ikke oplyst.")},
        ))
    LAST_TOTAL, LAST_ZONE = len(rows), len(out)
    LAST_OTHER, LAST_CALLS = LAST_TOTAL - LAST_ZONE, reader.calls
    return out
