#!/usr/bin/env python3
"""Fill the "Recent activity" block of README.md from the user's public GitHub events.

Usage:
    GITHUB_TOKEN=... LOGIN=Riiocodee python3 scripts/update_activity.py README.md
    python3 scripts/update_activity.py README.md --demo      # fake events, no network

The README must contain these two marker lines; everything between them is replaced:
    <!-- RECENT-ACTIVITY:START -->
    <!-- RECENT-ACTIVITY:END -->

The block holds the whole section, heading included, so the section disappears from the
profile when there is no recent activity and comes back when there is.

Standard library only. Public events only, newest first, at most MAX_ITEMS lines.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime

START = "<!-- RECENT-ACTIVITY:START -->"
END = "<!-- RECENT-ACTIVITY:END -->"
MAX_ITEMS = 8
HEADING = "## 07 · Recent activity"
DIVIDER = '<img src="assets/readme/divider.svg" width="100%" alt="" />'


def fetch_events(login, token):
    req = urllib.request.Request(
        f"https://api.github.com/users/{login}/events/public?per_page=100",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-activity-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def day(created_at):
    return datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").strftime("%d %b %Y")


def link(repo):
    return f"[{repo}](https://github.com/{repo})"


def describe(ev):
    """Return (key, text) for one event, or None to skip it."""
    t, repo, p = ev["type"], ev["repo"]["name"], ev.get("payload", {})
    if t == "PushEvent":
        n = p.get("size") or len(p.get("commits", []))
        what = f"{n} commit{'s' if n != 1 else ''}" if n else "commits"
        return ("push", repo, f"🔨 Pushed {what} to {link(repo)}")
    if t == "PullRequestEvent":
        pr = p.get("pull_request", {})
        action = p.get("action")
        if action == "closed" and pr.get("merged"):
            verb = "Merged"
        elif action == "opened":
            verb = "Opened"
        else:
            return None
        title = (pr.get("title") or "pull request").replace("[", "(").replace("]", ")")
        return ("pr", f"{repo}#{pr.get('number')}", f"🔀 {verb} PR [{title}]({pr.get('html_url', 'https://github.com/' + repo)}) in {link(repo)}")
    if t == "CreateEvent" and p.get("ref_type") == "repository":
        return ("create", repo, f"✨ Created repository {link(repo)}")
    if t == "ForkEvent":
        return ("fork", repo, f"🍴 Forked {link(repo)}")
    if t == "WatchEvent":
        return ("star", repo, f"⭐ Starred {link(repo)}")
    if t == "IssuesEvent" and p.get("action") == "opened":
        issue = p.get("issue", {})
        title = (issue.get("title") or "issue").replace("[", "(").replace("]", ")")
        return ("issue", f"{repo}#{issue.get('number')}", f"🐛 Opened issue [{title}]({issue.get('html_url', 'https://github.com/' + repo)}) in {link(repo)}")
    if t == "PullRequestReviewEvent":
        return ("review", repo, f"👀 Reviewed a pull request in {link(repo)}")
    if t == "ReleaseEvent" and p.get("action") == "published":
        return ("release", repo, f"🚀 Published a release in {link(repo)}")
    return None


def build(events, login):
    own_profile_repo = f"{login}/{login}".lower()
    lines, seen = [], set()
    for ev in events:
        if ev["repo"]["name"].lower() == own_profile_repo:
            continue  # editing the profile README is noise
        d = describe(ev)
        if not d:
            continue
        kind, ident, text = d
        key = (kind, ident, day(ev["created_at"]))
        if key in seen:
            continue  # collapse repeated pushes to one repo on one day
        seen.add(key)
        lines.append(f"- {text} · `{day(ev['created_at'])}`")
        if len(lines) >= MAX_ITEMS:
            break
    if not lines:
        return ""  # nothing to show: hide the section
    return f"\n{HEADING}\n\n" + "\n".join(lines) + f"\n\n{DIVIDER}\n"


def demo_events():
    return [
        {"type": "PushEvent", "repo": {"name": "Riiocodee/AI-Mandi"}, "created_at": "2026-12-01T10:00:00Z", "payload": {"size": 3}},
        {"type": "PushEvent", "repo": {"name": "Riiocodee/AI-Mandi"}, "created_at": "2026-12-01T12:00:00Z", "payload": {"size": 1}},
        {"type": "PullRequestEvent", "repo": {"name": "qBraid/pyqasm"}, "created_at": "2026-11-20T09:00:00Z",
         "payload": {"action": "closed", "pull_request": {"merged": True, "title": "Fix [c3x] mirror entries", "number": 12, "html_url": "https://github.com/qBraid/pyqasm/pull/12"}}},
        {"type": "WatchEvent", "repo": {"name": "langchain-ai/langgraph"}, "created_at": "2026-11-18T09:00:00Z", "payload": {}},
        {"type": "PushEvent", "repo": {"name": "Riiocodee/Riiocodee"}, "created_at": "2026-11-17T09:00:00Z", "payload": {"size": 1}},
        {"type": "CreateEvent", "repo": {"name": "Riiocodee/AI-Course-Builder"}, "created_at": "2026-11-10T09:00:00Z", "payload": {"ref_type": "repository"}},
    ]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else "README.md"
    login = os.environ.get("LOGIN", "Riiocodee")
    if "--demo" in sys.argv:
        events = demo_events()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set")
        events = fetch_events(login, token)

    with open(path, encoding="utf-8") as f:
        text = f.read()
    if START not in text or END not in text:
        raise SystemExit(f"Markers not found in {path}: add {START} and {END}")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    new = f"{head}{START}\n{build(events, login)}\n{END}{tail}"
    if new != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"updated {path}")
    else:
        print("no change")


if __name__ == "__main__":
    main()
