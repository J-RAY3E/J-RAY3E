#!/usr/bin/env python3
"""Long ASCII Shenron-style dragon flying left -> right, looping body animation (no wings)."""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLS, ROWS = 232, 30
RAMP = " .:-=+*#%@"
N_FRAMES = 10
X_TAIL, X_HEAD = 40.0, 198.0
BODY_SPAN = X_HEAD - X_TAIL
PREVIEW = Path('/tmp/opencode/design/dragon_fly_preview.png')

SX, SY = 12, 24  # supersample per cell


def _poly(draw, pts, fill=255):
    draw.polygon([(int(x * SX), int(y * SY)) for x, y in pts], fill=fill)


def _line(draw, pts, width, fill=255):
    draw.line([(int(x * SX), int(y * SY)) for x, y in pts], fill=fill, width=max(1, int(width * SX)), joint='curve')


def _ribbon(draw, pts, width, fill=255):
    """Solid filled ribbon along a polyline (uniform thickness, no dotted lines)."""
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == len(pts) - 1:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        left.append((x + nx * width / 2, y + ny * width / 2))
        right.append((x - nx * width / 2, y - ny * width / 2))
    draw.polygon([(int(x * SX), int(y * SY)) for x, y in left + right[::-1]], fill=fill)


def _ellipse(draw, cx, cy, rx, ry, fill=255):
    draw.ellipse([(int((cx - rx) * SX), int((cy - ry) * SY)), (int((cx + rx) * SX), int((cy + ry) * SY))], fill=fill)


