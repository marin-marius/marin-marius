#!/usr/bin/env python3
"""
Turns a portrait photo into the "hollow" neofetch-style ASCII portraits used in the
profile card: same size (25 rows x 38 cols) and character set as Andrew6rant's card.

    python tools/ascii_portrait.py path/to/photo.jpg --preview preview.png

Like the reference, there are two portraits:
  assets/ascii_light.txt  light mode: dark hair/beard dense, skin hollow, features drawn as lines
  assets/ascii_dark.txt   dark mode:  inverted, lit skin dense, dark features carved out

How: your face is found automatically (OpenCV's built-in detector), the background
is removed (GrabCut, seeded around the face), the photo is turned into an "ink" map
(tone + facial feature lines + silhouette outline), and for every character cell the
glyph whose rendered SHAPE best matches that patch is chosen. That keeps eyes, nose
and mouth recognisable at this tiny size.

today.py puts the .txt files into light_mode.svg / dark_mode.svg. Re-run this only if
you change the photo. The photo is NOT stored in the repo and GitHub Actions never
needs it. Hand-editing the .txt files afterwards is fine too.

Requires (local only, not in CI): pip install -r tools/requirements.txt
Looks best with the Consolas font installed (it ships with Windows).
"""
import argparse
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROWS, COLS = 25, 38
CW, CH = 19, 40                     # cell size at 2x (9.6 x 20 px in the SVG)
CHARS = " !\"#$%&'*+,-./:;=@BFHLMNTW[\\]^`bdghijklmnprwxy{|}~"   # the reference art's characters
HERE = os.path.dirname(os.path.abspath(__file__))

PARAMS = {
    "light": dict(invert=False, edge_w=0.8, blur_s=1.2, mean_w=3.0, tone_lo=0.60, tone_span=0.40, gamma=0.9),
    "dark": dict(invert=True, edge_w=0.5, blur_s=1.2, mean_w=3.0, tone_lo=0.18, tone_span=0.55, gamma=0.9),
}


