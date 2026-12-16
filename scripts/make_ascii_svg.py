#!/usr/bin/env python3
"""Render source-prepped.png as an animated ASCII-art SVG (dark + light).

90 columns, brightness ramp ' .:-=+*#%@' (darkest pixel = densest char),
370x330 canvas, font-size 6.5, line-height 7, rows fade/slide in with a
~12ms stagger via SMIL. If the prepped photo is missing, a placeholder
silhouette is drawn so the README never breaks.
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
COLS = 90
WIDTH, HEIGHT = 370, 330
FONT_SIZE = 6.5
LINE_HEIGHT = 7
RAMP = " .:-=+*#%@"
FONT = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
THEMES = {
    "avi-ascii.svg": {"bg": "#0d1117", "fg": "#c9d1d9", "border": "#30363d"},
    "avi-ascii-light.svg": {"bg": "#ffffff", "fg": "#24292f", "border": "#d0d7de"},
}


def ascii_rows() -> list[str]:
    src = ROOT / "source-prepped.png"
    max_rows = int((HEIGHT - 16) / LINE_HEIGHT)
    if src.exists():
        img = Image.open(src).convert("L")
        img = ImageOps.autocontrast(img, cutoff=1)
        # Character cells are ~0.557 as wide as they are tall.
        rows = max(10, min(max_rows,
                           round(COLS * (img.height / img.width) * 0.557)))
        img = img.resize((COLS, rows), Image.LANCZOS)
        px = img.load()
        lines = []
        for y in range(rows):
            line = "".join(
                RAMP[round((255 - px[x, y]) / 255 * (len(RAMP) - 1))]
                for x in range(COLS)
            )
            lines.append(line.rstrip())
        return lines
    # Placeholder silhouette (head + shoulders) from ellipse falloff.
    lines = []
    for y in range(max_rows):
        chars = []
        for x in range(COLS):
            nx, ny = x / COLS, y / max_rows
            head = ((nx - 0.5) / 0.17) ** 2 + ((ny - 0.34) / 0.24) ** 2
            shoulders = ((nx - 0.5) / 0.36) ** 2 + ((ny - 1.02) / 0.42) ** 2
            d = min(head, shoulders)
            level = max(0.0, min(1.0, (1.15 - d) / 0.9))
            chars.append(RAMP[round(level * (len(RAMP) - 1))])
        lines.append("".join(chars).rstrip())
    return lines


def render(lines: list[str], theme: dict) -> str:
    char_w = FONT_SIZE * 0.6
    x = (WIDTH - COLS * char_w) / 2
    block_h = len(lines) * LINE_HEIGHT
    y0 = (HEIGHT - block_h) / 2 + FONT_SIZE
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" '
        f'aria-label="ASCII portrait of Mukesh Aswal">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="8" '
        f'fill="{theme["bg"]}" stroke="{theme["border"]}"/>',
        f'<g font-family="{FONT}" font-size="{FONT_SIZE}" '
        f'fill="{theme["fg"]}" xml:space="preserve">',
    ]
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        begin = f"{i * 12}ms"
        y = y0 + i * LINE_HEIGHT
        parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" opacity="0">{escape(line)}'
            f'<animate attributeName="opacity" from="0" to="1" '
            f'begin="{begin}" dur="350ms" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" '
            f'from="-6 0" to="0 0" begin="{begin}" dur="350ms" fill="freeze"/>'
            f"</text>"
        )
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    lines = ascii_rows()
    for filename, theme in THEMES.items():
        out = ROOT / filename
        out.write_text(render(lines, theme), encoding="utf-8")
        print(f"wrote {out.name} ({len(lines)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
