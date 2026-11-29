"""Små test af build_nytaar.py. Kør med: python3 scripts/test_build_nytaar.py"""
import json, pathlib, sys, tempfile
from datetime import datetime, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_nytaar import byg, md, rens, tal, tid, dato, url

# Hjælpefunktioner
assert tal("1.523 kr.") == 1523 and tal("762,5") == 762.5 and tal(None) is None and tal(840) == 840
assert tid("2026-11-29T15:36+13:00 (lokal tid)") == "2026-11-29T15:36:00+13:00"
assert tid("2026-11-29T03:45+0100") == "2026-11-29T03:45:00+01:00"
assert tid("2026-11-29T15:46-15:47") is None and tid("29.11 kl. 15.44") is None
assert tid("2026-11-29 15:49 NZDT") == "2026-11-29T15:49:00+13:00"
assert rens("Se fork_oslo for detaljer. Fint.") == "Fint." and rens("Fra fællesbriefen. Godt.") == "Godt."
assert dato("book senest 10.1.2027") == "2027-01-10" and dato("senest 30. november 2026") == "2026-11-30"
assert url("javascript:alert(1)") is None and url("https://x.dk/a b") == "https://x.dk/a%20b"
assert url("https://x.dk/Gothenburg_Hostel/data.json") == "https://x.dk/Gothenburg_Hostel/data.json"
assert rens("Billigt hostel. Transport lægges til af hovedagenten.") == "Billigt hostel."
assert rens("Karsten og Frederik vil gerne. Fint sted – tæt på stationen.") == "Fint sted, tæt på stationen."

FUND = {"id": "oslo-cruise", "titel": "Oslo, minicruise", "land": "DK/NO", "by": "Oslo", "lat": 59.9, "lon": 10.7, "type": "krydstogt",
        "pitch": "Billig kahyt.", "hvorfor_billigt": "Kampagne. Koden skal bruges, book senest 1. dec. 2026.",
        "normalpris_pr_person_dkk": 2000, "samlet_pris_pr_person_dkk": "500 kr.", "vurdering": 8,
        "nytaar": {"tekst": "Fest om bord.", "kilde": "https://example.com/nytaar"},
        "lockin": {"tekst": "Bord i kahytten.", "steder": [{"navn": "Biblioteket", "url": "javascript:alert(1)", "aabent_29_31_dec": "lukket 24.12-1.1", "pris": "gratis"}]},
        "overnatning": [{"navn": "Kahyt", "booking_url": "https://example.com/book?from=2026-12-30", "naetter": "30.12-1.1",
                         "pris_dkk_for_to": 1000, "ledighed": "ledig ved tjek, kun 2 kahytter tilbage", "tjekket": "2026-11-29T15:40+13:00", "kilde": "egen side"}],
        "transport": [{"maade": "Egen bil", "straekning": "Hjem til terminalen", "pris_for_to_tur_retur_dkk": 120, "tjekket": "2026-11-29T15:41+13:00"},
                      {"maade": "Fly", "straekning": "CPH til OSL", "pris_for_to_tur_retur_dkk": 1800, "url": "https://example.com/fly"}],
        "fordele": ["Billigt"], "ulemper": ["Kræver medlemskab af klubben for at få prisen."]}
BY = {"id": "aarhus", "titel": "Aarhus, havnen", "land": "DK", "by": "Aarhus", "type": "by", "samlet_pris_pr_person_dkk": 1200, "vurdering": 7,
      "overnatning": [{"navn": "Hostel", "pris_dkk_for_to": 1600, "ledighed": "udsolgt"}]}

