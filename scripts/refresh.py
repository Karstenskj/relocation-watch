#!/usr/bin/env python3
"""Kører alle automatiske kilder og opdaterer data.json for ruten til og fra Danmark ved nytår.

Manuelle tilbud (uden `source`-felt) rører vi ikke. Fejler en kilde, beholder vi dens
gamle opslag og skriver fejlen i loggen, så det kan ses, at den ikke blev tjekket.
Logteksterne er uden kolon.
"""
import importlib, json, sys, pathlib, re, time, traceback
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common
from common import ROOT, now_iso, past_cutoff, da, d

SOURCES = ["imoova", "roadsurfer", "driveback", "hertzfreerider", "indiecampers", "touringcars",
           "driiveme", "hjemferd", "norwaycampers", "camperrally"]

# Kilder der afviser GitHubs servere, men virker fra en almindelig internetforbindelse.
# Tom indtil en kørsel i skyen har vist andet.
RESIDENTIAL_ONLY = set()


def uden_kolon(s):
    """Tider med punktum og anden tegnsætning med komma. Adresser bevares."""
    def tekst(s):
        def tidspunkt(m):
            t = datetime.fromisoformat(m.group())
            if t.tzinfo:
                t = t.astimezone(common.CPH)
            return f"{t.day}. {common.DA_MONTHS[t.month - 1]}. kl. {t:%H.%M}"
        s = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?", tidspunkt, s)
        s = re.sub(r"(\d{1,2}):(\d{2})", r"\1.\2", s)
        return s.replace(": ", ", ").replace(":", ", ")
    return "".join(x if i % 2 else tekst(x) for i, x in enumerate(re.split(r"(https?://\S+)", s)))


