#!/usr/bin/env python3
"""Animated terminal-style info card (dark + light), 490x330.

Edit PROFILE below to change what the card shows. Leave a value empty
(e.g. LinkedIn until the real URL is known) and its line is omitted.
"""
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 490, 330
FONT = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
FONT_SIZE = 13
LINE_H = 22

PROFILE = [
    ("Name", "Mukesh Aswal"),
    ("Role", "Flutter Developer | Mobile App Developer"),
    ("Location", "Noida, India"),
    ("Company", "Immortal technologies private limited"),
    ("Focus", "Building scalable & user-friendly apps"),
    ("Stack", "Flutter, Dart, Android, React, Firebase, Node.js, Git"),
    ("Email", "mukesha00276@gmail.com"),
    ("GitHub", "github.com/fluttermukesh2000"),
    ("LinkedIn", ""),  # TODO: set to the real profile URL; omitted while empty
]

THEMES = {
    "info-card.svg": {
        "bg": "#0d1117", "bar": "#161b22", "border": "#30363d",
        "fg": "#c9d1d9", "muted": "#8b949e", "accent": "#58a6ff",
        "green": "#3fb950",
    },
    "info-card-light.svg": {
        "bg": "#ffffff", "bar": "#f6f8fa", "border": "#d0d7de",
        "fg": "#24292f", "muted": "#57606a", "accent": "#0969da",
        "green": "#1a7f37",
    },
}
DOTS = ["#ff5f56", "#ffbd2e", "#27c93f"]


def display_lines():
    """Yield (label, value) rows, wrapping long values to fit 490px."""
    rows = []
    for label, value in PROFILE:
        if not value.strip():
            continue
        wrapped = textwrap.wrap(value, width=42) or [""]
        rows.append((label, wrapped[0]))
        rows.extend(("", extra) for extra in wrapped[1:])
    return rows


def render(t: dict) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="Profile info for Mukesh Aswal">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" fill="{t["bg"]}" '
        f'stroke="{t["border"]}"/>',
        f'<path d="M0 8 a8 8 0 0 1 8-8 h474 a8 8 0 0 1 8 8 v28 h-490 z" '
        f'fill="{t["bar"]}"/>',
        f'<line x1="0" y1="36" x2="{WIDTH}" y2="36" stroke="{t["border"]}"/>',
    ]
    for i, colour in enumerate(DOTS):
        parts.append(f'<circle cx="{20 + i * 20}" cy="18" r="6" fill="{colour}"/>')
    parts.append(
        f'<text x="{WIDTH // 2}" y="22" text-anchor="middle" '
        f'font-family="{FONT}" font-size="12" fill="{t["muted"]}">'
        f"mukesh@github: ~</text>"
    )

    y = 64
    step = 0

    def fade(inner: str) -> str:
        nonlocal step
        begin = f"{step * 120}ms"
        step += 1
        return (f'<g opacity="0">{inner}'
                f'<animate attributeName="opacity" from="0" to="1" '
                f'begin="{begin}" dur="400ms" fill="freeze"/></g>')

    parts.append(fade(
        f'<text x="24" y="{y}" font-family="{FONT}" font-size="{FONT_SIZE}">'
        f'<tspan fill="{t["green"]}">$</tspan>'
        f'<tspan fill="{t["fg"]}"> whoami</tspan></text>'
    ))
    for label, value in display_lines():
        y += LINE_H
        label_text = f"{label}:".ljust(11) if label else " " * 11
        parts.append(fade(
            f'<text x="24" y="{y}" font-family="{FONT}" '
            f'font-size="{FONT_SIZE}" xml:space="preserve">'
            f'<tspan fill="{t["accent"]}">{escape(label_text)}</tspan>'
            f'<tspan fill="{t["fg"]}">{escape(value)}</tspan></text>'
        ))
    y += LINE_H + 4
    parts.append(fade(
        f'<text x="24" y="{y}" font-family="{FONT}" font-size="{FONT_SIZE}">'
        f'<tspan fill="{t["green"]}">$</tspan>'
        f'<tspan fill="{t["fg"]}"> </tspan></text>'
        f'<rect x="44" y="{y - 11}" width="8" height="14" fill="{t["accent"]}">'
        f'<animate attributeName="opacity" values="1;0;1" dur="1.1s" '
        f'repeatCount="indefinite"/></rect>'
    ))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    for filename, theme in THEMES.items():
        out = ROOT / filename
        out.write_text(render(theme), encoding="utf-8")
        print(f"wrote {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
