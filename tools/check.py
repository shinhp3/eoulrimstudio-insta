#!/usr/bin/env python3
"""예약 작업이 시작하자마자 부르는 빠른 확인.

할 일이 없으면 'NO_WORK'를 출력하고 종료 코드 10으로 끝나요.
이때 예약 작업은 CLAUDE.md를 읽지 않고 바로 끝내요 (사용량 절약).

할 일:
- uploaded / rewrite / accepted 게시물
- scheduled 중 게시 시간이 지난 게시물 (게시됐는지 확인)
- data/best-times.json이 7일보다 오래됨
- data/config.json에 Metricool 설정이 없음 (처음 설정 필요)
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KST = timezone(timedelta(hours=9))


def parse(dt):
    if not dt:
        return None
    try:
        if len(dt) == 16:  # YYYY-MM-DDTHH:mm (서울 시간)
            return datetime.fromisoformat(dt).replace(tzinfo=KST)
        d = datetime.fromisoformat(dt.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=KST)
    except ValueError:
        return None


def main():
    now = datetime.now(KST)
    counts = {"uploaded": 0, "rewrite": 0, "accepted": 0, "scheduled_due": 0}
    pdir = os.path.join(ROOT, "posts")
    for name in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []:
        pj = os.path.join(pdir, name, "post.json")
        if not os.path.isfile(pj):
            continue
        try:
            p = json.load(open(pj, encoding="utf-8"))
        except (ValueError, OSError):
            continue
        st = p.get("status")
        if st in ("uploaded", "rewrite", "accepted"):
            counts[st] += 1
        elif st == "scheduled":
            t = parse(p.get("publishAt", ""))
            if t is None or t <= now:
                counts["scheduled_due"] += 1

    stale = True
    try:
        bt = json.load(open(os.path.join(ROOT, "data", "best-times.json"), encoding="utf-8"))
        u = parse(bt.get("updatedAt", ""))
        stale = u is None or now - u > timedelta(days=7)
    except (OSError, ValueError):
        pass

    try:
        cfg = json.load(open(os.path.join(ROOT, "data", "config.json"), encoding="utf-8"))
        configured = bool(cfg.get("metricool", {}).get("blogId"))
    except (OSError, ValueError):
        configured = False

    work = any(counts.values()) or stale or not configured
    print(json.dumps({**counts, "best_times_stale": stale, "setup_needed": not configured}, ensure_ascii=False))
    if not configured:
        print("SETUP_NEEDED: CLAUDE.md의 '처음 설정'부터 하세요")
    if not work:
        print("NO_WORK")
        sys.exit(10)
    print("WORK")


if __name__ == "__main__":
    main()
