"""Permanent 1-Command Compositor for Nina 3D UX Shorts (1080x1920, 30 fps, 48 kHz).

Signature Visual Design System: Ultra-Minimal Apple / Linear Monochrome + Single Warm Amber Accent (#F5B951)
  1. Lanczos upscales cool-laptop 810x1440 JPEGs -> crisp 1080x1920
  2. Frame-0 Editorial Monochrome Hook Card (matte charcoal #14151A, 1.5px hairline border,
     warm amber micro-kicker + bold white headline)
  3. Floating Above-Head Editorial Typographic UX Cards (`ux_cards`) in the top 40% above Nina:
     generous whitespace, big bold stats, pure matte charcoal monochrome + 1 single warm amber
     accent (#F5B951) highlighting the fix state (zero noisy red/green dashboard boxes!)
  4. Sleek bold Avenir Next Heavy captions (4px dark edge + soft blurred drop shadow,
     auto-lowered below Nina's chin whenever an above-head UX card is active!)
  5. Outputs final MP4 + 1 stitched 6-panel QA contact sheet JPEG!
"""
import argparse
import json
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30

# Elevated Apple / Linear Monochrome + Single Warm Amber Accent Palette
# Elevated 1 step above twilight buildings (#20232E) with crisp 30% luminous rim so cards POP!
CHARCOAL = (32, 35, 46, 246)            # #20232E elevated matte charcoal card surface
CHARCOAL_SUB = (42, 46, 60, 238)        # #2A2E3C clean recessed sub-panel
CHARCOAL_AMBER = (56, 47, 32, 245)      # warm-lit amber focus surface
CHARCOAL_DARK_TXT = (20, 22, 29, 255)   # crisp dark ink on solid amber pill badge
HAIRLINE = (255, 255, 255, 78)          # crisp 30% Linear rim light separating card from night sky!
HAIRLINE_SOFT = (255, 255, 255, 32)     # subtle divider & inactive outline
HAIRLINE_ACTIVE = (255, 255, 255, 130)  # clear active monochrome focus outline
WHITE = (252, 253, 255, 255)            # #FCFDFF pure crisp white
TEXT_MUTED = (168, 174, 188, 255)       # #A8AEBC crisp readable neutral gray
TEXT_DIM = (114, 120, 136, 255)         # #727888 receded comparison text
AMBER = (247, 190, 84, 255)             # #F7BE54 luminous warm amber accent!
AMBER_BORDER = (247, 190, 84, 235)

SOFT_EDGE = (12, 14, 20, 228)
EMERALD = (92, 232, 168, 255)
BOSS_TAG_BG = (22, 30, 32, 238)
BOSS_TAG_BORDER = (92, 232, 168, 200)


