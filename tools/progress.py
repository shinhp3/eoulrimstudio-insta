#!/usr/bin/env python3
"""예약 작업의 진행 상황을 runs/current.json에 기록하고 바로 push해요.
컨트롤 페이지의 '진행 중' 탭이 이 파일을 몇 초마다 읽어서 보여 줘요.

사용법 (저장소 루트에서):
  python3 tools/progress.py start
      처리할 게시물을 posts/에서 찾아 실행을 시작해요. 게시물마다 레인(담당 줄)이 생겨요.
  python3 tools/progress.py step <레인ID> <단계> <active|done|error|skip> [--note "지금 하는 일"] [--agent "캡션 담당 2"]
      레인ID는 게시물 id, 게시 확인은 'check'. 단계 이름은 아래 PIPELINES 참고.
  python3 tools/progress.py log "메시지"
  python3 tools/progress.py finish [--failed]

  모든 명령에 --no-push를 붙이면 커밋·push 없이 파일만 바꿔요 (여러 개를 묶을 때).

총괄(메인 에이전트)과 제작 담당(하위 에이전트)이 동시에 실행해도 돼요. runs/.lock으로 한 번에 하나씩만 기록·push해요.
"""
import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CUR = os.path.join(ROOT, "runs", "current.json")
HIST = os.path.join(ROOT, "runs", "history.json")
KST = timezone(timedelta(hours=9))
RUN_MINUTE = 17          # 예약 작업 실행 분
RUN_HOURS = range(8, 22)  # 8시~21시 (서울 시간)


def next_run(after):
    t = after.replace(minute=RUN_MINUTE, second=0, microsecond=0)
    if t <= after:
        t += timedelta(hours=1)
    while t.hour not in RUN_HOURS:
        t += timedelta(hours=1)
    return t

PIPELINES = {
    "caption": [  # uploaded / rewrite
        ("look", "사진 확인", "제작 담당"),
        ("crop", "사진 다듬기", "제작 담당"),
        ("write", "캡션 쓰기", "제작 담당"),
        ("review", "톤 검수", "검수 담당"),
        ("save", "컨펌 대기로", "총괄"),
    ],
    "publish": [  # accepted
        ("time", "시간 정하기", "총괄"),
        ("url", "사진 주소 확인", "총괄"),
        ("metricool", "Metricool 예약", "총괄"),
        ("save", "기록", "총괄"),
    ],
    "check": [  # scheduled
        ("fetch", "예약 목록 확인", "총괄"),
        ("save", "상태 반영", "총괄"),
    ],
}


def now():
    return datetime.now(KST).isoformat(timespec="seconds")


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def git(*args, check=True):
    return subprocess.run(["git", "-C", ROOT, *args], check=check, capture_output=True, text=True)


def push(message):
    git("add", "runs")
    if git("diff", "--cached", "--quiet", "--", "runs", check=False).returncode == 0:
        return
    # runs/만 커밋해요. 총괄이 작업 중인 posts/ 변경은 건드리지 않아요.
    git("commit", "-m", f"progress: {message}", "--", "runs")
    for attempt in range(4):
        r = git("-c", "push.negotiate=true", "push", "origin", "HEAD:main", check=False)
        if r.returncode == 0:
            return
        git("pull", "--rebase", "--autostash", "-X", "theirs", "origin", "main", check=False)
        time.sleep(1 + attempt)
    print("경고: 진행 기록을 push하지 못했어요 (작업은 계속해요)", file=sys.stderr)


def read_posts():
    out = []
    pdir = os.path.join(ROOT, "posts")
    if not os.path.isdir(pdir):
        return out
    for name in sorted(os.listdir(pdir)):
        pj = os.path.join(pdir, name, "post.json")
        if os.path.isfile(pj):
            out.append(load(pj, {}))
    return out


def make_lane(lane_id, kind, title, thumb=""):
    return {
        "id": lane_id, "kind": kind, "title": title, "thumb": thumb,
        "agent": "", "note": "", "state": "waiting",
        "steps": [{"key": k, "label": label, "agent": agent, "state": "todo", "at": ""} for k, label, agent in PIPELINES[kind]],
    }


