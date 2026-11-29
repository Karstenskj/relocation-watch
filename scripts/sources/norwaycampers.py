"""Norway Campers' tilbudstabel. Rabatten er aldrig lejeprisen."""
import datetime
import hashlib
import re
from urllib.parse import urljoin

from common import assess, build_deal, ends
from source_reader import SourceReader
from sources.public_html import Document

SOURCE = "norwaycampers-auto"
LABEL = "Norway Campers"
PAGE = "https://www.norwaycampers.no/oneway/"
LAST_TOTAL = LAST_ZONE = LAST_OTHER = None
LAST_CALLS = 0
MONTHS = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), range(1, 13)))


def date(value):
    day, month, year = value.split()
    return datetime.date(int(year), MONTHS[month], int(day)).isoformat()


def parse(page):
    root = Document(page).root
    tables = root.find("table", "nc-oneway-table")
    if len(tables) != 1:
        raise ValueError("Norway Campers' tilbudstabel blev ikke fundet")
    rows = []
    for tr in tables[0].find("tr"):
        cells = {n.attrs.get("data-label"): n for n in tr.find("td")}
        if not cells:
            continue
        required = ("Category", "Pick up", "Earliest", "Drop off", "Latest", "Discount")
        if not all(k in cells and cells[k].text() for k in required):
            raise ValueError("Norway Campers mangler felter i tilbudstabellen")
        links = cells.get("Get quote")
        links = links.find("a") if links else []
        rows.append(dict(category=cells["Category"].text(), frm=cells["Pick up"].text(),
                         to=cells["Drop off"].text(), pf=date(cells["Earliest"].text()),
                         latest=date(cells["Latest"].text()), discount=cells["Discount"].text(),
                         url=urljoin(PAGE, links[0].attrs["href"]) if links else PAGE))
    # En tom tabel kræver også en udtrykkelig tommelding, så layoutfejl ikke sletter gamle tilbud.
    if not rows and not re.search(r"\b0 open relocations?\b|no (?:current |open )?(?:offers|relocations)", root.text(), re.I):
        raise ValueError("Norway Campers viste ingen læsbare tilbud eller tommelding")
    return rows


def fetch_deals(w, now, reader=None):
    global LAST_TOTAL, LAST_ZONE, LAST_OTHER, LAST_CALLS
    LAST_TOTAL = LAST_ZONE = LAST_OTHER = None
    LAST_CALLS = 0
    reader = reader or SourceReader(max_calls=20)
    rows = parse(reader.read(PAGE))
    out, seen = [], set()
    for row in rows:
        key = tuple(row[k] for k in ("frm", "to", "pf", "latest", "category"))
        if key in seen:
            continue
        seen.add(key)
        e = ends(w, row["frm"], row["to"], "NO", "NO")
        if not e["direction"]:
            continue
        reason = "Slutpris og konkret afhentningsdag skal bekræftes hos udlejeren. Rabatten er ikke en lejepris. Alderskrav, sæder og dansk kørekort skal bekræftes."
        a = assess(w, row["pf"], None, None, None, None, e["direction"], zone=e["zone"])
        a.update(fit="ukendt", fitReason=reason, state="ukendt", plan=None,
                 yourPlan="Indhent tilbud med slutpris, afhentningsdag og førerkrav")
        key_id = hashlib.sha256("|".join(key).encode()).hexdigest()[:20]
        out.append(build_deal(
            w, now, a, id="norwaycampers-" + key_id, source=SOURCE,
            provider=LABEL, platform=LABEL, url=row["url"],
            vehicle="Camper", vehicleType="campervan", canSleepIn=True,
            route=f"{row['frm']} → {row['to']}", pickupCity=row["frm"], dropoffCity=row["to"],
            pickupCountry="NO", dropoffCountry="NO", days=None,
            price="Lejepris ikke oplyst", pricePerDay=None, currency=None,
            discount=row["discount"], minAge=None,
            totalCost="Slutpris og gebyrer oplyses efter forespørgsel",
            notes=f"Annonceret rabat {row['discount']}. Rabatten trækkes fra normalprisen. Kategorien hos udlejeren er {row['category']}. Ingen forespørgsel er sendt.",
            availability={"from": row["pf"], "to": None, "spaces": "Ukendt",
                          "confidence": "tilbudstabel, kræver bekræftelse",
                          "detail": f"Tidligst {row['pf']}. Seneste dato i tabellens afleveringskolonne er {row['latest']}. Konkret afhentningsdag og lejetid skal bekræftes."},
        ))
    LAST_TOTAL, LAST_ZONE = len(seen), len(out)
    LAST_OTHER, LAST_CALLS = LAST_TOTAL - LAST_ZONE, reader.calls
    return out
