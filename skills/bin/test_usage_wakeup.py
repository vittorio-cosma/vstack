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
        uw.AGENT = self.dir / "agent.plist"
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
        self.fail(time.time() + 9 * 86400)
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
        self.assertEqual(len(uw.parked()), 1)

    def test_unparked_while_waiting_is_not_woken(self):
        self.fail(time.time() + 1)
        real = time.sleep

        def sleep(seconds):
            uw.queue_file("s").unlink(missing_ok=True)
            real(seconds)
        with mock.patch.object(uw.time, "sleep", side_effect=sleep):
            self.assertEqual(self.wait(), 0)

    def test_nothing_is_parked_after_uninstall(self):
        uw.save(uw.CANCEL, 1)
        self.fail(time.time())
        self.assertEqual(self.wait(), 0)
        self.assertEqual(uw.parked(), [])

    def fable(self, **extra):
        self.fail(time.time() + 3 * 86400, message={"content": [
            {"text": "You've hit your Fable limit · resets Dec 31 at 2pm"}]}, **extra)

    def test_model_limit_restarts_on_another_model(self):
        self.fable()
        self.assertEqual(self.wait(), 0)
        entry = uw.parked()[0][1]
        self.assertEqual((entry["model"], uw.ready(entry)), ("opus", True))
        self.assertTrue(uw.model_reset("fable"))
        self.assertIsNone(uw.model_reset("opus"))

    def test_model_limit_in_subagent_or_terminal_is_only_recorded(self):
        self.assertEqual(self.wait(agent_id="a", last_assistant_message="You've hit your Fable limit"), 0)
        self.assertTrue(uw.model_reset("fable"))
        self.fable(kind="interactive")
        self.wait()
        self.assertEqual(uw.parked(), [])

    def test_all_models_limited_waits(self):
        for m in uw.FALLBACK:
            uw.save(uw.STATE / f"model-{m}.json", time.time() + 99)
        self.fail(time.time() + 60, message={"content": [{"text": "You've hit your Opus limit"}]})
        with mock.patch.object(uw.os, "getppid", return_value=1):
            self.wait()
        entry = uw.parked()[0][1]
        self.assertNotIn("model", entry)
        self.assertFalse(uw.ready(entry))


