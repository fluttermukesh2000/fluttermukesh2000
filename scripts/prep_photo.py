#!/usr/bin/env python3
"""Prepare a portrait photo for ASCII conversion (Pillow only).

Usage:
    python scripts/prep_photo.py path/to/photo.jpg
    python scripts/prep_photo.py photo.jpg --crop 0.34,0.30,0.64,0.58

Flattens transparency onto white, pushes pixels close to the estimated
corner background colour towards white (best effort without a real
background-removal model), boosts contrast, crops to the subject and
writes source-prepped.png in the repo root.
"""
import argparse
import math
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
TARGET_ASPECT = 1.14  # width/height that fills 90 cols x ~44 rows of ASCII


def flatten_to_white(img: Image.Image) -> Image.Image:
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        return Image.alpha_composite(bg, img).convert("RGB")
    return img.convert("RGB")


def corner_background(img: Image.Image):
    w, h = img.size
    pts = [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3),
           (w // 2, 2), (2, h // 2), (w - 3, h // 2)]
    samples = [img.getpixel(p) for p in pts]
    return tuple(int(statistics.median(c[i] for c in samples)) for i in range(3))


def whiten_background(img: Image.Image, bg, threshold=42.0, feather=55.0):
    """Blend pixels near the background colour towards white."""
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            dist = math.sqrt((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2)
            if dist < threshold + feather:
                t = max(0.0, min(1.0, (dist - threshold) / feather))  # 0=bg, 1=subject
                px[x, y] = tuple(int(255 + (c - 255) * t) for c in (r, g, b))
    return img


def subject_bbox(img: Image.Image, pad_frac=0.04):
    gray = img.convert("L")
    # Subject = noticeably darker than white background.
    mask = gray.point(lambda v: 255 if v < 238 else 0)
    bbox = mask.getbbox()
    if not bbox:
        return None
    w, h = img.size
    pad_x, pad_y = int(w * pad_frac), int(h * pad_frac)
    return (max(0, bbox[0] - pad_x), max(0, bbox[1] - pad_y),
            min(w, bbox[2] + pad_x), min(h, bbox[3] + pad_y))


def crop_to_aspect(img: Image.Image, aspect=TARGET_ASPECT):
    w, h = img.size
    if w / h > aspect:  # too wide
        new_w = int(h * aspect)
        x0 = (w - new_w) // 2
        return img.crop((x0, 0, x0 + new_w, h))
    new_h = int(w / aspect)
    y0 = max(0, (h - new_h) // 3)  # bias towards the head (upper third)
    return img.crop((0, y0, w, y0 + new_h))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("photo", help="Path to the raw portrait photo")
    ap.add_argument("-o", "--output", default=str(ROOT / "source-prepped.png"))
    ap.add_argument("--crop", help="Optional fractional crop box x0,y0,x1,y1 (0-1)")
    args = ap.parse_args()

    src = Path(args.photo)
    if not src.exists():
        print(f"error: photo not found: {src}", file=sys.stderr)
        return 1

    img = flatten_to_white(Image.open(src))

    if args.crop:
        fx0, fy0, fx1, fy1 = (float(v) for v in args.crop.split(","))
        w, h = img.size
        img = img.crop((int(fx0 * w), int(fy0 * h), int(fx1 * w), int(fy1 * h)))
    else:
        bg = corner_background(img)
        # Only attempt background whitening when corners look like one
        # fairly uniform backdrop; busy scenes are left alone.
        corners = [img.getpixel(p) for p in
                   [(2, 2), (img.width - 3, 2), (2, img.height - 3),
                    (img.width - 3, img.height - 3)]]
        spread = max(max(c[i] for c in corners) - min(c[i] for c in corners)
                     for i in range(3))
        if spread < 60:
            img = whiten_background(img, bg)
            bbox = subject_bbox(img)
            if bbox:
                img = img.crop(bbox)

    img = crop_to_aspect(img)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Contrast(img).enhance(1.2)
    # Lift midtones so backgrounds go sparse (near-white) in ASCII while
    # hair/features stay dense.
    gamma = [min(255, int(255 * (v / 255) ** 0.62)) for v in range(256)]
    img = img.point(gamma * 3)
    img = ImageEnhance.Sharpness(img).enhance(1.4)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
    if img.width < 460:  # upscale small crops so ASCII sampling stays smooth
        scale = 460 / img.width
        img = img.resize((460, int(img.height * scale)), Image.LANCZOS)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"wrote {out} ({img.width}x{img.height})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
