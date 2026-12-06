"""Fetch only allowlisted, already-public GitHub REST data."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "data/profile.json").read_text(encoding="utf-8"))
LOGIN = CONFIG["login"]
API = "https://api.github.com"
EVENT_TYPES = {
    "PushEvent": "push",
    "PullRequestEvent": "pull_request",
    "PullRequestReviewEvent": "review",
    "IssuesEvent": "issue",
    "ReleaseEvent": "release",
}


def fetch(path, allow_missing=False, paginate=False):
    items = []
    remaining = 20 if paginate else 1
    while remaining:
        remaining -= 1
        query = Request(API + path, headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"{LOGIN}-public-portfolio",
        })
        if token := os.environ.get("GITHUB_TOKEN"):
            query.add_header("Authorization", "Bearer " + token)
        for attempt in range(3):
            try:
                with urlopen(query, timeout=20) as response:
                    payload = json.load(response)
                    link = response.headers.get("Link", "")
                break
            except HTTPError as error:
                if allow_missing and error.code == 404:
                    return None
                if error.code not in {500, 502, 503, 504} or attempt == 2:
                    raise RuntimeError(f"GitHub API {error.code} for {path}") from None
            except URLError:
                if attempt == 2:
                    raise RuntimeError(f"GitHub API unavailable for {path}") from None
            time.sleep(2 ** attempt)
        if not paginate:
            return payload
        items.extend(payload)
        match = re.search(r'<(https://api\.github\.com/[^>]+)>; rel="next"', link)
        if not match:
            return items
        target = urlparse(match[1])
        path = target.path + ("?" + target.query if target.query else "")
    raise RuntimeError("Pagination limit reached. Previous snapshot retained.")


def collect(today):
    account = fetch(f"/users/{LOGIN}")
    public = fetch(f"/users/{LOGIN}/repos?type=owner&per_page=100", paginate=True)
    names = {p["repo"]: i for i, p in enumerate(CONFIG["projects"])}
    public = [
        repo for repo in public
        if not repo["private"] and repo["owner"]["login"] == LOGIN and repo["name"] != LOGIN
    ]
    public.sort(key=lambda repo: (names.get(repo["name"], len(names)), repo["name"].casefold()))
    projects = []
    languages = Counter()
    for repo in public:
        name = repo["name"]
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name):
            continue
        row = {
            "name": name, "branch": repo["default_branch"], "description": repo["description"],
            "language": repo["language"], "archived": repo["archived"], "fork": repo["fork"],
            "license": (repo["license"] or {}).get("spdx_id"), "stars": repo["stargazers_count"],
            "forks": repo["forks_count"], "release": None,
        }
        if not repo["fork"]:
            for language, size in fetch(f"/repos/{LOGIN}/{name}/languages").items():
                languages[language] += size
        if name in names:
            release = fetch(f"/repos/{LOGIN}/{name}/releases/latest", allow_missing=True)
            if release and not release["draft"] and not release["prerelease"]:
                row["release"] = {
                    "tag": release["tag_name"], "date": release["published_at"][:10],
                    "downloads": sum(asset["download_count"] for asset in release["assets"]),
                }
        projects.append(row)
    visible_repos = {f"{LOGIN}/{row['name']}" for row in projects}
    collaboration = fetch("/repos/moder-endu/Study-Hub", allow_missing=True)
    if collaboration and not collaboration["private"]:
        visible_repos.add(collaboration["full_name"])
    events = fetch(f"/users/{LOGIN}/events/public?per_page=100", paginate=True)
    since = today - timedelta(days=21 + today.weekday())
    weeks = [{"start": (since + timedelta(days=week * 7)).isoformat(), "count": 0} for week in range(4)]
    activity = {}
    for event in events:
        repo = event["repo"]["name"]
        kind = EVENT_TYPES.get(event["type"])
        if not event.get("public") or not kind or repo not in visible_repos:
            continue
        if not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repo):
            continue
        day = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00")).date()
        if since <= day <= today:
            weeks[(day - since).days // 7]["count"] += 1
        key = (day.isoformat(), repo, kind)
        activity[key] = activity.get(key, 0) + 1
    return {
        "followers": account["followers"],
        "public_repos": account["public_repos"],
        "stars": sum(p["stars"] for p in projects),
        "forks": sum(p["forks"] for p in projects),
        "projects": projects,
        "languages": dict(sorted(languages.items(), key=lambda item: (-item[1], item[0]))),
        "weeks": weeks,
        "activity": [
            {"date": day, "repo": repo, "kind": kind, "count": count}
            for (day, repo, kind), count in list(activity.items())[:10]
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/snapshot.json")
    args = parser.parse_args()
    snapshot = collect(datetime.now(timezone.utc).date())
    temporary = args.output.with_suffix(".tmp")
    temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.output)
    print(f"Snapshot refreshed for {len(snapshot['projects'])} public project repositories.")


if __name__ == "__main__":
    main()