class Tick(Failures):
    """Drives cmd_tick() with a fake `claude` that records its calls."""

    def setUp(self):
        super().setUp()
        self.fail(time.time())
        self.booted = 0
        self.during = lambda: None  # runs while `claude agents` is being read

    def park(self, session="s", **extra):
        uw.enqueue({"session": session, "transcript": str(self.log), "uuid": "f1", "due": time.time(),
                    "parked": time.time(), "reset": 1, **extra})

    def tick(self, row, sessions=("s",)):
        """One tick; row is each session's line in `claude agents`, or None when removed."""
        done = []

        def claude(*args, cwd=None):
            if args[0] != "agents":
                done.append(args)
                return mock.Mock(returncode=0, stdout="backgrounded · c0py1234 · name", stderr="")
            self.during()
            return mock.Mock(stdout="" if row == "broken" else json.dumps(
                [{"sessionId": s, "cwd": "/", **row} for s in sessions] if row else []))
        with mock.patch.object(uw, "claude", claude), \
                mock.patch.object(uw, "booted", lambda: self.booted), \
                mock.patch.object(uw.subprocess, "run"):
            uw.cmd_tick([])
        return done

    gone, live = {"state": "blocked"}, {"state": "blocked", "status": "idle", "pid": 1}

    def test_restarts_only_when_the_process_is_gone(self):
        self.park(note="next: tests")
        self.assertEqual(self.tick("broken"), [])
        self.assertEqual(self.tick(self.live), [])
        call, = self.tick(self.gone)
        self.assertEqual(call[:3], ("--bg", "--resume", "s"))
        self.assertIn("next: tests", call[-1])
        self.assertNotIn("--model", call)

    def test_not_before_due(self):
        self.park(due=time.time() + 60)
        self.assertEqual(self.tick(self.gone), [])
        self.assertEqual(len(uw.parked()), 1)

    def test_stopped_or_removed_is_forgotten(self):
        self.park()
        self.assertEqual(self.tick({"state": "stopped"}), [])
        self.assertEqual(uw.parked(), [])
        self.park()
        self.assertEqual(self.tick(None), [])
        self.assertEqual(len(uw.parked()), 1)  # one incomplete list proves nothing
        self.park(missing=time.time() - 700)
        self.assertEqual(self.tick(None), [])
        self.assertEqual(uw.parked(), [])

    def reboot(self, hours):
        """The Mac went down this long ago and has just started."""
        self.park(parked=time.time() - hours * 3600 - 60)
        uw.save(uw.STATE / "tick", 0)
        uw.os.utime(uw.STATE / "tick", (time.time() - hours * 3600,) * 2)
        self.booted = time.time() - 1

    def test_stopped_by_a_long_shutdown_is_restarted(self):
        self.reboot(50)
        self.assertEqual(len(self.tick({"state": "stopped"})), 1)

    def test_second_reboot_keeps_the_first_shutdown_time(self):
        self.reboot(50)
        self.limits(100)
        self.tick({"state": "stopped"})
        uw.os.utime(uw.STATE / "tick", (time.time() - 60,) * 2)
        self.assertEqual(self.tick({"state": "stopped"}), [])
        self.assertEqual(len(uw.parked()), 1)

    def test_stopped_by_the_user_after_a_reboot_stays_stopped(self):
        self.reboot(1)
        self.assertEqual(self.tick({"state": "stopped"}), [])
        self.assertEqual(uw.parked(), [])

    def test_another_error_is_not_work(self):
        self.park()
        self.fail(uuid="f2", error="unknown")
        self.assertEqual(len(self.tick(self.gone)), 1)
        self.assertEqual(len(uw.parked()), 1)

    def test_change_during_a_tick_wins(self):
        self.park()
        self.during = lambda: uw.queue_file("s").unlink(missing_ok=True)
        self.assertEqual(self.tick(self.gone), [])
        self.assertEqual(uw.parked(), [])
        self.park(parked=1)
        self.during = lambda: self.park(parked=2, due=time.time() + 60)
        self.assertEqual(self.tick(self.gone), [])
        self.assertEqual(uw.parked()[0][1]["parked"], 2)

    def test_nothing_restarts_on_paid_credits(self):
        self.park()
        self.limits(100)
        self.assertEqual(self.tick(self.gone), [])
        self.assertEqual(len(uw.parked()), 1)

    def test_forgotten_once_it_works_again(self):
        self.park()
        self.fail(uuid="f2", isApiErrorMessage=False)
        self.assertEqual(self.tick(self.gone), [])
        self.assertEqual(uw.parked(), [])

    def test_gives_up_after_three_restarts(self):
        self.park()
        restarts = []
        for _ in range(4):
            restarts.append(len(self.tick(self.gone)))
            for _p, e in uw.parked():
                self.assertGreater(e["due"], time.time() + 200)  # not again at the next tick
                uw.enqueue({**e, "due": 0})
        self.assertEqual(restarts, [1, 1, 1, 0])
        self.assertEqual(uw.parked(), [])

    def test_model_is_passed(self):
        self.park(model="opus")
        uw.save(uw.STATE / "priority-s.json", "high")
        self.assertEqual(self.tick(self.gone)[0][3:5], ("--model", "opus"))
        self.assertEqual(self.tick(self.gone), [])  # continued as a copy: one restart only
        self.assertEqual(uw.priority("c0py1234-rest"), "high")

    def test_important_first_and_two_at_a_time(self):
        for s in ("a", "b", "c"):
            self.park(s)
        uw.save(uw.STATE / "priority-c.json", "high")
        self.assertEqual([c[2] for c in self.tick(self.gone, "abc")], ["c", "a"])

    def test_low_priority_waits_for_room(self):
        self.park()
        uw.save(uw.STATE / "priority-s.json", "low")
        self.limits(75)
        self.assertEqual(self.tick(self.gone), [])
        self.limits(5, time.time() + 90)
        self.assertEqual(len(self.tick(self.gone)), 1)

    def test_self_parked_session_that_spoke_is_forgotten(self):
        self.park(ready=time.time() - 60)
        path, e = uw.parked()[0]
        del e["uuid"]
        uw.save(path, e)
        self.assertEqual(len(self.tick(self.gone)), 1)
        uw.save(path, e)
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        with open(self.log, "a") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": stamp, "message": {"model": "claude-x"}}) + "\n")
        self.assertEqual(self.tick(self.gone), [])
        self.assertEqual(uw.parked(), [])

    def test_uninstall_stops_ticks(self):
        uw.SETTINGS.write_text("{}")
        self.park()
        self.run_cmd(uw.cmd_uninstall, {})
        self.assertEqual(uw.parked(), [])
        self.assertEqual(self.tick(self.gone), [])


