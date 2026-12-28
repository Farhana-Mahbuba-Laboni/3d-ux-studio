"""Compositor for 3D UX Shorts (1080x1920, 30 fps, 48 kHz).

Signature Visual Aesthetic: 1997 Satoshi Kon / Perfect Blue Cel-Anime Film Look
  1. Lanczos upscales cool-laptop 810x1440 JPEGs -> crisp 1080x1920
  2. Authentic 1997 35mm Optical Pass (`visual_style: "perfect_blue"`, default):
     - Subtle 1px RGB chromatic aberration (vintage animation rostrum lens fringe)
     - Film shoulder highlight rolloff + deep midnight cobalt-teal shadow lift
     - Dynamic Red-vs-Blue dichotomy: subtle crimson window neon spill during Boss
       danger/problem windows, cooling to calm midnight indigo/teal on Nina's fix
     - Restrained red-amber optical halation strictly on genuine lights (lum > 0.78)
     - 8% vintage optical softness + soft 35mm vignette + animated per-frame 35mm grain
  3. Locked Retro-Tech Lightboard Overlay System (`Futura Condensed ExtraBold` + `Menlo Bold`):
     - Frame-0 Hook: Solid crimson [UX CASE FILE] stamp + Futura Condensed ExtraBold hook
     - Card-Only "Jhir Jhir" CRT TV Static Snap: 3-frame (0.10s) blue-violet CRT snow
       strictly inside the top floating card rectangle above Nina's head (Nina stays 100% sharp!)
     - Stroke-by-stroke animated chunky glowing Lightboard sketches (8 boxes -> 12px crimson X
       -> gold arrow -> 3 boxes + glowing gold loop around [ MAIN PICK ]) with subtle 5fps
       hand-drawn cel line-boil so sketches feel alive on film
  4. Sharp-corner Criterion Subtitle Pill (warm ivory #F4F1E8 on deep midnight ink)
  5. Shared 35mm grain applied AFTER overlays so text & sketches live inside the film stock
  6. Outputs final H.264/AAC MP4 + 1 stitched 6-panel QA contact sheet JPEG.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30

# 1997 Perfect Blue / Retro-Tech Lightboard Palette
IVORY = (246, 248, 255, 255)
IVORY_WARM = (244, 241, 232, 255)
IVORY_DIM = (180, 196, 218, 238)
CRIMSON = (226, 44, 72, 255)
CRIMSON_STROKE = (248, 56, 84)
GOLD = (255, 222, 112, 255)
GOLD_STROKE = (255, 212, 82)
WHITE_STROKE = (238, 245, 255)
DIM_BOX_STROKE = (178, 202, 226)
INK_BG = (10, 12, 18, 222)
INK_BORDER = (244, 241, 232, 46)

# Card ROI (strictly above Nina's hair; clears YT Shorts / IG Reels top UI!)
CARD_X1, CARD_Y1, CARD_X2, CARD_Y2 = 76, 154, 1004, 762
ROI_X1, ROI_Y1, ROI_X2, ROI_Y2 = 44, 130, 1036, 796
ROI_W, ROI_H = ROI_X2 - ROI_X1, ROI_Y2 - ROI_Y1


def load_font(size, weight="bold"):
    idx = {"heavy": 8, "bold": 0, "demi": 2, "medium": 5, "regular": 7}.get(weight, 0)
    for path, fi in (
        ("/System/Library/Fonts/Avenir Next.ttc", idx),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 0 if weight in ("regular", "medium") else 1),
        ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 0),
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=fi)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size, index=0)
                except Exception:
                    pass
    return ImageFont.load_default()


def load_mono(size, bold=True):
    for path, fi in (
        ("/System/Library/Fonts/Menlo.ttc", 1 if bold else 0),
        ("/System/Library/Fonts/Courier.ttc", 1 if bold else 0),
        ("/System/Library/Fonts/Monaco.ttf", 0),
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=fi)
            except Exception:
                pass
    return load_font(size, "bold" if bold else "medium")


def load_poster_display(size):
    """Futura Condensed ExtraBold (matching 1997 Satoshi Kon poster DNA with phone-bold weight)."""
    for path, fi in (
        ("/System/Library/Fonts/Futura.ttc", 4),
        ("/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf", 0),
        ("/System/Library/Fonts/Avenir Next Condensed.ttc", 8),
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=fi)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size, index=0)
                except Exception:
                    pass
    return load_font(size, "heavy")


FONT_POSTER_HOOK = load_poster_display(86)
FONT_POSTER_H = load_poster_display(84)
FONT_POSTER_H_SINGLE = load_poster_display(90)
FONT_POSTER_LBL = load_poster_display(44)
FONT_TAG = load_mono(27, True)
FONT_SM = load_mono(24, True)
FONT_SUB = load_font(42, "bold")

# Precompute spatial grids once for fast per-frame 35mm optical pass
_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
_NX, _NY = _XX / W, _YY / H
_NEON_FIELD = np.exp(-(((_NX - 0.14) / 0.34) ** 2 + ((_NY - 0.22) / 0.28) ** 2))[:, :, None]
_CALM_FIELD = np.exp(-(((_NX - 0.50) / 0.45) ** 2 + ((_NY - 0.20) / 0.32) ** 2))[:, :, None]
_VIG_FIELD = (1.0 - 0.34 * np.clip(((_NX - 0.5) * 1.35) ** 2 + ((_NY - 0.46) * 1.15) ** 2, 0.0, 1.0))[:, :, None]

# Subtle dark blue-black top vignette behind Lightboard so glowing strokes & white text pop cleanly
_TOP_DARK_VIG = Image.new("RGBA", (W, H), (0, 0, 0, 0))
_td = ImageDraw.Draw(_TOP_DARK_VIG)
for _y in range(0, 880):
    _t = max(0.0, 1.0 - max(0, _y - 520) / 360.0)
    _a = int(112 * (_t ** 1.35))
    _td.line([(0, _y), (W, _y)], fill=(6, 10, 20, _a))


def apply_perfect_blue_optical_pass(im_rgb, crimson_weight=0.0):
    """Apply 1997 Satoshi Kon / Perfect Blue optical color & lens pass (no grain yet)."""
    arr = np.asarray(im_rgb, dtype=np.float32) / 255.0

    # 1. Subtle 1px RGB chromatic aberration (vintage animation camera lens dispersion)
    ca = np.empty_like(arr)
    ca[:, :, 0] = np.roll(arr[:, :, 0], 1, axis=1)
    ca[:, :, 1] = arr[:, :, 1]
    ca[:, :, 2] = np.roll(arr[:, :, 2], -1, axis=1)
    arr = arr * 0.35 + ca * 0.65

    # 2. Slight 90s film desaturation + creamy highlight rolloff
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    graded = np.power(np.clip(arr * 0.89 + lum[:, :, None] * 0.11, 0.0, 1.0), 1.10)

    # 3. Midnight cobalt-teal shadow floor
    lum2 = 0.299 * graded[:, :, 0] + 0.587 * graded[:, :, 1] + 0.114 * graded[:, :, 2]
    sh_w = np.clip(1.0 - lum2 * 1.85, 0.0, 1.0)[:, :, None]
    graded = graded * np.array([0.97, 0.96, 1.02], dtype=np.float32) + sh_w * np.array([0.018, 0.042, 0.095], dtype=np.float32)

    # 4. Dynamic Red-vs-Blue dichotomy: crimson window neon spill during Boss danger vs calm teal on fix
    cw = float(max(0.0, min(1.0, crimson_weight)))
    if cw > 0.01:
        graded = np.clip(graded + _NEON_FIELD * sh_w * np.array([0.44, 0.03, 0.14], dtype=np.float32) * cw, 0.0, 1.0)
    if cw < 0.99:
        graded = np.clip(graded + _CALM_FIELD * sh_w * np.array([0.02, 0.10, 0.18], dtype=np.float32) * (1.0 - cw), 0.0, 1.0)

    # 5. Restrained red-amber halation strictly on genuine glowing lights (lum > 0.78)
    hi_mask = np.clip((lum - 0.78) / 0.22, 0.0, 1.0)
    hi_small = Image.fromarray((np.clip(arr * hi_mask[:, :, None], 0, 1) * 255).astype(np.uint8)).resize((W // 2, H // 2), Image.Resampling.BILINEAR)
    bloom_s = hi_small.filter(ImageFilter.GaussianBlur(radius=9)).resize((W, H), Image.Resampling.BILINEAR)
    bloom = np.asarray(bloom_s, dtype=np.float32) / 255.0
    hal_tint = np.array([1.20 * cw + 1.05 * (1 - cw), 0.42 * cw + 0.78 * (1 - cw), 0.52 * cw + 0.62 * (1 - cw)], dtype=np.float32)
    graded = np.clip(graded + bloom * hal_tint * 0.23, 0.0, 1.0)

    # 6. Soft 90s optical bloom (8%) + soft 35mm vignette
    soft = np.asarray(Image.fromarray((graded * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    graded = np.clip((graded * 0.92 + soft * 0.08) * _VIG_FIELD, 0.0, 1.0)

    return Image.fromarray((graded * 255).astype(np.uint8))


def add_animated_film_grain(im_rgb, frame_idx, sigma=0.017):
    """Per-frame organic 35mm cel film grain (applied AFTER overlays so graphics live on film)."""
    arr = np.asarray(im_rgb, dtype=np.float32) / 255.0
    rng = np.random.default_rng(1997 + frame_idx * 31)
    grain = rng.normal(0.0, sigma, (H // 2, W // 2, 1)).astype(np.float32)
    grain_full = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    return Image.fromarray((np.clip(arr + grain_full, 0.0, 1.0) * 255).astype(np.uint8))


def wrap_lines(text, max_chars=22, max_lines=2):
    words = text.split()
    lines, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > max_chars:
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(" ".join(cur))
    return lines[:max_lines]


# ---------------------------------------------------------------------------
# Fast ROI Lightboard Drawing Helpers (drawn on 992x666 ROI, then composited)
# ---------------------------------------------------------------------------
def _jitter_pts(p0, p1, steps=12, amp=2.2, seed=0):
    rng = random.Random(seed)
    pts = []
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    for i in range(steps + 1):
        t = i / steps
        env = math.sin(t * math.pi)
        wob = (rng.uniform(-1, 1) * 0.65 + math.sin(t * math.pi * 2.3 + seed) * 0.35) * amp * env
        pts.append((p0[0] + dx * t + nx * wob, p0[1] + dy * t + ny * wob))
    return pts


def _partial_polyline(pts, prog):
    """Trim a polyline smoothly to progress prog in [0, 1] for stroke-by-stroke animation."""
    if prog <= 0.0 or len(pts) < 2:
        return []
    if prog >= 0.999:
        return pts
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = sum(segs)
    if total <= 1e-6:
        return pts[:2]
    target = total * prog
    out = [pts[0]]
    acc = 0.0
    for i, sl in enumerate(segs):
        if acc + sl >= target:
            r = (target - acc) / max(sl, 1e-6)
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r
            out.append((x, y))
            break
        out.append(pts[i + 1])
        acc += sl
    return out if len(out) >= 2 else []


def _draw_glow_polyline(roi, pts, color, width=8, glow_r=9, glow_alpha=155, prog=1.0):
    pts_sub = _partial_polyline(pts, prog)
    if len(pts_sub) < 2:
        return
    # Shift full-frame coords into ROI space
    rpts = [(x - ROI_X1, y - ROI_Y1) for x, y in pts_sub]
    gl = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).line(rpts, fill=(color[0], color[1], color[2], glow_alpha), width=int(width * 1.85), joint="curve")
    roi.alpha_composite(gl.filter(ImageFilter.GaussianBlur(glow_r)))

    core = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core)
    cd.line(rpts, fill=(color[0], color[1], color[2], 255), width=width, joint="curve")
    hot = (min(255, color[0] + 65), min(255, color[1] + 65), min(255, color[2] + 65), 240)
    cd.line(rpts, fill=hot, width=max(2, int(width * 0.42)), joint="curve")
    roi.alpha_composite(core)


def _draw_sketch_box(roi, x, y, w, h, color, width=8, alpha_scale=1.0, seed=1, prog=1.0):
    if prog <= 0.0:
        return
    # Continuous perimeter path + 2 interior wireframe lines
    edges = [
        _jitter_pts((x, y), (x + w, y), steps=10, amp=2.1, seed=seed * 17 + 0),
        _jitter_pts((x + w, y), (x + w, y + h), steps=8, amp=2.1, seed=seed * 17 + 1),
        _jitter_pts((x + w, y + h), (x, y + h), steps=10, amp=2.1, seed=seed * 17 + 2),
        _jitter_pts((x, y + h), (x, y), steps=8, amp=2.1, seed=seed * 17 + 3),
    ]
    perim = edges[0] + edges[1][1:] + edges[2][1:] + edges[3][1:]
    l1 = _jitter_pts((x + w * 0.16, y + h * 0.36), (x + w * 0.62, y + h * 0.36), steps=6, amp=1.1, seed=seed * 31 + 1)
    l2 = _jitter_pts((x + w * 0.16, y + h * 0.65), (x + w * 0.80, y + h * 0.65), steps=6, amp=1.1, seed=seed * 31 + 2)

    layer = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    p_perim = min(1.0, prog / 0.72)
    _draw_glow_polyline(layer, perim, color, width=width, glow_r=8, glow_alpha=int(130 * alpha_scale), prog=p_perim)
    if prog > 0.70:
        p_l1 = min(1.0, (prog - 0.70) / 0.16)
        _draw_glow_polyline(layer, l1, color, width=max(4, width - 3), glow_r=5, glow_alpha=int(95 * alpha_scale), prog=p_l1)
    if prog > 0.84:
        p_l2 = min(1.0, (prog - 0.84) / 0.16)
        _draw_glow_polyline(layer, l2, color, width=max(4, width - 3), glow_r=5, glow_alpha=int(80 * alpha_scale), prog=p_l2)

    if alpha_scale < 0.99:
        r, g, b, a = layer.split()
        layer = Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * alpha_scale))))
    roi.alpha_composite(layer)


def _tracked_width(text, font, tracking=0):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    if not text:
        return 0
    return sum(d.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)


def _draw_tracked_text(roi, pos, text, font, fill, tracking=0, glow_color=None, glow_r=7, shadow=True):
    rx, ry = pos[0] - ROI_X1, pos[1] - ROI_Y1

    def _paint(draw_obj, ox, oy, col):
        cx = ox
        for ch in text:
            draw_obj.text((cx, oy), ch, font=font, fill=col)
            cx += draw_obj.textlength(ch, font=font) + tracking
        return cx - tracking

    if shadow:
        sh = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
        _paint(ImageDraw.Draw(sh), rx + 3, ry + 4, (4, 7, 14, 215))
        roi.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    if glow_color:
        gl = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
        _paint(ImageDraw.Draw(gl), rx, ry, glow_color)
        roi.alpha_composite(gl.filter(ImageFilter.GaussianBlur(glow_r)))
    tx = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    end_rx = _paint(ImageDraw.Draw(tx), rx, ry, fill)
    roi.alpha_composite(tx)
    return end_rx + ROI_X1


def _draw_crimson_stamp(roi, x0, y_k, badge_txt, law_txt=None):
    rx, ry = x0 - ROI_X1, y_k - ROI_Y1
    ov = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    b_bb = od.textbbox((0, 0), badge_txt, font=FONT_TAG)
    bw = (b_bb[2] - b_bb[0]) + 30
    bh = 44
    od.rectangle([rx, ry, rx + bw, ry + bh], fill=CRIMSON)
    if law_txt:
        l_bb = od.textbbox((0, 0), law_txt, font=FONT_TAG)
        lw = (l_bb[2] - l_bb[0]) + 40
        od.rectangle([rx + bw, ry, rx + bw + lw, ry + bh], fill=(9, 14, 26, 224))
        od.rectangle([rx + bw, ry, rx + bw + lw, ry + bh], outline=(240, 246, 255, 88), width=2)
    roi.alpha_composite(ov)
    _draw_tracked_text(roi, (x0 + 15, y_k + 6), badge_txt, FONT_TAG, (255, 255, 255, 255), shadow=False)
    if law_txt:
        _draw_tracked_text(roi, (x0 + bw + 18, y_k + 6), law_txt, FONT_TAG, (244, 249, 255, 255), glow_color=(150, 215, 255, 95), glow_r=5, shadow=False)


def build_card_static_overlay(im_base_rgb, frame_idx, badge_txt="UX CASE FILE", status_txt="//  SIGNAL LOCK...", intensity=1.0):
    """Card-Only 90s 'Jhir Jhir' CRT TV Static Flash — strictly inside top card rectangle above Nina!"""
    cx1, cy1, cx2, cy2 = CARD_X1, CARD_Y1, CARD_X2, CARD_Y2
    cw_box, ch_box = cx2 - cx1, cy2 - cy1

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Soft outer CRT glow around the card edges
    glow_roi = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    ImageDraw.Draw(glow_roi).rectangle(
        [cx1 - ROI_X1 - 4, cy1 - ROI_Y1 - 4, cx2 - ROI_X1 + 4, cy2 - ROI_Y1 + 4],
        fill=(130, 175, 255, int(75 * intensity)),
    )
    ov.alpha_composite(glow_roi.filter(ImageFilter.GaussianBlur(16)), dest=(ROI_X1, ROI_Y1))

    # Coarse 3x3 animated CRT snow (blue-violet 90s BPL TV tint)
    rng = np.random.default_rng(1997 + frame_idx * 97)
    snow_small = rng.uniform(15.0, 245.0, size=(ch_box // 3, cw_box // 3)).astype(np.float32)
    snow = np.asarray(Image.fromarray(snow_small.astype(np.uint8)).resize((cw_box, ch_box), Image.Resampling.NEAREST), dtype=np.float32)
    snow_rgb = np.stack([snow * 0.84, snow * 0.92, np.clip(snow * 1.15, 0, 255)], axis=-1)

    bg_crop = np.asarray(im_base_rgb.crop((cx1, cy1, cx2, cy2)), dtype=np.float32)
    card_arr = snow_rgb * (0.82 * intensity) + bg_crop * (1.0 - 0.82 * intensity)
    card_arr[::4, :, :] *= 0.68

    # Moving horizontal CRT tracking bars (jump every frame!)
    bar1 = (120 + (frame_idx * 137) % 340)
    bar2 = (bar1 + 195) % (ch_box - 24)
    card_arr[bar1:bar1 + 20, :, :] = np.clip(card_arr[bar1:bar1 + 20, :, :] * 0.55 + 155, 0, 255)
    card_arr[bar2:bar2 + 10, :, :] = np.clip(card_arr[bar2:bar2 + 10, :, :] * 0.60 + 125, 0, 255)

    card_rgb = np.empty_like(card_arr)
    card_rgb[:, :, 0] = np.roll(card_arr[:, :, 0], -4, axis=1)
    card_rgb[:, :, 1] = card_arr[:, :, 1]
    card_rgb[:, :, 2] = np.roll(card_arr[:, :, 2], 4, axis=1)

    card_rgba = Image.fromarray(np.clip(card_rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    card_rgba.putalpha(int(228 * intensity))
    ov.paste(card_rgba, (cx1, cy1))

    # Crisp 90s monitor outline + crimson stamp flashing inside static card
    roi = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(roi)
    rd.rectangle([cx1 - ROI_X1, cy1 - ROI_Y1, cx2 - ROI_X1, cy2 - ROI_Y1], outline=(195, 224, 255, int(210 * intensity)), width=3)
    if intensity > 0.55:
        _draw_crimson_stamp(roi, cx1 + 20, cy1 + 16, badge_txt, status_txt)
    ov.alpha_composite(roi, dest=(ROI_X1, ROI_Y1))
    return ov


def build_hook_title(hook_cfg, alpha=1.0):
    """Frame-0 Opening Hook: Option A Crimson [UX CASE FILE] stamp + Futura Condensed ExtraBold."""
    text = hook_cfg["text"]
    kicker = hook_cfg.get("kicker", "UX CASE FILE").upper()
    law = hook_cfg.get("law")  # intentionally omitted on Frame 0 so the UX law stays a reveal!
    y_k = int(hook_cfg.get("y", 176))
    lines = [ln.upper() for ln in (hook_cfg.get("lines") or wrap_lines(text, max_chars=18, max_lines=2))]

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.alpha_composite(_TOP_DARK_VIG)

    roi = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    x0 = 96
    _draw_crimson_stamp(roi, x0, y_k, kicker, f"//  {law.upper()}" if law else None)

    cy = y_k + 62
    for ln in lines:
        _draw_tracked_text(roi, (x0, cy), ln, FONT_POSTER_HOOK, IVORY, tracking=2, glow_color=(180, 215, 255, 90), glow_r=7)
        cy += 90

    ov.alpha_composite(roi, dest=(ROI_X1, ROI_Y1))
    if alpha < 0.999:
        ov.putalpha(ov.split()[3].point(lambda v: int(v * alpha)))
    return ov


def build_lightboard_roi(card, dt, boil_seed):
    """Render the glowing Futura Condensed ExtraBold + Menlo Bold Lightboard inside ROI."""
    roi = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
    x0, y_k = 96, 166
    badge = card.get("badge", "UX CASE FILE").upper()
    law = card.get("law", "HICK'S LAW").upper()
    mode = card.get("mode", "grid_before")

    # Header + Headline fade/snap in right as static clears (dt >= 0.08s)
    head_p = max(0.0, min(1.0, (dt - 0.08) / 0.12))
    if head_p <= 0.0:
        return roi

    _draw_crimson_stamp(roi, x0, y_k, badge, f"//  {law}")

    if mode == "grid_before":
        title_lines = [ln.upper() for ln in (card.get("title_lines") or wrap_lines(card.get("title", ""), 20, 2))]
        cy = 226
        last_line = ""
        last_end_x = x0
        for ln in title_lines:
            last_line = ln
            last_end_x = _draw_tracked_text(roi, (x0, cy), ln, FONT_POSTER_H, IVORY, tracking=2, glow_color=(180, 215, 255, 95), glow_r=8)
            cy += 88

        # Animated crimson underline under key word (e.g. "FREEZE.")
        u_word = (card.get("underline_word") or "").upper()
        u_prog = max(0.0, min(1.0, (dt - 0.78) / 0.22))
        if u_word and u_word in last_line and u_prog > 0.0:
            prefix = last_line[:last_line.index(u_word)]
            ux0 = x0 + _tracked_width(prefix, FONT_POSTER_H, tracking=2) - 2
            ux1 = ux0 + _tracked_width(u_word, FONT_POSTER_H, tracking=2) + 6
            uy = cy - 88 + 94
            u_pts = _jitter_pts((ux0, uy), (ux1, uy - 4), steps=14, amp=2.8, seed=9 + boil_seed * 3)
            _draw_glow_polyline(roi, u_pts, CRIMSON_STROKE, width=10, glow_r=10, glow_alpha=185, prog=u_prog)

        # Animated stroke-by-stroke 8-box (or N-box) wireframe grid
        n_boxes = int(card.get("box_count", 8))
        cols = 4 if n_boxes >= 6 else max(2, n_boxes)
        rows = math.ceil(n_boxes / cols)
        bx0, by0 = 96, 444
        gx, gy = 26, 22
        cw = int((888 - gx * (cols - 1)) / cols)
        ch = 102 if rows == 2 else 148
        idx = 0
        for r in range(rows):
            for c in range(cols):
                if idx >= n_boxes:
                    break
                box_start = 0.20 + idx * 0.068
                box_prog = max(0.0, min(1.0, (dt - box_start) / 0.16))
                if box_prog > 0.0:
                    _draw_sketch_box(
                        roi,
                        bx0 + c * (cw + gx),
                        by0 + r * (ch + gy),
                        cw, ch,
                        color=WHITE_STROKE,
                        width=8,
                        alpha_scale=1.0,
                        seed=10 + idx + boil_seed * 19,
                        prog=box_prog,
                    )
                idx += 1

        # Bottom count + crimson-bordered mono tag appear right as boxes finish
        if dt >= 0.68:
            lbl_a = min(1.0, (dt - 0.68) / 0.14)
            lbl_roi = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
            y_lbl = 700
            cnt_txt = card.get("count_label", f"{n_boxes:02d} PLANS").upper()
            end_cnt = _draw_tracked_text(lbl_roi, (x0, y_lbl), cnt_txt, FONT_POSTER_LBL, IVORY, tracking=2, glow_color=(180, 215, 255, 90), glow_r=6)
            tag_txt = card.get("tag_label", "DECISION PARALYSIS").upper()
            if tag_txt:
                od = ImageDraw.Draw(lbl_roi)
                tbb = od.textbbox((0, 0), tag_txt, font=FONT_SM)
                tx = int(end_cnt + 22)
                ty = y_lbl + 6
                tw = (tbb[2] - tbb[0]) + 26
                od.rectangle([tx - ROI_X1, ty - ROI_Y1, tx - ROI_X1 + tw, ty - ROI_Y1 + 38], fill=(40, 12, 22, 224))
                od.rectangle([tx - ROI_X1, ty - ROI_Y1, tx - ROI_X1 + tw, ty - ROI_Y1 + 38], outline=(255, 94, 118, 215), width=2)
                _draw_tracked_text(lbl_roi, (tx + 13, ty + 5), tag_txt, FONT_SM, (255, 206, 214, 255), shadow=False)
            if lbl_a < 0.99:
                lbl_roi.putalpha(lbl_roi.split()[3].point(lambda v: int(v * lbl_a)))
            roi.alpha_composite(lbl_roi)

    else:
        # Beat 2 ("grid_before_to_after"): dimmed N boxes -> 12px crimson X -> gold arrow -> M boxes + gold circle!
        title_lines = [ln.upper() for ln in (card.get("title_lines") or wrap_lines(card.get("title", ""), 20, 2))]
        cy = 236
        last_line = ""
        for ln in title_lines:
            last_line = ln
            _draw_tracked_text(roi, (x0, cy), ln, FONT_POSTER_H_SINGLE, IVORY, tracking=2, glow_color=(180, 215, 255, 95), glow_r=8)
            cy += 92

        # Gold underline under key word (e.g. "3.")
        u_word = (card.get("underline_word") or "").upper()
        u_prog = max(0.0, min(1.0, (dt - 0.62) / 0.18))
        if u_word and u_word in last_line and u_prog > 0.0:
            prefix = last_line[:last_line.index(u_word)]
            ux0 = x0 + _tracked_width(prefix, FONT_POSTER_H_SINGLE, tracking=2) - 4
            ux1 = ux0 + _tracked_width(u_word, FONT_POSTER_H_SINGLE, tracking=2) + 6
            uy = cy - 92 + 100
            _draw_glow_polyline(roi, _jitter_pts((ux0, uy), (ux1, uy - 3), steps=10, amp=2.6, seed=42 + boil_seed * 3), GOLD_STROKE, width=10, glow_r=10, glow_alpha=185, prog=u_prog)

        # Left dimmed before-grid (always present right after static clears)
        lx0, ly0 = 96, 488
        sw, sh, sgx, sgy = 80, 54, 12, 14
        b_cnt = int(card.get("before_count", 8))
        b_cols = 4 if b_cnt >= 6 else max(2, b_cnt)
        b_rows = math.ceil(b_cnt / b_cols)
        idx = 0
        for r in range(b_rows):
            for c in range(b_cols):
                if idx >= b_cnt:
                    break
                _draw_sketch_box(roi, lx0 + c * (sw + sgx), ly0 + r * (sh + sgy), sw, sh, color=DIM_BOX_STROKE, width=5, alpha_scale=0.55, seed=40 + idx + boil_seed * 13, prog=1.0)
                idx += 1

        bw_left = b_cols * sw + (b_cols - 1) * sgx
        bh_left = b_rows * sh + (b_rows - 1) * sgy

        # Two crisp animated 12px crimson marker slashes ("shhhk-shhhk") synced to audio!
        x1_p = max(0.0, min(1.0, (dt - 0.18) / 0.16))
        x2_p = max(0.0, min(1.0, (dt - 0.36) / 0.16))
        if x1_p > 0.0:
            _draw_glow_polyline(roi, _jitter_pts((lx0 - 16, ly0 - 16), (lx0 + bw_left + 16, ly0 + bh_left + 16), steps=14, amp=3.4, seed=71 + boil_seed * 5), CRIMSON_STROKE, width=12, glow_r=12, glow_alpha=195, prog=x1_p)
        if x2_p > 0.0:
            _draw_glow_polyline(roi, _jitter_pts((lx0 + bw_left + 16, ly0 - 16), (lx0 - 16, ly0 + bh_left + 16), steps=14, amp=3.4, seed=72 + boil_seed * 5), CRIMSON_STROKE, width=12, glow_r=12, glow_alpha=195, prog=x2_p)

        # Animated hand-drawn gold arrow
        arr_p = max(0.0, min(1.0, (dt - 0.54) / 0.18))
        arr_y = ly0 + bh_left // 2
        arr_x1 = lx0 + bw_left + 28
        arr_x2 = arr_x1 + 78
        if arr_p > 0.0:
            _draw_glow_polyline(roi, _jitter_pts((arr_x1, arr_y + 2), (arr_x2, arr_y - 2), steps=8, amp=2.0, seed=80 + boil_seed * 3), GOLD_STROKE, width=9, glow_r=9, glow_alpha=175, prog=min(1.0, arr_p / 0.65))
            if arr_p > 0.60:
                hp = min(1.0, (arr_p - 0.60) / 0.40)
                _draw_glow_polyline(roi, _jitter_pts((arr_x2 - 26, arr_y - 24), (arr_x2 + 2, arr_y - 2), steps=5, amp=1.2, seed=81), GOLD_STROKE, width=9, glow_r=9, glow_alpha=175, prog=hp)
                _draw_glow_polyline(roi, _jitter_pts((arr_x2 - 26, arr_y + 22), (arr_x2 + 2, arr_y - 2), steps=5, amp=1.2, seed=82), GOLD_STROKE, width=9, glow_r=9, glow_alpha=175, prog=hp)

        # Right-side 3 chunky glowing boxes sketching on
        a_cnt = int(card.get("after_count", 3))
        rx0, ry0 = 588, 474
        rgx = 24
        rw = int((390 - rgx * (a_cnt - 1)) / max(1, a_cnt))
        rh = 142
        hl_idx = min(a_cnt - 1, a_cnt // 2)
        for i in range(a_cnt):
            bp = max(0.0, min(1.0, (dt - (0.70 + i * 0.09)) / 0.18))
            if bp > 0.0:
                col = (255, 232, 132) if i == hl_idx else WHITE_STROKE
                _draw_sketch_box(roi, rx0 + i * (rw + rgx), ry0, rw, rh, color=col, width=8, alpha_scale=1.0, seed=90 + i + boil_seed * 11, prog=bp)

        # Animated glowing gold loop circling the main pick + [ MAIN PICK ] tag
        mcx = rx0 + hl_idx * (rw + rgx) + rw / 2
        mcy = ry0 + rh / 2
        oval_p = max(0.0, min(1.0, (dt - 0.98) / 0.28))
        if oval_p > 0.0:
            rng_o = random.Random(101 + boil_seed * 7)
            oval_pts = []
            for i in range(44):
                ang = (i / 40.0) * math.tau - 0.35
                oval_pts.append((mcx + math.cos(ang) * (rw * 0.66 + rng_o.uniform(-2.0, 2.0)),
                                 mcy + math.sin(ang) * (rh * 0.65 + rng_o.uniform(-2.0, 2.0))))
            _draw_glow_polyline(roi, oval_pts, GOLD_STROKE, width=10, glow_r=11, glow_alpha=190, prog=oval_p)

        if dt >= 1.12:
            mp_txt = card.get("highlight_tag", "[ MAIN PICK ]").upper()
            mp_a = min(1.0, (dt - 1.12) / 0.14)
            mp_roi = Image.new("RGBA", (ROI_W, ROI_H), (0, 0, 0, 0))
            md = ImageDraw.Draw(mp_roi)
            mpb = md.textbbox((0, 0), mp_txt, font=FONT_SM)
            mpw = (mpb[2] - mpb[0]) + 22
            mpx = int(mcx - mpw / 2)
            mpy = 388
            md.rectangle([mpx - ROI_X1, mpy - ROI_Y1, mpx - ROI_X1 + mpw, mpy - ROI_Y1 + 38], fill=(12, 16, 26, 224))
            md.rectangle([mpx - ROI_X1, mpy - ROI_Y1, mpx - ROI_X1 + mpw, mpy - ROI_Y1 + 38], outline=(255, 214, 88, 195), width=2)
            _draw_tracked_text(mp_roi, (mpx + 11, mpy + 5), mp_txt, FONT_SM, (255, 226, 124, 255), glow_color=(255, 198, 60, 115), glow_r=5, shadow=False)
            if mp_a < 0.99:
                mp_roi.putalpha(mp_roi.split()[3].point(lambda v: int(v * mp_a)))
            roi.alpha_composite(mp_roi)

        # Bottom labels
        l_lbl = card.get("before_label", f"{b_cnt:02d} PLANS").upper()
        l_w = _tracked_width(l_lbl, FONT_POSTER_LBL, tracking=2)
        _draw_tracked_text(roi, (int(lx0 + bw_left / 2 - l_w / 2), 686), l_lbl, FONT_POSTER_LBL, IVORY_DIM, tracking=2, shadow=True)
        if dt >= 0.85:
            r_lbl = card.get("after_label", f"{a_cnt:02d} PLANS").upper()
            r_w = _tracked_width(r_lbl, FONT_POSTER_LBL, tracking=2)
            _draw_tracked_text(roi, (int(mcx - r_w / 2), 686), r_lbl, FONT_POSTER_LBL, GOLD, tracking=2, glow_color=(255, 198, 60, 120), glow_r=7, shadow=True)

    if head_p < 0.99:
        roi.putalpha(roi.split()[3].point(lambda v: int(v * head_p)))
    return roi


def build_subtitle_layer(sub, y_top=1490):
    """Sharp-corner Criterion Subtitle Pill (warm ivory text on translucent midnight ink)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    lines = sub.get("lines") or wrap_lines(sub["text"], max_chars=26, max_lines=2)
    line_h = 54
    max_w = max(d.textbbox((0, 0), ln, font=FONT_SUB)[2] - d.textbbox((0, 0), ln, font=FONT_SUB)[0] for ln in lines)
    pad_x, pad_y = 32, 20
    bw = max_w + pad_x * 2
    bh = len(lines) * line_h + pad_y * 2 - 8
    x0 = (W - bw) // 2
    y0 = int(y_top)

    d.rectangle([x0, y0, x0 + bw, y0 + bh], fill=INK_BG, outline=INK_BORDER, width=2)
    if sub.get("speaker", "").lower() == "boss":
        d.rectangle([x0, y0, x0 + 6, y0 + bh], fill=CRIMSON)

    for i, ln in enumerate(lines):
        bb = d.textbbox((0, 0), ln, font=FONT_SUB)
        tw = bb[2] - bb[0]
        d.text(((W - tw) // 2 - bb[0], y0 + pad_y + i * line_h - bb[1]), ln, font=FONT_SUB, fill=IVORY_WARM)
    return ov


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--qa-out", required=True)
    ap.add_argument("--ext", default="jpg")
    args = ap.parse_args()

    with open(args.episode, "r") as f:
        ep = json.load(f)
    with open(args.cues, "r") as f:
        cues = json.load(f)

    total_frames = int(cues["total_frames"])
    lead_in = float(cues.get("lead_in_sec", 0.05))
    subs = cues["subtitles"]
    ux_cards = ep.get("ux_cards", [])
    hook = ep.get("hook_pill")
    use_pb = (ep.get("visual_style", "perfect_blue").lower() != "clean")
    lighting_mood = ep.get("lighting_mood", "twilight").lower()

    shots = ep.get("shots", [])

    def crimson_weight_at(t):
        if lighting_mood == "morning":
            return 0.0
        active = shots[0] if shots else {}
        for s in shots:
            if float(s.get("start_sec", 0.0)) <= t:
                active = s
            else:
                break
        sm = active.get("speaker_mood")
        if sm == "crimson":
            return 1.0
        if sm == "teal":
            return 0.0
        return 0.0 if active.get("cam") == "nina_cu_explain" else 0.85

    sub_layers = [build_subtitle_layer(s, y_top=1495) for s in subs]
    hook_full = build_hook_title(hook, 1.0) if hook else None

    # Cache completed Lightboard ROI frames for 3 subtle cel line-boil seeds (huge speed win!)
    settled_roi_cache = {}

    qa_targets = [max(1, min(total_frames, int(total_frames * p))) for p in (0.04, 0.27, 0.42, 0.56, 0.79, 0.97)]
    qa_captures = {}

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-", "-i", args.audio,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-shortest", args.out,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    for fr in range(1, total_frames + 1):
        t = (fr - 1) / FPS
        im_raw = Image.open(os.path.join(args.frames, f"frame_{fr:04d}.{args.ext}")).convert("RGB")
        if im_raw.size != (W, H):
            im_raw = im_raw.resize((W, H), Image.Resampling.LANCZOS)

        im_graded = apply_perfect_blue_optical_pass(im_raw, crimson_weight=crimson_weight_at(t)) if use_pb else im_raw
        im = im_graded.convert("RGBA")

        if hook:
            hst, hen = float(hook.get("start", 0.0)), float(hook.get("end", 2.35))
            if hst <= t <= hen:
                rem = hen - t
                im.alpha_composite(build_hook_title(hook, max(0.0, rem / 0.15)) if rem < 0.15 else hook_full)

        # Render active UX Lightboard Card (with card-only 3-frame "jhir jhir" CRT static snap!)
        for ci, card in enumerate(ux_cards):
            cst = float(card["start"]) + lead_in
            cen = float(card["end"]) + lead_in
            if not (cst <= t <= cen):
                continue
            dt = t - cst
            rem = cen - t
            im.alpha_composite(_TOP_DARK_VIG)

            static_dur = float(card.get("static_sec", 0.10))  # 3 frames @ 30fps!
            if dt < static_dur:
                # 3-frame card-only "jhir jhir" TV static snap
                st_int = 1.0 if dt < static_dur * 0.67 else 0.55
                st_ov = build_card_static_overlay(
                    im_graded, fr,
                    badge_txt=card.get("badge", "UX CASE FILE").upper(),
                    status_txt="//  SIGNAL LOCK...",
                    intensity=st_int,
                )
                im.alpha_composite(st_ov)
            elif rem < 0.068:
                # Crisp 2-frame CRT power-off flicker right as card closes
                st_ov = build_card_static_overlay(
                    im_graded, fr,
                    badge_txt=card.get("badge", "UX CASE FILE").upper(),
                    status_txt="//  CASE CLOSED",
                    intensity=0.48,
                )
                im.alpha_composite(st_ov)
            else:
                boil_seed = (fr // 6) % 3  # 5fps authentic 90s hand-drawn cel line-boil!
                if dt >= 1.32:
                    ckey = (ci, boil_seed)
                    if ckey not in settled_roi_cache:
                        settled_roi_cache[ckey] = build_lightboard_roi(card, 2.0, boil_seed)
                    roi = settled_roi_cache[ckey]
                else:
                    roi = build_lightboard_roi(card, dt, boil_seed)
                im.alpha_composite(roi, dest=(ROI_X1, ROI_Y1))

        for sub, layer in zip(subs, sub_layers):
            if float(sub["start"]) <= t <= float(sub["end"]):
                im.alpha_composite(layer)
                break

        rgb = im.convert("RGB")
        if use_pb:
            rgb = add_animated_film_grain(rgb, frame_idx=fr, sigma=0.017)

        if fr in qa_targets:
            qa_captures[fr] = rgb.copy()
        proc.stdin.write(rgb.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        print("FFMPEG ERROR:\n", err, file=sys.stderr)
        sys.exit(ret)

    tw, th = 360, 640
    sheet = Image.new("RGB", (tw * 3, th * 2), (12, 14, 20))
    for idx, fr in enumerate(qa_targets):
        if fr in qa_captures:
            sheet.paste(qa_captures[fr].resize((tw, th), Image.Resampling.LANCZOS), ((idx % 3) * tw, (idx // 3) * th))
    sheet.save(args.qa_out, quality=90)
    print(f"SUCCESS: {args.out}\nQA SHEET: {args.qa_out}")


if __name__ == "__main__":
    main()
