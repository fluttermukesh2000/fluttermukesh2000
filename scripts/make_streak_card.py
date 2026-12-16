#!/usr/bin/env python3
"""Contribution streak card (dark + light), 490x200.

Reads data/contributions.json (written by fetch_contributions.py) and
shows current streak, longest streak and total contributions. Missing
or empty data renders honest zeros so the README never breaks.
"""
import json
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
WIDTH, HEIGHT = 490, 200
FONT = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
THEMES = {
    "streak-card.svg": {"bg": "#0d1117", "border": "#30363d", "fg": "#c9d1d9",
                        "muted": "#8b949e", "accent": "#58a6ff",
                        "flame": "#f0883e"},
    "streak-card-light.svg": {"bg": "#ffffff", "border": "#d0d7de",
                              "fg": "#24292f", "muted": "#57606a",
                              "accent": "#0969da", "flame": "#bc4c00"},
}


def load_days() -> dict[date, int]:
    try:
        raw = json.loads(DATA.read_text(encoding="utf-8"))
    except Exception:
        return {}
    entries = raw.get("days", []) if isinstance(raw, dict) else raw
    days = {}
    for entry in entries or []:
        try:
            days[date.fromisoformat(entry["date"])] = int(entry.get("count", 0))
        except Exception:
            continue
    return days


def compute(days: dict[date, int]) -> tuple[int, int, int]:
    total = sum(days.values())
    longest = run = 0
    prev = None
    for day in sorted(days):
        if days[day] > 0 and prev is not None and day - prev == timedelta(days=1):
            run += 1
        elif days[day] > 0:
            run = 1
        else:
            run = 0
        longest = max(longest, run)
        prev = day
    # Current streak: count back from today, or yesterday if today is
    # still empty (the day isn't over yet).
    current = 0
    cursor = date.today()
    if days.get(cursor, 0) == 0:
        cursor -= timedelta(days=1)
    while days.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)
    return current, longest, total


def render(values, t: dict) -> str:
    current, longest, total = values
    columns = [
        (f"{current}", "current streak", t["flame"]),
        (f"{longest}", "longest streak", t["fg"]),
        (f"{total:,}", "total contributions", t["fg"]),
    ]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="Contribution streak">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" fill="{t["bg"]}" '
        f'stroke="{t["border"]}"/>',
        f'<text x="24" y="36" font-family="{FONT}" font-size="15" '
        f'font-weight="bold" fill="{t["accent"]}">contribution streak</text>',
    ]
    for i, (number, label, colour) in enumerate(columns):
        cx = WIDTH * (2 * i + 1) // 6
        if i:
            x = WIDTH * i // 3
            parts.append(
                f'<line x1="{x}" y1="62" x2="{x}" y2="158" '
                f'stroke="{t["border"]}"/>'
            )
        flame = ""
        if i == 0:  # small flame glyph beside the current streak
            flame = (
                f'<path transform="translate({cx - 52},78) scale(1.15)" '
                f'd="M12 1c-2.5 4.5-7 7.5-7 13a7 7 0 0 0 14 0c0-5.5-4.5-8.5-7-13z" '
                f'fill="{t["flame"]}"/>'
                f'<path transform="translate({cx - 52},78) scale(1.15)" '
                f'd="M12 10c-1.2 2.2-3.2 3.6-3.2 6a3.2 3.2 0 0 0 6.4 0c0-2.4-2-3.8-3.2-6z" '
                f'fill="{t["bg"]}" opacity="0.55"/>'
            )
        parts.append(
            f'<g opacity="0" font-family="{FONT}" text-anchor="middle">{flame}'
            f'<text x="{cx + (10 if i == 0 else 0)}" y="112" font-size="34" font-weight="bold" '
            f'fill="{colour}">{escape(number)}</text>'
            f'<text x="{cx}" y="142" font-size="12" fill="{t["muted"]}">'
            f"{escape(label)}</text>"
            f'<animate attributeName="opacity" from="0" to="1" '
            f'begin="{i * 180}ms" dur="500ms" fill="freeze"/></g>'
        )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    values = compute(load_days())
    print("current/longest/total:", values)
    for filename, theme in THEMES.items():
        out = ROOT / filename
        out.write_text(render(values, theme), encoding="utf-8")
        print(f"wrote {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
