#!/usr/bin/env python3
"""Generate assets/readme/stats.svg from the GitHub GraphQL API.

Usage:
    GITHUB_TOKEN=... LOGIN=Riiocodee python3 scripts/generate_stats.py assets/readme/stats.svg
    python3 scripts/generate_stats.py out.svg --demo      # fake data, no network

Uses only the standard library. Counts public data only, because the built-in
Actions token cannot see private contributions.
"""
import json
import os
import sys
import urllib.request
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests(states: MERGED) { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestReviewContributions
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

FALLBACK_COLORS = ["#38bdf8", "#fbbf24", "#34d399", "#a78bfa", "#f472b6", "#fb923c"]


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if "errors" in payload or not payload.get("data", {}).get("user"):
        raise SystemExit(f"GitHub API error: {payload.get('errors') or 'user not found'}")
    return payload["data"]["user"]


def summarise(user):
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    sizes = {}
    colors = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            sizes[name] = sizes.get(name, 0) + e["size"]
            colors[name] = e["node"]["color"]
    langs = sorted(sizes.items(), key=lambda kv: kv[1], reverse=True)[:6]
    total = sum(s for _, s in langs) or 1
    lang_rows = []
    for i, (name, size) in enumerate(langs):
        lang_rows.append((name, size / total, colors.get(name) or FALLBACK_COLORS[i % 6]))
    cc = user["contributionsCollection"]
    return {
        "REPOS": user["repositories"]["totalCount"],
        "STARS": stars,
        "FOLLOWERS": user["followers"]["totalCount"],
        "PRS MERGED": user["pullRequests"]["totalCount"],
        "COMMITS / YR": cc["totalCommitContributions"],
        "REVIEWS / YR": cc["totalPullRequestReviewContributions"],
    }, lang_rows


def demo():
    metrics = {
        "REPOS": 14, "STARS": 9, "FOLLOWERS": 21,
        "PRS MERGED": 3, "COMMITS / YR": 186, "REVIEWS / YR": 2,
    }
    langs = [("Python", 0.42, "#3572A5"), ("JavaScript", 0.26, "#f1e05a"),
             ("C++", 0.14, "#f34b7d"), ("HTML", 0.09, "#e34c26"),
             ("Java", 0.06, "#b07219"), ("CSS", 0.03, "#563d7c")]
    return metrics, langs


def render(login, metrics, langs):
    out = []
    a = out.append
    a('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="250" viewBox="0 0 900 250" '
      f'role="img" aria-label="GitHub statistics for {escape(login)}">')
    a('<defs><clipPath id="bar"><rect x="470" y="62" width="398" height="14" rx="7"/></clipPath>'
      '<style>'
      "text{font-family:'JetBrains Mono','Fira Code','SF Mono',Consolas,'DejaVu Sans Mono',monospace}"
      '.tag{font-size:12px;letter-spacing:2px;fill:#64748b}'
      '.lab{font-size:11px;letter-spacing:1.5px;fill:#64748b}'
      '.num{font-size:30px;font-weight:700;fill:#fbbf24}'
      '.ln{font-size:13px;fill:#e2e8f0}.pc{font-size:13px;fill:#64748b}'
      '.rise{opacity:0;animation:rise .6s ease-out forwards}'
      '@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}'
      '</style></defs>')
    a('<rect x="1" y="1" width="898" height="248" rx="14" fill="#0b1220" stroke="#1e2a44" stroke-width="2"/>')
    a('<g fill="none" stroke="#38bdf8" stroke-width="2" opacity="0.7">'
      '<path d="M14 38V14H38"/><path d="M886 38V14H862"/>'
      '<path d="M14 212V236H38"/><path d="M886 212V236H862"/></g>')
    a(f'<text x="32" y="38" class="tag">// TELEMETRY · {escape(login).upper()}</text>')
    a('<text x="470" y="38" class="tag">// LANGUAGES BY CODE SIZE</text>')
    a('<path d="M440 24V226" stroke="#1e2a44"/>')

    names = list(metrics.keys())
    for i, name in enumerate(names):
        col, row = i % 3, i // 3
        x = 32 + col * 134
        y = 82 + row * 80
        delay = f"animation-delay:{0.15 * i:.2f}s"
        a(f'<g class="rise" style="{delay}">'
          f'<text x="{x}" y="{y}" class="lab">{escape(name)}</text>'
          f'<text x="{x}" y="{y + 34}" class="num">{escape(str(metrics[name]))}</text></g>')

    if langs:
        a('<g clip-path="url(#bar)"><rect x="470" y="62" width="398" height="14" fill="#16223a"/>')
        x = 470.0
        for name, frac, color in langs:
            w = 398 * frac
            a(f'<rect x="{x:.2f}" y="62" width="{w:.2f}" height="14" fill="{escape(color)}"/>')
            x += w
        a('</g>')
        for i, (name, frac, color) in enumerate(langs):
            col, row = i % 2, i // 2
            lx = 470 + col * 200
            ly = 112 + row * 30
            a(f'<g class="rise" style="animation-delay:{0.15 * i:.2f}s">'
              f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{escape(color)}"/>'
              f'<text x="{lx + 18}" y="{ly}" class="ln">{escape(name)}</text>'
              f'<text x="{lx + 160}" y="{ly}" class="pc" text-anchor="end">{frac * 100:.1f}%</text></g>')
    else:
        a('<text x="470" y="112" class="ln">No public code yet. Push a repo and this fills in.</text>')

    a('</svg>')
    return "\n".join(out) + "\n"


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    out_path = args[0] if args else "assets/readme/stats.svg"
    login = os.environ.get("LOGIN", "Riiocodee")
    if "--demo" in sys.argv:
        metrics, langs = demo()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set")
        metrics, langs = summarise(fetch(login, token))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(render(login, metrics, langs))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