class Pace(Base):
    def week(self, used, days_left):
        uw.save(uw.STATE / "limits.json", {"seven_day": {
            "used_percentage": used, "resets_at": time.time() + days_left * 86400}})

    def test_ahead_of_the_calendar(self):
        for used, left, waits in ((12, 6.9, True), (40, 4, False), (60, 4, True), (99, 0.5, False)):
            self.week(used, left)
            self.assertEqual(bool(uw.ahead()), waits, (used, left))

    def test_only_low_priority_is_held(self):
        self.week(60, 4)
        call = {"session_id": "s", "hook_event_name": "PreToolUse"}
        self.assertEqual(self.run_cmd(uw.cmd_gate, call)[1], "")
        uw.save(uw.STATE / "priority-s.json", "low")
        self.assertIn('"deny"', self.run_cmd(uw.cmd_gate, call)[1])
        self.assertEqual(self.run_cmd(uw.cmd_gate, {**call, "agent_id": "a"})[1], "")
        call["hook_event_name"] = "PostToolUse"
        self.assertIn("park", self.run_cmd(uw.cmd_warn, call)[1])
        self.assertEqual(self.run_cmd(uw.cmd_warn, call)[1], "")

    def test_fully_used_stops_every_session(self):
        self.week(100, 0.5)
        self.assertTrue(uw.ahead())
        call = {"session_id": "s", "hook_event_name": "PreToolUse"}
        for extra in ({}, {"agent_id": "a"}):
            self.assertIn("credits", self.run_cmd(uw.cmd_gate, {**call, **extra})[1])
        call["hook_event_name"] = "PostToolUse"
        self.assertIn("credits", self.run_cmd(uw.cmd_warn, call)[1])
        self.assertEqual(self.run_cmd(uw.cmd_warn, call)[1], "")

    def test_normal_session_parked_for_room_ignores_the_calendar(self):
        self.week(50, 5.6)
        entry = {"session": "s", "due": 0, "parked": 0}
        self.assertTrue(uw.ahead())
        self.assertTrue(uw.ready(entry))
        uw.save(uw.STATE / "priority-s.json", "low")
        self.assertFalse(uw.ready(entry))

    def test_no_agents_on_a_limited_model(self):
        uw.save(uw.STATE / "model-fable.json", time.time() + 99)
        for model, denied in (("fable", True), ("opus", False), (None, False)):
            out = self.run_cmd(uw.cmd_gate, {"session_id": "s", "tool_input": {"model": model}})[1]
            self.assertEqual('"deny"' in out, denied, model)

    def test_weekly_warning(self):
        self.week(96, 0.5)
        self.assertIn("7d usage window is 96%", self.run_cmd(
            uw.cmd_warn, {"session_id": "s", "hook_event_name": "PostToolUse"})[1])

    def test_park_waits_then_reports(self):
        (self.dir / ".claude/projects/p").mkdir(parents=True)
        (self.dir / ".claude/projects/p/s1.jsonl").touch()
        self.limits(100, time.time() + 1)
        out = io.StringIO()
        with mock.patch.dict(uw.os.environ, CLAUDE_CODE_SESSION_ID="s1"), \
                mock.patch.object(uw.Path, "home", return_value=self.dir), redirect_stdout(out):
            start = time.time()
            uw.cmd_park(["--until", "5h", "run", "tests"])
            self.assertGreaterEqual(time.time(), start + 0.9)
            self.assertIn("Note: run tests", out.getvalue())
            self.assertIn("ready", uw.parked()[0][1])
            uw.cmd_unpark(["s1"])
        self.assertEqual(uw.parked(), [])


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
