#!/usr/bin/env python3
"""Top-languages card (dark + light), 490x200, from the REST API.

Sums language bytes across owned non-fork repositories and draws the
top 6 as animated horizontal bars. Renders an honest empty state when
GitHub reports no language bytes yet. GITHUB_TOKEN is read from the
environment if present; never hardcoded.
"""
import os
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

import requests

ROOT = Path(__file__).resolve().parent.parent
USERNAME = "fluttermukesh2000"
WIDTH, HEIGHT = 490, 200
FONT = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
THEMES = {
    "langs-card.svg": {"bg": "#0d1117", "border": "#30363d", "fg": "#c9d1d9",
                       "muted": "#8b949e", "accent": "#58a6ff",
                       "track": "#21262d"},
    "langs-card-light.svg": {"bg": "#ffffff", "border": "#d0d7de",
                             "fg": "#24292f", "muted": "#57606a",
                             "accent": "#0969da", "track": "#eaeef2"},
}
# GitHub's language colours (subset; grey fallback for anything else).
LANG_COLOURS = {
    "Dart": "#00B4AB", "Flutter": "#02569B", "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6", "Python": "#3572A5", "Java": "#b07219",
    "Kotlin": "#A97BFF", "Swift": "#F05138", "HTML": "#e34c26",
    "CSS": "#563d7c", "C": "#555555", "C++": "#f34b7d", "C#": "#178600",
    "Go": "#00ADD8", "Rust": "#dea584", "PHP": "#4F5D95", "Ruby": "#701516",
    "Shell": "#89e051", "Objective-C": "#438eff", "Scala": "#c22d40",
    "Vue": "#41b883", "SCSS": "#c6538c", "Jupyter Notebook": "#DA5B0B",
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


def fetch_languages() -> list[tuple[str, int]]:
    totals: Counter = Counter()
    page = 1
    while True:
        repos = api_get(
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?per_page=100&page={page}&type=owner")
        for repo in repos:
            if repo.get("fork"):
                continue
            for lang, count in api_get(repo["languages_url"]).items():
                totals[lang] += int(count)
        if len(repos) < 100:
            break
        page += 1
    return totals.most_common(6)


def render(langs, t: dict) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="Top languages for {USERNAME}">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" fill="{t["bg"]}" '
        f'stroke="{t["border"]}"/>',
        f'<text x="24" y="36" font-family="{FONT}" font-size="15" '
        f'font-weight="bold" fill="{t["accent"]}">top languages</text>',
    ]
    if not langs:
        parts.append(
            f'<text x="{WIDTH // 2}" y="112" text-anchor="middle" '
            f'font-family="{FONT}" font-size="13.5" fill="{t["muted"]}">'
            f"No language data yet</text>"
            f'<text x="{WIDTH // 2}" y="134" text-anchor="middle" '
            f'font-family="{FONT}" font-size="11.5" fill="{t["muted"]}">'
            f"push some code and this card will light up</text>"
        )
    else:
        total = sum(count for _, count in langs)
        bar_x, bar_max = 150, WIDTH - 150 - 86
        for i, (lang, count) in enumerate(langs):
            y = 62 + i * 23
            pct = count / total * 100 if total else 0
            width = max(3.0, bar_max * pct / 100)
            colour = LANG_COLOURS.get(lang, "#8b949e")
            begin = f"{i * 140}ms"
            parts.append(
                f'<g font-family="{FONT}" font-size="12.5">'
                f'<circle cx="30" cy="{y - 4}" r="5" fill="{colour}"/>'
                f'<text x="44" y="{y}" fill="{t["fg"]}">{escape(lang)}</text>'
                f'<rect x="{bar_x}" y="{y - 10}" width="{bar_max}" '
                f'height="11" rx="5.5" fill="{t["track"]}"/>'
                f'<rect x="{bar_x}" y="{y - 10}" width="0" height="11" '
                f'rx="5.5" fill="{colour}">'
                f'<animate attributeName="width" from="0" to="{width:.1f}" '
                f'begin="{begin}" dur="800ms" fill="freeze"/></rect>'
                f'<text x="{WIDTH - 24}" y="{y}" text-anchor="end" '
                f'fill="{t["muted"]}">{pct:.1f}%</text></g>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    try:
        langs = fetch_languages()
    except Exception as exc:
        print(f"warning: could not fetch languages ({exc}); empty state")
        langs = []
    print("languages:", langs)
    for filename, theme in THEMES.items():
        out = ROOT / filename
        out.write_text(render(langs, theme), encoding="utf-8")
        print(f"wrote {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
