#!/usr/bin/env python3
"""Render a short premium product film from real photos and a synthesized score."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FPS = 60
DUR = 18.5
NF = int(DUR * FPS)

TXT_COL = np.array([0.98, 0.95, 0.89])
DARK_COL = np.array([0.20, 0.13, 0.09])

DEFAULT_FONT_CANDIDATES = [
    Path("/usr/share/fonts/truetype/sand-box/google/Cormorant Garamond/CormorantGaramond-VariableFont_wght.ttf"),
    Path("/usr/share/fonts/truetype/google/Cormorant Garamond/CormorantGaramond-VariableFont_wght.ttf"),
    Path("/usr/share/fonts/truetype/cormorant/CormorantGaramond-Regular.ttf"),
    Path.home() / ".fonts/CormorantGaramond-VariableFont_wght.ttf",
]


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def eo(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


def find_font(explicit: Path | None) -> Path:
    if explicit:
        if not explicit.is_file():
            raise SystemExit(f"font not found: {explicit}")
        return explicit
    for path in DEFAULT_FONT_CANDIDATES:
        if path.is_file():
            return path
    raise SystemExit(
        "Cormorant Garamond not found. Install it or pass --font path/to/CormorantGaramond.ttf"
    )


def load_crop(path: Path, box, tw=2400):
    im = Image.open(path).convert("RGB").crop(box)
    s = tw / im.width
    im = im.resize((tw, int(im.height * s)), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255


def kb(img, p, z0, z1, cx0, cy0, cx1, cy1):
    h, w = img.shape[:2]
    base = max(W / w, H / h)
    z = base * (z0 + (z1 - z0) * p)
    cx = (cx0 + (cx1 - cx0) * p) * w
    cy = (cy0 + (cy1 - cy0) * p) * h
    M = np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def grade(img, warm=1.0, lift=0.035):
    tint = np.array([1.04, 1.0, 0.93]) ** warm
    img = np.clip(img * tint, 0, 1)
    img = lift * np.array([1.0, 0.72, 0.55]) + img * (1 - lift)
    return img


def text_layer(font_path: Path, s, size=118, wght=500, track=2):
    f = ImageFont.truetype(str(font_path), size)
    try:
        f.set_variation_by_axes([wght])
    except Exception:
        pass
    widths = [f.getlength(c) for c in s]
    tw = int(sum(widths) + track * (len(s) - 1)) + 40
    im = Image.new("L", (tw, int(size * 1.5)), 0)
    d = ImageDraw.Draw(im)
    x = 20
    for c, wd in zip(s, widths):
        d.text((x, int(size * 0.15)), c, font=f, fill=255)
        x += wd + track
    return np.asarray(im).astype(np.float32) / 255


def put_text(img, layer, x, y, alpha, col=TXT_COL, shadow=True, dy=0.0):
    M = np.float32([[1, 0, x], [0, 1, y + dy]])
    a = cv2.warpAffine(layer, M, (W, H), flags=cv2.INTER_LINEAR) * alpha
    if shadow:
        sh = cv2.GaussianBlur(a, (0, 0), 14) * 0.45
        img = img * (1 - sh[..., None])
    return img * (1 - a[..., None]) + col * a[..., None]


def txt_alpha(t, t0, t1, fin=0.6, fout=0.35):
    return ease((t - t0) / fin) * (1 - ease((t - (t1 - fout)) / fout))


def required_file(path: Path, label: str) -> Path:
    if not path.is_file():
        raise SystemExit(f"{label} not found: {path}")
    return path


def build_scene(assets: Path, hero_cut: Path, font_path: Path):
    photos = {
        "p29623050.jpg": required_file(assets / "p29623050.jpg", "photo"),
        "p10356185.jpg": required_file(assets / "p10356185.jpg", "photo"),
        "p20359824.jpg": required_file(assets / "p20359824.jpg", "photo"),
        "p9715331.jpg": required_file(assets / "p9715331.jpg", "photo"),
    }
    required_file(hero_cut, "hero cutout")

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.38 * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
    vig = np.clip(vig, 0, 1)[..., None]

    def sweep(p, ang=0.35, width=260, strength=0.18):
        pos = -500 + p * (W + 1000)
        d = (xx + (yy - H / 2) * ang) - pos
        band = np.exp(-((d / width) ** 2)) * strength
        return band[..., None] * np.array([1.0, 0.9, 0.75])

    S1 = load_crop(photos["p29623050.jpg"], (0, 0, 2600, 1792), 2400)
    S2 = load_crop(photos["p10356185.jpg"], (0, 500, 2400, 1850), 2400)
    S3a = load_crop(photos["p20359824.jpg"], (0, 1900, 1600, 2800), 2200)
    S3b = load_crop(photos["p9715331.jpg"], (150, 950, 2250, 2131), 2300)
    S4 = load_crop(photos["p10356185.jpg"], (0, 1050, 2400, 2400), 2400)

    cut = Image.open(hero_cut).crop((700, 1900, 2200, 3350))
    cut = cut.resize((int(cut.width * 0.62), int(cut.height * 0.62)), Image.LANCZOS)
    hc = np.asarray(cut).astype(np.float32) / 255
    if hc.shape[2] < 4:
        raise SystemExit(f"hero cutout must have an alpha channel: {hero_cut}")
    hrgb = hc[..., :3]
    ha = hc[..., 3:]
    hrgb = np.clip((hrgb**0.68) * np.array([1.07, 1.0, 0.90]) * 1.12, 0, 1)

    bg = np.zeros((H + 200, W + 300, 3), np.float32)
    by, bx = np.mgrid[0 : H + 200, 0 : W + 300].astype(np.float32)
    c1 = np.array([0.95, 0.90, 0.82])
    c2 = np.array([0.80, 0.68, 0.54])
    gr = np.clip(((bx - (W + 300) * 0.30) ** 2 / (1500**2) + (by - (H + 200) * 0.30) ** 2 / (1100**2)), 0, 1)[
        ..., None
    ]
    bg = c1 * (1 - gr) + c2 * gr
    stripe = (0.5 + 0.5 * np.sin((bx * 0.9 + by * 0.5) / 95.0)) ** 6
    stripe = cv2.GaussianBlur(stripe, (0, 0), 25)[..., None]
    bg = bg * (1 - 0.06 * stripe)

    L1 = text_layer(font_path, "6.12 AM.", 150, 500, 6)
    L2 = text_layer(font_path, "Before the noise.", 124, 500, 2)
    L3 = text_layer(font_path, "Slow light.", 124, 500, 2)
    L4 = text_layer(font_path, "One cup.", 150, 500, 4)
    L5a = text_layer(font_path, "Made for the", 96, 500, 2)
    L5b = text_layer(font_path, "first quiet minute.", 96, 500, 2)
    WM = text_layer(font_path, "@JPuurnomoa", 34, 500, 3)

    rng = np.random.default_rng(3)
    grains = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(8)]

    def frame(i):
        t = i / FPS
        if t < 3:
            p = t / 3
            img = kb(S1, p, 1.06, 1.16, 0.42, 0.42, 0.40, 0.38)
            img = grade(img, 1.1)
            img = img + sweep(0.15 + p * 0.5, 0.5, 420, 0.06) * 0.6
            img = img * vig
            img = put_text(
                img,
                L1,
                W / 2 - L1.shape[1] / 2,
                H * 0.70,
                txt_alpha(t, 0.55, 3.0),
                dy=18 * (1 - eo((t - 0.55) / 0.9)),
            )
            img *= ease(t / 0.6)
        elif t < 6:
            p = (t - 3) / 3
            img = kb(S2, p, 1.02, 1.12, 0.40, 0.55, 0.36, 0.52)
            img = grade(img, 1.05)
            img = img * vig
            img = put_text(
                img,
                L2,
                W * 0.53,
                H * 0.62,
                txt_alpha(t, 3.35, 6.0),
                dy=18 * (1 - eo((t - 3.35) / 0.9)),
            )
        elif t < 7.5:
            p = (t - 6) / 1.5
            img = kb(S3a, p, 1.08, 1.14, 0.38, 0.50, 0.50, 0.48)
            img = grade(img, 1.0)
            img = img + sweep(p, 0.4, 300, 0.10)
            img = img * vig
        elif t < 9:
            p = (t - 7.5) / 1.5
            img = kb(S3b, p, 1.04, 1.12, 0.48, 0.42, 0.48, 0.40)
            img = grade(img, 1.0)
            img = img * vig
            img = put_text(
                img,
                L3,
                W / 2 - L3.shape[1] / 2,
                H * 0.74,
                txt_alpha(t, 7.7, 9.0, 0.5, 0.3),
                dy=14 * (1 - eo((t - 7.7) / 0.8)),
            )
        elif t < 12:
            p = (t - 9) / 3
            img = kb(S4, p, 1.03, 1.13, 0.40, 0.52, 0.40, 0.47)
            img = grade(img, 1.05)
            img = img * vig
            img = put_text(
                img,
                L4,
                W * 0.56,
                H * 0.30,
                txt_alpha(t, 9.35, 12.0),
                dy=18 * (1 - eo((t - 9.35) / 0.9)),
            )
        else:
            p = (t - 12) / (DUR - 12)
            q = eo(p)
            ox = 150 - 60 * q
            oy = 100 - 20 * q
            img = cv2.warpAffine(bg, np.float32([[1, 0, -ox], [0, 1, -oy]]), (W, H), flags=cv2.INTER_LINEAR)
            s = 1.0 + 0.07 * p
            hh, ww = ha.shape[:2]
            cx = W * 0.31 + 30 * q
            cy = H * 0.54 - 10 * q
            M = np.float32([[s, 0, cx - s * ww / 2], [0, s, cy - s * hh / 2]])
            a = cv2.warpAffine(ha, M, (W, H), flags=cv2.INTER_CUBIC)[..., None]
            rgb = cv2.warpAffine(hrgb, M, (W, H), flags=cv2.INTER_CUBIC)
            sh = np.exp(-(((xx - cx + 20) / (ww * s * 0.34)) ** 2 + ((yy - (cy + hh * s * 0.425)) / (18 * s)) ** 2))[
                ..., None
            ] * 0.6
            sh2 = cv2.GaussianBlur(a[..., 0], (0, 0), 40)[..., None]
            sh2 = np.roll(sh2, (38, 30), (0, 1)) * 0.22
            img = img * (1 - sh) * (1 - sh2)
            rgb = rgb + sweep(min(1, max(0, (t - 12.8) / 2.4)), 0.55, 170, 0.30) * a
            img = img * (1 - a) + rgb * a
            img = img * (0.88 + 0.12 * vig)
            x0 = W * 0.545
            img = put_text(
                img,
                L5a,
                x0,
                H * 0.40,
                txt_alpha(t, 12.7, DUR + 1),
                DARK_COL,
                False,
                dy=16 * (1 - eo((t - 12.7) / 1.0)),
            )
            img = put_text(
                img,
                L5b,
                x0,
                H * 0.40 + 112,
                txt_alpha(t, 13.1, DUR + 1),
                DARK_COL,
                False,
                dy=16 * (1 - eo((t - 13.1) / 1.0)),
            )
            img = put_text(
                img,
                WM,
                W - WM.shape[1] - 50,
                H - 80,
                txt_alpha(t, 14.2, DUR + 1) * 0.55,
                DARK_COL,
                False,
            )
        g = cv2.resize(grains[i % 8], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        img = img + g * 0.012
        if t > DUR - 0.8:
            fo = ease((t - (DUR - 0.8)) / 0.8)
            img = img * (1 - fo) + np.array([0.95, 0.91, 0.84]) * fo
        return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)

    return frame


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Render a premium product film from real photos.")
    parser.add_argument(
        "--assets",
        type=Path,
        default=Path("examples/coffee-mug/assets"),
        help="Folder of licensed photos (default: examples/coffee-mug/assets)",
    )
    parser.add_argument(
        "--hero-cut",
        type=Path,
        default=None,
        help="Transparent PNG of the cut-out object (default: <assets>/hero_cut.png)",
    )
    parser.add_argument(
        "--music",
        type=Path,
        default=Path("music.wav"),
        help="WAV from scripts/music.py (default: ./music.wav)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("video.mp4"),
        help="MP4 path to write (default: ./video.mp4)",
    )
    parser.add_argument("--font", type=Path, default=None, help="Path to Cormorant Garamond or another serif TTF")
    parser.add_argument(
        "--preview",
        nargs="+",
        type=float,
        metavar="SEC",
        help="Write JPEG stills at these timestamps and exit",
    )
    parser.add_argument(
        "--preview-dir",
        type=Path,
        default=Path("preview"),
        help="Folder for --preview stills (default: ./preview)",
    )
    return parser.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    hero_cut = args.hero_cut or (args.assets / "hero_cut.png")
    font_path = find_font(args.font)
    frame = build_scene(args.assets, hero_cut, font_path)

    if args.preview is not None:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        for ts in args.preview:
            out = args.preview_dir / f"prev_{ts:05.2f}.jpg"
            cv2.imwrite(str(out), cv2.cvtColor(frame(int(ts * FPS)), cv2.COLOR_RGB2BGR))
            print(f"wrote {out}")
        return

    required_file(args.music, "music")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(args.music),
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "21",
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "high",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(args.output),
    ]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NF):
        pr.stdin.write(frame(i).tobytes())
        if i % 120 == 0:
            print(i, flush=True)
    pr.stdin.close()
    pr.wait()
    if pr.returncode != 0:
        raise SystemExit(f"ffmpeg failed with code {pr.returncode}")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
