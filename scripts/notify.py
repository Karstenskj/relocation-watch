#!/usr/bin/env python3
"""Opretter ét GitHub-issue for hver tur i data.json, der passer, og som ikke har fået et før.

Karsten ejer repoet, så GitHub giver ham besked (mail og GitHub-appen på telefonen). Issuet
tildeles også ejeren, så beskeden kommer, selv hvis han kun får besked om det, han deltager i.

Dubletter undgås med en usynlig markør med opslagets id i issue-teksten. Alle issues tjekkes,
også lukkede. Højst 5 nye issues pr. kørsel, de tidligste afhentninger først. Kan de eksisterende
issues ikke hentes, oprettes ingenting.

Lokalt uden at oprette noget:      python3 scripts/notify.py --dry-run
Helt uden GitHub (fx i en test):    python3 scripts/notify.py --dry-run --existing issues.json
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import ROOT, d, da

MAX_NEW = 5
PAGE = "https://karstenskj.github.io/relocation-watch/"
MARK = "<!-- relocation-watch deal-id={} -->"
MARK_RE = re.compile(r"<!-- relocation-watch deal-id=(\S+) -->")


def known_ids(issues):
    """Opslags-id'er, der allerede har et issue (åbent eller lukket)."""
    return {m[1] for it in issues for m in MARK_RE.finditer(it.get("body") or "")}


def pending(data, known):
    todo = [x for x in data.get("deals", []) if x.get("fit") == "passer" and x.get("id")
            and x["id"] not in known]
    return sorted(todo, key=lambda x: (x.get("availability") or {}).get("from") or "9999")


def when(deal):
    av = deal.get("availability") or {}
    f, t = d(av.get("from")), d(av.get("to"))
    if f and t and t != f:
        return f"afhentning {da(f)} til {da(t)}"
    return f"afhentning {da(f)}" if f else "afhentning ikke oplyst"


def title(deal):
    return f"Ny flyttebil {deal.get('route') or 'ukendt rute'} · {when(deal)} · {deal.get('price') or 'pris ikke oplyst'}"[:250]


def body(deal):
    countries = (f" ({deal.get('pickupCountry') or '?'} til {deal.get('dropoffCountry') or '?'})"
                 if deal.get("pickupCountry") or deal.get("dropoffCountry") else "")
    kr = deal.get("pricePerDayDKK")
    lines = [
        f"{deal.get('route')}{countries}, {deal.get('vehicle') or 'bil'} hos {deal.get('platform') or deal.get('provider')}.",
        f"{when(deal).capitalize()}. {(deal.get('yourPlan') or '').rstrip('.')}.".replace(". .", "."),
        f"Pris {deal.get('price') or 'ikke oplyst'}" + (f", ca. {kr:.0f} kr. pr. dag." if kr is not None else "."),
        deal.get("fitReason") or "",
        "",
        f"Åbn turen {deal.get('url') or PAGE}",
        f"Alle ture {PAGE}",
        "",
        MARK.format(deal["id"]),
    ]
    return "\n".join(lines)


def gh(args, repo):
    cmd = ["gh", *args] + (["-R", repo] if repo else [])
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def list_issues(repo):
    return json.loads(gh(["issue", "list", "--state", "all", "--limit", "5000", "--json", "number,body"], repo))


def create(deal, repo, assignee):
    args = ["issue", "create", "--title", title(deal), "--body", body(deal)]
    try:
        return gh(args + (["--assignee", assignee] if assignee else []), repo).strip()
    except subprocess.CalledProcessError:
        if not assignee:
            raise
        return gh(args, repo).strip()    # fx hvis ejeren ikke kan tildeles


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="vis hvad der ville blive oprettet")
    ap.add_argument("--existing", help="JSON-fil med eksisterende issues i stedet for at spørge GitHub")
    ap.add_argument("--data", default=str(ROOT / "data.json"))
    args = ap.parse_args(argv)
    repo = os.environ.get("GITHUB_REPOSITORY")
    assignee = os.environ.get("GITHUB_REPOSITORY_OWNER")

    data = json.loads(pathlib.Path(args.data).read_text(encoding="utf-8"))
    if data.get("stopped"):
        print("Overvågningen er slukket. Ingen beskeder.")
        return 0
    try:
        issues = (json.loads(pathlib.Path(args.existing).read_text(encoding="utf-8"))
                  if args.existing else list_issues(repo))
    except (subprocess.CalledProcessError, OSError, ValueError) as e:
        print(f"Kunne ikke hente eksisterende issues ({type(e).__name__}). Opretter ingenting, så der ikke kommer dubletter.")
        return 1
    todo = pending(data, known_ids(issues))
    if not todo:
        print("Ingen nye ture, der passer.")
        return 0
    for deal in todo[:MAX_NEW]:
        if args.dry_run:
            print(f"TØR KØRSEL, ville oprette issue\n  {title(deal)}\n  " + body(deal).replace("\n", "\n  "))
        else:
            print(f"Oprettet {create(deal, repo, assignee)} for {deal['id']}")
    if len(todo) > MAX_NEW:
        print(f"{len(todo) - MAX_NEW} ture mere venter til næste kørsel (højst {MAX_NEW} pr. kørsel).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
