"""Test af bygning, prisgrundlag, kalenderregler og neutral privatlivssikring."""
import copy
import json
import os
import pathlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import build_nytaar as b
import refresh

ROD = pathlib.Path(__file__).resolve().parent.parent
NEUTRAL = timezone(-timedelta(hours=5))


def ophold(**felter):
    return dict(navn="Hytten", naetter="29.12-2.1", pris_dkk_for_to=1600,
                ledighed="ledig 26.12 til 4.1", kilde="egen side",
                tjekket="2026-11-29T12:10+01:00", **felter)


def fund(**felter):
    m = dict(id="soehytte", titel="Hytte ved søen", by="Søby", land="SE", type="hytte",
             samlet_pris_pr_person_dkk=1200, ro=9, ro_tekst="Bord, stole og fiber 100/100.",
             oplevelse_score=8, overnatning=[ophold()],
             nytaar={"tekst": "Nytårsmiddag.", "kilde": "https://example.com/fest"})
    m.update(felter)
    return b.normalisér(m, "rt-syd", None)


class BygTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("NYTAAR_PRIVATE_WORDS", None)
        b.KURSER.clear()

    def tearDown(self):
        self.env.stop()

    def test_aktiviteter_paa_fire_sprog(self):
        eksempler = {
            "sauna": ["Sauna og vinterbad", "Bastu og kallbad", "Badstue og vinterbading", "Sauna und Eisbaden"],
            "hav": ["Stranden ved kysten", "Havet vid kusten", "Strand langs kysten", "Küste an der Ostsee"],
            "natur": ["Vandretur i naturen", "Vandring i nationalparken", "Fottur på turstier", "Wanderwege zum Nationalpark"],
            "soe-skov": ["Søen og skoven", "Sjön och skogen", "Sjøen og skog", "See und Wald"],
            "ski": ["Ski og skøjtebane", "Skidåkning og skridskor", "Skitur og langrenn", "Skifahren und Schnee"],
            "by-mad": ["Byliv og restaurant", "Middag og buffet", "Stadsliv och restauranger", "Kafé og restaurant", "Stadtbummel und Restaurants"],
            "kultur": ["Museer og udstillinger", "Museet och utställningar", "Museum og konsert", "Museen und Ausstellungen"],
            "fest": ["Nytårsfest og fyrværkeri", "Nyårsfest og fyrverkeri", "Nyttårsfest", "Silvester und Feuerwerk"],
        }
        for id_, tekster in eksempler.items():
            for tekst in tekster:
                with self.subTest(id=id_, tekst=tekst):
                    f = fund(pitch=tekst)
                    self.assertIn(id_, f["aktiviteter"])
                    self.assertEqual(len(f["aktiviteter"]), len(f["aktivitet_navne"]))

    def test_aktiviteter_kun_fra_indhold_og_uden_naegtelser(self):
        self.assertEqual(fund(pitch="Søge efter måske billige priser", nytaar=None)["aktiviteter"], [])
        self.assertEqual(fund(pitch="Se https://example.com/sauna", nytaar=None)["aktiviteter"], [])
        for tekst in ["Ingen sauna", "Uden sauna", "Inte bastu", "Uten badstue", "Ohne Sauna", "Sauna er lukket", "Bastu är stängd"]:
            with self.subTest(tekst=tekst):
                self.assertNotIn("sauna", fund(pitch=tekst)["aktiviteter"])
        f = fund(pitch="Ingen sauna. Men sauna i nabobyen.")
        self.assertIn("sauna", f["aktiviteter"])
        f = fund(nytaar=None, overnatning=[ophold(note="Sauna ved søen")],
                 oplevelser=[{"url": "https://example.com/sauna", "pris": "Sauna", "aabent": "Ski"}])
        self.assertEqual(f["aktiviteter"], [])
        f = fund(pitch="Arbejd i stilhed", ro_tekst="Arbejdsro", nytaar=None)
        self.assertEqual(f["aktiviteter"], ["arbejde-ro"])
        self.assertNotIn("arbejde-ro", fund(pitch="Arbejdsro og vandring")["aktiviteter"])

    def test_aktiviteter_alle_felter_og_januar_uden_fest(self):
        m = {"pitch": "Strand", "ro_tekst": "Ro ved skoven", "nytaar": {"tekst": "Nytårsfest"},
             "oplevelser": [{"navn": "Sauna", "tekst": "Vandretur og museum"}]}
        f = b.normalisér(m, "feb", None)
        self.assertEqual(set(f["aktiviteter"]), {"hav", "soe-skov", "sauna", "natur", "kultur"})
        self.assertNotIn("Fest og nytårsliv", f["aktivitet_navne"])
        self.assertIn("fest", b.normalisér(m, "dk", None)["aktiviteter"])

    def test_biler_renses_som_de_andre_bilag(self):
        with tempfile.TemporaryDirectory() as tmp:
            rod = pathlib.Path(tmp)
            kilde, biler, ud, ord_ = [rod / n for n in ("resultat.json", "biler.json", "ud.json", "ord.txt")]
            kilde.write_text('{"muligheder": []}')
            ord_.write_text("hemmeligtord")
            biler.write_text(json.dumps({"status": "hemmeligtord. Intet set.", "moenstre": [{
                "title": "En fører på 24 år", "text": "Ingen fast frist.", "checked": "2026-11-29T04:00:00Z"}]}))
            with patch.dict(os.environ, {"NYTAAR_PRIVATE_WORDS": str(ord_)}):
                b.main([str(kilde), "--out", str(ud), "--biler", str(biler),
                        "--planer", str(rod / "mangler"), "--planb", str(rod / "mangler"), "--praktisk", str(rod / "mangler")])
            tekst = ud.read_text()
            self.assertNotIn("hemmeligtord", tekst)
            self.assertNotIn("24 år", tekst)
            self.assertEqual(json.loads(tekst)["biler"]["moenstre"][0]["checked"], "2026-11-29T05:00:00+01:00")

    def test_tal_og_overslag(self):
        self.assertEqual(b.tal("1.523 kr."), 1523)
        self.assertEqual(b.tal("762,5"), 762.5)
        self.assertIsNone(b.tal(None))
        for tekst, forventet in [("= 1606.93 DKK pr. person.", 1607),
                                  ("giver 1.971,08 kr. pr. person. Tre nætter 300 kr. pr. person", 1971),
                                  ("cirka 2.485 kr. pr. person før parkering", 2485)]:
            self.assertEqual(b.overslag_pp(tekst), forventet)
        for note in ("Transport alene", "Overnatning er ikke set", "samlet pris er ukendt",
                     "Overnatning ukendt", "Overnatningen er ukendt", "ingen samlet pris"):
            self.assertIsNone(b.overslag_pp("Bilen 823 kr. pr. person. " + note))
        self.assertIsNone(b.overslag_pp(None))

    def test_tider(self):
        vinter = datetime(2026, 11, 29, 3, 20, tzinfo=NEUTRAL).isoformat()
        sommer = datetime(2026, 7, 29, 3, 20, tzinfo=NEUTRAL).isoformat()
        self.assertEqual(b.tid(vinter), "2026-11-29T09:20:00+01:00")
        self.assertEqual(b.tid(sommer), "2026-07-29T10:20:00+02:00")
        self.assertEqual(b.rens("Set " + vinter + "."), "Set 29. nov. kl. 09.20.")
        self.assertEqual(b.rens("Set 2026-11-29T09:14 uden zone."), "Set 29. nov. kl. 09.14 uden zone.")
        self.assertEqual(b.rens("Afgang 12:30 og kl. 14.00 CET."), "Afgang 12.30 og kl. 14.00.")
        self.assertEqual(b.rens("Set 2026-11-29T04:37:11Z."), "Set 29. nov. kl. 05.37.")
        self.assertIsNone(b.tid("2026-11-29T15:46-15:47"))
        self.assertEqual(b.dato("book senest 10.1.2027"), "2027-01-10")
        self.assertEqual(b.dato("senest 30. november 2026"), "2026-11-30")

    def test_privat_ord_kun_lokalt(self):
        with tempfile.TemporaryDirectory() as tmp:
            sti = pathlib.Path(tmp) / "ord.txt"
            sti.write_text("hemmeligtord\n", encoding="utf-8")
            with patch.dict(os.environ, {"NYTAAR_PRIVATE_WORDS": str(sti)}):
                self.assertEqual(b.rens("Privat hemmeligtord. Fint sted."), "Fint sted.")
                self.assertEqual(b.rens("Se https://example.com/hemmeligtord/data.json."),
                                 "Se https://example.com/hemmeligtord/data.json.")
                self.assertEqual(b.url("https://example.com/hemmeligtord"), "https://example.com/hemmeligtord")
                self.assertEqual(b.rens_alt({"agent": "internt", "tekst": "hemmeligtord"}), {"tekst": None})
        self.assertEqual(b.rens("Privat hemmeligtord."), "Privat hemmeligtord.")
        self.assertEqual(b.rens("Fra briefen. Fint."), "Fint.")
        self.assertEqual(b.rens("Rute: søen. null."), "Rute, søen. ukendt.")
        self.assertIsNone(b.url("javascript:alert(1)"))
        self.assertEqual(b.url("https://example.com/a b"), "https://example.com/a%20b")

    def test_valuta(self):
        tekst = "101.87 XXX pr. nat. Pris vist i XXX (ECB 27.11 til 3.7387 kr pr. XXX)."
        self.assertIn("381 kr.", b.rens(tekst))
        self.assertNotIn("XXX", b.rens(tekst))
        r = b.rens_alt({"valuta": "XXX", "pris_total": 407.48, "pris_dkk_for_to": 1523})
        self.assertEqual((r["valuta"], r["pris_total"]), ("DKK", 1523))

    def test_kalender_datoer(self):
        blandet = "ikke ledig 26.12 til 28.12, ledig 29.12 til 4.1"
        self.assertTrue(b.er_ledig(blandet, "29.12.2026-02.01.2027"))
        for n in (None, "26.12-2.1", "29.12-5.1", "datoer ukendte"):
            self.assertFalse(b.er_ledig(blandet, n))
        for tekst in ("ledig 29.12 til 4.1, optaget før 29.12", "optaget, ledig 29.12-2.1"):
            self.assertTrue(b.er_ledig(tekst, "29.12-2.1"))
        for tekst in ("ikke ledig", "ledighed ikke set", "optaget", None):
            self.assertFalse(b.er_ledig(tekst))
        self.assertTrue(b.er_ledig("ledig ved tjek"))
        self.assertFalse(b.optaget(fund(overnatning=[dict(ophold(), ledighed="ikke ledighed set")])) )
        self.assertTrue(b.optaget(fund(overnatning=[dict(ophold(), ledighed=blandet, naetter="26.12-2.1")])) )

    def test_pris_og_maerke_faelles_grundlag(self):
        billig = dict(ophold(), navn="Billigt", kilde="tredjepart", pris_dkk_for_to=1500)
        dyr = dict(ophold(), navn="Dyrt", pris_dkk_for_to=4000)
        f = fund(overnatning=[dyr, billig])
        self.assertFalse(f["ledig"])
        self.assertTrue(f["ledig_tredjepart"])
        self.assertTrue(f["tjek_selv"])
        self.assertEqual(f["prisgrundlag"], [1])
        self.assertEqual(b.ledig_maerke(f), "Set ledig hos tredjepart")
        f = fund(overnatning=[dict(billig, ledighed="ikke set"), dyr])
        self.assertFalse(f["ledig"] or f["ledig_tredjepart"])
        f = fund(overnatning=[dict(ophold(), ledighed="ledig, kortophold skal aftales")])
        self.assertEqual(b.ledig_maerke(f), "Ledig ifølge kalender, kortophold skal aftales")
        self.assertFalse(fund(overnatning=[])["ledig"])

    def test_optaget_overlapper_ophold(self):
        for status in ("optaget", "udsolgt", "utilgængelig", "bokat", "ej tillgängligt", "ikke ledig"):
            for periode in ("31.12 til 1.1", "28.12 til 30.12", "1.1 til 3.1", "28.12 til 3.1"):
                tekst = f"ledig 29.12 til 4.1, {status} {periode}"
                with self.subTest(tekst=tekst):
                    self.assertFalse(b.er_ledig(tekst, "29.12-2.1"))
                    self.assertFalse(fund(overnatning=[dict(ophold(), ledighed=tekst)])["ledig"])
            for periode in ("28.12 til 29.12", "2.1 til 3.1"):
                self.assertTrue(b.er_ledig(f"{status} {periode}, ledig 29.12 til 4.1", "29.12-2.1"))

    def test_helsingborg_hovedforslag(self):
        sti = ROD / "nytaar-kilder" / "rt3-skaane" / "resultat.json"
        m = next(m for m in json.loads(sti.read_text())["muligheder"] if m["id"] == "rt3-skaane-helsingborg-takvaaning")
        for eksplicit in (True, False):
            if not eksplicit:
                m.pop("prisgrundlag")
            f = b.normalisér(m, "rt3-skaane", None)
            self.assertEqual(f["prisgrundlag"], [0])
            self.assertEqual(f["pris_pp"], 1928)
            self.assertEqual(f["overnatning"][0]["naetter"], "29.12-2.1")
            overnatning = [t for t in b.todo(f) if t["tekst"].startswith("Overnatning")]
            self.assertEqual(len(overnatning), 1)
            self.assertIn("29.12-2.1", overnatning[0]["tekst"])
        m["overnatning"][0]["ledighed"] = "optaget 29.12 til 2.1"
        self.assertFalse(b.normalisér(m, "rt3-skaane", None)["ledig"])

    def test_wroclaw_hovedforslag(self):
        sti = ROD / "nytaar-kilder" / "oest" / "resultat.json"
        m = next(m for m in json.loads(sti.read_text())["muligheder"] if m["id"] == "wroclaw-polsat")
        f = b.normalisér(m, "oest", None)
        self.assertEqual(f["prisgrundlag"], [3])
        self.assertEqual(f["pris_pp"], 2803)
        o = f["overnatning"][3]
        self.assertEqual(o["naetter"], "30.12-2.1")
        self.assertEqual(o["pris_dkk_for_to"], 2496)
        overnatning = [t for t in b.todo(f) if t["tekst"].startswith("Overnatning")]
        self.assertEqual(len(overnatning), 1)
        self.assertIn("30.12-2.1", overnatning[0]["tekst"])
        self.assertIn("dateIn=2026-12-30&nights=3", overnatning[0]["url"])
        m["overnatning"][3]["ledighed"] = "optaget 30.12 til 2.1"
        f = b.normalisér(m, "oest", None)
        self.assertFalse(f["ledig"])
        self.assertIn("dateIn=2026-12-30&nights=3", b.todo(f)[0]["url"])

    def test_tydeligt_prisgrundlag(self):
        ov = [dict(ophold(), naetter="29.12-2.1", pris_dkk_for_to=3000, kilde="tredjepart"),
              dict(ophold(), naetter="30.12-2.1", pris_dkk_for_to=1000)]
        f = fund(overnatning=ov, regnestykke="4 nætter, overnatning 3.000 kr. for to plus bus.")
        self.assertEqual(f["prisgrundlag"], [0])
        self.assertFalse(f["ledig"])
        ov = [dict(ophold(), navn="Twin", pris_dkk_for_to=3000),
              dict(ophold(), navn="Sovesal", pris_dkk_for_to=1000, kilde="tredjepart")]
        self.assertTrue(fund(overnatning=ov, prisgrundlag=[0], regnestykke="4 nætter, twin 3.000 kr. plus bus.")["ledig"])

    def test_logtekster(self):
        self.assertEqual(refresh.uden_kolon("NYT: afhentning 2026-11-29T08:20:00+01:00. Fejl: prøv igen"),
                         "NYT, afhentning 29. nov. kl. 08.20. Fejl, prøv igen")
        self.assertEqual(refresh.uden_kolon("Kilde: https://example.com/a?tid=12:30"),
                         "Kilde, https://example.com/a?tid=12:30")

    def test_flere_rutestop(self):
        rute = [{"sted": "A", "naetter": "29.12-31.12"}, {"sted": "B", "naetter": "31.12-2.1"}]
        ov = [dict(ophold(), naetter="29.12-31.12"), dict(ophold(), navn="B", naetter="31.12-2.1")]
        f = fund(rute=rute, overnatning=ov)
        self.assertTrue(f["ledig"])
        self.assertEqual(f["prisgrundlag"], [0, 1])
        self.assertEqual(len([t for t in b.todo(f) if t["tekst"].startswith("Overnatning")]), 2)
        ov[1]["ledighed"] = "ikke set"
        self.assertFalse(fund(rute=rute, overnatning=ov)["ledig"])
        self.assertFalse(fund(rute=rute, overnatning=ov[:1])["ledig"])

    def test_adresser(self):
        for separator in (" ; ", "%20;%20"):
            adresse = "https://example.com/a" + separator + "https://example.com/b"
            k = b.kilde({"tekst": "Fest", "kilde": adresse})
            self.assertEqual(k["kilde"], "https://example.com/a")
            self.assertEqual(k["kilder"], ["https://example.com/b"])
            self.assertEqual(b.kilde(b.rens_alt({"tekst": "Fest", "kilde": adresse})), k)
            self.assertEqual(b.alle_links(adresse, []), ["https://example.com/a", "https://example.com/b"])
            self.assertEqual(b.rens_alt({"kilde": adresse})["kilder"], ["https://example.com/b"])
        self.assertEqual(b.url("https://example.com/a;b=2"), "https://example.com/a;b=2")

    def test_bil_og_sortering(self):
        bil = dict(km_i_alt=380, braendstof_dkk=385.07, broer_faerger_dkk=470, parkering_dkk=None)
        self.assertIsNone(fund(bil=bil)["bil"]["i_alt_dkk"])
        self.assertEqual(fund(bil=dict(bil, parkering_dkk=0))["bil"]["pr_person_dkk"], 427.54)
        a = fund(id="a", by="A", ro=10, overnatning=[])
        c = fund(id="c", by="C", ro=7)
        d = fund(id="d", by="D", ro=9, samlet_pris_pr_person_dkk=2600)
        self.assertEqual(b.bedste([a, c, d]), ["c", "a", "d"])
        self.assertFalse(b.langt_over_maal(fund(samlet_pris_pr_person_dkk=2500)))
        self.assertTrue(b.langt_over_maal(d))
        self.assertIsNone(fund(id="vikingline-helsingfors-nytaar", normalpris_pr_person_dkk=3000)["normal_pp"])

    def test_samling_og_noter(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = pathlib.Path(tmp)
            (t / "dk").mkdir()
            m = dict(id="tur", titel="Tur", by="By", type="hytte", overnatning=[ophold()],
                     transport=[{"maade": "Bus", "tjekket": "2026-11-28T09:00+01:00"},
                                {"maade": "Tog", "tjekket": "2026-11-29T13:00+01:00"}],
                     regnestykke="Hytte og transport giver 1.200 kr. pr. person.",
                     tjekket="2026-11-29T14:00+01:00")
            sti = t / "dk" / "resultat.json"
            sti.write_text(json.dumps({"tjekket": "2026-11-27T15:00+01:00", "muligheder": [m, copy.deepcopy(m), dict(m, id="ukendt", titel="Anden", by="Anden", overnatning=[])]}))
            d = b.byg([sti], nu=datetime(2026, 11, 30, tzinfo=b.KBH))
        n = d["noegletal"]
        self.assertEqual(n["antal"], 2)
        self.assertEqual(n["dubletter_fjernet"], 1)
        self.assertEqual(n["antal_ledige"], 1)
        self.assertEqual(n["billigst"]["pris_pp"], 1200)
        self.assertTrue(n["billigst"]["overslag"])
        self.assertEqual(n["tjekket_fra"], "2026-11-28T09:00:00+01:00")
        self.assertEqual(n["tjekket_til"], "2026-11-29T13:00:00+01:00")
        tekst = b.md(d)
        self.assertIn("Pris pr. person overslag ca. 1.200 kr.", tekst)
        self.assertIn("Overslag ca. 1.200 kr.", d["fund"][0]["begrundelse"])
        self.assertNotIn("ukendt kr.", tekst)
        self.assertNotIn(". .", tekst)
        self.assertNotRegex(tekst, r"\d{4}-\d\d-\d\dT")

    def test_standardkilder_og_bilag(self):
        with tempfile.TemporaryDirectory() as tmp:
            rod = pathlib.Path(tmp)
            k = rod / "nytaar-kilder"
            (k / "dk").mkdir(parents=True)
            (k / "dk" / "resultat.json").write_text(json.dumps({"muligheder": [{"id": "tur", "titel": "Tur"}]}))
            for omr in b.OMRAADE:
                if omr != "dk":
                    (k / omr).mkdir()
                    (k / omr / "resultat.json").write_text('{"muligheder": []}')
            for key, v in {"planer": [{"id": "tur", "titel": "Plan", "i_alt_pr_person_dkk": 1650}],
                           "praktisk": {"pakkeliste": ["Isskraber"]}, "planb": {"titel": "Reserve"}}.items():
                (k / (key + ".json")).write_text(json.dumps(v))
            ud, noter = rod / "ud.json", rod / "noter.md"
            with patch.object(b, "__file__", str(rod / "scripts" / "build_nytaar.py")):
                b.main(["--out", str(ud), "--md", str(noter)])
            d = json.loads(ud.read_text())
            self.assertEqual(d["noegletal"]["antal"], 1)
            self.assertEqual(d["planer"][0]["i_alt_pr_person_dkk"], 1650)
            self.assertIn("Fire færdige planer", noter.read_text())
            self.assertIn("planb", d)
            self.assertEqual(d["praktisk"]["pakkeliste"], ["Isskraber"])
            b.main([str(k / "dk" / "resultat.json"), "--out", str(ud), "--planb", str(rod / "mangler"),
                    "--planer", str(k / "planer.json"), "--praktisk", str(k / "praktisk.json")])
            self.assertNotIn("planb", json.loads(ud.read_text()))


if __name__ == "__main__":
    unittest.main()