def load_font(size, weight="heavy"):
    # Avenir Next.ttc indices on macOS: 0=Bold, 2=DemiBold, 6=Medium, 8=Heavy
    idx = {"heavy": 8, "bold": 0, "demi": 2, "medium": 6}.get(weight, 8)
    for path, fi in (
        ("/System/Library/Fonts/Avenir Next.ttc", idx),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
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


FONT_HOOK_KICKER = load_font(21, "demi")
FONT_HOOK_TITLE = load_font(40, "bold")
FONT_SUB = load_font(56, "heavy")
FONT_TAG = load_font(23, "heavy")
FONT_CARD_BADGE = load_font(22, "bold")
FONT_CARD_TITLE = load_font(36, "bold")
FONT_CARD_LABEL = load_font(20, "demi")
FONT_CARD_STAT = load_font(62, "heavy")
FONT_CARD_NOTE = load_font(26, "medium")


def wrap_caption(text, max_chars=24):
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
    return lines[:2]


def build_hook_pill(hook_cfg, alpha=1.0):
    """Editorial Apple/Linear Frame-0 Hook Card: matte charcoal, hairline border,
    warm amber accent dot + subtle kicker over crisp bold white headline."""
    text = hook_cfg["text"]
    kicker = hook_cfg.get("kicker", "UX PSYCHOLOGY").upper()
    y0 = int(hook_cfg.get("y", 190))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    kbb = d.textbbox((0, 0), kicker, font=FONT_HOOK_KICKER)
    kw, kh = kbb[2] - kbb[0], kbb[3] - kbb[1]
    tbb = d.textbbox((0, 0), text, font=FONT_HOOK_TITLE)
    tw, th = tbb[2] - tbb[0], tbb[3] - tbb[1]

    pad_x = 64
    pad_top, pad_bot, gap = 36, 38, 18
    pw = max(tw, kw + 28) + pad_x * 2
    ph = pad_top + kh + gap + th + pad_bot
    x0 = (W - pw) // 2

    # Soft wide cinema ambient shadow
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 16, x0 + pw, y0 + ph + 16], radius=28, fill=(2, 4, 10, 195))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=22))
    ov.alpha_composite(sh)

    d = ImageDraw.Draw(ov)
    # Elevated charcoal container + crisp 2px luminous rim border
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], radius=28, fill=CHARCOAL, outline=HAIRLINE, width=2)
    # Sleek warm amber top accent bar with generous breathing space above kicker
    bar_w = 64
    d.rounded_rectangle([(W - bar_w) // 2, y0 + 2, (W + bar_w) // 2, y0 + 6], radius=2, fill=AMBER)

    # Centered micro-kicker with tiny warm amber dot
    dot_r = 5
    k_total_w = dot_r * 2 + 12 + kw
    kx0 = (W - k_total_w) // 2
    ky_mid = y0 + pad_top + kh // 2
    d.ellipse([kx0, ky_mid - dot_r, kx0 + dot_r * 2, ky_mid + dot_r], fill=AMBER)
    d.text((kx0 + dot_r * 2 + 12 - kbb[0], y0 + pad_top - kbb[1]), kicker, font=FONT_HOOK_KICKER, fill=AMBER)

    # Crisp bold white editorial headline
    d.text(((W - tw) // 2 - tbb[0], y0 + pad_top + kh + gap - tbb[1]), text, font=FONT_HOOK_TITLE, fill=WHITE)

    if alpha < 0.999:
        ov.putalpha(ov.split()[3].point(lambda v: int(v * alpha)))
    return ov


def build_floating_ux_card(card, t):
    """Ultra-Minimal Apple/Linear Editorial Typographic UX Card (matte charcoal #14151A,
    generous whitespace, big bold stats, single warm amber accent #F5B951)."""
    st, en = float(card["start"]), float(card["end"])
    if not (st <= t <= en):
        return None
    dt, rem = t - st, en - t
    alpha = min(1.0, dt / 0.16) * min(1.0, rem / 0.16)
    slide_y = int((1.0 - min(1.0, dt / 0.18)) ** 2 * 20)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cw, ch = 928, 444
    x0 = (W - cw) // 2
    y0 = int(card.get("y", 178)) + slide_y

    # Deep elevated shadow so card physically pops off twilight night sky
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 20, x0 + cw, y0 + ch + 20], radius=30, fill=(2, 3, 8, 210))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=26))
    ov.alpha_composite(sh)

    d = ImageDraw.Draw(ov)
    # Elevated charcoal card + crisp 30% luminous rim border
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=30, fill=CHARCOAL, outline=HAIRLINE, width=2)

    pad = 42
    # Solid Warm Amber pill badge w/ dark ink text & generous 12x24 padding (instant eye magnet!)
    badge = card.get("badge", "UX PRINCIPLE").upper()
    bbb = d.textbbox((0, 0), badge, font=FONT_CARD_BADGE)
    bw, bh = (bbb[2] - bbb[0]) + 48, (bbb[3] - bbb[1]) + 24
    bx0, by0 = x0 + pad, y0 + 34
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=bh // 2, fill=AMBER)
    d.text((bx0 + 24 - bbb[0], by0 + 12 - bbb[1] - 1), badge, font=FONT_CARD_BADGE, fill=CHARCOAL_DARK_TXT)

    # Clean editorial headline with generous spacing
    title = card.get("title", "")
    t_y = by0 + bh + 20
    d.text((x0 + pad, t_y), title, font=FONT_CARD_TITLE, fill=WHITE)

    # Hairline horizontal divider
    div_y = t_y + 58
    d.line([(x0 + pad, div_y), (x0 + cw - pad, div_y)], fill=HAIRLINE_SOFT, width=2)

    # Two-Column Editorial Typographic Comparison (Monochrome -> Single Warm Amber Accent!)
    switch_t = float(card.get("switch_sec", (st + en) * 0.5))
    fix_active = (t >= switch_t)

    box_y = div_y + 24
    box_h = 216
    gap = 24
    col_w = (cw - pad * 2 - gap) // 2

    # Left Column: BEFORE
    lx0 = x0 + pad
    l_fill = CHARCOAL_SUB
    l_outline = HAIRLINE_ACTIVE if not fix_active else HAIRLINE_SOFT
    l_label_col = TEXT_MUTED if not fix_active else TEXT_DIM
    l_stat_col = WHITE if not fix_active else TEXT_DIM
    l_note_col = TEXT_MUTED if not fix_active else TEXT_DIM

    d.rounded_rectangle([lx0, box_y, lx0 + col_w, box_y + box_h], radius=22, fill=l_fill, outline=l_outline, width=2)
    d.text((lx0 + 30, box_y + 26), card.get("before_label", "BEFORE").upper(), font=FONT_CARD_LABEL, fill=l_label_col)
    d.text((lx0 + 30, box_y + 64), card.get("before_stat", ""), font=FONT_CARD_STAT, fill=l_stat_col)
    d.text((lx0 + 30, box_y + 152), card.get("before_note", ""), font=FONT_CARD_NOTE, fill=l_note_col)

    # Right Column: THE FIX (illuminates cleanly with Warm Amber!)
    rx0 = lx0 + col_w + gap
    r_fill = CHARCOAL_AMBER if fix_active else CHARCOAL_SUB
    r_outline = AMBER_BORDER if fix_active else HAIRLINE_SOFT
    r_label_col = AMBER if fix_active else TEXT_DIM
    r_stat_col = AMBER if fix_active else TEXT_DIM
    r_note_col = WHITE if fix_active else TEXT_DIM

    d.rounded_rectangle([rx0, box_y, rx0 + col_w, box_y + box_h], radius=22, fill=r_fill, outline=r_outline, width=3 if fix_active else 2)
    if fix_active:
        d.ellipse([rx0 + col_w - 36, box_y + 26, rx0 + col_w - 22, box_y + 40], fill=AMBER)
    d.text((rx0 + 30, box_y + 26), card.get("after_label", "THE FIX").upper(), font=FONT_CARD_LABEL, fill=r_label_col)
    d.text((rx0 + 30, box_y + 64), card.get("after_stat", ""), font=FONT_CARD_STAT, fill=r_stat_col)
    d.text((rx0 + 30, box_y + 152), card.get("after_note", ""), font=FONT_CARD_NOTE, fill=r_note_col)

    if alpha < 0.999:
        ov.putalpha(ov.split()[3].point(lambda v: int(v * alpha)))
    return ov