def find_face(img):
    """Largest face in the photo as (centre x, centre y, size) in pixels."""
    if not hasattr(cv2, "CascadeClassifier"):
        raise SystemExit("This OpenCV has no face detector. Install the tools' requirements: "
                         "pip install -r tools/requirements.txt  (needs opencv-python < 5)")
    gray = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    m = min(img.shape[:2])
    faces = det.detectMultiScale(gray, 1.1, 5, minSize=(m // 10, m // 10))
    if len(faces) == 0:
        raise SystemExit("No face found. Use a front-facing photo where your face is clearly visible, "
                         "or pass --face X Y SIZE yourself (see --help).")
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return x + w / 2, y + h / 2, float(w)


def segment(img, face):
    """Separate the person from the background with GrabCut (no ML model download needed).
    The seed regions are placed relative to the detected face, so any head-and-shoulders photo works."""
    h, w = img.shape[:2]
    cx, cy, f = face
    P = lambda dx, dy: (int(np.clip(cx + dx * f, 0, w - 1)), int(np.clip(cy + dy * f, 0, h - 1)))
    A = lambda ax, ay: (max(1, int(ax * f)), max(1, int(ay * f)))
    mask = np.full((h, w), cv2.GC_BGD, np.uint8)
    cv2.rectangle(mask, P(-1.35, -0.80), P(1.35, 9), cv2.GC_PR_BGD, -1)                # around the person
    cv2.ellipse(mask, P(0, -0.10), A(0.42, 0.62), 0, 0, 360, cv2.GC_PR_FGD, -1)        # head + hair
    cv2.rectangle(mask, P(-1.10, 0.66), P(1.10, 9), cv2.GC_PR_FGD, -1)                 # shoulders
    cv2.ellipse(mask, P(0, -0.05), A(0.28, 0.48), 0, 0, 360, cv2.GC_FGD, -1)           # surely face
    cv2.rectangle(mask, P(-0.70, 0.94), P(0.70, 9), cv2.GC_FGD, -1)                    # surely chest
    cv2.setRNGSeed(0)                 # GrabCut is randomised: fix the seed so runs are repeatable
    bgm, fgm = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(img, mask, None, bgm, fgm, 8, cv2.GC_INIT_WITH_MASK)
    m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    _, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    return np.where(lab == k, 255, 0).astype(np.uint8)


def face_crop(img, face, zoom=1.0):
    """Head-and-shoulders box framed like the reference card (38x25 cells = 0.73 aspect).
    Areas outside the photo are padded so the crop never fails."""
    cx, cy, f = face
    hw, top, bottom = 0.66 * f / zoom, 0.806 * f / zoom, 1.0 * f / zoom
    return [int(cx - hw), int(cy - top), int(cx + hw), int(cy + bottom)]


FONTS = ["consola.ttf", "Consolas.ttf", "Menlo.ttc", "DejaVuSansMono.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"]


def mono_font(size):
    """Consolas (what GitHub renders on Windows) first, then common monospace fonts."""
    for name in FONTS:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise SystemExit("No monospace font found. Install Consolas or DejaVu Sans Mono.")


def glyphs():
    font = mono_font(35)   # 16px * 109% size-adjust, at 2x
    G = []
    for ch in CHARS:
        im = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(im).text((0, 3), ch, font=font, fill=255)
        G.append(np.asarray(im, np.float32) / 255)
    return np.stack(G)


def to_ascii(img, mask, crop, invert, edge_w, blur_s, mean_w, tone_lo, tone_span, gamma):
    x0, y0, x1, y1 = crop
    W, H = COLS * CW, ROWS * CH
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    g = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(g)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    m = cv2.resize(mask[y0:y1, x0:x1], (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

    # dark ridges = facial feature lines (eyelids, brows, nostrils, lips, jaw)
    dog = cv2.GaussianBlur(g, (0, 0), 6) - cv2.GaussianBlur(g, (0, 0), 1.6)
    ridge = np.clip((dog - 0.025) / 0.06, 0, 1)
    outline = np.clip(cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)), 0, 1)

    if invert:   # dark mode: lit skin dense, dark features carved out
        tone = np.clip((g - tone_lo) / tone_span, 0, 1) ** gamma
        ink = np.clip(tone - ridge * edge_w, 0, 1)
    else:        # light mode: dark hair/beard dense, skin hollow, features drawn as lines
        tone = np.clip((tone_lo - g) / tone_span, 0, 1) ** gamma
        ink = np.clip(tone + ridge * edge_w, 0, 1)
    ink = np.clip(ink * (m > 0.5) + outline * 0.6, 0, 1)

    G = glyphs()
    dens = G.reshape(len(G), -1).mean(1)
    scale = dens.max()
    Gb = np.stack([cv2.GaussianBlur(x, (0, 0), blur_s) for x in G]) / scale   # densest glyph ~ 1
    T = cv2.GaussianBlur(ink, (0, 0), blur_s)

    lines = []
    for r in range(ROWS):
        row = ""
        for c in range(COLS):
            cell = np.s_[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW]
            if m[cell].mean() < 0.1:              # background is dropped entirely
                row += " "
                continue
            P = T[cell]
            d = ((Gb - P) ** 2).reshape(len(G), -1).sum(1)          # shape match
            d += mean_w * P.size * (dens / scale - P.mean()) ** 2   # tone match
            row += CHARS[int(np.argmin(d))]
        lines.append(row.rstrip())
    return lines


def preview(art, path):
    font = mono_font(16)
    w, h = int(COLS * 9.6) + 30, ROWS * 20 + 30
    im = Image.new("RGB", (w * 2, h))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, h], fill="#161b22")
    d.rectangle([w, 0, 2 * w, h], fill="#f6f8fa")
    for i, line in enumerate(art["dark"]):
        d.text((15, 15 + i * 20), line, font=font, fill="#c9d1d9")
    for i, line in enumerate(art["light"]):
        d.text((w + 15, 15 + i * 20), line, font=font, fill="#24292f")
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description="Photo -> the two ASCII portraits in assets/.")
    ap.add_argument("photo", help="a front-facing head-and-shoulders photo (any background)")
    ap.add_argument("--outdir", default=os.path.join(HERE, "..", "assets"))
    ap.add_argument("--preview", help="also save a PNG preview of both portraits")
    ap.add_argument("--zoom", type=float, default=1.0,
                    help="frame tighter (>1) or wider (<1) around the face; default 1.0")
    ap.add_argument("--face", type=float, nargs=3, metavar=("X", "Y", "SIZE"),
                    help="skip face detection: face centre and width in pixels")
    a = ap.parse_args()

    img = cv2.imread(a.photo)
    if img is None:
        raise SystemExit(f"cannot read {a.photo}")
    face = tuple(a.face) if a.face else find_face(img)
    mask = segment(img, face)

    # pad the photo so the crop box may run past its edges (padding = background)
    x0, y0, x1, y1 = face_crop(img, face, a.zoom)
    pad = max(0, -x0, -y0, x1 - img.shape[1], y1 - img.shape[0])
    if pad:
        img = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
        mask = cv2.copyMakeBorder(mask, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    crop = [x0 + pad, y0 + pad, x1 + pad, y1 + pad]
    art = {mode: to_ascii(img, mask, crop, **p) for mode, p in PARAMS.items()}

    os.makedirs(a.outdir, exist_ok=True)
    for mode, lines in art.items():
        with open(os.path.join(a.outdir, f"ascii_{mode}.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        print(f"--- {mode} ---\n" + "\n".join(lines))
    if a.preview:
        preview(art, a.preview)
        print("preview saved to", a.preview)


if __name__ == "__main__":
    main()
