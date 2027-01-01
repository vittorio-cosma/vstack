#!/usr/bin/env python3
"""Tests for fleet-plan.py. Run: python3 orchestrator/ccpm/references/scripts/test_fleet_plan.py"""
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("fp", HERE / "fleet-plan.py")
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)


class Fleet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)

    def epic(self, name, status="backlog", deps="[]", base=".claude/epics"):
        d = Path(base, name)
        d.mkdir(parents=True)
        (d / "epic.md").write_text(f"---\nname: {name}\nstatus: {status}\ndepends_on_epics: {deps}\n---\n")

    def task(self, epic, num, files="[]", status="open", deps="[]", parallel="true", conflicts="[]"):
        Path(".claude/epics", epic, f"{num}.md").write_text(
            f"---\nname: T{num}\nstatus: {status}\ndepends_on: {deps}\nparallel: {parallel}\n"
            f"conflicts_with: {conflicts}\nfiles: {files}\n---\n")

    def run_plan(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fp.main(list(args))
        return code, out.getvalue()

    def waves(self, workers=5, tracks=3):
        epics, _, _ = fp.load(".", [])
        plan, stuck = fp.waves(epics, workers, tracks)
        return [sorted(t.id for t in w) for w in plan], stuck

    def test_independent_tracks_share_a_wave(self):
        for n, f in (("a", "src/a.ts"), ("b", "src/b.ts")):
            self.epic(n)
            self.task(n, "001", f"[{f}]")
        self.assertEqual(self.waves(), ([["a/001", "b/001"]], []))
        self.assertEqual(self.run_plan()[0], 0)

    def test_cross_track_overlap_blocks_until_ordered_or_accepted(self):
        self.epic("a")
        self.epic("b")
        self.task("a", "001", "[package.json]")
        self.task("b", "001", "[package.json]")
        code, out = self.run_plan()
        self.assertEqual(code, 1)
        self.assertIn("a/001 and b/001 touch the same files: package.json", out)
        self.assertEqual(self.run_plan("--accept", "package.json")[0], 0)
        Path(".claude/epics/b/epic.md").write_text("---\nstatus: backlog\ndepends_on_epics: [a]\n---\n")
        self.assertEqual(self.run_plan()[0], 0)
        self.assertEqual(self.waves()[0], [["a/001"], ["b/001"]])

    def test_accepting_a_file_does_not_accept_a_wider_glob(self):
        self.epic("a")
        self.epic("b")
        self.task("a", "001", "[src/x.ts]")
        self.task("b", "001", "[src/**]")
        self.assertEqual(self.run_plan("--accept", "src/x.ts")[0], 1)

    def test_same_track_overlap_conflict_and_serial_split_waves(self):
        for second in ({"files": "[src/x.ts]"}, {"files": "[y]", "conflicts": "[001]"},
                       {"files": "[y]", "parallel": "false"}):
            with self.subTest(second), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.epic("a")
                self.task("a", "001", "[src/**]")
                self.task("a", "002", **second)
                self.assertEqual(self.waves()[0], [["a/001"], ["a/002"]])

    def test_limits_and_fair_turns(self):
        for n in "abcd":
            self.epic(n)
            for i in "123":
                self.task(n, f"00{i}", f"[{n}/{i}]")
        plan, stuck = self.waves(workers=3, tracks=2)
        self.assertEqual(stuck, [])
        self.assertEqual(plan[0], ["a/001", "a/002", "b/001"])
        self.assertTrue(all(len(w) <= 3 and len({t[0] for t in w}) <= 2 for w in plan))
        self.assertEqual(sum(map(len, plan)), 12)

    def test_running_and_closed_tasks(self):
        self.epic("a")
        self.task("a", "001", "[x]", status="closed")
        self.task("a", "002", "[y]", status="in-progress")
        self.task("a", "003", "[y]", deps="[001]")
        self.assertEqual(self.waves()[0], [["a/002"], ["a/003"]])

    def test_cycles_and_missing_things_are_problems(self):
        self.epic("a", deps="[b]")
        self.epic("b", deps="[a]")
        self.task("a", "001", "[x]")
        self.task("b", "001", "[y]", deps="[009]")
        self.epic("c", deps="[ghost]")
        self.task("c", "001")
        code, out = self.run_plan()
        self.assertEqual(code, 1)
        for want in ("waiting on each other", "missing task: b/009", "no such epic: ghost", "c/001 has no files"):
            self.assertIn(want, out)

    def test_landed_epics_satisfy_dependencies(self):
        self.epic("old", base=".claude/epics/archived")
        self.epic("done", status="completed")
        self.epic("a", deps="[old, done]")
        self.task("a", "001", "[x]")
        self.assertEqual(self.run_plan("a")[0], 0)

    def test_list_forms(self):
        Path("f.md").write_text('---\nx: ["1", #2]   # why\ny:   # why\n  - a.ts\n  - b.ts\nz:\nw: a # note\n---\n')
        fm = fp.frontmatter(Path("f.md"))
        self.assertEqual([fp.listing(fm, k) for k in "xyzw"], [["1", "2"], ["a.ts", "b.ts"], [], ["a"]])

    def test_overlap(self):
        for a, b, want in (("a/b.ts", "a/b.ts", True), ("a", "a/b.ts", True), ("a", "ab", False),
                           ("src/*.ts", "src/x.ts", True), ("src/**", "lib/**", False),
                           ("src/a*", "src", True), ("./x", "x", True), ("**", "x", True), ("src/App.ts", "src/app.ts", True),
                           (".", "src/x", True), ("src//x", "src/x", True), ("app/[id]/a.ts", "app/b.ts", False),
                           ("app/[id]/a.ts", "app/[id]/a.ts", True), ("src/x[ab].ts", "src/xa.ts", True),
                           ("src/[ab]*.ts", "src/a.ts", True), ("pages/[id].tsx", "pages/about.tsx", False),
                           ("app/[[...s]]/a", "app/b", False), ("app/[id]/*", "app/b", False)):
            self.assertEqual(fp.overlap(a, b), want, (a, b))
            self.assertEqual(fp.overlap(b, a), want, (b, a))

    def test_unreadable_paths_are_problems(self):
        for files in ("src/x.ts, src/y.ts", "\n  - src/x.ts (new)", "\n  - `src/x.ts`", "[/src/x.ts]", "[a/../x.ts]",
                      "[src/x.ts", "[src/x.ts], src/y.ts"):
            with self.subTest(files), tempfile.TemporaryDirectory() as d:
                os.chdir(d)
                self.epic("a")
                self.task("a", "001", files)
                self.assertEqual(self.run_plan()[0], 1)

    def test_wrapped_list_is_read_whole(self):
        for n, f in (("a", "[src/a.ts,  # one\n  src/shared.ts]"), ("b", "[src/shared.ts]")):
            self.epic(n)
            self.task(n, "001", f)
        self.assertIn("touch the same files: src/shared.ts", self.run_plan()[1])

    def test_epic_waits_for_one_that_is_built_but_not_landed(self):
        self.epic("a", status="in-progress")
        self.epic("b", deps="[a]")
        self.epic("c", deps="[b]")
        self.epic("d")
        self.task("a", "001", "[x]", status="closed")
        for n in "bcd":
            self.task(n, "001", f"[{n}]")
        self.assertEqual(self.waves(), ([["d/001"]], []))
        code, out = self.run_plan()
        self.assertEqual(code, 0)
        self.assertIn("b waits for a to land", out)

    def test_cycle_between_built_epics_is_reported(self):
        self.epic("a", deps="[b]")
        self.epic("b", deps="[a]")
        for n in "ab":
            self.task(n, "001", f"[{n}]", status="closed")
        self.assertEqual(self.run_plan()[0], 1)

    def test_migrations_are_never_accepted(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            fp.main(["--accept", "supabase/migrations/1.sql"])

    def test_shell_scripts_read_every_list_form(self):
        self.epic("a")
        self.epic("b")
        self.task("b", "2", "[y]")
        for deps, want in (("[]        # epic names that must land", ""), ("\n  - a", "epic:a"),
                           ("[a]  # why", "epic:a"), ("[\n  a\n]", "epic:a"), ("[#1]", "epic:1"),
                           ("\n\n# why\n  - a", "epic:a")):
            Path(".claude/epics/b/epic.md").write_text(
                f"---\nstatus: backlog\ndepends_on_epics: {deps}\nprogress: 0%\n---\n")
            out = subprocess.run(["bash", "-c", f'. "{HERE}/lib.sh"; unmet_deps .claude/epics/b/2.md'],
                                 capture_output=True, text=True).stdout.strip()
            self.assertEqual(out, want, deps)

    def test_next_and_blocked_scripts_wait_for_the_epic(self):
        self.epic("a")
        self.epic("b", deps="[a]")
        self.task("a", "1", "[x]")
        self.task("b", "2", "[y]")

        def sh(name):
            return subprocess.run(["bash", HERE / name], capture_output=True, text=True).stdout
        self.assertNotIn("#2", sh("next.sh"))
        self.assertIn("Waiting for: epic:a", sh("blocked.sh"))
        Path(".claude/epics/a/epic.md").write_text("---\nstatus: completed\n---\n")
        self.assertIn("Ready: #2", sh("next.sh"))


if __name__ == "__main__":
    unittest.main()