def _body_pt(t, ph):
    """Centre line from tail (t=0, x=4) to neck (t=1, x=132)."""
    x = X_TAIL + t * BODY_SPAN
    # long serpentine wave, tail sways more
    amp = 0.75 + 0.95 * math.sin(math.pi * min(1, t * 1.35))
    y = 15.2 - 2.2 * t + amp * math.sin(t * math.pi * 3.2 + ph + 0.5) + 0.75 * (1 - t) * math.sin(ph * 2 + t * 10)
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
        # extra-thick uniform body: short tail taper, then full torso, neck stays thick
        if t < 0.25:
            return 1.3 + 3.1 * (t / 0.25) ** 0.8
        if t < 0.88:
            return 4.4 + 0.95 * math.sin((t - 0.25) / 0.63 * math.pi)
        return 4.6 - 0.9 * ((t - 0.88) / 0.12)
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
    _poly(d, body, 188)
    # dorsal mane: flowing crest tufts swept back along the spine
    for idx, t in enumerate(np.linspace(0.05, 0.94, 32)):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(min(1, t + 0.01), ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        if ny > 0: nx, ny = -nx, -ny
        bx, by = x + nx * thick(t), y + ny * thick(t)
        grow = 0.45 + 0.85 * math.sin(math.pi * min(1, max(0, (t - 0.12) / 0.82)))
        h = (0.8 + 1.25 * grow) * (0.78 + 0.32 * math.sin(idx * 1.7 + ph * 2.0))
        sway = 0.5 * math.sin(ph * 2 + t * 9)
        _poly(d, [(bx - 1.8, by + 1.3), (bx - 2.6 + sway, by - h), (bx + 1.5, by + 1.1), (bx - 0.6, by - h * 0.4)], 192)
    # pale segmented belly strip along the underside (sparser ink, dense separators after)
    b_left, b_right = [], []
    for t in np.linspace(0.05, 0.96, 64):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(min(1, t + 0.01), ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln
        if ny < 0: nx, ny = -nx, -ny
        w = thick(t)
        cxp, cyp = x + nx * w * 0.48, y + ny * w * 0.48
        b_left.append((cxp - nx * w * 0.34, cyp - ny * w * 0.34))
        b_right.append((cxp + nx * w * 0.34, cyp + ny * w * 0.34))
    _poly(d, b_left + b_right[::-1], 95)
    # belly bands (dark arcs)
    for t in np.linspace(0.08, 0.88, 24):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(t + 0.01, ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln
        if ny < 0: nx, ny = -nx, -ny
        w = thick(t)
        ox, oy = x + nx * w * .82, y + ny * w * .82
        _line(d, [(ox - 0.55 * nx, oy - 0.55 * ny), (x + nx * w * .18, y + ny * w * .18)], 0.5, 205)
    # scales: small dark dashes on upper body
    for i, t in enumerate(np.linspace(0.10, 0.84, 34)):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(t + 0.01, ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        if ny > 0: nx, ny = -nx, -ny
        off = 0.55 * math.sin(i * 2.3)
        sx, sy = x + nx * (thick(t) * 0.35 + 0.5) + dx / ln * off, y + ny * (thick(t) * 0.35 + 0.5) + dy / ln * off
        _line(d, [(sx, sy), (sx + 0.8 * dx / ln + 0.25 * nx, sy + 0.8 * dy / ln + 0.25 * ny)], 0.3, 132)
    # --- tail detail: chevron scales over the tail, profiled underside finlets, arrow tip ---
    for i, t in enumerate(np.linspace(0.03, 0.30, 26)):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(min(1, t + 0.01), ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        ux, uy = dx / ln, dy / ln
        nx, ny = -dy / ln, dx / ln
        if ny > 0: nx, ny = -nx, -ny
        w = thick(t)
        for sgn in (-1, 1):
            ox, oy = x + nx * (-sgn) * w * 0.45, y + ny * (-sgn) * w * 0.45
            fill_v = int(125 + 45 * math.sin(i * 2.7 + sgn))
            _line(d, [(ox - ux * 0.55, oy - uy * 0.55), (ox + ux * 0.25 - nx * sgn * 0.3, oy + uy * 0.25 - ny * sgn * 0.3)], 0.38, fill_v)
    for t in np.linspace(0.06, 0.55, 16):
        x, y = _body_pt(t, ph)
        x2, y2 = _body_pt(min(1, t + 0.01), ph)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = dy / ln, -dx / ln
        if ny < 0: nx, ny = -nx, -ny
        w = thick(t)
        bx, by = x + nx * w * 0.95, y + ny * w * 0.95
        sway = 0.4 * math.sin(ph * 2 + t * 12)
        _poly(d, [(bx - 0.85, by - 0.35), (bx + 0.95, by - 0.2), (bx - 1.7 + sway, by + 1.15)], 205)
    ox, oy = _body_pt(0.02, ph)
    tpts = []
    for frac in np.linspace(0, 1, 22):
        tpts.append((ox - frac * 37.0, oy + math.sin(frac * 9.0 - ph * 2.0) * 1.7 * frac + frac * 2.6))
    for i in range(len(tpts) - 1):
        frac = i / (len(tpts) - 1)
        _line(d, [tpts[i], tpts[i + 1]], max(0.16, 1.05 * (1 - frac) + 0.22), 235)
    for fi, (tt, off, lng, droop) in enumerate([(0.05, -1.2, 30.0, -1.5), (0.10, 1.3, 26.0, 2.2), (0.16, -0.9, 21.0, -2.6), (0.22, 1.1, 16.0, 1.6)]):
        fx, fy = _body_pt(tt, ph)
        fy += off
        fpts = []
        for frac in np.linspace(0, 1, 16):
            fpts.append((fx - frac * lng, fy + math.sin(frac * 7.0 - ph * 2.0 + fi * 1.3) * 1.3 * frac + frac * droop))
        for i in range(len(fpts) - 1):
            frac = i / (len(fpts) - 1)
            _line(d, [fpts[i], fpts[i + 1]], max(0.14, 0.5 * (1 - frac) + 0.16), 215)
    # ---------------- Shenron legs with claws (no wings) ----------------
    def leg(t0, phase_off, scale, dim):
        bx, by = _body_pt(t0, ph)
        swing = 0.7 * math.sin(ph + phase_off)
        hip = (bx, by + thick(t0) * 0.35)
        knee = (bx - 0.9 * scale + swing * 0.3, hip[1] + 3.0 * scale)
        ankle = (knee[0] + 2.6 * scale + swing * 0.6, knee[1] + 2.0 * scale)
        _ribbon(d, [hip, knee], 2.0 * scale, dim)
        _ribbon(d, [knee, ankle], 1.5 * scale, dim)
        for j in range(3):
            _ribbon(d, [ankle, (ankle[0] + (2.6 - j * 0.45) * scale + swing * 0.2,
                                ankle[1] + (1.4 - j * 0.8) * scale)], 1.05 * scale, 255)
    leg(0.38, 0.0, 0.85, 198)
    leg(0.45, 0.7, 1.0, 245)
    leg(0.74, 1.9, 0.82, 198)
    leg(0.81, 2.6, 0.98, 248)
    # ---------------- Shenron head: big attached face, antlers, barbels, mane ----------------
    hx, hy = _body_pt(1.0, ph)
    hx += 2
    bob = 0.35 * math.sin(ph + 0.7)
    hy += bob
    sw1 = 0.8 * math.sin(ph * 1.5 + 0.4)
    sw2 = 0.7 * math.sin(ph * 1.5 + 1.8)
    # solid mane fan behind the skull (fully attached, no floating tufts)
    _poly(d, [(hx + 3.0, hy - 4.6), (hx - 6.0, hy - 5.4), (hx - 8.5, hy - 1.0), (hx - 7.0, hy + 3.5), (hx + 1.0, hy + 4.6), (hx + 4.0, hy + 1.0)], 170)
    for j, (tx0, ty0, tx1, ty1) in enumerate([(-4.5, -5.0, -10.5, -6.8), (-7.5, -3.2, -12.5, -3.4), (-8.0, -0.4, -12.8, 0.2), (-6.0, 2.4, -11.0, 3.8)]):
        sway = 0.6 * math.sin(ph * 2 + j * 1.4)
        _poly(d, [(hx + tx0, hy + ty0), (hx + tx1, hy + ty1 + sway), (hx + tx0 + 1.5, hy + ty0 + 1.6)], 190)
    # ear fin attached behind the jaw
    _poly(d, [(hx + 2.0, hy - 1.0), (hx - 5.0, hy - 3.0), (hx - 2.5, hy + 0.5), (hx - 5.5, hy + 2.6), (hx + 1.5, hy + 2.2)], 205)
    # neck join overlapping the body end
    _ellipse(d, hx, hy, 5.5, 4.2, 192)
    # skull + elongated snout (bigger face)
    _poly(d, [(hx - 2.5, hy - 2.6), (hx + 2.0, hy - 5.0), (hx + 8.0, hy - 3.8), (hx + 14.0, hy - 2.8), (hx + 20.0, hy - 2.0), (hx + 23.0, hy - 0.6), (hx + 19.5, hy + 0.9), (hx + 10.0, hy + 0.9), (hx + 3.0, hy + 1.2), (hx - 1.5, hy + 0.7)], 215)
    # lower jaw, open
    _poly(d, [(hx + 0.5, hy + 1.4), (hx + 7.0, hy + 1.9), (hx + 14.0, hy + 2.3), (hx + 19.8, hy + 3.0), (hx + 17.8, hy + 5.0), (hx + 9.0, hy + 5.2), (hx + 2.0, hy + 3.4)], 120)
    # fierce brow ridge + brow spike
    _poly(d, [(hx + 3.4, hy - 3.6), (hx + 9.6, hy - 2.4), (hx + 8.4, hy - 1.2), (hx + 3.8, hy - 1.9)], 150)
    _line(d, [(hx + 3.2, hy - 3.4), (hx + 6.5, hy - 2.8), (hx + 9.8, hy - 2.1)], 0.8, 60)
    _line(d, [(hx + 4.2, hy - 3.3), (hx + 1.6, hy - 5.8)], 1.1, 248)
    # eye: large dark socket, bright iris, slit pupil (carved wider at cell resolution)
    eye_cx, eye_cy = hx + 6.6, hy - 1.4
    _ellipse(d, eye_cx, eye_cy, 2.6, 1.4, 45)
    _ellipse(d, eye_cx + 0.15, eye_cy, 1.9, 1.0, 238)
    _ellipse(d, eye_cx + 0.7, eye_cy, 0.75, 0.6, 28)
    if k % N_FRAMES == 5:
        _line(d, [(eye_cx - 1.9, eye_cy), (eye_cx + 1.9, eye_cy)], 1.1, 18)
    # cheek scale shading
    _line(d, [(hx + 3.5, hy + 0.4), (hx + 6.5, hy + 1.1)], 0.65, 85)
    _line(d, [(hx + 4.2, hy + 1.6), (hx + 7.2, hy + 2.2)], 0.6, 85)
    # nostril + snout bridge
    _ellipse(d, hx + 19.6, hy - 1.0, 0.65, 0.42, 40)
    _line(d, [(hx + 10.0, hy - 3.0), (hx + 15.0, hy - 2.2), (hx + 20.5, hy - 1.2)], 0.7, 68)
    _line(d, [(hx + 11.0, hy - 2.0), (hx + 18.0, hy - 0.7)], 0.55, 85)
    _line(d, [(hx + 18.4, hy - 1.9), (hx + 20.9, hy - 1.1), (hx + 20.2, hy - 0.25)], 0.6, 70)
    _line(d, [(hx + 22.6, hy + 1.0), (hx + 15.0, hy + 1.9), (hx + 8.0, hy + 2.1), (hx + 3.5, hy + 1.8)], 0.8, 55)
    _line(d, [(hx + 3.0, hy + 3.2), (hx + 10.0, hy + 3.9), (hx + 17.5, hy + 3.4)], 0.6, 90)
    # teeth: wide-based upper teeth, big front fangs, lower fangs
    for tx, tl in [(hx + 10.0, 1.1), (hx + 12.6, 1.25), (hx + 15.2, 1.4)]:
        _poly(d, [(tx, hy + 0.55), (tx + tl * 0.55, hy + 0.55 + tl), (tx + tl + 0.3, hy + 0.6)], 255)
    _poly(d, [(hx + 18.2, hy + 0.5), (hx + 19.1, hy + 2.9), (hx + 20.0, hy + 0.6)], 255)
    for tx in (hx + 13.8, hx + 16.6):
        _poly(d, [(tx, hy + 2.35), (tx + 0.55, hy + 1.7), (tx + 1.05, hy + 2.4)], 255)
    # forked tongue (frames 3-6), thick and attached at the mouth
    mouth_x0, mouth_x1, mouth_y = hx + 9.0, hx + 19.5, hy + 2.0
    if k in (3, 4, 5, 6):
        tg = 0.6 + 0.6 * abs(flap)
        _line(d, [(hx + 17.2, hy + 2.6), (hx + 21.5 + tg, hy + 3.8), (hx + 23.2 + tg, hy + 3.1)], 0.9, 255)
        _line(d, [(hx + 21.5 + tg, hy + 3.8), (hx + 23.2 + tg, hy + 4.7)], 0.9, 255)
    # upward branching antlers like the reference, bases buried in the skull
    _ribbon(d, [(hx + 4.5, hy - 3.4), (hx + 2.2, hy - 7.4), (hx - 1.2, hy - 11.2)], 2.0, 252)
    _ribbon(d, [(hx + 3.1, hy - 6.6), (hx + 0.1, hy - 9.6)], 1.25, 248)
    _ribbon(d, [(hx + 1.6, hy - 9.0), (hx - 2.6, hy - 11.4)], 1.15, 240)
    _ribbon(d, [(hx + 3.4, hy - 7.2), (hx + 6.2, hy - 10.2)], 1.15, 240)
    _ribbon(d, [(hx + 7.2, hy - 3.7), (hx + 5.2, hy - 7.8), (hx + 3.0, hy - 11.2)], 1.6, 240)
    _ribbon(d, [(hx + 5.6, hy - 7.0), (hx + 3.4, hy - 10.0)], 1.05, 232)
    _ribbon(d, [(hx + 6.6, hy - 6.2), (hx + 9.0, hy - 8.8)], 1.0, 232)
    # thick flowing barbels (filled ribbons), rooted inside the snout and chin
    _ribbon(d, [(hx + 17.5, hy - 1.2), (hx + 11.0, hy - 6.0 + sw1), (hx + 1.0, hy - 10.4 + sw2), (hx - 9.0, hy - 11.8 + sw1), (hx - 18.0, hy - 12.2 + sw2)], 0.65, 245)
    _ribbon(d, [(hx + 15.5, hy + 0.2), (hx + 8.0, hy - 4.5 + sw2), (hx - 2.0, hy - 8.6 + sw1), (hx - 12.0, hy - 11.0 + sw2), (hx - 19.0, hy - 11.2 + sw1)], 0.55, 232)
    _ribbon(d, [(hx + 16.5, hy + 2.2), (hx + 7.0, hy + 4.6 + sw2), (hx - 3.0, hy + 4.4 + sw1), (hx - 11.0, hy + 5.8 + sw2), (hx - 17.0, hy + 6.8 + sw1)], 0.6, 225)
    # prominent beard: solid jagged fan under the chin + long thick strands streaming back
    _poly(d, [(hx + 9.0, hy + 3.8), (hx + 2.0, hy + 7.6 + sw2), (hx - 7.0, hy + 8.6 + sw1), (hx - 3.0, hy + 4.8), (hx + 3.0, hy + 4.0)], 195)
    _ribbon(d, [(hx + 7.5, hy + 4.2), (hx - 1.0, hy + 8.2 + sw2), (hx - 10.0, hy + 8.8 + sw1), (hx - 15.0, hy + 8.2 + sw2)], 1.25, 228)
    _ribbon(d, [(hx + 11.0, hy + 4.0), (hx + 4.0, hy + 8.6 + sw1), (hx - 5.0, hy + 9.8 + sw2), (hx - 12.0, hy + 9.4 + sw1)], 1.1, 215)
    _ribbon(d, [(hx + 4.5, hy + 4.4), (hx - 2.0, hy + 9.4 + sw1), (hx - 11.0, hy + 10.2 + sw2)], 1.0, 205)
    _ribbon(d, [(hx + 13.0, hy + 3.6), (hx + 7.0, hy + 7.6 + sw2), (hx - 1.0, hy + 9.0 + sw1)], 0.9, 235)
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
    er, ec = int(round(eye_cy)), int(round(eye_cx))
    if 1 <= er < ROWS - 1 and 1 <= ec < COLS - 3:
        if k % N_FRAMES == 5:
            val[er, ec - 1:ec + 3] = 0.85
            val[er + 1, ec - 1:ec + 3] = 0.45
        else:
            val[er - 1, ec + 1:ec + 5] = 0.0
            val[er, ec:ec + 3] = 0.0
            val[er, ec + 3] = 0.9
            val[er + 1, ec - 1:ec + 2] = 0.0
    nr, nc = int(round(hy - 1.0)), int(round(hx + 19.6))
    if 0 <= nr < ROWS and 0 <= nc < COLS:
        val[nr, nc] = 0.0
    mr, mc0, mc1 = int(round(mouth_y)), int(round(mouth_x0)), int(round(mouth_x1))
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
