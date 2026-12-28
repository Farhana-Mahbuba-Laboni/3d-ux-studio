"""Audio mastering and cue generator for 3D UX Shorts.

Reads an episode.json config and outputs:
  - master_48k.wav (48 kHz stereo: Boss speakerphone EQ, zero-delay intercom chime,
    clean Nina voice, UI slash/pop SFX synced to UX overlays, office ambience,
    and optional low-volume lo-fi bed)
  - cues.json (30 fps boss_led_frames, nina_lipsync envelope, shifted subtitles and windows)

Usage:
  python3 prepare_nina_audio.py --episode /tmp/ep02/episode.json --out-dir /tmp/ep02
"""
import argparse
import json
import math
import os
import random
import struct
import subprocess
import wave

SR = 48000
FPS = 30


def read_wav_f32(path):
    with wave.open(path, "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    vals = struct.unpack(f"<{len(raw)//2}h", raw)
    return [v / 32768.0 for v in vals]


def write_wav_stereo(path, samples_l, samples_r):
    n = len(samples_l)
    out = bytearray(n * 4)
    for i in range(n):
        lv = max(-32767, min(32767, int(samples_l[i] * 32767.0)))
        rv = max(-32767, min(32767, int(samples_r[i] * 32767.0)))
        struct.pack_into("<hh", out, i * 4, lv, rv)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(out)


def smooth_mask(t_orig, windows, fade=0.025):
    m = 0.0
    for a, b in windows:
        if a - fade <= t_orig <= b + fade:
            v = 1.0
            if t_orig < a:
                v = (t_orig - (a - fade)) / fade
            elif t_orig > b:
                v = ((b + fade) - t_orig) / fade
            m = max(m, max(0.0, min(1.0, v)))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    with open(args.episode, "r") as f:
        ep = json.load(f)

    src_audio = ep["audio_path"]
    # Zero-delay Frame-0 Shorts pacing: speech starts at ~0.05s, tight 0.18s loopable ending
    lead_in = float(ep.get("lead_in_sec", 0.05))
    tail_pad = float(ep.get("tail_pad_sec", 0.18))
    amb_path = ep.get("ambience_path")
    amb_db = float(ep.get("ambience_db", -28.0))
    music_path = ep.get("music_path")
    music_db = float(ep.get("music_db", -26.0))

    raw_wav = os.path.join(args.out_dir, "raw_48k.wav")
    spk_wav = os.path.join(args.out_dir, "boss_spk_48k.wav")

    subprocess.run(
        ["ffmpeg", "-y", "-i", src_audio, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", raw_wav],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", raw_wav,
            "-af", "highpass=f=380,lowpass=f=3200,equalizer=f=1500:t=q:w=1.2:g=4.0,acompressor=threshold=-22dB:ratio=3.5:attack=5:release=60,volume=1.18",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", spk_wav,
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    raw_s = read_wav_f32(raw_wav)
    spk_s = read_wav_f32(spk_wav)
    orig_n = len(raw_s)
    orig_dur = orig_n / SR

    dialogue = ep["dialogue"]
    boss_wins = [(float(d["start"]), float(d["end"])) for d in dialogue if d["speaker"].lower() == "boss"]
    nina_wins = [(float(d["start"]), float(d["end"])) for d in dialogue if d["speaker"].lower() != "boss"]

    total_dur = lead_in + orig_dur + tail_pad
    total_n = int(round(total_dur * SR))
    total_frames = int(math.ceil(total_dur * FPS))
    lead_n = int(round(lead_in * SR))

    boss_track = [0.0] * total_n
    nina_track = [0.0] * total_n
    for i in range(orig_n):
        t = i / SR
        bm = smooth_mask(t, boss_wins)
        nm = 1.0 - bm
        idx = lead_n + i
        if idx < total_n:
            boss_track[idx] = spk_s[i] * bm
            nina_track[idx] = raw_s[i] * nm

    sfx_track = [0.0] * total_n

    def add_beep(start_t, freq, dur, amp=0.12):
        s0 = int(start_t * SR)
        sn = int(dur * SR)
        for k in range(sn):
            if 0 <= s0 + k < total_n:
                tk = k / SR
                env = math.sin(math.pi * (k / sn)) ** 0.65
                sfx_track[s0 + k] += (math.sin(math.tau * freq * tk) + 0.18 * math.sin(math.tau * freq * 2.0 * tk)) * env * amp

    def add_ui_pop(start_t, freq_lo=420.0, freq_hi=680.0, dur=0.075, amp=0.08):
        """Subtle tactile pop when an editorial UX title appears."""
        s0 = int(start_t * SR)
        sn = int(dur * SR)
        phase = 0.0
        for k in range(sn):
            if 0 <= s0 + k < total_n:
                p = k / max(1, sn - 1)
                f = freq_lo + (freq_hi - freq_lo) * (1.0 - (1.0 - p) ** 2)
                phase += math.tau * f / SR
                env = math.sin(math.pi * p) * ((1.0 - p) ** 0.5)
                sfx_track[s0 + k] += math.sin(phase) * env * amp

    def add_crimson_slash_sfx(start_t, dur=0.14, amp=0.095):
        """Crisp subtle 90s film-wipe / ink slash + warm harmonic resolve on switch_sec."""
        s0 = int(start_t * SR)
        sn = int(dur * SR)
        rng = random.Random(int(start_t * 1000))
        prev = 0.0
        for k in range(sn):
            if 0 <= s0 + k < total_n:
                p = k / max(1, sn - 1)
                # Filtered crisp paper/brush whoosh
                white = rng.uniform(-1.0, 1.0)
                bp = white - prev * 0.65
                prev = white * 0.55 + prev * 0.45
                env = (math.sin(math.pi * p) ** 1.3) * (1.0 - 0.35 * p)
                # Tiny warm bell resolve at end of slash
                tk = k / SR
                bell = math.sin(math.tau * 784.0 * tk) * math.exp(-tk * 22.0) * 0.45
                sfx_track[s0 + k] += (bp * 0.38 * env + bell) * amp

    # Quick intercom chime layered UNDER opening word (zero pre-speech delay!)
    if boss_wins:
        add_beep(0.02, 660.0, 0.07, amp=0.09)
        add_beep(0.09, 880.0, 0.09, amp=0.10)
        add_beep(lead_in + boss_wins[-1][1] + 0.04, 520.0, 0.06, amp=0.06)

    # Cozy soft mechanical keyboard typing SFX during any shot with "posture": "typing"
    def add_key_click(start_t, pitch_hz=1850.0, amp=0.055):
        s0 = int(start_t * SR)
        sn = int(0.024 * SR)
        rng_k = random.Random(int(start_t * 10000))
        prev = 0.0
        for k in range(sn):
            if 0 <= s0 + k < total_n:
                tk = k / SR
                # Soft tactile switch thock (low thump + muted crisp top click)
                noise = rng_k.uniform(-1.0, 1.0)
                hp = noise - prev * 0.72
                prev = noise * 0.5 + prev * 0.5
                thock = math.sin(math.tau * 310.0 * tk) * math.exp(-tk * 145.0) * 0.55
                tick = (math.sin(math.tau * pitch_hz * tk) * 0.35 + hp * 0.45) * math.exp(-tk * 260.0)
                sfx_track[s0 + k] += (thock + tick) * amp

    shots_cfg = ep.get("shots", [])
    if ep.get("typing_sfx", True) and shots_cfg:
        rng_t = random.Random(404)
        for si, sh in enumerate(shots_cfg):
            if sh.get("posture") != "typing":
                continue
            t_start = float(sh.get("start_sec", 0.0)) + 0.14
            t_end = (float(shots_cfg[si + 1]["start_sec"]) if si + 1 < len(shots_cfg) else total_dur) - 0.12
            cur = t_start
            while cur < t_end:
                # Natural human typing bursts (tiny irregular intervals + occasional brief thought pause)
                add_key_click(cur, pitch_hz=rng_t.uniform(1500.0, 2200.0), amp=rng_t.uniform(0.036, 0.062))
                step_dt = rng_t.uniform(0.085, 0.165)
                if rng_t.random() < 0.16:
                    step_dt += rng_t.uniform(0.18, 0.32)
                cur += step_dt

    # Sync crisp subtle SFX to Option B UX title entrances and crimson slash switches
    for card in ep.get("ux_cards", []):
        cst = float(card["start"]) + lead_in
        add_ui_pop(cst)
        sw = card.get("switch_sec")
        if sw is not None:
            sw_t = float(sw) + lead_in
            if sw_t <= float(card["end"]) + lead_in:
                add_crimson_slash_sfx(sw_t)

    # Office room ambience
    amb_l = [0.0] * total_n
    amb_r = [0.0] * total_n
    if amb_path and os.path.exists(amb_path):
        amb_wav = os.path.join(args.out_dir, "amb_48k.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", amb_path, "-t", f"{total_dur:.3f}",
             "-af", "highpass=f=60,lowpass=f=4200", "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", amb_wav],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        amb_s = read_wav_f32(amb_wav)
        peak_amb = max((abs(x) for x in amb_s), default=1.0) or 1.0
        gain = (10.0 ** (amb_db / 20.0)) / peak_amb
        for i in range(min(total_n, len(amb_s))):
            fade = min(1.0, i / (SR * 0.15)) * min(1.0, (total_n - i) / (SR * 0.12))
            val = amb_s[i] * gain * fade
            amb_l[i] = val
            amb_r[i] = val

    # Optional quiet background lo-fi music track (-26 dB)
    if music_path and os.path.exists(music_path):
        mus_wav = os.path.join(args.out_dir, "music_48k.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-stream_loop", "-1", "-i", music_path, "-t", f"{total_dur:.3f}",
             "-af", "highpass=f=50,lowpass=f=6500", "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", mus_wav],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        mus_s = read_wav_f32(mus_wav)
        peak_m = max((abs(x) for x in mus_s), default=1.0) or 1.0
        mgain = (10.0 ** (music_db / 20.0)) / peak_m
        for i in range(min(total_n, len(mus_s))):
            fade = min(1.0, i / (SR * 0.25)) * min(1.0, (total_n - i) / (SR * 0.20))
            val = mus_s[i] * mgain * fade
            amb_l[i] += val
            amb_r[i] += val

    master_l = [0.0] * total_n
    master_r = [0.0] * total_n
    for i in range(total_n):
        ml = nina_track[i] * 0.96 + boss_track[i] * 0.86 + sfx_track[i] * 0.90 + amb_l[i]
        mr = nina_track[i] * 0.96 + boss_track[i] * 1.02 + sfx_track[i] * 1.00 + amb_r[i]
        master_l[i] = math.tanh(ml * 1.05) * 0.94
        master_r[i] = math.tanh(mr * 1.05) * 0.94

    master_wav = os.path.join(args.out_dir, "master_48k.wav")
    write_wav_stereo(master_wav, master_l, master_r)

    win_samps = int(SR / FPS)
    boss_rms_all, nina_rms_all = [], []
    for fr in range(total_frames):
        s0 = fr * win_samps
        s1 = min(total_n, s0 + win_samps)
        if s1 <= s0:
            boss_rms_all.append(0.0)
            nina_rms_all.append(0.0)
            continue
        boss_rms_all.append(math.sqrt(sum(boss_track[k] ** 2 for k in range(s0, s1)) / (s1 - s0)))
        nina_rms_all.append(math.sqrt(sum(nina_track[k] ** 2 for k in range(s0, s1)) / (s1 - s0)))

    b_peak = max(boss_rms_all) or 1.0
    boss_led_frames = []
    nina_lipsync = []
    for fr in range(total_frames):
        t = fr / FPS
        t_orig = t - lead_in
        if 0.02 <= t <= 0.18 and boss_wins:
            led = 1.0
        elif any(a <= t_orig <= b for a, b in boss_wins):
            norm = min(1.0, (boss_rms_all[fr] / (b_peak * 0.65)) ** 0.65)
            led = 0.25 + 0.75 * norm
        else:
            led = 0.06
        boss_led_frames.append(round(led, 3))

        active_win = next(((a, b) for a, b in nina_wins if a <= t_orig <= b), None)
        if not active_win:
            nina_lipsync.append({"A": 0.0, "I": 0.0, "U": 0.0, "E": 0.0, "O": 0.0})
            continue
        wa_f = max(0, int((active_win[0] + lead_in) * FPS))
        wb_f = min(total_frames - 1, int((active_win[1] + lead_in) * FPS))
        win_peak = max(nina_rms_all[wa_f:wb_f + 1]) or 1.0
        rel = nina_rms_all[fr] / (win_peak + 1e-6)
        if rel < 0.12 or nina_rms_all[fr] < 0.007:
            nina_lipsync.append({"A": 0.0, "I": 0.0, "U": 0.0, "E": 0.0, "O": 0.0})
        else:
            amp = round(min(0.95, max(0.30, (rel ** 0.68) * 0.90)), 3)
            nina_lipsync.append({"A": amp, "I": 0.0, "U": 0.0, "E": 0.0, "O": 0.0})

    subtitles = []
    for d in dialogue:
        item = {
            "start": round(float(d["start"]) + lead_in, 3),
            "end": round(float(d["end"]) + lead_in, 3),
            "speaker": d["speaker"],
            "text": d["text"],
        }
        if d.get("lines"):
            item["lines"] = d["lines"]
        if d.get("hl"):
            item["hl"] = d["hl"]
        if d.get("mood"):
            item["mood"] = d["mood"]
        subtitles.append(item)

    cues = {
        "fps": FPS,
        "duration_sec": round(total_dur, 3),
        "total_frames": total_frames,
        "lead_in_sec": lead_in,
        "boss_windows": [[round(a + lead_in, 3), round(b + lead_in, 3)] for a, b in boss_wins],
        "nina_windows": [[round(a + lead_in, 3), round(b + lead_in, 3)] for a, b in nina_wins],
        "boss_led_frames": boss_led_frames,
        "nina_lipsync": nina_lipsync,
        "subtitles": subtitles,
    }
    cues_json = os.path.join(args.out_dir, "cues.json")
    with open(cues_json, "w") as f:
        json.dump(cues, f)

    print(f"Mastered audio: {master_wav} ({total_dur:.2f}s, {total_frames} frames @ {FPS}fps)")
    print(f"Saved cues: {cues_json}")


if __name__ == "__main__":
    main()
