#!/usr/bin/env python3
"""Long ASCII dragon flying left -> right, with looping wing/body animation."""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLS, ROWS = 156, 26
RAMP = " .:-=+*#%@"
N_FRAMES = 10
X_TAIL, X_HEAD = 4.0, 132.0
BODY_SPAN = X_HEAD - X_TAIL
PREVIEW = Path('/tmp/opencode/design/dragon_fly_preview.png')

SX, SY = 12, 24  # supersample per cell


def _poly(draw, pts, fill=255):
    draw.polygon([(int(x * SX), int(y * SY)) for x, y in pts], fill=fill)


def _line(draw, pts, width, fill=255):
    draw.line([(int(x * SX), int(y * SY)) for x, y in pts], fill=fill, width=max(1, int(width * SX)), joint='curve')


def _ellipse(draw, cx, cy, rx, ry, fill=255):
    draw.ellipse([(int((cx - rx) * SX), int((cy - ry) * SY)), (int((cx + rx) * SX), int((cy + ry) * SY))], fill=fill)


def _body_pt(t, ph):
    """Centre line from tail (t=0, x=4) to neck (t=1, x=132)."""
    x = X_TAIL + t * BODY_SPAN
    # long serpentine wave, tail sways more
    amp = 1.15 + 1.65 * math.sin(math.pi * min(1, t * 1.35))
    y = 14.6 - 2.4 * t + amp * math.sin(t * math.pi * 4.0 + ph + 0.5) + 1.0 * (1 - t) * math.sin(ph * 2 + t * 10)
    return x, y


