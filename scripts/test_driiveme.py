"""Offline test af DriiveMe-modulet med en gemt testside (scripts/fixtures/driiveme_list.html).

Turene på testsiden er opdigtede og publiceres aldrig som tilbud. Kør med: python3 scripts/test_driiveme.py
"""
import json
import unittest
import urllib.error
from unittest.mock import patch

import common
from common import ROOT
from source_reader import SourceReader
from sources import driiveme, watchpages

WINDOW = json.loads((ROOT / "data.json").read_text())["window"]
PAGE = (ROOT / "scripts" / "fixtures" / "driiveme_list.html").read_text(encoding="utf-8")
EMPTY = '        <div class="list-trajet-has-more hideme"></div>\n'


def other_ids(page):
    """Samme side med andre ture, som når side 2 læses."""
    return page.replace("details-90000", "details-80000").replace("/12/2026 and", "/11/2026 and")


class DriiveMeTests(unittest.TestCase):
    def setUp(self):
        common.UNKNOWN.clear()

    def run_pages(self, *pages):
        with patch.object(SourceReader, "read", side_effect=list(pages)) as read:
            deals = driiveme.fetch_deals(WINDOW, "test")
        return deals, read

    def test_cards_and_map_line_up(self):
        rows = driiveme.parse_cards(PAGE)
        pois = driiveme.attach(rows, driiveme.parse_pois(PAGE))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["validFrom"], "2026-12-27")
        self.assertEqual(rows[0]["validTo"], "2027-01-02")
        self.assertEqual(rows[0]["options"], ["5 seats", "48 rental hours"])
        self.assertEqual(rows[0]["vehicle"], "City / Manual / 5 seats")
        self.assertEqual(rows[0]["offerEnds"], "2026-12-27 07:00")
        self.assertEqual(pois[0]["key"], "9000001")
        self.assertEqual(pois[2]["names"], ("Malmö", "Bruxelles (Zaventem)"))

    def test_whole_list_until_first_empty_page(self):
        deals, read = self.run_pages(PAGE, other_ids(PAGE), EMPTY, PAGE)
        self.assertEqual(read.call_count, 3)                  # stopper ved første tomme side
        self.assertTrue(read.call_args_list[1].args[0].endswith("?page=2"))
        self.assertEqual(driiveme.LAST_TOTAL, 6)
        self.assertEqual(driiveme.LAST_OTHER, 2)              # de franske ture
        self.assertEqual(len(deals), 4)
        self.assertIsNone(driiveme.PARTIAL)

    def test_copenhagen_deal_fields(self):
        deals, _ = self.run_pages(PAGE, EMPTY)
        deal = next(x for x in deals if x["route"].startswith("Copenhagen"))
        self.assertEqual(deal["id"], "driiveme-copenhagen-airport-hamburg-nord-2026-12-27-2027-01-02-city-manual-5-seats")
        self.assertEqual(deal["direction"], "fra-dk")
        self.assertEqual(deal["fit"], "passer")
        self.assertEqual(deal["route"], "Copenhagen (Airport) → Hamburg (Nord)")
        self.assertEqual(deal["days"], 2)
        self.assertEqual(deal["currency"], "EUR")
        self.assertEqual(deal["pricePerDay"], 0.5)
        self.assertEqual(deal["availability"]["from"], "2026-12-27")
        self.assertEqual(deal["availability"]["to"], "2027-01-02")
        self.assertIn("48 timer", deal["availability"]["detail"])
        self.assertTrue(deal["url"].endswith("-details-9000001.html"))
        self.assertIn("ikke inkluderet", deal["fuel"])
        self.assertIsNone(deal["kmLimit"])

    def test_age_is_never_guessed(self):
        deals, _ = self.run_pages(PAGE, EMPTY)
        for deal in deals:
            self.assertIsNone(deal["minAge"])
            self.assertIsNone(deal["licenseYears"])
            self.assertTrue(deal["minAgeNote"].startswith("Tjek alder og kørekortsår"))
            self.assertNotIn("Tjek aldersgrænsen", deal["fitReason"])
        self.assertIn("Tjek alder og kørekortsår.", deals[0]["fitReason"])

    def test_zone_end_and_dates_outside_window(self):
        deals, _ = self.run_pages(PAGE, EMPTY)
        deal = next(x for x in deals if x["route"].startswith("Malmö"))
        self.assertEqual(deal["direction"], "zone")
        self.assertEqual(deal["fit"], "nej")

    def test_far_away_towns_do_not_fill_unknown_places(self):
        self.run_pages(PAGE, EMPTY)
        self.assertNotIn("Sainte-Geneviève", common.UNKNOWN)
        self.assertNotIn("Argenteuil (Nord)", common.UNKNOWN)

    def test_pages_without_map_data_keep_the_same_ids(self):
        with_map, _ = self.run_pages(PAGE, EMPTY)
        page = PAGE.replace("POIS_TRANSPORTS", "OTHER_DATA")      # side 2 og frem har ingen kortdata
        deals, _ = self.run_pages(page, EMPTY)
        self.assertEqual(len(deals), 2)
        self.assertTrue(all(x["url"].endswith("transport-list?page=1") for x in deals))
        self.assertEqual([x["id"] for x in deals], [x["id"] for x in with_map])

    def test_repeated_page_fails(self):
        with self.assertRaises(ValueError):
            self.run_pages(PAGE, PAGE)

    def test_changed_layout_fails_but_empty_list_is_fine(self):
        with self.assertRaises(ValueError):
            self.run_pages("<html>Changed layout</html>")
        deals, _ = self.run_pages(EMPTY)
        self.assertEqual(deals, [])

    def test_call_budget_gives_partial_instead_of_failure(self):
        reader = SourceReader(max_calls=3, pause=0)
        answers = iter(["User-agent: *\nAllow: /", PAGE, other_ids(PAGE), PAGE])

        def raw(url, delay):            # tæller som den rigtige _raw
            if reader.calls >= reader.max_calls:
                raise RuntimeError("Kildens kaldeloft er nået")
            reader.calls += 1
            return next(answers)
        with patch.object(reader, "_raw", side_effect=raw) as mocked:
            deals = driiveme.fetch_deals(WINDOW, "test", reader=reader)
        self.assertEqual(mocked.call_count, 3)                # robots.txt og to sider
        self.assertEqual(len(deals), 4)
        self.assertTrue(driiveme.PARTIAL)

    def test_too_many_requests_stops_the_source(self):
        reader = SourceReader(pause=0)
        error = urllib.error.HTTPError(driiveme.LIST.format(2), 429, "Too Many Requests", {}, None)
        with patch.object(reader, "_raw", side_effect=["User-agent: *\nAllow: /", PAGE, error]) as raw:
            with self.assertRaises(urllib.error.HTTPError):
                driiveme.fetch_deals(WINDOW, "test", reader=reader)
        self.assertEqual(raw.call_count, 3)                    # intet nyt forsøg efter 429

    def test_budget_and_pause_settings(self):
        self.assertLessEqual(driiveme.MAX_CALLS, 60)
        self.assertGreaterEqual(driiveme.PAUSE, 2)

    def test_driiveme_left_the_watch_pages(self):
        self.assertFalse(any("driiveme" in page[1] for page in watchpages.PAGES))


if __name__ == "__main__":
    unittest.main()
