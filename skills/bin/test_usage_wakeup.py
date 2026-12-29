#!/usr/bin/env python3
"""Tests for usage-wakeup.py. Run: python3 skills/bin/test_usage_wakeup.py"""
import importlib.util
import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("uw", Path(__file__).with_name("usage-wakeup.py"))
uw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uw)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        uw.STATE, uw.SETTINGS, uw.GRACE = self.dir / "state", self.dir / "settings.json", 0
        self.log = self.dir / "t.jsonl"

    def limits(self, pct, resets=None):
        uw.save(uw.STATE / "limits.json",
                {"five_hour": {"used_percentage": pct, "resets_at": resets or time.time() + 60}})

    def run_cmd(self, fn, payload):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(json.dumps(payload))), \
                redirect_stdout(out), redirect_stderr(err):
            code = fn([])
        return code, out.getvalue(), err.getvalue()


class Wait(Base):
    def fail(self, resets=None, kind="bg", uuid="f1", **extra):
        rec = {"type": "assistant", "uuid": uuid, "isApiErrorMessage": True, "error": "rate_limit",
               "sessionKind": kind, **extra}
        if resets:
            rec["quotaLimits"] = {"resetsAt": resets}
        with open(self.log, "a") as f:
            f.write(json.dumps(rec) + "\n")

    def wait(self, error="rate_limit"):
        return self.run_cmd(uw.cmd_wait, {"session_id": "s", "error": error,
                                          "transcript_path": str(self.log)})[0]

    def test_wakes_after_reset_not_before(self):
        reset = time.time() + 1
        self.fail(reset)
        self.assertEqual(self.wait(), 2)
        self.assertGreaterEqual(time.time(), reset)

    def test_interactive_left_to_claude_code(self):
        self.fail(time.time(), kind="interactive")
        self.assertEqual(self.wait(), 0)

    def test_plain_429_is_not_a_usage_limit(self):
        self.limits(40)
        self.fail()
        self.assertEqual(self.wait(), 0)

    def test_missing_reset_time_uses_full_window(self):
        self.limits(100, time.time() + 1)
        self.fail()
        self.assertEqual(self.wait(), 2)

    def test_too_far_away(self):
        self.fail(time.time() + 3 * 86400)
        self.assertEqual(self.wait(), 0)

    def test_already_resumed(self):
        self.fail(time.time() + 1)

        real_sleep = time.sleep

        def resume(seconds):
            with open(self.log, "a") as f:
                f.write(json.dumps({"type": "user", "uuid": "u2"}) + "\n")
            real_sleep(seconds)
        with mock.patch.object(uw.time, "sleep", side_effect=resume) as slept:
            self.assertEqual(self.wait(), 0)
        self.assertTrue(slept.called)

    def test_stops_after_three_wakes_for_one_reset(self):
        self.fail(time.time() - 5)
        with mock.patch.object(uw, "RETRY", 0):
            self.assertEqual([self.wait() for _ in range(4)], [2, 2, 2, 0])

    def test_session_gone(self):
        self.fail(time.time() + 60)
        with mock.patch.object(uw.os, "getppid", return_value=1):
            self.assertEqual(self.wait(), 0)


class Warn(Base):
    payload = {"session_id": "s", "hook_event_name": "PostToolUse"}

    def test_once_per_window(self):
        self.limits(84, 9e9)
        self.assertEqual(self.run_cmd(uw.cmd_warn, self.payload)[1], "")
        self.limits(90, 9e9)
        out = json.loads(self.run_cmd(uw.cmd_warn, self.payload)[1])
        self.assertIn("90%", out["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.run_cmd(uw.cmd_warn, self.payload)[1], "")
        self.limits(90, 9e9 + 1)
        self.assertNotEqual(self.run_cmd(uw.cmd_warn, self.payload)[1], "")

    def test_silent_for_subagents_and_expired_windows(self):
        self.limits(99)
        self.assertEqual(self.run_cmd(uw.cmd_warn, {**self.payload, "agent_id": "a"})[1], "")
        self.limits(99, time.time() - 1)
        self.assertEqual(self.run_cmd(uw.cmd_warn, self.payload)[1], "")

    def test_stale_reading_never_wins(self):
        w = lambda p, r: {"five_hour": {"used_percentage": p, "resets_at": r}}
        self.assertEqual(uw.merge_limits(w(80, 10), w(20, 10)), w(80, 10))
        self.assertEqual(uw.merge_limits(w(80, 10), w(2, 20)), w(2, 20))


class Wiring(Base):
    def test_round_trip_keeps_everything_else(self):
        mine = {"model": "opus", "statusLine": {"type": "command", "command": "sh '/a b/x.sh' | cat"},
                "hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}]}}
        once = uw.wire(json.loads(json.dumps(mine)))
        self.assertEqual(uw.wire(json.loads(json.dumps(once))), once)
        self.assertEqual(len(once["hooks"]["PostToolUse"]), 2)
        self.assertEqual(uw.strip(once), mine)
        self.assertEqual(uw.strip(uw.wire({})), {})

    def test_malformed_settings_untouched(self):
        uw.SETTINGS.write_text("{oops")
        with self.assertRaises(ValueError):
            uw.rewrite(uw.wire)
        self.assertEqual(uw.SETTINGS.read_text(), "{oops")


if __name__ == "__main__":
    unittest.main()
