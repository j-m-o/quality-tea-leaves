"""Tests for the Almanac and the retune loop. Run: python -m unittest discover -s tests -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "quality-tea-leaves"
sys.path.insert(0, str(SKILL / "scripts"))
import almanac  # noqa: E402
import almanac_render  # noqa: E402
import tealeaves  # noqa: E402

DEMO = SKILL / "assets" / "almanac-demo"
AS_OF = json.loads((DEMO / "manifest.json").read_text())["graded_at"]


def load(name):
    return json.loads((DEMO / name).read_text())


def deck():
    return json.loads((SKILL / "assets" / "deck.json").read_text())


def history(values, threshold=10):
    """A tiny Almanac for one card, one reading a week from 2026-01-05."""
    readings = []
    for k, v in enumerate(values):
        entry = {"state": "clouded", "missing": ["x"]} if v is None else {"state": "upright" if v > threshold else "quiet", "value": v}
        readings.append({"as_of": f"2026-01-{5 + 7 * k:02d}T00:00:00Z" if 5 + 7 * k <= 31 else
                         f"2026-02-{5 + 7 * k - 31:02d}T00:00:00Z", "cards": {"fool": entry}})
    return readings


def event(i, at):
    return {"id": f"E{i}", "at": at, "cards": ["fool"], "summary": f"event {i}"}


class Grading(unittest.TestCase):
    def grade(self, values, events, threshold=10, graded_at="2026-03-30T00:00:00Z"):
        rows, status = almanac.grade_card("fool", history(values, threshold), events, threshold, 28, almanac.parse_ts(graded_at))
        return [r["outcome"] for r in rows], status

    def test_warning_comes_true_within_window(self):
        out, status = self.grade([20, 5, 5, 5, 5], [event(1, "2026-01-20T00:00:00Z")])
        self.assertEqual(out[0], "hit")
        self.assertEqual(status["E1"], "foreseen")

    def test_warning_without_trouble_is_false_alarm(self):
        out, _ = self.grade([20, 5, 5, 5, 5], [])
        self.assertEqual(out[0], "false_alarm")

    def test_trouble_after_window_does_not_count(self):
        out, status = self.grade([20, 5, 5, 5, 5, 5], [event(1, "2026-02-03T00:00:00Z")])
        self.assertEqual(out[0], "false_alarm")
        self.assertEqual(status["E1"], "missed")
        self.assertEqual(out[4], "miss")

    def test_unforeseen_trouble_is_charged_to_reading_on_watch(self):
        out, _ = self.grade([5, 5, 5, 5], [event(1, "2026-01-14T00:00:00Z")])
        self.assertEqual(out, ["calm", "miss", "calm", "calm"])

    def test_clouded_watch_is_not_charged(self):
        out, status = self.grade([5, None, 5, 5], [event(1, "2026-01-14T00:00:00Z")])
        self.assertEqual(out[1], "clouded")
        self.assertEqual(status["E1"], "unseen")
        self.assertNotIn("miss", out)

    def test_unsettled_weeks_are_pending(self):
        out, _ = self.grade([5, 20], [], graded_at="2026-01-20T00:00:00Z")
        self.assertEqual(out, ["pending", "pending"])

    def test_early_trouble_settles_a_warning_before_its_window_ends(self):
        out, _ = self.grade([20], [event(1, "2026-01-07T00:00:00Z")], graded_at="2026-01-10T00:00:00Z")
        self.assertEqual(out, ["hit"])

    def test_trouble_after_grading_time_is_ignored(self):
        out, _ = self.grade([20], [event(1, "2026-01-08T00:00:00Z")], graded_at="2026-01-07T00:00:00Z")
        self.assertEqual(out, ["pending"])

    def test_verdicts(self):
        cfg = deck()["almanac"]
        base = {"hit": 0, "false_alarm": 0, "miss": 0, "calm": 0, "clouded": 0, "pending": 0}

        def v(**kw):
            c = {**base, **kw}
            c["correct"], c["wrong"] = c["hit"] + c["calm"], c["false_alarm"] + c["miss"]
            return almanac.verdict(c, cfg)
        self.assertEqual(v(hit=5, calm=10), "trusted")
        self.assertEqual(v(hit=2, false_alarm=5, calm=10), "noisy")
        self.assertEqual(v(hit=2, miss=2, calm=10), "quiet")
        self.assertEqual(v(hit=2, calm=4, clouded=10), "clouded")
        self.assertEqual(v(hit=1, calm=3), "learning")


class DemoAlmanac(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = almanac.scorecard(deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        cls.by_id = {c["id"]: c for c in cls.card["cards"]}

    def test_only_forward_looking_cards_are_graded(self):
        self.assertEqual(len(self.card["cards"]), 8)
        self.assertEqual(self.card["not_graded"], ["Death", "The Star"])

    def test_verdicts_tell_the_story(self):
        expected = {"fool": "trusted", "emperor": "trusted", "hierophant": "clouded", "hermit": "noisy",
                    "hanged_man": "trusted", "flaky_tower": "noisy", "moon": "quiet", "judgement": "trusted"}
        self.assertEqual({k: c["verdict"] for k, c in self.by_id.items()}, expected)

    def test_totals_add_up(self):
        t = self.card["totals"]
        self.assertEqual(t["hit"] + t["false_alarm"] + t["miss"] + t["calm"] + t["clouded"] + t["pending"], 26 * 8)
        self.assertIn(f"Of {t['hit'] + t['false_alarm']} warnings, {t['hit']} came true", self.card["headline"])

    def test_holdout_is_the_last_four_settled_weeks(self):
        self.assertEqual(self.card["holdout"], ["2026-10-12T00:00:00Z", "2026-10-19T00:00:00Z",
                                                "2026-10-26T00:00:00Z", "2026-11-02T00:00:00Z"])

    def test_train_view_hides_the_holdout(self):
        view = almanac.train_view(deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        seen = {w["as_of"] for c in view["cards"] for w in c["weeks"]}
        self.assertFalse(seen & set(self.card["holdout"]))
        self.assertEqual(len(seen), 22)

    def test_no_people_in_outcomes(self):
        for e in load("outcomes.json")["events"]:
            self.assertNotIn("@", e["summary"])


class Retune(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outcome = almanac.judge(load("proposals.json"), deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        cls.by_card = {r["card"]: r for r in cls.outcome["results"]}

    def failed(self, card):
        return [f["guard"] for f in self.by_card[card]["failed"]]

    def test_flaky_tower_passes_and_cuts_false_alarms(self):
        r = self.by_card["flaky_tower"]
        self.assertEqual(r["decision"], "passed")
        self.assertLess(r["after"]["train"]["false_alarm"], r["before"]["train"]["false_alarm"])
        self.assertEqual(r["after"]["all"]["miss"], r["before"]["all"]["miss"])

    def test_guardian_cannot_miss_more_to_look_tidier(self):
        r = self.by_card["hanged_man"]
        self.assertEqual(r["decision"], "rejected")
        self.assertEqual(self.failed("hanged_man")[0], "guardian")
        self.assertGreater(r["after"]["train"]["correct"], r["before"]["train"]["correct"])  # it looked better
        self.assertIn("checkout outage on October 15", r["failed"][0]["detail"])

    def test_holdout_catches_overfitting(self):
        self.assertEqual(self.failed("hermit"), ["holdout"])

    def test_moon_passes_and_stops_missing(self):
        r = self.by_card["moon"]
        self.assertEqual(r["decision"], "passed")
        self.assertEqual(r["after"]["all"]["miss"], 0)

    def test_status_waits_for_a_human(self):
        self.assertEqual(self.outcome["status"], "AWAITING_HUMAN_PROMOTION")

    def judge_one(self, proposal):
        return almanac.judge({"proposals": [proposal]}, deck(), load("almanac.json"), load("outcomes.json"), AS_OF)["results"][0]

    def test_invalid_and_stale_proposals_are_refused(self):
        cases = [
            {"card": "death", "change": {"threshold": {"from": 1.0, "to": 2.0}}, "why": "x"},
            {"card": "fool", "change": {"threshold": {"from": 7, "to": 12}}, "why": "x"},
            {"card": "fool", "change": {"threshold": {"from": 10, "to": 12}}, "why": " "},
            {"card": "fool", "change": {"min_sample": {"from": 10, "to": 5}}, "why": "x"},
            {"card": "fool", "change": {"threshold": {"from": 10, "to": -1}}, "why": "x"},
        ]
        for p in cases:
            with self.subTest(p=p):
                r = self.judge_one(p)
                self.assertEqual(r["decision"], "rejected")
                self.assertEqual(r["failed"][0]["guard"], "invalid")

    def test_a_change_with_no_gain_is_refused(self):
        r = self.judge_one({"card": "emperor", "change": {"threshold": {"from": 0, "to": 0.5}}, "why": "x"})
        self.assertIn("no_gain", [f["guard"] for f in r["failed"]])

    def test_budget_caps_proposals_per_run(self):
        many = {"proposals": [{"card": "moon", "change": {"threshold": {"from": 25, "to": 15}}, "why": "x"}] * 7}
        run = almanac.judge(many, deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        self.assertEqual([r["failed"][0]["guard"] for r in run["results"][5:]], ["budget", "budget"])

    def test_suggest_never_sees_the_holdout_and_can_be_fooled(self):
        props = almanac.suggest(deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        cards = {p["card"] for p in props["proposals"]}
        self.assertIn("hermit", cards)
        run = almanac.judge(props, deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        hermit = next(r for r in run["results"] if r["card"] == "hermit")
        self.assertEqual(hermit["decision"], "rejected")


class LedgerAndPromotion(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.ledger = self.dir / "ledger.jsonl"
        run = almanac.judge(load("proposals.json"), deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        almanac.log_run(self.ledger, run, AS_OF)

    def test_ledger_verifies_and_detects_edits(self):
        self.assertEqual(almanac.verify(self.ledger), [])
        text = self.ledger.read_text().replace('"to": 5', '"to": 9')
        self.ledger.write_text(text)
        self.assertTrue(almanac.verify(self.ledger))

    def test_promotion_writes_a_new_deck_and_logs_it(self):
        new = almanac.promote(self.ledger, [1, 4], "Release owner", deck(), "2026-12-01T00:00:00Z")
        cards = {c["id"]: c for c in new["cards"]}
        self.assertEqual(new["version"], "1.3.0")
        self.assertEqual(cards["flaky_tower"]["threshold"], 5)
        self.assertEqual(cards["moon"]["threshold"], 15)
        self.assertEqual(deck()["version"], "1.2.0")  # the bundled deck is untouched
        last = almanac.read_ledger(self.ledger)[-1]
        self.assertEqual((last["kind"], last["by"]), ("promotion", "Release owner"))
        self.assertEqual(almanac.verify(self.ledger), [])

    def test_rejected_proposals_cannot_be_promoted(self):
        with self.assertRaises(almanac.AlmanacError):
            almanac.promote(self.ledger, [2], "Release owner", deck(), "2026-12-01T00:00:00Z")

    def test_promotion_needs_a_human(self):
        with self.assertRaises(almanac.AlmanacError):
            almanac.promote(self.ledger, [1], "  ", deck(), "2026-12-01T00:00:00Z")

    def test_promotion_refuses_a_tampered_ledger(self):
        self.ledger.write_text(self.ledger.read_text().replace("passed", "PASSED", 1))
        with self.assertRaises(almanac.AlmanacError):
            almanac.promote(self.ledger, [1], "Release owner", deck(), "2026-12-01T00:00:00Z")

    def test_promoted_deck_reads(self):
        new = almanac.promote(self.ledger, [1], "Release owner", deck(), "2026-12-01T00:00:00Z")
        path = self.dir / "deck-next.json"
        path.write_text(json.dumps(new))
        reading = tealeaves.read(SKILL / "assets" / "demo", deck_path=path)
        self.assertEqual(reading["deck_version"], "1.3.0")


class Recording(unittest.TestCase):
    def test_a_real_reading_records_its_measurements(self):
        reading = tealeaves.read(SKILL / "assets" / "demo")
        book = almanac.record(None, reading)
        cards = book["readings"][0]["cards"]
        self.assertEqual(cards["hierophant"]["state"], "clouded")
        self.assertIn("value", cards["flaky_tower"])
        self.assertEqual(cards["flaky_tower"]["threshold"], 3)
        with self.assertRaises(almanac.AlmanacError):
            almanac.record(book, reading)

    def test_pr_readings_are_not_recorded(self):
        reading = tealeaves.read(SKILL / "assets" / "demo", pr_path=SKILL / "assets" / "demo" / "demo_pr.json")
        with self.assertRaises(almanac.AlmanacError):
            almanac.record(None, reading)

    def test_replay_matches_the_reading(self):
        reading = tealeaves.read(SKILL / "assets" / "demo")
        book = almanac.record(None, reading)
        for c in reading["cards"]:
            if c.get("measured"):
                with self.subTest(card=c["id"]):
                    warned = almanac.warns(book["readings"][0]["cards"][c["id"]], c["measured"]["threshold"])
                    self.assertEqual(warned, c["state"] == "upright")


class Contract(unittest.TestCase):
    def test_outcomes_without_evidence_refs_are_refused(self):
        bad = {"events": [{"id": "E1", "at": "2026-06-01T00:00:00Z", "cards": ["fool"]}]}
        with self.assertRaises(almanac.AlmanacError):
            almanac.scorecard(deck(), load("almanac.json"), bad, AS_OF)


class Pages(unittest.TestCase):
    def test_demo_writes_every_page_without_em_dashes(self):
        out = Path(tempfile.mkdtemp())
        _, _, paths = almanac.run_demo(out)
        for p in paths:
            text = p.read_text()
            self.assertTrue(text.strip(), p.name)
            self.assertNotIn(chr(0x2014), text, p.name)
        html = (out / "retune.html").read_text()
        self.assertIn("almanac.py promote", html)
        self.assertIn("REJECTED BY THE RULES", html)

    def test_markdown_has_one_row_per_graded_card(self):
        card = almanac.scorecard(deck(), load("almanac.json"), load("outcomes.json"), AS_OF)
        md = almanac_render.almanac_md(card)
        self.assertEqual(md.count("\n| The ") + md.count("\n| Judgement"), 8)


if __name__ == "__main__":
    unittest.main()
