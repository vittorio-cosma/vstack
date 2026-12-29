#!/usr/bin/env python3
"""Tests for roadmap-publish.py. Run: python3 orchestrator/ccpm/references/scripts/test_roadmap_publish.py"""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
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
    def test_unchanged_roadmap_is_not_republished(self):
        with mock.patch.object(rp, "load", return_value=model(pr(1, "B1"))), \
                mock.patch.object(rp, "push_files") as push:
            with mock.patch.object(rp, "published", return_value=(None, {})):
                rp.publish({"plan": "p"}, "o/r", NOW)
            state = json.loads(push.call_args[0][1]["state.json"])
            with mock.patch.object(rp, "published", return_value=("h", state)):
                self.assertEqual(rp.publish({"plan": "p"}, "o/r", NOW + 60), "up to date")
                self.assertEqual(push.call_count, 1)
                rp.publish({"plan": "p"}, "o/r", NOW + 3700)
        self.assertEqual(push.call_count, 2)

    def test_load_ignores_merges_into_other_branches_and_uses_the_first_plan_commit(self):
        prs = [dict(pr(1, "B1"), baseRefName="main"), dict(pr(2, "B2"), baseRefName="feat/x"),
               dict(pr(3, "B2b", start="2025-01-01T00:00:00Z"), baseRefName="main")]
        with mock.patch.object(rp, "gh", side_effect=[PLAN, "2026-01-02T00:00:00Z\n2025-12-01T00:00:00Z\n", "main\n"]), \
                mock.patch.object(rp, "ghj", return_value=prs):
            m = rp.load({"plan": "p"}, "o/r")
        self.assertEqual([s["state"] for s in phase(m, "B")["slices"]], ["done", "todo", "todo"])

    def test_broken_or_missing_config_is_reported(self):
        for text, want in (("{oops", "not valid JSON"), ("[]", "no \"plan\"")):
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / ".claude").mkdir()
                (Path(d) / ".claude/roadmap.json").write_text(text)
                with mock.patch.object(rp, "here", return_value=Path(d)), \
                        contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(rp.main(["publish"]), 1)
            self.assertIn(want, err.getvalue())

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


    def test_phased_plan_guide_example_parses(self):
        guide = Path(__file__).parents[4] / "skills/_shared/phased-plan.md"
        example = guide.read_text().split("```markdown\n")[1].split("```")[0]
        _, phases = rp.parse_plan(example)
        self.assertEqual([(p["key"], len(p["slices"])) for p in phases], [("1", 2), ("2", 1)])


FAKE_GH = """#!/bin/bash
case "$*" in
  "repo view"*) echo o/shop ;;
  "project create"*) echo "$*" >> "$LOG"; echo '{"number": 7, "id": "P7"}' ;;
  "project field-list"*) echo '{"fields": [{"name": "Start", "id": "S"}, {"name": "Target", "id": "T"}]}' ;;
  "project list"*) echo '{"projects": []}' ;;
  "api user"*) echo o ;;
esac
"""


class Init(unittest.TestCase):
    def run_init(self, before=None, **env):
        """Run roadmap-init.sh from a linked worktree; return (project title, config, output)."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            main, tree = d / "main", d / "tree"
            git = ["git", "-C", str(main), "-c", "user.name=t", "-c", "user.email=t@example.com"]
            subprocess.run(["git", "init", "-q", str(main)], check=True)
            subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "x"], check=True)
            subprocess.run(git + ["worktree", "add", "-q", str(tree)], check=True, capture_output=True)
            if before:
                (main / ".claude").mkdir()
                (main / ".claude/roadmap.json").write_text(json.dumps(before))
            (d / "gh").write_text(FAKE_GH)
            (d / "gh").chmod(0o755)
            clean = {k: v for k, v in os.environ.items() if not k.startswith(("ROADMAP_", "GIT_"))}
            r = subprocess.run(["bash", str(Path(__file__).with_name("roadmap-init.sh"))], cwd=tree, text=True,
                               capture_output=True, env=dict(clean, PATH="%s:%s" % (d, clean["PATH"]),
                                                             LOG=str(d / "log"), **env))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertFalse((tree / ".claude").exists() and "ROADMAP_PLAN" in env)
            made = (d / "log").read_text().split("--title ")[1].split(" --format")[0]
            return made, json.loads(((main if "ROADMAP_PLAN" in env else tree) / ".claude/roadmap.json").read_text()), r.stdout

    def test_a_plan_gets_its_own_project_and_a_readme_line(self):
        title, cfg, out = self.run_init(ROADMAP_PLAN="docs/plans/roadmap.md")
        self.assertEqual((title, cfg["title"], cfg["plan"]), ("shop roadmap", "shop roadmap", "docs/plans/roadmap.md"))
        self.assertIn('src="https://github.com/o/shop/raw/roadmap/gantt-light.svg"', out)

    def test_a_planned_repo_keeps_its_project_and_an_epic_one_does_not(self):
        old = {"title": "Vstack Roadmap", "skip": ["A"]}
        title, cfg, _ = self.run_init(before=dict(old, plan="p.md"), ROADMAP_PLAN="p.md")
        self.assertEqual((title, cfg["skip"]), ("Vstack Roadmap", ["A"]))
        self.assertEqual(self.run_init(before=old, ROADMAP_PLAN="p.md")[0], "shop roadmap")

    def test_without_a_plan_nothing_changes(self):
        self.assertEqual(self.run_init()[0], "Vstack Roadmap")


if __name__ == "__main__":
    unittest.main()
