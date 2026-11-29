"""Små test af build_nytaar.py. Kør med: python3 scripts/test_build_nytaar.py"""
import json, pathlib, sys, tempfile
from datetime import datetime, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_nytaar import byg, md, rens, tal, tid, dato, url, normalisér, bedste, overslag_pp, langt_over_maal, optaget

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
assert rens("Rute: søen. Afgang 12:30. https://example.com") == "Rute, søen. Afgang 12:30. https://example.com"
assert rens("To 25-årige rejser. Gratis sauna fra 14 år. Ung 16 til 25 giver rabat. Eget bord.") == "Eget bord."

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

# Et tilbud uden set ledighed skal stadig tjekkes af læseren selv.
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

# Roadtrips og hytter bevarer bevis, rute, decimaler og ukendte biludgifter.
ROAD = {"id": "soehytte", "titel": "Hytte ved søen", "by": "Søby", "type": "hytte", "ro": "9", "ro_tekst": "Egen hytte med bord, stole og fiber 100/100. Karsten arbejder her.",
        "oplevelse_score": 8, "samlet_pris_pr_person_dkk": None,
        "rute": [{"sted": "København", "km": 0},
                 {"sted": "Søby", "naetter": "29.12–02.01", "koretid_fra_forrige": "2 t 30", "km": 180, "hvorfor": "Sauna og ro. Fra briefen."}],
        "bil": {"km_i_alt": 380, "braendstof_dkk": 385.07, "broer_faerger_dkk": 470, "parkering_dkk": None,
                "note": "Returpris ikke set. Hovedagenten tjekker."},
        "nytaar": {"tekst": "Bekræftet nytårsmiddag. Intet gratis fyrværkeri bekræftet.", "kilde": "https://example.com/fest"},
        "overnatning": [{"navn": "Søhytten", "naetter": "29.12-02.01", "ledighed": "ikke set", "url": "javascript:alert(1)"}]}
with tempfile.TemporaryDirectory() as tmp:
    t = pathlib.Path(tmp)
    for omr, muligheder in [("rt-syd", [ROAD]), ("rt-dkde", [dict(ROAD, id="landhus", titel="Hus på landet", by="Landby", type="roadtrip", ro=8)]), ("dk", [FUND, BY])]:
        (t / omr).mkdir()
        (t / omr / "resultat.json").write_text(json.dumps({"muligheder": muligheder}), encoding="utf-8")
    road_data = byg([t / o / "resultat.json" for o in ("rt-syd", "rt-dkde", "dk")])
assert road_data["noegletal"]["antal"] == 4, "tidligere fund bevares"
assert [o["omraade"] for o in road_data["omraader"]] == ["Roadtrip Sverige og Norge", "Roadtrip Danmark og Tyskland", "Danmark"]
assert road_data["bedste"][:2] == ["soehytte", "landhus"], "ro kommer før gamle tilbud"
r = road_data["fund"][0]
assert r["type"] == "hytte" and road_data["fund"][1]["type"] == "roadtrip"
assert r["ro"] == 9 and r["oplevelse_score"] == 8 and r["ro_tekst"] == "Egen hytte med bord, stole og fiber 100/100."
assert r["rute"] == [{"sted": "København", "naetter": None, "koretid_fra_forrige": None, "km": 0, "hvorfor": None},
                     {"sted": "Søby", "naetter": "29.12-02.01", "koretid_fra_forrige": "2 t 30", "km": 180, "hvorfor": "Sauna og ro."}]
assert r["bil"]["braendstof_dkk"] == 385.07 and r["bil"]["parkering_dkk"] is None
assert r["bil"]["i_alt_dkk"] is None and r["pris_pp"] is None and not r["under_maal"]
assert r["bil"]["note"] == "Returpris ikke set." and r["tjek_selv"]
assert r["overnatning"][0]["url"] is None
legacy = next(f for f in road_data["fund"] if f["id"] == "aarhus")
assert legacy["ro"] is None and legacy["rute"] == [] and legacy["bil"] is None
road_md = md(road_data)
assert all(x in road_md for x in ("Ro til arbejde 9 af 10", "fiber 100/100", "Køretid fra forrige stop 2 t 30", "Biloverslag for to", "Parkering ukendt", "Sauna og ro."))
assert "Karsten arbejder" not in road_md and "agent" not in road_md.lower() and "javascript" not in json.dumps(road_data)

def road(**felter):
    return normalisér(dict(ROAD, **felter), "rt-syd", None)