def render_frame(k):
    ph = 2 * math.pi * k / N_FRAMES
    flap = math.sin(ph)              # -1..1
    img = Image.new('L', (COLS * SX, ROWS * SY), 0)
    d = ImageDraw.Draw(img)
    # ---------------- tail + body (tapered ribbon) ----------------
    ts = np.linspace(0, 1, 140)
    pts = [_body_pt(t, ph) for t in ts]
    def thick(t):
        # tail tip thin, swells through body, slimmer neck
        if t < 0.25:
            return 0.25 + 1.75 * (t / 0.25) ** 0.8
        if t < 0.88:
            return 2.0 + 0.75 * math.sin((t - 0.25) / 0.63 * math.pi)
        return 2.1 - 0.7 * ((t - 0.88) / 0.12)
    left, right = [], []
    for t, (x, y) in zip(ts, pts):
        x2, y2 = _body_pt(min(1, t + 0.01), ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = thick(t)
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    body = left + right[::-1]
    _poly(d, body, 165)
    # dorsal spines along top (dorsal = one side of centreline)
    for t in np.linspace(0.20, 0.87, 36):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(t + 0.01, ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        # choose upward normal
        if ny > 0: nx, ny = -nx, -ny
        w = thick(t)
        bx, by = x + nx * w, y + ny * w
        h = 1.0 + 0.9 * math.sin(t * 30 + ph * 1.0)
        _poly(d, [(bx - 0.9, by + 0.2), (bx + 0.1 + 1.0 * (t - 0.5), by - h), (bx + 0.9, by + 0.2)], 240)
    # belly bands (dark arcs)
    for t in np.linspace(0.26, 0.85, 18):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(t + 0.01, ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln
        if ny < 0: nx, ny = -nx, -ny
        w = thick(t)
        ox, oy = x + nx * w * .82, y + ny * w * .82
        _line(d, [(ox - 0.55 * nx, oy - 0.55 * ny), (x + nx * w * .2, y + ny * w * .2)], 0.45, 110)
    # scales: small dark dashes on upper body
    for i, t in enumerate(np.linspace(0.10, 0.84, 56)):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(t + 0.01, ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        if ny > 0: nx, ny = -nx, -ny
        off = 0.55 * math.sin(i * 2.3)
        sx, sy = x + nx * (thick(t) * 0.35 + 0.5) + dx / ln * off, y + ny * (thick(t) * 0.35 + 0.5) + dy / ln * off
        _line(d, [(sx, sy), (sx + 0.8 * dx / ln + 0.25 * nx, sy + 0.8 * dy / ln + 0.25 * ny)], 0.32, 90)
    # ---------------- near wing (bright, bat-like) ----------------
    sh = _body_pt(0.54, ph)
    wrist_y = sh[1] - 9.0 - 4.3 * flap
    wrist_x = sh[0] + 10
    _line(d, [(sh[0] - 1, sh[1] - 0.6), (sh[0] + 5.0, sh[1] - 6.5 - 1.2 * flap), (wrist_x, wrist_y)], 1.6, 255)
    # wing fingers + scalloped membrane
    fingers = [
        (wrist_x - 3, wrist_y + 10.5 - 1.2 * flap),
        (wrist_x - 8, wrist_y + 11.8 - 1.0 * flap),
        (wrist_x - 13, wrist_y + 9.2 - 0.7 * flap),
    ]
    # membrane between arm and fingers as several triangles with scalloped edges
    mem = [(sh[0] - 1, sh[1] - 0.6), (sh[0] + 5.0, sh[1] - 6.5 - 1.2 * flap), (wrist_x, wrist_y), fingers[0], fingers[1], fingers[2]]
    _poly(d, mem, 105)
    # scalloped cut-outs / veins
    for fi, (fx, fy) in enumerate(fingers):
        _line(d, [(wrist_x, wrist_y), (fx, fy)], 1.05, 255)
        _poly(d, [(wrist_x - 2.2, wrist_y + 1.0), (fx + 2.8, fy + 1.3), (fx, fy)], 60)
    # leading arm highlight + claw at wrist
    _line(d, [(wrist_x, wrist_y), (wrist_x + 2.2, wrist_y - 1.8)], 0.9, 255)
    _poly(d, [(wrist_x + 2.2, wrist_y - 1.8), (wrist_x + 3.4, wrist_y - 3.4), (wrist_x + 1.0, wrist_y - 2.6)], 255)
    # trailing edge arcs from fingers to body
    base = _body_pt(0.68, ph)
    _line(d, [(fingers[2][0], fingers[2][1]), (base[0] - 4, base[1] - 0.5), (sh[0] + 5, sh[1] - 0.8)], 0.9, 255)
    # ---------------- tucked legs / claws ----------------
    for leg_t, dy, s in [(0.72, 2.2, 1.0), (0.79, 2.4, .9)]:
        lp = _body_pt(leg_t, ph)
        lx, ly = lp[0], lp[1] + dy
        _line(d, [(lx, ly), (lx + 2.5 * s, ly + 3.2 * s)], 1.0, 240)
        for j in range(3):
            _line(d, [(lx + 2.5 * s, ly + 3.2 * s), (lx + (3.4 + j * 0.9) * s, ly + (4.7 - 0.1 * j) * s + (j - 1) * 0.5)], 0.65, 255)
    # ---------------- head (right side, looking right) ----------------
    hx, hy = _body_pt(1.0, ph)
    hx += 2
    bob = 0.35 * math.sin(ph + 0.7)
    hy += bob
    # neck join
    _ellipse(d, hx, hy, 4.0, 2.7, 180)
    # skull + upper jaw
    _poly(d, [(hx - 1.0, hy - 2.0), (hx + 3.5, hy - 3.4), (hx + 7.5, hy - 2.6), (hx + 11.5, hy - 1.5), (hx + 13.4, hy - 0.4), (hx + 11.8, hy + 0.3), (hx + 6.0, hy + 0.6), (hx + 1.5, hy + 1.0)], 255)
    # lower jaw slightly open
    _poly(d, [(hx + 1.8, hy + 1.3), (hx + 6.0, hy + 1.7), (hx + 10.7, hy + 2.3), (hx + 9.2, hy + 3.2), (hx + 5.2, hy + 3.3), (hx + 1.0, hy + 2.4)], 235)
    # teeth
    for tx in (hx + 7.6, hx + 9.2, hx + 10.6):
        _poly(d, [(tx, hy + 0.45), (tx + 0.55, hy + 1.05), (tx + 1.0, hy + 0.5)], 255)
        _poly(d, [(tx, hy + 2.3), (tx + 0.5, hy + 1.8), (tx + 0.95, hy + 2.35)], 255)
    # tongue forked
    if k in (2, 3, 4, 5, 6):
        tg = min(1.0, abs(flap))
        _line(d, [(hx + 9.5, hy + 2.0), (hx + 14.5 + 2.2 * tg, hy + 2.9), (hx + 16.0 + 2.2 * tg, hy + 2.2)], 0.75, 255)
        _line(d, [(hx + 14.5 + 2.2 * tg, hy + 2.9), (hx + 16.0 + 2.2 * tg, hy + 3.7)], 0.75, 255)
    # horns sweeping back-left
    _line(d, [(hx + 2.5, hy - 2.6), (hx - 1.0, hy - 5.2), (hx - 5.5, hy - 6.0)], 1.35, 255)
    _line(d, [(hx + 4.2, hy - 2.9), (hx + 1.2, hy - 5.8), (hx - 1.5, hy - 7.0)], 1.0, 235)
    # cheek frill / crest
    _poly(d, [(hx + 0.8, hy - 1.6), (hx - 3.8, hy - 2.7), (hx - 1.4, hy - 0.8), (hx - 4.4, hy + 0.1), (hx - 0.2, hy + 1.3)], 230)
    # eye: bright ring with dark slit
    _ellipse(d, hx + 4.6, hy - 1.2, 1.35, 0.86, 38)
    _ellipse(d, hx + 4.6, hy - 1.2, 0.85, 0.55, 255)
    if k % N_FRAMES == 5:
        _line(d, [(hx + 3.3, hy - 1.2), (hx + 5.9, hy - 1.2)], 0.9, 20)
    # nostril hint
    _ellipse(d, hx + 11.2, hy - 1.0, 0.45, 0.32, 50)
    # whiskers
    _line(d, [(hx + 9.6, hy + 0.1), (hx + 14.0, hy - 1.6), (hx + 16.5, hy - 0.8)], 0.5, 230)
    _line(d, [(hx + 8.4, hy + 2.9), (hx + 12.5, hy + 4.1), (hx + 14.6, hy + 3.2)], 0.45, 200)
    # ---------------- downsample into ASCII ----------------
    hi = np.asarray(img, dtype=np.float32) / 255.0
    arr = hi.reshape(ROWS, SY, COLS, SX).mean(axis=(1, 3))
    cov = (hi > 0.06).astype(np.float32).reshape(ROWS, SY, COLS, SX).mean(axis=(1, 3))
    # crisp edge layer from silhouette coverage (keeps the line art readable)
    from PIL import ImageFilter
    cov_img = Image.fromarray(np.uint8(np.clip(cov * 255, 0, 255)))
    blur = np.asarray(cov_img.filter(ImageFilter.GaussianBlur(1.3)), dtype=np.float32) / 255.0
    edge = np.clip((cov - blur) * 3.2 + (cov > 0.45) * np.clip(np.asarray(cov_img.filter(ImageFilter.FIND_EDGES), dtype=np.float32) / 255.0, 0, 1) * 0.5, 0, 1)
    val = np.clip(arr * 0.66 + edge * 0.55, 0, 1) ** 0.86
    # preserve crisp face landmarks at cell resolution
    er, ec = int(round(hy - 1.2)), int(round(hx + 4.6))
    if 0 <= er < ROWS and 0 <= ec < COLS:
        val[er, ec] = 0.0
    mr, mc0, mc1 = int(round(hy + 1.55)), int(round(hx + 6.6)), int(round(hx + 11.6))
    if 0 <= mr < ROWS:
        val[mr, max(0, mc0):min(COLS, mc1)] = 0.0
    out = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            v = val[r, c]
            idx = 0 if v < 0.05 else min(len(RAMP) - 1, max(1, int(v * (len(RAMP) - 1) + 0.5)))
            row.append(RAMP[idx])
        out.append(''.join(row).rstrip())
    return out


def build_frames():
    return [render_frame(k) for k in range(N_FRAMES)]


def render_preview(frames=None, path=PREVIEW):
    frames = frames or build_frames()
    cell_w, cell_h = 11, 20
    pad = 20
    sheet_w = max(len(r) for f in frames for r in f) * cell_w + pad * 2
    frame_h = len(frames[0]) * cell_h
    sheet = Image.new('RGB', (sheet_w, frame_h * len(frames) + pad * 2), '#0f1612')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('/tmp/opencode/fonts/JetBrainsMono[wght].ttf', 16)
    for fi, frame in enumerate(frames):
        for ri, row in enumerate(frame):
            draw.text((pad, pad + fi * frame_h + ri * cell_h), row, font=font, fill='#a8c59b')
    sheet.save(path)
    return path


if __name__ == '__main__':
    frames = build_frames()
    print('frames:', len(frames), 'cols:', max(len(r) for r in frames[0]), 'rows:', len(frames[0]))
    print('\n'.join(frames[0]))
    render_preview(frames)
    print('preview:', PREVIEW)
