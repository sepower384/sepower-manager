# -*- coding: utf-8 -*-
"""회차 게이트 — cron-job.org 가 매시 :03·:33 에 mode=cycle 을 불러도 실제 cycle 은 2시간에 한 번만.

config.json 의 schedule.cycle_gate 를 따른다(KST 짝수 시 · 분 ≤ 25). hours 를 비우면 예전처럼 매 호출 돈다.
표준 라이브러리만 쓴다 — GitHub Actions 가 pip·playwright 설치 전에 판정할 수 있게.
"""
import json
import os
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")


def now_kst():
    return datetime.now(KST)


def load_gate(cfg=None, path=CONFIG):
    """게이트 설정. cfg 를 주면 그 dict 에서, 없으면 config.json 에서 읽는다."""
    if cfg is None:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    return (cfg.get("schedule") or {}).get("cycle_gate") or {}


def cycle_due(now, gate):
    """now(KST) 가 실제 cycle 을 돌릴 회차인가. gate 가 비어 있으면 늘 True."""
    hours = gate.get("hours")
    if not hours:
        return True
    return now.hour in hours and now.minute <= gate.get("minute_max", 59)


def due_now(cfg=None, now=None):
    return cycle_due(now or now_kst(), load_gate(cfg))
