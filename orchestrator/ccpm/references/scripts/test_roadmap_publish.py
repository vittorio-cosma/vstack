#!/usr/bin/env python3
"""Tests for roadmap-publish.py. Run: python3 orchestrator/ccpm/references/scripts/test_roadmap_publish.py"""
import importlib.util
import unittest
import xml.dom.minidom
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("rp", Path(__file__).with_name("roadmap-publish.py"))
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)

PLAN = """# Implementation plan: a <demo> & more
## 2. Phase A: paperwork (T0)
- A1. Write it down.
## 3. Phase B: clear the ground (no visible change)
- B1 (T1). Delete dead code: all of it.
- B2 (T2, migration). Drop tables.
- B2b (T2). A rule.
## 4. Phase 1: first (steps 1 and 2)
- 1.1 (T1). Set-up.
- 1.10 (T1). Later.
## 5. Phases 6 to 7: explaining, the rest (steps 8 to 9)
- 6.1 (T1). Commentary.
- 7.1 (T1). Pricing.
## 6. Decisions
- D1. Not a slice.
"""
NOW = rp.when("2026-01-02T12:00:00Z")


def pr(n, title, start="2026-01-01T10:00:00Z", end="2026-01-01T11:00:00Z", state=None):
    return {"number": n, "title": title, "url": "https://x/%d" % n, "createdAt": start, "mergedAt": end,
            "state": state or ("MERGED" if end else "OPEN")}


def model(*prs, since=0):
    title, phases = rp.parse_plan(PLAN, ["A"])
    return {"title": title, "phases": rp.attach(phases, prs, since)}


def phase(m, key):
    return next(p for p in m["phases"] if p["key"] == key)


class Parse(unittest.TestCase):
    def test_phases_and_slices(self):
        title, phases = rp.parse_plan(PLAN, ["A"])
        self.assertEqual(title, "A <demo> & more")
        self.assertEqual([(p["key"], p["name"], [s["id"] for s in p["slices"]]) for p in phases], [
            ("B", "Clear the ground", ["B1", "B2", "B2b"]), ("1", "First", ["1.1", "1.10"]),
            ("6", "Explaining", ["6.1"]), ("7", "The rest", ["7.1"])])

    def test_empty_plan_fails_instead_of_publishing_nothing(self):
        with self.assertRaises(rp.Fail):
            rp.parse_plan("# nothing\n")

    def test_names_slice(self):
        for title, sid, want in [
                ("feat: slice 1.1 set-up", "1.1", True), ("feat: slice 1.10 later", "1.1", False),
                ("chore: bump lib to 1.1", "1.1", False), ("feat: slices 1.1 and 6.1", "6.1", True),
                ("feat: B2 tables", "B2", True), ("feat: B2b rule", "B2", False),
                ("feat: slice 1.1, part two", "1.1", True), ("slice 1.1.", "1.1", True)]:
            self.assertEqual(rp.names_slice(title, sid), want, (title, sid))


class State(unittest.TestCase):
    def test_states(self):
        m = model(pr(1, "B1 x"), pr(2, "slice 1.1 x", end=None), pr(3, "slice 6.1", end=None, state="CLOSED"),
                  pr(4, "slice 7.1"))
        self.assertEqual([p["status"] for p in m["phases"]], ["In Progress", "In Progress", "Todo", "Done"])
        self.assertEqual(phase(m, "1")["open"], ["1.1"])
        self.assertIsNone(phase(m, "1")["end"])

    def test_follow_up_reopens_a_slice(self):
        self.assertEqual(phase(model(pr(1, "slice 7.1"), pr(2, "fix: slice 7.1", end=None)), "7")["done"], 0)

    def test_prs_before_the_plan_are_ignored(self):
        self.assertEqual(phase(model(pr(1, "B1 old"), since=NOW), "B")["done"], 0)


class Draw(unittest.TestCase):
    def test_every_window_draws(self):
        for start in ("2026-01-02T11:59:00Z", "2026-01-01T10:00:00Z", "2025-03-01T10:00:00Z", "2015-01-01T00:00:00Z"):
            m = model(pr(1, "slice 1.1 x", start=start, end=None))
            for theme in rp.THEMES:
                xml.dom.minidom.parseString(rp.svg(m, NOW, theme))
            self.assertIn("in review: 1.1", rp.show(m, NOW))
        xml.dom.minidom.parseString(rp.svg(model(), NOW, "light"))
        self.assertIn("not started", rp.show(model(), NOW))


class Publish(unittest.TestCase):
    def test_due(self):
        still, moving = model(pr(1, "B1"))["phases"], model(pr(1, "B1", end=None))["phases"]
        st = lambda age: {"digest": "d", "generated": NOW - age}
        self.assertTrue(rp.due({}, "d", still, NOW))
        self.assertTrue(rp.due(st(60), "other", still, NOW))
        self.assertFalse(rp.due(st(60), "d", moving, NOW))
        self.assertTrue(rp.due(st(3700), "d", moving, NOW))
        self.assertFalse(rp.due(st(3700), "d", still, NOW))
        self.assertTrue(rp.due(st(90000), "d", still, NOW))

    def test_project_failure_still_publishes_chart_and_retries(self):
        with mock.patch.object(rp, "load", return_value=model(pr(1, "B1"))), \
                mock.patch.object(rp, "published", return_value=("h", {})), \
                mock.patch.object(rp, "sync_project", side_effect=rp.Fail("scope")), \
                mock.patch.object(rp, "push_files") as push:
            with self.assertRaises(rp.Fail):
                rp.publish({"plan": "p", "project_id": "x"}, "o/r", NOW)
        self.assertIn('"digest": null', push.call_args[0][1]["state.json"])

    def test_refuses_a_foreign_roadmap_branch(self):
        refs = [{"ref": "refs/heads/roadmap", "object": {"sha": "s"}}]
        with mock.patch.object(rp, "ghj", side_effect=[refs, rp.Fail("HTTP 404")]):
            with self.assertRaisesRegex(rp.Fail, "not touching"):
                rp.published("o/r")


if __name__ == "__main__":
    unittest.main()
