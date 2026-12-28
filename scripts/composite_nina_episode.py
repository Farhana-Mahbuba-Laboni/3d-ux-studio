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
  3. Option B — 90s Anime / Criterion Editorial Title Typography (NO SaaS card boxes!):
     - Frame-0 Hook: Crimson hairline bar + tracked mono kicker + bold Criterion ivory serif
     - Floating UX Lesson (`ux_cards`): Bold serif headline + big BEFORE -> THE FIX stat
       contrast with an animated crimson slash slicing through BEFORE at `switch_sec`
  4. Sharp-corner Criterion Subtitle Pill (warm ivory #F4F1E8 on deep midnight ink)
  5. Shared 35mm grain applied AFTER overlays so text lives inside the 1997 film stock
  6. Outputs final H.264/AAC MP4 + 1 stitched 6-panel QA contact sheet JPEG.
"""
import argparse
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30

# 1997 Criterion / Perfect Blue Editorial Palette
IVORY = (244, 241, 232, 255)             # #F4F1E8 warm film ivory
IVORY_SOFT = (182, 190, 208, 225)        # muted cool slate-ivory
IVORY_DIM = (158, 168, 190, 210)         # recessed BEFORE stat
CRIMSON = (228, 62, 82, 248)             # #E43E52 Perfect Blue warning crimson
CRIMSON_KICKER = (226, 108, 118, 245)    # soft crimson kicker label
GOLD = (246, 206, 114, 255)              # #F6CE72 warm 90s film amber-gold
GOLD_SOFT = (238, 198, 116, 240)
INK_BG = (9, 12, 20, 208)                # crisp Criterion midnight ink pill
INK_BORDER = (244, 241, 232, 34)


def load_font(size, weight="bold"):
    # Verified macOS Avenir Next.ttc indices: 0=Bold, 2=Demi Bold, 5=Medium, 7=Regular, 8=Heavy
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


def load_serif(size):
    for path in (
        "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/System/Library/Fonts/NewYork.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return load_font(size, "heavy")


FONT_KICKER = load_mono(23, True)
FONT_HOOK_SERIF = load_serif(62)
FONT_UX_SERIF = load_serif(64)
FONT_UX_STAT = load_serif(74)
FONT_UX_NOTE = load_mono(20, False)
FONT_UX_NOTE_BOLD = load_mono(20, True)
FONT_SUB = load_font(42, "bold")

# Precompute spatial grids once for fast per-frame 35mm optical pass
_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
_NX, _NY = _XX / W, _YY / H
_NEON_FIELD = np.exp(-(((_NX - 0.14) / 0.34) ** 2 + ((_NY - 0.22) / 0.28) ** 2))[:, :, None]
_CALM_FIELD = np.exp(-(((_NX - 0.50) / 0.45) ** 2 + ((_NY - 0.20) / 0.32) ** 2))[:, :, None]
_VIG_FIELD = (1.0 - 0.34 * np.clip(((_NX - 0.5) * 1.35) ** 2 + ((_NY - 0.46) * 1.15) ** 2, 0.0, 1.0))[:, :, None]

# Reusable subtle dark scrim behind Option B floating text so ivory typography reads cleanly
_TOP_SCRIM = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(_TOP_SCRIM).rectangle([52, 200, W - 52, 675], fill=(8, 11, 20, 145))
_TOP_SCRIM = _TOP_SCRIM.filter(ImageFilter.GaussianBlur(radius=42))


def apply_perfect_blue_optical_pass(im_rgb, crimson_weight=0.0):
    """Apply 1997 Satoshi Kon / Perfect Blue optical color & lens pass (no grain yet)."""
    arr = np.asarray(im_rgb, dtype=np.float32) / 255.0

    # 1. Subtle 1px RGB chromatic aberration (vintage animation camera lens dispersion)
    ca = np.empty_like(arr)
    ca[:, :, 0] = np.roll(arr[:, :, 0], 1, axis=1)
    ca[:, :, 1] = arr[:, :, 1]
    ca[:, :, 2] = np.roll(arr[:, :, 2], -1, axis=1)
    arr = arr * 0.35 + ca * 0.65

    # 2. Slight 90s film desaturation + creamy highlight rolloff (zero blown-out white!)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    graded = np.power(np.clip(arr * 0.89 + lum[:, :, None] * 0.11, 0.0, 1.0), 1.10)

    # 3. Midnight cobalt-teal shadow floor
    lum2 = 0.299 * graded[:, :, 0] + 0.587 * graded[:, :, 1] + 0.114 * graded[:, :, 2]
    sh_w = np.clip(1.0 - lum2 * 1.85, 0.0, 1.0)[:, :, None]
    graded = graded * np.array([0.97, 0.96, 1.02], dtype=np.float32) + sh_w * np.array([0.018, 0.042, 0.095], dtype=np.float32)

    # 4. Dynamic Red-vs-Blue dichotomy: crimson window neon spill during Boss danger vs. calm teal on fix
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
    """Per-frame organic 35mm cel film grain (applied AFTER overlays so text lives on the film)."""
    arr = np.asarray(im_rgb, dtype=np.float32) / 255.0
    rng = np.random.default_rng(1997 + frame_idx * 31)
    grain = rng.normal(0.0, sigma, (H // 2, W // 2, 1)).astype(np.float32)
    # 2x film grain clusters match real scanned 35mm anime celluloid stock and run 4x faster!
    grain_full = np.repeat(np.repeat(grain, 2, axis=0), 2, axis=1)
    return Image.fromarray((np.clip(arr + grain_full, 0.0, 1.0) * 255).astype(np.uint8))


def wrap_lines(text, max_chars=24, max_lines=2):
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


def build_hook_title(hook_cfg, alpha=1.0):
    """Option B 90s Anime Frame-0 Opening Title (no card box): crimson rule + tracked kicker + ivory serif."""
    text = hook_cfg["text"]
    kicker = hook_cfg.get("kicker", "UX CASE FILE").upper()
    y0 = int(hook_cfg.get("y", 252))
    lines = hook_cfg.get("lines") or wrap_lines(text, max_chars=22, max_lines=2)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Subtle soft backdrop scrim so serif reads cleanly over twilight blinds
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(scrim).rectangle([52, y0 - 44, W - 52, y0 + 230], fill=(8, 11, 20, 140))
    ov.alpha_composite(scrim.filter(ImageFilter.GaussianBlur(radius=38)))

    d = ImageDraw.Draw(ov)
    lx = 104
    d.rectangle([lx, y0 + 11, lx + 56, y0 + 16], fill=CRIMSON)
    d.text((lx + 72, y0 - 1), kicker, font=FONT_KICKER, fill=CRIMSON_KICKER)

    cy = y0 + 46
    for ln in lines:
        d.text((lx, cy), ln, font=FONT_HOOK_SERIF, fill=IVORY)
        cy += 72

    if alpha < 0.999:
        ov.putalpha(ov.split()[3].point(lambda v: int(v * alpha)))
    return ov


def build_floating_ux_card(card, t):
    """Option B — 90s Anime / Criterion Title Typography (NO card box!):
       Crimson rule + mono kicker + editorial serif title + BEFORE (animated crimson slash!) -> THE FIX.
    """
    st, en = float(card["start"]), float(card["end"])
    if not (st <= t <= en):
        return None
    dt, rem = t - st, en - t
    alpha = min(1.0, dt / 0.16) * min(1.0, rem / 0.16)
    slide_y = int((1.0 - min(1.0, dt / 0.18)) ** 2 * 16)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ov.alpha_composite(_TOP_SCRIM)
    d = ImageDraw.Draw(ov)

    lx = 104
    y0 = int(card.get("y", 252)) + slide_y

    # Crimson hairline rule + tracked uppercase kicker
    badge = card.get("badge", "UX PSYCHOLOGY").upper()
    kicker = card.get("kicker", f"UX CASE FILE  ·  {badge}").upper()
    d.rectangle([lx, y0 + 13, lx + 58, y0 + 18], fill=CRIMSON)
    d.text((lx + 76, y0), kicker, font=FONT_KICKER, fill=CRIMSON_KICKER)

    # Editorial 90s Serif Headline (1 or 2 crisp lines)
    title_lines = card.get("title_lines") or wrap_lines(card.get("title", ""), max_chars=24, max_lines=2)
    cy = y0 + 46
    for ln in title_lines:
        d.text((lx, cy), ln, font=FONT_UX_SERIF, fill=IVORY)
        cy += 72

    # Clean hairline divider
    div_y = cy + 20
    d.line([(lx, div_y), (W - lx, div_y)], fill=(244, 241, 232, 62), width=2)

    # BEFORE -> THE FIX contrast with animated crimson slash right on switch_sec!
    switch_t = float(card.get("switch_sec", (st + en) * 0.5))
    slash_p = max(0.0, min(1.0, (t - switch_t) / 0.18))  # 0.18s crisp animated crimson slash!
    fix_active = (t >= switch_t)

    stat_y = div_y + 28
    b_txt = card.get("before_stat", "")
    a_txt = card.get("after_stat", "")
    bbb = d.textbbox((0, 0), b_txt, font=FONT_UX_STAT)
    bw = bbb[2] - bbb[0]

    # BEFORE stat (dims gently once slashed)
    b_col = IVORY_DIM if fix_active else IVORY
    d.text((lx, stat_y), b_txt, font=FONT_UX_STAT, fill=b_col)

    # Animated crimson slash cutting cleanly across BEFORE at switch_sec!
    if slash_p > 0.0:
        sx0, sy0 = lx - 6, stat_y + 48
        sx1, sy1 = lx + bw + 8, stat_y + 34
        cx = sx0 + (sx1 - sx0) * slash_p
        cy_s = sy0 + (sy1 - sy0) * slash_p
        d.line([(sx0, sy0), (cx, cy_s)], fill=CRIMSON, width=6)

    # Crisp vector arrow + THE FIX glowing warm 90s film gold
    ax0, ax1, ay = lx + bw + 34, lx + bw + 92, stat_y + 42
    arr_col = GOLD_SOFT if fix_active else (158, 168, 190, 140)
    d.line([(ax0, ay), (ax1, ay)], fill=arr_col, width=5)
    d.line([(ax1 - 15, ay - 13), (ax1, ay), (ax1 - 15, ay + 13)], fill=arr_col, width=5)

    rx = lx + bw + 114
    a_col = GOLD if fix_active else (142, 152, 174, 150)
    d.text((rx, stat_y), a_txt, font=FONT_UX_STAT, fill=a_col)

    # Crisp mono micro-captions underneath each stat
    note_y = stat_y + 92
    b_note = card.get("before_note", "").upper()
    a_note = card.get("after_note", "").upper()
    d.text((lx, note_y), b_note, font=FONT_UX_NOTE, fill=IVORY_DIM)
    d.text((rx, note_y), a_note, font=FONT_UX_NOTE_BOLD if fix_active else FONT_UX_NOTE,
           fill=GOLD_SOFT if fix_active else (142, 152, 174, 150))

    if alpha < 0.999:
        ov.putalpha(ov.split()[3].point(lambda v: int(v * alpha)))
    return ov


def build_subtitle_layer(sub, y_top=1480):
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

    # Sharp-corner midnight ink container + subtle warm ivory hairline border
    d.rectangle([x0, y0, x0 + bw, y0 + bh], fill=INK_BG, outline=INK_BORDER, width=2)
    # Tiny crimson left accent edge when Boss is speaking on speakerphone (clean, non-distracting!)
    if sub.get("speaker", "").lower() == "boss":
        d.rectangle([x0, y0, x0 + 6, y0 + bh], fill=CRIMSON)

    for i, ln in enumerate(lines):
        bb = d.textbbox((0, 0), ln, font=FONT_SUB)
        tw = bb[2] - bb[0]
        d.text(((W - tw) // 2 - bb[0], y0 + pad_y + i * line_h - bb[1]), ln, font=FONT_SUB, fill=IVORY)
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
    subs = cues["subtitles"]
    ux_cards = ep.get("ux_cards", [])
    hook = ep.get("hook_pill")
    use_pb = (ep.get("visual_style", "perfect_blue").lower() != "clean")
    lighting_mood = ep.get("lighting_mood", "twilight").lower()

    # Determine crimson danger timeline (shots with speaker_mood == "crimson", or Boss lines before first fix)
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
        # Default: crimson during boss problem shots, calm teal during nina_cu_explain fix!
        return 0.0 if active.get("cam") == "nina_cu_explain" else 0.85

    sub_layers = []
    for s in subs:
        # Always clean lower-chest Criterion pill position so face & top negative space stay 100% clear!
        sub_layers.append(build_subtitle_layer(s, y_top=1495))

    hook_full = build_hook_title(hook, 1.0) if hook else None
    qa_targets = [max(1, min(total_frames, int(total_frames * p))) for p in (0.04, 0.20, 0.37, 0.56, 0.78, 0.93)]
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

        if use_pb:
            im_graded = apply_perfect_blue_optical_pass(im_raw, crimson_weight=crimson_weight_at(t))
        else:
            im_graded = im_raw

        im = im_graded.convert("RGBA")

        if hook:
            hst, hen = float(hook.get("start", 0.0)), float(hook.get("end", 2.25))
            if hst <= t <= hen:
                rem = hen - t
                im.alpha_composite(build_hook_title(hook, max(0.0, rem / 0.15)) if rem < 0.15 else hook_full)

        for card in ux_cards:
            ov = build_floating_ux_card(card, t)
            if ov is not None:
                im.alpha_composite(ov)

        for sub, layer in zip(subs, sub_layers):
            if float(sub["start"]) <= t <= float(sub["end"]):
                im.alpha_composite(layer)
                break

        rgb = im.convert("RGB")
        # Apply animated 35mm cel film grain AFTER overlays so typography feels printed on the film!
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