def main():
    path = ROOT / "data.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    w = data["window"]
    now = now_iso()

    # Slukket. Efter sidste brugsdag henter vi ingenting mere.
    if past_cutoff(w):
        if not data.get("stopped"):
            data["stopped"] = {"ts": now, "reason": f"Overvågningen sluttede efter {da(d(w['stopAfter']))}."}
            data["log"].append({"ts": now, "summary": (
                f"Overvågningen er slut. Sidste dag, der talte med, var {da(d(w['stopAfter']))}, "
                "så det automatiske tjek er slukket. Siden bliver stående, som den så ud til sidst.")})
            data["updated"] = now
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("Slukket, fordi sidste brugsdag er passeret. Skrev afsluttende status.")
        else:
            print("Slukket, fordi sidste brugsdag er passeret. Ingenting at gøre.")
        return 0

    data.pop("stopped", None)
    fresh, ok_sources, failures, skipped, counts, others, partial, hidden = [], set(), [], [], {}, {}, {}, {}
    for i, name in enumerate(SOURCES):
        if i:
            time.sleep(1)
        mod = importlib.import_module(f"sources.{name}")
        try:
            if name == "camperrally":
                # Nye originalopslag erstatter gamle. Ved kildefejl bruges de bevarede opslag.
                originals = fresh + [x for x in data["deals"] if x.get("source") not in ok_sources]
                deals = mod.fetch_deals(w, now, existing_deals=originals)
            else:
                deals = mod.fetch_deals(w, now)
            fresh += deals
            ok_sources.add(mod.SOURCE)
            counts[mod.LABEL] = len(deals)
            if getattr(mod, "LAST_OTHER", None) is not None:
                others[mod.LABEL] = mod.LAST_OTHER
            if getattr(mod, "PARTIAL", None):
                partial[mod.LABEL] = mod.PARTIAL
            if getattr(mod, "HIDDEN", None):
                hidden[mod.LABEL] = mod.HIDDEN
        except Exception as e:
            if name in RESIDENTIAL_ONLY:
                skipped.append(mod.LABEL)
                print(f"{mod.LABEL} sprunget over, fordi den afviser denne maskines IP-adresse ({type(e).__name__}).")
            else:
                failures.append(f"{mod.LABEL} kunne ikke læses ({type(e).__name__}, {uden_kolon(str(e)[:120])})")
                traceback.print_exc()
        # Status på kildekortet
        for s in data.get("sources", []):
            if s.get("autoKey") == name:
                s["lastCheck"] = {"ts": now, "ok": mod.SOURCE in ok_sources,
                                  "count": counts.get(mod.LABEL),
                                  "others": others.get(mod.LABEL),
                                  "hidden": hidden.get(mod.LABEL),
                                  "skipped": mod.LABEL in skipped,
                                  "partial": (f"delvist læst ({', '.join(partial[mod.LABEL])})"
                                              if mod.LABEL in partial else None)}
                if hasattr(mod, "LAST_TOTAL"):
                    s["lastCheck"].update(total=mod.LAST_TOTAL,
                                          inZone=getattr(mod, "LAST_ZONE", None),
                                          duplicates=getattr(mod, "LAST_DUPLICATES", 0),
                                          calls=getattr(mod, "LAST_CALLS", None))

    # Sider uden struktureret liste. Hold øje med, om de ændrer sig.
    watch_notes = []
    try:
        from sources import watchpages
        entries, fingerprints, watch_notes = watchpages.check(now, data.get("watchState") or {})
        data["watch"] = entries
        data["watchState"] = fingerprints
    except Exception as e:
        print(f"Sideovervågning fejlede ({type(e).__name__}, {uden_kolon(str(e)[:100])})")

    old = {x["id"]: x for x in data["deals"] if x.get("source") in ok_sources}
    kept = [x for x in data["deals"] if x.get("source") not in ok_sources]
    data["deals"] = kept + fresh

    added = [x for x in fresh if x["id"] not in old]
    gone = [x for x in old.values() if x["id"] not in {y["id"] for y in fresh}]
    changed = [x for x in fresh if x["id"] in old and (
        x["availability"]["from"] != old[x["id"]]["availability"]["from"]
        or x["availability"]["to"] != old[x["id"]]["availability"]["to"]
        or x["pricePerDay"] != old[x["id"]]["pricePerDay"]
        or x["fit"] != old[x["id"]]["fit"])]

    bits = []
    quiet = 0
    for x in added:
        if x["fit"] == "nej":
            quiet += 1          # nye opslag uden for vinduet nævnes kun som et tal
            continue
        tag = ("NYT tilbud fra " if x["fit"] == "passer" else
               "uafklaret tilbud fra " if x["fit"] == "ukendt" else "tilbud tæt på kravene fra ")
        duration = f"{x['days']} dage" if x["days"] is not None else "lejetid ikke bekræftet"
        dates = (f"afhentning {x['availability']['from']} til {x['availability']['to']}"
                 if x["availability"]["from"] and x["availability"]["to"]
                 else "afhentningsdag ikke bekræftet")
        bits.append(f"{tag}{x['platform']}. {x['vehicle']} ({x['route']}, {duration}, {x['price']}, {dates})")
    if quiet:
        bits.append(f"{quiet} nye opslag, der ikke opfylder kravene")
    for x in changed:
        bits.append(f"ændret hos {x['platform']}. {x['vehicle']}, nu {x['fit']}, "
                    f"{x['availability']['from']} til {x['availability']['to']}")
    for x in gone:
        bits.append(f"væk fra {x['platform']}. {x['vehicle']} ({x['route']})")
    bits += watch_notes
    bits += [f"FEJL. {f}" for f in failures]
    bits += [f"{k} delvist læst ({', '.join(v)})" for k, v in partial.items()]

    # Stednavne, som stedlisten ikke kender. De tæller som uden for zonen og kan lægges til senere.
    unknown = sorted(common.UNKNOWN)
    if ok_sources:
        new_unknown = [n for n in unknown if n not in set(data.get("unknownPlaces") or [])]
        data["unknownPlaces"] = unknown[:80]
        if new_unknown:
            bits.append(f"{len(new_unknown)} ukendte stednavne (tæller som uden for zonen). "
                        + ", ".join(new_unknown[:10]) + (" m.fl." if len(new_unknown) > 10 else ""))
    if skipped:
        bits.append(", ".join(skipped) + " kunne ikke læses herfra (kræver almindelig internetforbindelse)")

    n_pass = sum(1 for x in data["deals"] if x["fit"] == "passer")
    head = ("Automatisk tjek (" + ", ".join(
        f"{k} {v} med Danmark eller zonen" + (f" ({hidden[k]} flere ikke vist)" if k in hidden else "")
        + (f" og {others[k]} andre" if k in others else "")
        for k, v in counts.items()) + "). ") if counts else "Automatisk tjek. Ingen kilder kunne læses. "
    summary = uden_kolon(head + (" · ".join(bits) if bits else "ingen ændringer."))

    log = data.setdefault("log", [])
    if bits or not log or not log[-1]["summary"].startswith("Automatisk tjek"):
        log.append({"ts": now, "summary": summary})
        data["log"] = log[-40:]
    else:
        log[-1] = {"ts": now, "summary": summary}

    data["updated"] = now
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(summary)
    print(f"{len(fresh)} automatiske opslag · {n_pass} passer i alt")
    return 1 if failures and not counts else 0


if __name__ == "__main__":
    sys.exit(main())