def build_subtitle_layer(sub, bottom_y=1410):
    shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow_layer)
    dt = ImageDraw.Draw(text_layer)

    lines = sub.get("lines") or wrap_caption(sub["text"])
    hl = sub.get("hl")
    line_gap = 14
    metrics = []
    for ln in lines:
        bb = dt.textbbox((0, 0), ln, font=FONT_SUB, stroke_width=4)
        metrics.append((ln, bb[2] - bb[0], bb[3] - bb[1], bb[0], bb[1]))

    total_h = sum(m[2] for m in metrics) + line_gap * max(0, len(metrics) - 1)
    start_y = bottom_y - total_h

    if sub.get("speaker", "").lower() == "boss":
        tag_txt = "BOSS  ·  SPEAKER"
        tbb = dt.textbbox((0, 0), tag_txt, font=FONT_TAG)
        ttw, tth = tbb[2] - tbb[0], tbb[3] - tbb[1]
        dot_r = 6
        pad_x_tag, pad_y_tag, dot_gap = 32, 14, 14
        tag_w = ttw + pad_x_tag * 2 + dot_r * 2 + dot_gap
        tag_h = tth + pad_y_tag * 2
        tx0, ty0 = (W - tag_w) // 2, start_y - tag_h - 22
        ds.rounded_rectangle([tx0, ty0 + 6, tx0 + tag_w, ty0 + tag_h + 6], radius=tag_h // 2, fill=(4, 8, 12, 165))
        dt.rounded_rectangle([tx0, ty0, tx0 + tag_w, ty0 + tag_h], radius=tag_h // 2,
                             fill=BOSS_TAG_BG, outline=BOSS_TAG_BORDER, width=2)
        dt.ellipse([tx0 + pad_x_tag, ty0 + tag_h // 2 - dot_r, tx0 + pad_x_tag + dot_r * 2, ty0 + tag_h // 2 + dot_r], fill=EMERALD)
        dt.text((tx0 + pad_x_tag + dot_r * 2 + dot_gap - tbb[0], ty0 + pad_y_tag - tbb[1] - 1), tag_txt, font=FONT_TAG, fill=EMERALD)

    cur_y = start_y
    for ln, lw, lh, bx0, by0 in metrics:
        x_start = (W - lw) // 2 - bx0
        ds.text((x_start, cur_y - by0 + 5), ln, font=FONT_SUB, fill=(4, 6, 14, 235),
                stroke_width=6, stroke_fill=(4, 6, 14, 215))
        if hl and hl in ln:
            parts = ln.split(hl)
            cur_x = x_start
            for ip, part in enumerate(parts):
                if part:
                    dt.text((cur_x, cur_y - by0), part, font=FONT_SUB, fill=WHITE, stroke_width=4, stroke_fill=SOFT_EDGE)
                    cur_x += dt.textlength(part, font=FONT_SUB)
                if ip < len(parts) - 1:
                    dt.text((cur_x, cur_y - by0), hl, font=FONT_SUB, fill=AMBER, stroke_width=4, stroke_fill=SOFT_EDGE)
                    cur_x += dt.textlength(hl, font=FONT_SUB)
        else:
            dt.text((x_start, cur_y - by0), ln, font=FONT_SUB, fill=WHITE, stroke_width=4, stroke_fill=SOFT_EDGE)
        cur_y += lh + line_gap

    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=9))
    shadow_layer.alpha_composite(text_layer)
    return shadow_layer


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
    subs = cues["subtitles"]
    ux_cards = ep.get("ux_cards", [])
    sub_layers = []
    for s in subs:
        mid_t = 0.5 * (float(s["start"]) + float(s["end"]))
        on_card = any(float(c["start"]) <= mid_t <= float(c["end"]) for c in ux_cards)
        sub_layers.append(build_subtitle_layer(s, bottom_y=1635 if on_card else 1410))

    hook = ep.get("hook_pill")
    hook_full = build_hook_pill(hook, 1.0) if hook else None

    qa_targets = [max(1, min(total_frames, int(total_frames * p))) for p in (0.05, 0.20, 0.37, 0.56, 0.78, 0.92)]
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
        im = Image.open(os.path.join(args.frames, f"frame_{fr:04d}.{args.ext}")).convert("RGBA")
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)

        if hook:
            hst, hen = float(hook.get("start", 0.0)), float(hook.get("end", 2.45))
            if hst <= t <= hen:
                rem = hen - t
                im.alpha_composite(build_hook_pill(hook, max(0.0, rem / 0.15)) if rem < 0.15 else hook_full)

        for card in ux_cards:
            ov = build_floating_ux_card(card, t)
            if ov is not None:
                im.alpha_composite(ov)

        for sub, layer in zip(subs, sub_layers):
            if float(sub["start"]) <= t <= float(sub["end"]):
                im.alpha_composite(layer)
                break

        rgb = im.convert("RGB")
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
    sheet = Image.new("RGB", (tw * 3, th * 2), (14, 15, 20))
    for idx, fr in enumerate(qa_targets):
        if fr in qa_captures:
            sheet.paste(qa_captures[fr].resize((tw, th), Image.Resampling.LANCZOS), ((idx % 3) * tw, (idx // 3) * th))
    sheet.save(args.qa_out, quality=90)
    print(f"SUCCESS: {args.out}\nQA SHEET: {args.qa_out}")


if __name__ == "__main__":
    main()
