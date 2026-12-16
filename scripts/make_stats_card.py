#!/usr/bin/env python3
"""GitHub stats card (dark + light), 490x200, from the REST API.

Totals: public repos, followers, following, stars and forks across
owned repositories. Uses GITHUB_TOKEN from the environment if present
(never hardcoded); works unauthenticated at lower rate limits.
"""
import os
from pathlib import Path
from xml.sax.saxutils import escape

import requests

ROOT = Path(__file__).resolve().parent.parent
USERNAME = "fluttermukesh2000"
WIDTH, HEIGHT = 490, 200
FONT = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
THEMES = {
    "stats-card.svg": {"bg": "#0d1117", "border": "#30363d", "fg": "#c9d1d9",
                       "muted": "#8b949e", "accent": "#58a6ff"},
    "stats-card-light.svg": {"bg": "#ffffff", "border": "#d0d7de",
                             "fg": "#24292f", "muted": "#57606a",
                             "accent": "#0969da"},
}


def api_get(url: str):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "profile-readme-generator"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fetch_stats() -> list[tuple[str, int]]:
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos, page = [], 1
    while True:
        batch = api_get(
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?per_page=100&page={page}&type=owner")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [
        ("Public Repos", int(user.get("public_repos", len(repos)))),
        ("Followers", int(user.get("followers", 0))),
        ("Following", int(user.get("following", 0))),
        ("Total Stars", sum(int(r.get("stargazers_count", 0)) for r in repos)),
        ("Total Forks", sum(int(r.get("forks_count", 0)) for r in repos)),
    ]


def render(stats, t: dict) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="GitHub stats for {USERNAME}">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" fill="{t["bg"]}" '
        f'stroke="{t["border"]}"/>',
        f'<text x="24" y="36" font-family="{FONT}" font-size="15" '
        f'font-weight="bold" fill="{t["accent"]}">'
        f"{escape(USERNAME)} · stats</text>",
    ]
    for i, (label, value) in enumerate(stats):
        y = 70 + i * 27
        begin = f"{i * 140}ms"
        # Dotted leader between label and right-aligned number.
        leader = "." * max(3, 53 - len(label) - len(f"{value:,}"))
        parts.append(
            f'<g opacity="0" font-family="{FONT}" font-size="13.5">'
            f'<text x="24" y="{y}" fill="{t["fg"]}">{escape(label)}</text>'
            f'<text x="{24 + (len(label) + 1) * 8.1:.0f}" y="{y}" '
            f'fill="{t["muted"]}">{leader}</text>'
            f'<text x="{WIDTH - 24}" y="{y}" text-anchor="end" '
            f'font-weight="bold" fill="{t["fg"]}">{value:,}</text>'
            f'<animate attributeName="opacity" from="0" to="1" '
            f'begin="{begin}" dur="450ms" fill="freeze"/></g>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    try:
        stats = fetch_stats()
    except Exception as exc:  # keep the README intact if the API is down
        print(f"warning: could not fetch stats ({exc}); rendering zeros")
        stats = [(label, 0) for label in
                 ("Public Repos", "Followers", "Following",
                  "Total Stars", "Total Forks")]
    print("stats:", stats)
    for filename, theme in THEMES.items():
        out = ROOT / filename
        out.write_text(render(stats, theme), encoding="utf-8")
        print(f"wrote {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
