"""Offline test af beskederne (scripts/notify.py). Opretter aldrig rigtige issues.

Kør med: python3 scripts/test_notify.py
"""
import io
import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import notify


def deal(n, fit="passer", start="2026-12-27"):
    return {"id": f"test-{n}", "fit": fit, "route": f"København → Hamborg {n}", "platform": "Testkilde",
            "vehicle": "Bil", "price": "1 EUR for hele turen", "pricePerDayDKK": 3.74,
            "pickupCountry": "DK", "dropoffCountry": "DE", "url": f"https://example.org/{n}",
            "yourPlan": "Hent 27. dec., aflever senest 29. dec.", "fitReason": "En ende i Danmark.",
            "availability": {"from": start, "to": "2027-01-02"}}


def write(tmp, name, obj):
    path = pathlib.Path(tmp) / name
    path.write_text(json.dumps(obj), encoding="utf-8")
    return str(path)


class FakeGh:
    """Står i stedet for gh. Husker kaldene og svarer som GitHub."""
    def __init__(self, issues, fail_list=False):
        self.issues, self.fail_list, self.created = issues, fail_list, []

    def __call__(self, cmd, **kw):
        self.assertSafe(cmd)
        if cmd[1:3] == ["issue", "list"]:
            if self.fail_list:
                raise subprocess.CalledProcessError(1, cmd)
            return subprocess.CompletedProcess(cmd, 0, json.dumps(self.issues), "")
        if cmd[1:3] == ["issue", "create"]:
            self.created.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, f"https://github.com/o/r/issues/{len(self.created)}\n", "")
        raise AssertionError(cmd)

    @staticmethod
    def assertSafe(cmd):
        assert cmd[0] == "gh" and isinstance(cmd, list)


class NotifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, {"GITHUB_REPOSITORY": "o/r", "GITHUB_REPOSITORY_OWNER": "o"})
        env.start()
        self.addCleanup(env.stop)

    def run_main(self, data, fake, *extra):
        out = io.StringIO()
        with patch.object(notify.subprocess, "run", side_effect=fake) as run, redirect_stdout(out):
            code = notify.main(["--data", write(self.tmp.name, "data.json", data), *extra])
        return code, out.getvalue(), run

    def test_body_has_route_dates_price_link_and_hidden_id(self):
        body = notify.body(deal(1))
        for part in ("København → Hamborg 1", "27. dec til 2. jan", "1 EUR for hele turen",
                     "https://example.org/1", "<!-- relocation-watch deal-id=test-1 -->"):
            self.assertIn(part, body)
        self.assertNotIn("—", body + notify.title(deal(1)))
        self.assertEqual(notify.known_ids([{"body": body}]), {"test-1"})

    def test_only_new_matches_and_never_duplicates_closed_issues(self):
        data = {"deals": [deal(1), deal(2), deal(3, fit="naesten"), deal(4, fit="nej")]}
        closed = [{"number": 7, "state": "CLOSED", "body": notify.body(deal(1))}]
        fake = FakeGh(closed)
        code, out, _ = self.run_main(data, fake)
        self.assertEqual(code, 0)
        self.assertEqual(len(fake.created), 1)
        cmd = fake.created[0]
        self.assertIn("deal-id=test-2", cmd[cmd.index("--body") + 1])
        self.assertEqual(cmd[cmd.index("--assignee") + 1], "o")
        self.assertEqual(cmd[cmd.index("-R") + 1], "o/r")
        self.assertEqual(list(cmd[1:3]), ["issue", "create"])

    def test_list_asks_for_all_states(self):
        fake = FakeGh([])
        _, _, run = self.run_main({"deals": [deal(1)]}, fake)
        listing = run.call_args_list[0].args[0]
        self.assertEqual(listing[listing.index("--state") + 1], "all")

    def test_at_most_five_per_run_earliest_first(self):
        data = {"deals": [deal(n, start=f"2026-12-{20 + n}") for n in range(7, 0, -1)]}
        fake = FakeGh([])
        code, out, _ = self.run_main(data, fake)
        self.assertEqual(len(fake.created), 5)
        first = fake.created[0]
        self.assertIn("deal-id=test-1", first[first.index("--body") + 1])
        self.assertIn("2 ture mere venter", out)

    def test_dry_run_creates_nothing(self):
        data = {"deals": [deal(1), deal(2)]}
        existing = write(self.tmp.name, "issues.json", [])
        fake = FakeGh([])
        code, out, run = self.run_main(data, fake, "--dry-run", "--existing", existing)
        self.assertEqual(code, 0)
        self.assertEqual(run.call_count, 0)
        self.assertEqual(out.count("TØR KØRSEL"), 2)

    def test_listing_failure_creates_nothing(self):
        fake = FakeGh([], fail_list=True)
        code, out, _ = self.run_main({"deals": [deal(1)]}, fake)
        self.assertEqual(code, 1)
        self.assertEqual(fake.created, [])

    def test_stopped_tracker_sends_nothing(self):
        fake = FakeGh([])
        code, _, run = self.run_main({"stopped": {"ts": "x"}, "deals": [deal(1)]}, fake)
        self.assertEqual(code, 0)
        self.assertEqual(run.call_count, 0)

    def test_workflow_has_permission_and_step(self):
        wf = (notify.ROOT / ".github" / "workflows" / "refresh.yml").read_text(encoding="utf-8")
        self.assertIn("issues: write", wf)
        self.assertIn("python3 scripts/notify.py", wf)
        self.assertIn("GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}", wf)


if __name__ == "__main__":
    unittest.main()
