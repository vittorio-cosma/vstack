#!/usr/bin/env python3
"""Tests for usage-wakeup.py. Run: python3 skills/bin/test_usage_wakeup.py"""
import importlib.util
import io
import json
import subprocess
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
        uw.CANCEL = uw.STATE / "uninstalled"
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


class Failures(Base):
    def fail(self, resets=None, kind="bg", uuid="f1", **extra):
        rec = {"type": "assistant", "uuid": uuid, "isApiErrorMessage": True, "error": "rate_limit",
               "sessionKind": kind, **extra}
        if resets:
            rec["quotaLimits"] = {"resetsAt": resets}
        with open(self.log, "a") as f:
            f.write(json.dumps(rec) + "\n")


class Wait(Failures):
    def wait(self, **extra):
        with mock.patch.object(uw, "start_revive") as self.revive:
            return self.run_cmd(uw.cmd_wait, {"session_id": "s", "error": "rate_limit",
                                              "transcript_path": str(self.log), **extra})[0]

    def later(self, record):
        """Append a record to the transcript while the hook is sleeping."""
        real_sleep = time.sleep

        def sleep(seconds):
            with open(self.log, "a") as f:
                f.write(json.dumps(record) + "\n")
            real_sleep(seconds)
        return mock.patch.object(uw.time, "sleep", side_effect=sleep)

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

        with self.later({"type": "assistant", "uuid": "a2", "message": {"model": "claude-x"}}) as m:
            self.assertEqual(self.wait(), 0)
        self.assertTrue(m.called)

    def test_local_command_does_not_cancel(self):
        for rec in ({"type": "user", "uuid": "u2"},
                    {"type": "assistant", "uuid": "a2", "message": {"model": "<synthetic>"}}):
            self.log.unlink(missing_ok=True)
            self.fail(time.time() + 0.3)
            with self.later(rec):
                self.assertEqual(self.wait(), 2)

    def test_subagent_failure_ignored(self):
        self.fail(time.time())
        self.assertEqual(self.wait(agent_id="a"), 0)

    def test_stops_after_three_wakes_for_one_reset(self):
        self.fail(time.time() - 5)
        with mock.patch.object(uw, "RETRY", 0):
            self.assertEqual([self.wait() for _ in range(4)], [2, 2, 2, 0])

    def test_session_gone(self):
        self.fail(time.time() + 60)
        with mock.patch.object(uw.os, "getppid", return_value=1):
            self.assertEqual(self.wait(), 0)
        self.assertTrue(self.revive.called)


class Revive(Failures):
    """Drives revive() with a fake `claude` that records its calls."""

    def calls(self, *states):
        """One dict per check: the session's row in `claude agents`, or None when removed."""
        self.log.unlink(missing_ok=True)
        self.fail(time.time())
        rows, done = list(states), []

        def claude(*args, cwd=None):
            if args[0] != "agents":
                done.append(args[0])
                return mock.Mock(returncode=0)
            row = rows.pop(0)
            if row == "broken":
                return mock.Mock(stdout="")
            return mock.Mock(stdout=json.dumps(
                [{"id": "j", "sessionId": "s", "cwd": "/", **row}] if row else []))
        wake = {"session": "s", "transcript": str(self.log), "uuid": "f1", "due": time.time(),
                "count": {"reset": 1, "n": 1}}
        with mock.patch.object(uw, "claude", claude), mock.patch.object(uw.time, "sleep"):
            uw.revive(wake)
        self.assertEqual(rows, [])
        return done

    def test_which_sessions_are_revived(self):
        retired, live = {"state": "blocked"}, {"state": "blocked", "status": "idle", "pid": 1}
        self.assertEqual(self.calls(retired), ["--bg"])
        self.assertEqual(self.calls({"state": "stopped"}), [])  # stopped on purpose
        self.assertEqual(self.calls(None), [])  # removed
        self.assertEqual(self.calls(live, live, retired), ["--bg"])  # a live one is only watched
        self.assertEqual(self.calls(live, {"state": "stopped"}), [])
        self.assertEqual(self.calls("broken", retired), ["--bg"])

    def test_uninstall_cancels_waiting_helpers(self):
        uw.SETTINGS.write_text("{}")
        self.run_cmd(uw.cmd_uninstall, {})
        self.assertEqual(self.calls(), [])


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

    def test_missing_script_never_blocks(self):
        with mock.patch.object(uw, "SELF", str(self.dir / "gone" / "usage-wakeup.py")):
            s = uw.wire({"statusLine": {"type": "command", "command": "cat; echo ' \"mine\"'"}})
        cmds = [g["hooks"][0]["command"] for gs in s["hooks"].values() for g in gs]
        for c in cmds:
            self.assertEqual(subprocess.run(["sh", "-c", c], input="{}", text=True).returncode, 0)
        r = subprocess.run(["sh", "-c", s["statusLine"]["command"]], input="in", text=True,
                           capture_output=True)
        self.assertEqual(r.stdout, 'in "mine"\n')

    def test_max_wait_from_settings_env(self):
        s = uw.wire({"env": {"VSTACK_USAGE_MAX_WAIT_HOURS": "200"}})
        self.assertEqual(s["hooks"]["StopFailure"][0]["hooks"][0]["timeout"], 201 * 3600)

    def test_malformed_settings_untouched(self):
        uw.SETTINGS.write_text("{oops")
        with self.assertRaises(ValueError):
            uw.rewrite(uw.wire)
        self.assertEqual(uw.SETTINGS.read_text(), "{oops")


if __name__ == "__main__":
    unittest.main()
