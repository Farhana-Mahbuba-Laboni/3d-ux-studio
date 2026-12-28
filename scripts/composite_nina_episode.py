#!/usr/bin/env python3
"""
3D UX Studio — Clean Starter Compositor (Open-Source Workflow Reference)
========================================================================
Reference compositor for the local Blender + Python vertical shorts pipeline.

What this starter script demonstrates:
  1. Lanczos upscaling of fast 75% EEVEE frames (810x1440) -> crisp 1080x1920.
  2. Clean, neutral opening hook header (top-left) driven by `episode.json`.
  3. Clean generic before/after info card above the character's head.
  4. Readable dark-pill subtitles with automatic speaker-bar differentiation.
  5. Automatic 6-panel QA contact sheet export + FFmpeg H.264 / 48 kHz AAC mux.

Note: This is the neutral open-source starter compositor. Plug in your own
typography, color grading / LUT pass, and overlay art direction to give your
channel its own visual identity.

Usage:
  python3 scripts/composite_nina_episode.py \\
    --episode episodes/ep01_hicks_law/episode.example.json \\
    --cues /tmp/ep01/cues.json \\
    --frames /tmp/ep01/render/frames \\
    --audio /tmp/ep01/master_48k.wav \\
    --out /tmp/ep01/ep01_final.mp4 \\
    --qa-out /tmp/ep01/ep01_qa.jpg
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30


def load_font(size, bold=True):
    """Load a clean sans-serif font across macOS / Linux / Windows with fallback."""
    candidates = [
        ("/System/Library/Fonts/Avenir Next.ttc", 0 if bold else 4),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1 if bold else 0),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
    ]
    for path, idx in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size, index=idx)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap_lines(text, max_chars=24, max_lines=2):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def draw_hook_banner(overlay, hook_cfg, alpha=1.0):
    """Minimal neutral top-left opening hook banner."""
    if not hook_cfg or alpha <= 0.02:
        return
    draw = ImageDraw.Draw(overlay)
    kicker = str(hook_cfg.get("kicker", "")).strip().upper()
    lines = hook_cfg.get("lines") or wrap_lines(str(hook_cfg.get("text", "")), max_chars=20, max_lines=2)
    x0, y0 = 64, int(hook_cfg.get("y", 176))
    a_full = int(255 * alpha)

    if kicker:
        f_k = load_font(24, bold=True)
        kw = int(draw.textlength(kicker, font=f_k))
        draw.rounded_rectangle([x0, y0, x0 + kw + 28, y0 + 40], radius=6, fill=(32, 38, 52, int(235 * alpha)))
        draw.text((x0 + 14, y0 + 6), kicker, font=f_k, fill=(235, 240, 248, a_full))
        y0 += 54

    f_t = load_font(56, bold=True)
    for line in lines:
        draw.text((x0 + 2, y0 + 3), line, font=f_t, fill=(0, 0, 0, int(160 * alpha)))
        draw.text((x0, y0), line, font=f_t, fill=(248, 249, 252, a_full))
        y0 += 66


def draw_info_card(overlay, card, t, alpha=1.0):
    """Clean neutral above-head before/after card."""
    if alpha <= 0.02:
        return
    draw = ImageDraw.Draw(overlay)
    x0, y0, cw, ch = 64, int(card.get("y", 170)), W - 128, 340
    a_bg = int(228 * alpha)
    a_fg = int(255 * alpha)

    draw.rounded_rectangle(
        [x0, y0, x0 + cw, y0 + ch],
        radius=16,
        fill=(22, 26, 36, a_bg),
        outline=(78, 88, 110, int(190 * alpha)),
        width=2,
    )

    f_badge = load_font(22, bold=True)
    f_title = load_font(40, bold=True)
    f_lbl = load_font(22, bold=True)
    f_stat = load_font(38, bold=True)
    f_note = load_font(22, bold=False)

    badge = str(card.get("law") or card.get("badge") or "TOPIC").upper()
    draw.text((x0 + 28, y0 + 24), badge, font=f_badge, fill=(140, 178, 232, a_fg))

    title = " ".join(card.get("title_lines", [])) or str(card.get("title", ""))
    draw.text((x0 + 28, y0 + 60), title[:34], font=f_title, fill=(246, 248, 252, a_fg))

    # Two-column before / after panels
    switched = t >= float(card.get("switch_sec", card["start"] + 3.0))
    py, pw, ph = y0 + 132, (cw - 76) // 2, 176
    left_x, right_x = x0 + 28, x0 + 48 + pw

    before_stat = str(card.get("before_stat") or card.get("before_label") or "Before")
    after_stat = str(card.get("after_stat") or card.get("after_label") or "After")

    # Left panel (Before)
    draw.rounded_rectangle(
        [left_x, py, left_x + pw, py + ph],
        radius=12,
        fill=(32, 37, 50, a_bg),
        outline=(110, 120, 140, int(160 * alpha)),
        width=2,
    )
    draw.text((left_x + 20, py + 18), str(card.get("before_label", "BEFORE")), font=f_lbl, fill=(168, 178, 196, a_fg))
    draw.text((left_x + 20, py + 58), before_stat, font=f_stat, fill=(244, 246, 250, a_fg))
    if card.get("before_note"):
        draw.text((left_x + 20, py + 118), str(card["before_note"]), font=f_note, fill=(168, 178, 196, a_fg))

    # Right panel (After / Fix)
    hi_outline = (112, 206, 174, int(235 * alpha)) if switched else (66, 74, 92, int(130 * alpha))
    draw.rounded_rectangle(
        [right_x, py, right_x + pw, py + ph],
        radius=12,
        fill=(30, 44, 48, a_bg) if switched else (26, 30, 42, int(180 * alpha)),
        outline=hi_outline,
        width=2,
    )
    draw.text((right_x + 20, py + 18), str(card.get("after_label", "THE FIX")), font=f_lbl, fill=(112, 206, 174, a_fg) if switched else (120, 130, 148, a_fg))
    draw.text((right_x + 20, py + 58), after_stat, font=f_stat, fill=(246, 250, 252, a_fg) if switched else (150, 160, 176, a_fg))
    if card.get("after_note"):
        draw.text((right_x + 20, py + 118), str(card["after_note"]), font=f_note, fill=(182, 210, 204, a_fg) if switched else (120, 130, 148, a_fg))


def draw_subtitle(overlay, sub, y_top=1490):
    """Clean dark subtitle pill with speaker accent bar."""
    draw = ImageDraw.Draw(overlay)
    lines = sub.get("lines") or wrap_lines(str(sub.get("text", "")), max_chars=26, max_lines=2)
    font = load_font(40, bold=True)
    line_h = 52
    max_w = max((int(draw.textlength(ln, font=font)) for ln in lines), default=0)
    pad_x, pad_y = 30, 18
    bw = max_w + pad_x * 2
    bh = len(lines) * line_h + pad_y * 2 - 8
    x0 = (W - bw) // 2

    draw.rounded_rectangle([x0, y_top, x0 + bw, y_top + bh], radius=8, fill=(16, 19, 28, 224))
    is_boss = str(sub.get("speaker", "")).lower() == "boss"
    if is_boss:
        draw.rectangle([x0, y_top, x0 + 6, y_top + bh], fill=(216, 76, 84, 255))

    cy = y_top + pad_y - 2
    for ln in lines:
        lw = int(draw.textlength(ln, font=font))
        draw.text(((W - lw) // 2, cy), ln, font=font, fill=(244, 245, 248, 255))
        cy += line_h


def main():
    ap = argparse.ArgumentParser(description="Clean starter 1080x1920 compositor for 3D UX Studio")
    ap.add_argument("--episode", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--qa-out", default="")
    args = ap.parse_args()

    with open(args.episode, "r", encoding="utf-8") as f:
        ep = json.load(f)
    with open(args.cues, "r", encoding="utf-8") as f:
        cues = json.load(f)

    lead_in = float(cues.get("lead_in_sec", ep.get("lead_in_sec", 0.05)))
    frames = sorted(glob.glob(os.path.join(args.frames, "frame_*.jpg")) or glob.glob(os.path.join(args.frames, "frame_*.png")))
    if not frames:
        sys.exit(f"No frames found in {args.frames}")

    comp_dir = os.path.join(os.path.dirname(os.path.abspath(args.frames)), "comp_starter")
    os.makedirs(comp_dir, exist_ok=True)

    dialogue = ep.get("dialogue", [])
    ux_cards = ep.get("ux_cards", [])
    hook_cfg = ep.get("hook_pill")

    total = len(frames)
    qa_indices = [int(round(p * (total - 1))) for p in (0.04, 0.27, 0.42, 0.58, 0.78, 0.96)]
    qa_imgs = {}

    for idx, fpath in enumerate(frames):
        t = idx / float(FPS)
        t_dlg = t - lead_in

        im = Image.open(fpath).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        rgba = im.convert("RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))

        # Opening hook
        if hook_cfg:
            hs, he = float(hook_cfg.get("start", 0.0)), float(hook_cfg.get("end", 2.4))
            if hs <= t <= he:
                fade_out = min(1.0, max(0.0, (he - t) / 0.25))
                draw_hook_banner(overlay, hook_cfg, alpha=fade_out)

        # Above-head info card
        active_card = None
        for card in ux_cards:
            cs, ce = float(card["start"]), float(card["end"])
            if cs <= t <= ce:
                alpha = min(1.0, (t - cs) / 0.22, (ce - t) / 0.22)
                draw_info_card(overlay, card, t, alpha=max(0.0, alpha))
                active_card = card
                break

        # Active subtitle
        for sub in dialogue:
            if float(sub["start"]) <= t_dlg <= float(sub["end"]):
                draw_subtitle(overlay, sub, y_top=1520 if active_card else 1490)
                break

        out_rgb = Image.alpha_composite(rgba, overlay).convert("RGB")
        out_frame = os.path.join(comp_dir, f"comp_{idx + 1:04d}.jpg")
        out_rgb.save(out_frame, quality=94)
        if idx in qa_indices:
            qa_imgs[idx] = out_rgb.copy()

    # Build 6-panel QA contact sheet
    if args.qa_out:
        tw, th = 540, 960
        sheet = Image.new("RGB", (tw * 3, th * 2), (14, 16, 22))
        for k, qi in enumerate(qa_indices):
            if qi in qa_imgs:
                sheet.paste(qa_imgs[qi].resize((tw, th), Image.LANCZOS), ((k % 3) * tw, (k // 3) * th))
        sheet.save(args.qa_out, quality=90)
        print(f"QA SHEET: {args.qa_out}")

    # Mux final MP4 via FFmpeg
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-framerate", str(FPS),
        "-i", os.path.join(comp_dir, "comp_%04d.jpg"),
        "-i", args.audio,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
        args.out,
    ]
    subprocess.run(cmd, check=True)
    shutil.rmtree(comp_dir, ignore_errors=True)
    print(f"SUCCESS: {args.out}")


if __name__ == "__main__":
    main()
