#!/usr/bin/env python3
"""Render data/contributions.json as a 53x7 heatmap SVG (dark + light).

10px rounded squares with 3px gaps, month labels, Mon/Wed/Fri labels,
Less -> More legend, cells fade in column by column (SMIL), total line
under the grid. Missing/empty data renders an all-zero grid.
"""
import json
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "contributions.json"
FONT = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
CELL, GAP = 10, 3
STEP = CELL + GAP
COLS, ROWS = 53, 7
LEFT, TOP = 42, 34
WIDTH = LEFT + COLS * STEP - GAP + 16
HEIGHT = TOP + ROWS * STEP - GAP + 42
THEMES = {
    "contrib-heatmap.svg": {
        "bg": "#0d1117", "border": "#30363d", "fg": "#c9d1d9",
        "muted": "#8b949e",
        "levels": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    },
    "contrib-heatmap-light.svg": {
        "bg": "#ffffff", "border": "#d0d7de", "fg": "#24292f",
        "muted": "#57606a",
        "levels": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    },
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load() -> tuple[dict[date, tuple[int, int]], int | None]:
    try:
        raw = json.loads(DATA.read_text(encoding="utf-8"))
    except Exception:
        return {}, None
    entries = raw.get("days", []) if isinstance(raw, dict) else raw
    total = raw.get("total") if isinstance(raw, dict) else None
    days = {}
    for entry in entries or []:
        try:
            count = int(entry.get("count", 0))
            level = entry.get("level")
            if level is None:
                level = (0 if count == 0 else 1 if count <= 2 else
                         2 if count <= 5 else 3 if count <= 9 else 4)
            days[date.fromisoformat(entry["date"])] = (count, int(level))
        except Exception:
            continue
    return days, total


def grid_start(days) -> date:
    """Sunday of the first of 53 weeks ending with the current week."""
    anchor = max(days) if days else date.today()
    sunday = anchor - timedelta(days=(anchor.weekday() + 1) % 7)
    return sunday - timedelta(weeks=COLS - 1)


def render(days, total, t: dict) -> str:
    start = grid_start(days)
    shown_total = (total if total is not None
                   else sum(c for c, _ in days.values()))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="Contribution heatmap">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" fill="{t["bg"]}" '
        f'stroke="{t["border"]}"/>',
    ]
    # Month labels above the first column that starts a new month.
    last_month = None
    for col in range(COLS):
        first = start + timedelta(weeks=col)
        if first.month != last_month:
            if col > 0 or first.day <= 7:
                parts.append(
                    f'<text x="{LEFT + col * STEP}" y="{TOP - 10}" '
                    f'font-family="{FONT}" font-size="10" '
                    f'fill="{t["muted"]}">{MONTHS[first.month - 1]}</text>'
                )
            last_month = first.month
    # Weekday labels (rows: Sun=0 .. Sat=6).
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(
            f'<text x="{LEFT - 8}" y="{TOP + row * STEP + 9}" '
            f'text-anchor="end" font-family="{FONT}" font-size="10" '
            f'fill="{t["muted"]}">{label}</text>'
        )
    for col in range(COLS):
        for row in range(ROWS):
            day = start + timedelta(weeks=col, days=row)
            count, level = days.get(day, (0, 0))
            level = max(0, min(4, level))
            x, y = LEFT + col * STEP, TOP + row * STEP
            parts.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" '
                f'rx="2" fill="{t["levels"][level]}" opacity="0">'
                f"<title>{escape(day.isoformat())}: {count} contributions</title>"
                f'<animate attributeName="opacity" from="0" to="1" '
                f'begin="{col * 25}ms" dur="300ms" fill="freeze"/></rect>'
            )
    footer_y = TOP + ROWS * STEP + 22
    parts.append(
        f'<text x="{LEFT}" y="{footer_y}" font-family="{FONT}" '
        f'font-size="11.5" fill="{t["fg"]}">'
        f"{shown_total:,} contributions in the last year</text>"
    )
    legend_x = WIDTH - 16 - (4 * 28 + 5 * STEP)
    parts.append(
        f'<text x="{legend_x}" y="{footer_y}" font-family="{FONT}" '
        f'font-size="10.5" fill="{t["muted"]}">Less</text>'
    )
    for i, colour in enumerate(t["levels"]):
        parts.append(
            f'<rect x="{legend_x + 36 + i * STEP}" y="{footer_y - 9}" '
            f'width="{CELL}" height="{CELL}" rx="2" fill="{colour}"/>'
        )
    parts.append(
        f'<text x="{legend_x + 36 + 5 * STEP + 4}" y="{footer_y}" '
        f'font-family="{FONT}" font-size="10.5" '
        f'fill="{t["muted"]}">More</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    days, total = load()
    print(f"heatmap: {len(days)} days of data, total={total}")
    for filename, theme in THEMES.items():
        out = ROOT / filename
        out.write_text(render(days, total, theme), encoding="utf-8")
        print(f"wrote {out.name} ({WIDTH}x{HEIGHT})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