with tempfile.TemporaryDirectory() as tmp:
    t = pathlib.Path(tmp)
    for omr, data in {"saer": {"tjekket": "2026-11-29T15:30+13:00", "muligheder": [FUND, BY],
                               "droppet": [{"navn": "Riga", "grund": "For dyrt. Det ligger hos de andre agenter."}],
                               "unge_siger": [{"kilde": "YouTube", "url": "https://example.com/v", "tekst": "Tag færgen."}]},
                      "dk": {"muligheder": [dict(BY, vurdering=5)], "droppet": [{"navn": "riga", "grund": "dublet"}]},
                      "oest": "ikke json"}.items():
        (t / omr).mkdir()
        (t / omr / "resultat.json").write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    d = byg([t / o / "resultat.json" for o in ("saer", "dk", "oest", "norden")], nu=datetime(2026, 11, 29, 4, tzinfo=timezone.utc))

n = d["noegletal"]
assert n["antal"] == 2 and n["dubletter_fjernet"] == 1, n
f = d["fund"][0]
assert f["id"] == "oslo-cruise" and d["bedste"][0] == "oslo-cruise"
assert f["pris_pp"] == 500 and f["besparelse_pp"] == 1500 and f["besparelse_pct"] == 75 and f["tilbud"]
assert n["billigst"]["pris_pp"] == 500 and n["stoerst"]["besparelse_pp"] == 1500
assert f["lockin"]["steder"][0]["url"] is None, "kun http og https"
assert f["frist"] == "2026-12-01" and f["tjekket_iso"] == "2026-11-29T15:41:00+13:00"
assert f["overnatning"][0]["pris_dkk_pp"] == 500
assert [x["kategori"] for x in d["transport"]] == ["Egen bil", "Fly"]
todo = [x for x in d["todo"] if x["fund_id"] == "oslo-cruise"]
assert [x["tekst"] for x in todo] == ["Book senest 1. dec.", "Overnatning, Kahyt, 30.12-1.1", "Fly, CPH til OSL"], todo   # egen bil uden færge bookes ikke
assert todo[1]["haster"] and todo[1]["frist"] == "2026-12-01" and not f["tjek_selv"]
assert {h["emne"] for h in d["husk"]} >= {"Lukket mellem jul og nytår", "Medlemskab"}, d["husk"]
assert [x["navn"] for x in d["droppet"]] == ["Riga"] and d["droppet"][0]["grund"] == "For dyrt."
assert d["unge_siger"][0]["url"] == "https://example.com/v"
assert [o["fundet"] for o in d["omraader"]] == [True, True, False, False]
aarhus = d["fund"][1]
assert aarhus["vurdering"] == 7, "den bedste udgave af en dublet bliver"

# Et tilbud uden set ledighed skal tjekkes af læseren selv og står først under Bedste bud
KRO = {"id": "kro", "titel": "Kro til halv pris", "by": "Sabro", "type": "by", "samlet_pris_pr_person_dkk": 1046,
       "normalpris_pr_person_dkk": 1996, "vurdering": 4, "ulemper": ["Ledighed nytårsaften ikke bekræftet", "Lock in ikke bekræftet"],
       "overnatning": [{"navn": "Kro", "booking_url": "https://example.com/kro", "ledighed": "ikke set"}]}
with tempfile.TemporaryDirectory() as tmp:
    (pathlib.Path(tmp) / "dk").mkdir()
    (pathlib.Path(tmp) / "dk" / "resultat.json").write_text(json.dumps({"muligheder": [dict(BY, vurdering=9), KRO]}), encoding="utf-8")
    d2 = byg([pathlib.Path(tmp) / "dk" / "resultat.json"])
kro = next(x for x in d2["fund"] if x["id"] == "kro")
assert d2["bedste"][0] == "kro" and kro["tjek_selv"] and kro["tjek_noter"] == ["Ledighed nytårsaften ikke bekræftet"]
assert next(x for x in d2["todo"] if x["fund_id"] == "kro")["tekst"] == "Tjek selv, om der er plads"
tekst = md(d)
assert "## Fravalgt" in tekst and "agent" not in tekst.lower() and "javascript" not in json.dumps(d)
print("Alle test bestod.")