complete = road(bil=dict(ROAD["bil"], parkering_dkk=0))
assert complete["bil"]["i_alt_dkk"] == 855.07 and complete["bil"]["pr_person_dkk"] == 427.54
unknown = road(bil=dict(ROAD["bil"], parkering_dkk=0, norske_bompenge_dkk=None, broer_faerger_budget_dkk=718))
assert unknown["bil"]["i_alt_dkk"] is None and unknown["bil"]["norske_bompenge_dkk"] is None
assert unknown["bil"]["broer_faerger_budget_dkk"] == 718
assert road(bil={"braendstof_dkk": -1})["bil"]["braendstof_dkk"] is None
assert road(ro=20, oplevelse_score=0)["ro"] == 10 and road(oplevelse_score=0)["oplevelse_score"] == 1
assert road(rute=[None, {"sted": "Karsten"}, "stop"], bil="ukendt")["rute"] == []
assert road(bil="ukendt")["bil"] is None
assert road(overnatning=[{"ledighed": "ledig"}, {"ledighed": "ikke set"}])["tjek_selv"]
assert road(samlet_pris_pr_person_dkk=2000, overnatning=[{"ledighed": "ledig"}])["tjek_selv"] is False

# Hvert kriterium vinder over alle efterfølgende kriterier.
assert bedste([road(id="a", ro=8, oplevelse_score=10, samlet_pris_pr_person_dkk=1), road(id="b", ro=9)]) == ["b"], "arbejdsro først"
assert bedste([road(id="a", oplevelse_score=7, samlet_pris_pr_person_dkk=1), road(id="b", oplevelse_score=8)]) == ["b"], "derefter oplevelse"
assert bedste([road(id="a", nytaar={"tekst": "Ingen bekræftet offentlig fest i 2026.", "kilde": "https://example.com"}, samlet_pris_pr_person_dkk=1), road(id="b")]) == ["b"], "derefter nytårsliv"
assert bedste([road(id="a", samlet_pris_pr_person_dkk=None), road(id="b", samlet_pris_pr_person_dkk=2500)]) == ["b"], "ukendt er ikke gratis"
assert bedste([road(id="a", samlet_pris_pr_person_dkk=2000), road(id="b", samlet_pris_pr_person_dkk=1500)]) == ["b"], "til sidst pris"
assert bedste([road(id="a", ro=10, ro_tekst=None), road(id="b", ro=6)]) == ["b"], "tal alene er ikke bevis"
# Overslag fra regnestykkets tekst, aldrig en datopris.
assert overslag_pp("= 1606.93 DKK pr. person. Ukendt parkering") == 1607
assert overslag_pp("giver 1.971,08 kr. pr. person. Tre nætter sparer 300 kr. pr. person") == 1971
assert overslag_pp("cirka 2.485 kr. pr. person før parkering") == 2485
assert overslag_pp("giver cirka 823 kr. pr. person for bilen. Overnatning ukendt.") is None, "uden overnatning er det ikke et overslag"
assert overslag_pp("ingen tal her") is None and overslag_pp(None) is None
# Ture langt over målet kommer sidst, men er stadig med, hvis der ikke er nok andre.
assert bedste([road(id="dyr", by="A", ro=9, samlet_pris_pr_person_dkk=3361)] + [road(id=i, by=i, ro=8, samlet_pris_pr_person_dkk=1600) for i in ("b", "c", "d")]) == ["b", "c", "d"], "langt over målet kommer sidst"
assert bedste([road(id="dyr", by="A", ro=9, samlet_pris_pr_person_dkk=3361), road(id="b", by="B", ro=8, samlet_pris_pr_person_dkk=1600)], n=2) == ["b", "dyr"], "men er med, hvis der mangler"
assert not langt_over_maal(road(samlet_pris_pr_person_dkk=2500)) and langt_over_maal(road(samlet_pris_pr_person_dkk=2501))
# Optagne ture kommer sidst, selv med top-ro.
assert optaget(road(overnatning=[{"ledighed": "optaget 29.-31.12"}])) and not optaget(road(overnatning=[{"ledighed": "ikke set"}])) and not optaget(road())
assert bedste([road(id="a", by="A", ro=9, overnatning=[{"ledighed": "optaget i de ønskede dage"}]), road(id="b", by="B", ro=7), road(id="c", by="C", ro=6), road(id="d", by="D", ro=5)]) == ["b", "c", "d"], "optaget kommer sidst"
print("Alle test bestod.")
