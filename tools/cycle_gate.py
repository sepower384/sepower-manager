# -*- coding: utf-8 -*-
"""회차 판정 — cron-job.org 가 매시 :03·:33 에 mode=cycle 을 불러도,
config.json 의 schedule.cycle_gate 에 맞는 회차에만 실제 cycle 이 돌게 한다(2시간 간격 = 하루 12회).

  python tools/cycle_gate.py                                    판정만 (사람이 읽는 한 줄)
  GITHUB_OUTPUT=... MODE=cycle python tools/cycle_gate.py       Actions 스텝 출력(proceed=true|false)

게이트에 안 맞는 회차는 워크플로가 npm·playwright 설치 전에 끝난다(Actions 시간 절약).
mode=updates·now·preview·report 는 게이트와 상관없이 그대로 돈다(proceed=true).
mode=gate 는 판정만 찍고 끝난다(proceed=false).
"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from manager import gate  # noqa: E402  (표준 라이브러리만 쓴다 → pip 설치 전에도 돈다)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    now = datetime.now(gate.KST)
    mode = (os.environ.get("MODE") or "cycle").strip()
    g = gate.load_gate()
    due = gate.cycle_due(now, g)
    hours = g.get("hours") or []
    spec = ("시 %s · 분 ≤ %s" % (",".join(str(h) for h in hours), g.get("minute_max", 59))
            if hours else "게이트 없음(항상 실행)")
    print("회차 판정 %s KST — cycle %s [%s]"
          % (now.strftime("%Y-%m-%d %H:%M"), "실행" if due else "건너뜀", spec))
    if mode == "gate":
        print("mode=gate — 판정만 하고 끝(수집·초안·발행·설치 없음)")
    elif mode != "cycle":
        print("mode=%s — 이 회차는 게이트와 상관없이 그대로 진행" % mode)

    proceed = due if mode == "cycle" else mode != "gate"
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write("proceed=%s\n" % ("true" if proceed else "false"))


if __name__ == "__main__":
    main()