def cmd_start(a):
    posts = read_posts()
    lanes = []
    for p in posts:
        st = p.get("status")
        thumb = (p.get("images") or p.get("originals") or [""])[0]
        if st in ("uploaded", "rewrite"):
            lanes.append(make_lane(p["id"], "caption", p.get("product", ""), thumb))
        elif st == "accepted":
            lanes.append(make_lane(p["id"], "publish", p.get("product", ""), thumb))
    if any(p.get("status") == "scheduled" for p in posts):
        lanes.append(make_lane("check", "check", "예약된 게시물 확인"))
    started = now()
    run = {
        "runId": datetime.now(KST).strftime("%Y%m%d-%H%M%S"),
        "state": "running", "startedAt": started, "finishedAt": "",
        "nextRunAt": "", "lanes": lanes,
        "log": [{"at": started, "msg": f"실행 시작: 처리할 게시물 {sum(1 for l in lanes if l['kind'] != 'check')}건"}],
    }
    save(CUR, run)
    if not a.no_push:
        push("실행 시작")
    print(json.dumps({"lanes": [l["id"] for l in lanes]}, ensure_ascii=False))


def find_lane(run, lane_id):
    for l in run["lanes"]:
        if l["id"] == lane_id:
            return l
    sys.exit(f"레인을 찾을 수 없어요: {lane_id}")


def cmd_step(a):
    run = load(CUR, None) or sys.exit("실행이 시작되지 않았어요. start를 먼저 하세요.")
    lane = find_lane(run, a.lane)
    step = next((s for s in lane["steps"] if s["key"] == a.step), None) or sys.exit(f"단계를 찾을 수 없어요: {a.step}")
    step["state"] = a.state
    step["at"] = now()
    if a.agent:
        step["agent"] = a.agent
    lane["agent"] = step["agent"] if a.state == "active" else lane.get("agent", "")
    if a.note is not None:
        lane["note"] = a.note
    states = [s["state"] for s in lane["steps"]]
    if "error" in states:
        lane["state"] = "error"
    elif all(s in ("done", "skip") for s in states):
        lane["state"] = "done"
        lane["agent"] = ""
    elif "active" in states or "done" in states:
        lane["state"] = "working"
    msg = f"{lane['title']}: {step['label']} " + {"active": "시작", "done": "완료", "error": "실패", "skip": "건너뜀"}[a.state]
    if a.note and a.state != "active":
        msg += f" ({a.note})"
    run["log"].append({"at": step["at"], "msg": msg})
    run["log"] = run["log"][-60:]
    save(CUR, run)
    if not a.no_push:
        push(msg)


def cmd_log(a):
    run = load(CUR, None) or sys.exit("실행이 시작되지 않았어요.")
    run["log"].append({"at": now(), "msg": a.message})
    run["log"] = run["log"][-60:]
    save(CUR, run)
    if not a.no_push:
        push(a.message)


def cmd_finish(a):
    run = load(CUR, None) or sys.exit("실행이 시작되지 않았어요.")
    fin = now()
    run["state"] = "failed" if a.failed else "done"
    run["finishedAt"] = fin
    run["nextRunAt"] = next_run(datetime.now(KST)).isoformat(timespec="seconds")
    done = sum(1 for l in run["lanes"] if l["kind"] != "check" and l["state"] == "done")
    err = sum(1 for l in run["lanes"] if l["state"] == "error")
    summary = f"완료 {done}건" + (f", 실패 {err}건" if err else "")
    if not any(l["kind"] != "check" for l in run["lanes"]):
        summary = "처리할 게시물 없음"
    run["summary"] = summary
    run["log"].append({"at": fin, "msg": f"실행 끝: {summary}"})
    save(CUR, run)
    hist = load(HIST, [])
    hist.insert(0, {"runId": run["runId"], "startedAt": run["startedAt"], "finishedAt": fin, "state": run["state"], "summary": summary})
    save(HIST, hist[:50])
    if not a.no_push:
        push(f"실행 끝 ({summary})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("--no-push", action="store_true"); s.set_defaults(fn=cmd_start)
    s = sub.add_parser("step")
    s.add_argument("lane"); s.add_argument("step"); s.add_argument("state", choices=["active", "done", "error", "skip"])
    s.add_argument("--note"); s.add_argument("--agent"); s.add_argument("--no-push", action="store_true"); s.set_defaults(fn=cmd_step)
    s = sub.add_parser("log"); s.add_argument("message"); s.add_argument("--no-push", action="store_true"); s.set_defaults(fn=cmd_log)
    s = sub.add_parser("finish"); s.add_argument("--failed", action="store_true"); s.add_argument("--no-push", action="store_true"); s.set_defaults(fn=cmd_finish)
    a = ap.parse_args()
    os.makedirs(os.path.join(ROOT, "runs"), exist_ok=True)
    with open(os.path.join(ROOT, "runs", ".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        a.fn(a)


if __name__ == "__main__":
    main()
