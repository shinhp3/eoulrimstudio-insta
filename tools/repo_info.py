#!/usr/bin/env python3
"""이 저장소의 GitHub 주인·이름과 사진 공개 주소, Metricool 설정을 알려 줘요.

저장소 이름을 파일에 적어 두지 않고 git 원격 주소에서 알아내서,
다른 저장소로 옮겨도 그대로 작동하게 하려는 거예요.

사용법 (저장소 루트에서):
  python3 tools/repo_info.py          # 사람이 읽기 좋은 형태
  python3 tools/repo_info.py --json   # JSON
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def remote_slug():
    try:
        url = subprocess.run(["git", "-C", ROOT, "remote", "get-url", "origin"],
                             capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None, None
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return (m.group(1), m.group(2)) if m else (None, None)


def main():
    owner, repo = remote_slug()
    try:
        cfg = json.load(open(os.path.join(ROOT, "data", "config.json"), encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    mc = cfg.get("metricool", {})
    branch = cfg.get("branch", "main")
    info = {
        "owner": owner,
        "repo": repo,
        "slug": f"{owner}/{repo}" if owner else None,
        "branch": branch,
        "pages_base": f"https://{owner.lower()}.github.io/{repo}/" if owner else None,
        "raw_base": f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/" if owner else None,
        "control_page": f"https://{owner.lower()}.github.io/{repo}/" if owner else None,
        "metricool_blogId": mc.get("blogId") or None,
        "metricool_brand": mc.get("brand") or None,
        "timezone": mc.get("timezone") or "Asia/Seoul",
        "configured": bool(mc.get("blogId")),
    }
    if "--json" in sys.argv:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return
    for k, v in info.items():
        print(f"{k}: {v}")
    if not info["configured"]:
        print("\n아직 Metricool 설정이 없어요. CLAUDE.md의 '처음 설정' 절차를 따라 data/config.json을 채워 주세요.")


if __name__ == "__main__":
    main()
