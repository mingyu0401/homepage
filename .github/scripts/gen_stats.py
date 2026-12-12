#!/usr/bin/env python3
"""生成 data/stats.json：开源项目数量 + 最近活跃项目及其版本号。

由 .github/workflows/stats.yml 每三天调用一次。
本地调试：OWNER=mingyu0401 EXCLUDE=homepage,mingyu0401,teeeest python gen_stats.py
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

OWNER = os.environ.get("OWNER", "mingyu0401").strip()
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

# 永远排除本仓库（否则每次提交 stats.json 都会改变自己的 pushed_at）
EXCLUDE = {"homepage"}
for item in os.environ.get("EXCLUDE", "").split(","):
    item = item.strip()
    if item:
        EXCLUDE.add(item)

API = "https://api.github.com"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "data", "stats.json")


def api(path):
    req = urllib.request.Request(API + path, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "mingyu0401-stats-bot",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch_repos():
    repos, page = [], 1
    while True:
        batch = api(f"/users/{OWNER}/repos?per_page=100&page={page}&sort=pushed")
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def fetch_version(repo):
    """优先取最新 release 的 tag，其次取最新 tag。返回 (version, url)。"""
    base = f"https://github.com/{OWNER}/{repo}"
    try:
        rel = api(f"/repos/{OWNER}/{repo}/releases/latest")
        tag = (rel or {}).get("tag_name")
        if tag:
            return tag, f"{base}/releases/latest"
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            print(f"  ! release 查询失败 {repo}: {exc.code}", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"  ! release 查询异常 {repo}: {exc}", file=sys.stderr)

    try:
        tags = api(f"/repos/{OWNER}/{repo}/tags?per_page=1")
        if isinstance(tags, list) and tags and tags[0].get("name"):
            return tags[0]["name"], f"{base}/tags"
    except Exception as exc:  # noqa: BLE001
        print(f"  ! tag 查询异常 {repo}: {exc}", file=sys.stderr)

    return None, base


def main():
    repos = fetch_repos()
    print(f"拉到 {len(repos)} 个仓库")

    projects = [
        r for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and not r.get("private")
        and r.get("name") not in EXCLUDE
    ]
    print(f"计入项目数：{len(projects)}")
    for r in projects:
        print(f"  - {r['name']}  pushed={r['pushed_at'][:10]}")

    latest = None
    if projects:
        top = max(projects, key=lambda r: r.get("pushed_at") or "")
        version, url = fetch_version(top["name"])
        latest = {
            "name": top["name"],
            "version": version,
            "url": url,
            "pushedAt": top.get("pushed_at"),
        }
        print(f"最新项目：{top['name']} {version or '(无版本号)'}")

    data = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repoCount": len(projects),
        "latest": latest,
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    # 内容没变就沿用旧的时间戳，避免每 3 天产生一条无意义的提交
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8") as fh:
                old = json.load(fh)
            same = (old.get("repoCount") == data["repoCount"]
                    and (old.get("latest") or {}).get("name") == (latest or {}).get("name")
                    and (old.get("latest") or {}).get("version") == (latest or {}).get("version"))
            if same and old.get("updatedAt"):
                data["updatedAt"] = old["updatedAt"]
                print("数据无变化，沿用旧时间戳")
        except Exception:  # noqa: BLE001
            pass

    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"已写入 {OUT}")


if __name__ == "__main__":
    main()
