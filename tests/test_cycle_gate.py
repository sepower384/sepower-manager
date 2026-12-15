# -*- coding: utf-8 -*-
"""회차 게이트(manager/gate.py) — cron-job.org 의 30분 호출을 2시간 간격으로 줄이는 판정."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from manager import gate  # noqa: E402

EVEN_HOURS = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22]
GATE = {"hours": EVEN_HOURS, "minute_max": 25}


def at(h, m):
    return datetime(2026, 12, 16, h, m, tzinfo=timezone(timedelta(hours=9)))


class CycleGateTest(unittest.TestCase):
    def test_even_hour_early_minute_runs(self):
        # cron-job.org 의 :03 호출 — 몇 분 늦게 떠도 25분까지는 잡는다
        self.assertTrue(gate.cycle_due(at(8, 3), GATE))
        self.assertTrue(gate.cycle_due(at(0, 0), GATE))
        self.assertTrue(gate.cycle_due(at(22, 25), GATE))

    def test_late_minute_skipped(self):
        # :33 호출과 늦게 뜬 회차
        self.assertFalse(gate.cycle_due(at(8, 26), GATE))
        self.assertFalse(gate.cycle_due(at(8, 33), GATE))
        self.assertFalse(gate.cycle_due(at(8, 59), GATE))

    def test_odd_hour_skipped(self):
        self.assertFalse(gate.cycle_due(at(7, 3), GATE))
        self.assertFalse(gate.cycle_due(at(23, 3), GATE))

    def test_two_hour_spacing(self):
        runs = [at(h, 3) for h in range(24) if gate.cycle_due(at(h, 3), GATE)]
        self.assertEqual([r.hour for r in runs], EVEN_HOURS)
        gaps = {(b - a).total_seconds() / 3600 for a, b in zip(runs, runs[1:])}
        self.assertEqual(gaps, {2.0})

    def test_no_gate_runs_always(self):
        self.assertTrue(gate.cycle_due(at(7, 33), {}))

    def test_repo_config(self):
        g = gate.load_gate()
        self.assertEqual(g["hours"], EVEN_HOURS)
        self.assertEqual(g["minute_max"], 25)

    def test_config_object_instead_of_file(self):
        self.assertTrue(gate.cycle_due(at(8, 3), gate.load_gate({"schedule": {"cycle_gate": GATE}})))
        self.assertFalse(gate.cycle_due(at(8, 33), gate.load_gate({"schedule": {"cycle_gate": GATE}})))


class CloudCycleUsesGateTest(unittest.TestCase):
    """run.py cloud cycle — 게이트에 안 맞는 회차는 수집·초안을 안 돌린다(버튼·미뤄둔 LLM 일·발행 정리는 그대로)."""

    def cloud(self, now):
        from unittest import mock

        import run
        called = []
        cfg = {"schedule": {"cycle_gate": GATE}}
        with mock.patch.object(run.store, "connect", lambda *a, **k: None), \
                mock.patch.object(run.pipeline, "apply_target", lambda db: None), \
                mock.patch.object(run.pipeline, "load_config", lambda: cfg), \
                mock.patch.object(run.pipeline, "log", lambda *a: None), \
                mock.patch.object(run, "handle_updates", lambda *a, **k: called.append("updates")), \
                mock.patch.object(run, "llm_tasks", lambda *a, **k: called.append("llm")), \
                mock.patch.object(run, "housekeeping", lambda *a, **k: called.append("housekeeping")), \
                mock.patch.object(run, "cycle", lambda *a, **k: called.append("cycle")), \
                mock.patch.object(run.gate, "due_now",
                                  lambda cfg=None, now=None: gate.cycle_due(now or self.now, gate.load_gate(cfg))):
            self.now = now
            run.cloud("cycle")
        return called

    def test_cycle_runs_on_even_hour(self):
        self.assertEqual(self.cloud(at(8, 4)), ["updates", "llm", "cycle", "housekeeping"])

    def test_cycle_skipped_off_interval(self):
        self.assertEqual(self.cloud(at(8, 34)), ["updates", "llm", "housekeeping"])
        self.assertEqual(self.cloud(at(7, 4)), ["updates", "llm", "housekeeping"])


if __name__ == "__main__":
    unittest.main()
