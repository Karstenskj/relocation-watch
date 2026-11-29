"""Offentlige læseopslag i Camper Rally Maps MCP. Originale bookinglinks hentes ikke."""
import hashlib
import json
from urllib.parse import urlsplit

from common import assess, build_deal, d, ends, locate, slug
from source_reader import SourceReader

SOURCE = "camperrally-auto"
LABEL = "Camper Rally Map"
PAGE = "https://camper.artems.net/connector"
ENDPOINT = "https://camper.artems.net/mcp"
ORIGINALS = {"roadsurfer-auto", "indiecampers-auto", "imoova-auto"}
PROVIDERS = {"roadsurfer": "Roadsurfer", "indiecampers": "Indie Campers", "imoova": "Imoova"}
LAST_TOTAL = LAST_ZONE = LAST_OTHER = None
LAST_DUPLICATES = LAST_CALLS = 0
PARTIAL = None


def parse_response(body, request_id):
    """Streamable HTTP kan give almindelig JSON eller SSE, også med flere events."""
    try:
        messages = [json.loads(body)]
    except json.JSONDecodeError:
        messages, data = [], []
        for line in body.replace("\r\n", "\n").split("\n") + [""]:
            if line.startswith("data:"):
                data.append(line[5:].lstrip(" "))
            elif not line and data:
                messages.append(json.loads("\n".join(data)))
                data = []
    replies = [m for m in messages if isinstance(m, dict) and m.get("id") == request_id]
    if len(replies) != 1:
        raise ValueError("MCP mangler et entydigt svar på opslaget")
    reply = replies[0]
    if reply.get("jsonrpc") != "2.0" or "error" in reply:
        raise ValueError("MCP returnerede en protokolfejl")
    result = reply.get("result")
    if not isinstance(result, dict) or result.get("isError"):
        raise ValueError("MCP kunne ikke læse tilbuddene")
    payload = result.get("structuredContent")
    if payload is None:
        texts = [c["text"] for c in result.get("content", []) if c.get("type") == "text"]
        if len(texts) != 1:
            raise ValueError("MCP mangler tilbudsdata")
        payload = json.loads(texts[0])
    if (not isinstance(payload, dict) or not isinstance(payload.get("deals"), list)
            or type(payload.get("total")) is not int or type(payload.get("returned")) is not int
            or payload["returned"] != len(payload["deals"])
            or payload["total"] < payload["returned"]):
        raise ValueError("MCP returnerede en ufuldstændig tilbudsliste")
    for row in payload["deals"]:
        required = ("provider", "from_city", "to_city", "start_date", "end_date", "booking_url", "map_url")
        if not all(isinstance(row.get(k), str) and row[k] for k in required):
            raise ValueError("MCP mangler felter i et tilbud")
        if row["provider"] not in PROVIDERS or d(row["start_date"]) > d(row["end_date"]):
            raise ValueError("MCP returnerede ukendt udbyder eller omvendte datoer")
        for field in ("booking_url", "map_url"):
            parts = urlsplit(row[field])
            if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
                raise ValueError("MCP returnerede et ugyldigt tilbudslink")
    return payload


def city_key(name, country=None):
    # locate springer navnenormalisering over ved et oplyst land uden for zonen.
    # Slå derfor også aliaset op uden land, men behold et udtrykkeligt landevalg.
    if slug(name) in ("wien-sud", "vienna-south"):
        return "vienna-south", country or "AT"
    name = {"venedig": "Venice"}.get(slug(name), name)
    place = locate(name)
    if country and (not place or place["country"] != country):
        place = locate(name, country)
    return ((slug(place["name"]), place["country"]) if place else
            (slug(name), country or ""))


def route_date(frm, to, start, fc=None, tc=None):
    # Slutdatoen kan betyde aflevering eller sidste afhentning hos originalkilden.
    # Sammenlign derfor ruter og første dato, aldrig en aflevering med en afhentning.
    return city_key(frm, fc), city_key(to, tc), start


def fetch_deals(w, now, existing_deals=(), reader=None):
    global LAST_TOTAL, LAST_ZONE, LAST_OTHER, LAST_DUPLICATES, LAST_CALLS, PARTIAL
    LAST_TOTAL = LAST_ZONE = LAST_OTHER = None
    LAST_DUPLICATES = LAST_CALLS = 0
    PARTIAL = None
    reader = reader or SourceReader(max_calls=20)
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "search_deals", "arguments": {"start_date": w["pickupFrom"],
        "end_date": w["pickupTo"], "limit": 100}}}
    result = parse_response(reader.post_json(ENDPOINT, payload), 1)
    if result["total"] > result["returned"]:
        PARTIAL = [f"kun {result['returned']} af {result['total']} opslag blev returneret"]
    originals = {route_date(x["pickupCity"], x["dropoffCity"], x["availability"].get("from"),
                            x.get("pickupCountry"), x.get("dropoffCountry"))
                 for x in existing_deals if x.get("source") in ORIGINALS}
    out, seen = [], set()
    in_zone = duplicates = outside = 0
    for row in result["deals"]:
        key = (row["provider"], row["from_city"], row["to_city"], row["start_date"], row["end_date"])
        if key in seen:
            continue
        seen.add(key)
        e = ends(w, row["from_city"], row["to_city"])
        if not e["direction"]:
            outside += 1
            continue
        in_zone += 1
        fingerprint = route_date(row["from_city"], row["to_city"], row["start_date"])
        if fingerprint in originals:
            duplicates += 1
            continue
        reason = "Pris, førerkrav og konkret afhentningsdag mangler og skal bekræftes hos originalkilden. Søgeresultatet viser et overlap i rejseperioden."
        a = assess(w, None, None, None, None, None, e["direction"], zone=e["zone"])
        a.update(fit="ukendt", fitReason=reason, state="ukendt", plan=None,
                 yourPlan="Bekræft afhentningsdag, pris og førerkrav hos originalkilden")
        key_id = hashlib.sha256("|".join(key).encode()).hexdigest()[:20]
        out.append(build_deal(
            w, now, a, id="camperrally-" + key_id, source=SOURCE,
            provider=PROVIDERS[row["provider"]], platform=LABEL,
            url=row["booking_url"], mapUrl=row["map_url"],
            vehicle="Camper", vehicleType="campervan", canSleepIn=True,
            route=f"{row['from_city']} → {row['to_city']}",
            pickupCity=row["from_city"], dropoffCity=row["to_city"],
            pickupCountry=e["fromCountry"], dropoffCountry=e["toCountry"], days=None,
            price="Pris ikke oplyst", pricePerDay=None, currency=None, minAge=None,
            totalCost="Lejepris, lejetid og gebyrer skal bekræftes",
            travelWindow={"from": row["start_date"], "to": row["end_date"]},
            availability={"from": None, "to": None, "spaces": "Ukendt",
                          "confidence": "samleside, originalkilden skal bekræfte",
                          "detail": f"Rejseperiode {row['start_date']} til {row['end_date']}. Et overlap er ikke en bekræftet afhentning i søgevinduet."},
            notes="Automatisk læst fra den offentlige MCP. Pris, sæder, alder og kørekortskrav er ikke oplyst. Originalkildens tilbud og kortet er linket. Ledighed skal bekræftes.",
        ))
    LAST_TOTAL, LAST_ZONE, LAST_OTHER = result["total"], in_zone, outside
    LAST_DUPLICATES, LAST_CALLS = duplicates, reader.calls
    return out
