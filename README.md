<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/showcase/hero_banner_dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="./docs/showcase/hero_banner_light.png" />
  <img src="./docs/showcase/hero_banner_dark.png" width="100%" alt="3D UX Studio — Declarative Headless Blender + Python Animation Engine" />
</picture>

<br /><br />

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Blender_5.3-Headless_EEVEE-E87D0D?style=for-the-badge&logo=blender&logoColor=white" alt="Blender" />
  <img src="https://img.shields.io/badge/VRoid-VRM_0.0-FF6B9D?style=for-the-badge&logo=v&logoColor=white" alt="VRM 0.0" />
  <img src="https://img.shields.io/badge/FFmpeg-48kHz_%2B_H.264-007808?style=for-the-badge&logo=ffmpeg&logoColor=white" alt="FFmpeg" />
  <img src="https://img.shields.io/badge/License-MIT-F7BE54?style=for-the-badge" alt="MIT License" />
</p>

<p>
  <a href="#-declarative-input--live-3d-output"><b>Live Demo</b></a> &nbsp;&bull;&nbsp;
  <a href="#-5-camera-headless-cinema-rig"><b>5-Camera Rig</b></a> &nbsp;&bull;&nbsp;
  <a href="#-iterative-engineering-evolution"><b>Case Study</b></a> &nbsp;&bull;&nbsp;
  <a href="#-system-architecture"><b>Architecture</b></a> &nbsp;&bull;&nbsp;
  <a href="#-render-benchmarks"><b>Benchmarks</b></a> &nbsp;&bull;&nbsp;
  <a href="#-quickstart"><b>Quickstart</b></a>
</p>

</div>

---

## Declarative Input &rarr; Live 3D Output

Instead of spending days keyframing in Blender's GUI—or fighting frame-to-frame hallucinations in 2D AI image generators—every episode is authored as a **compact `episode.json` spec** and built headlessly in 3 commands:

<table width="100%">
<tr>
  <td width="58%" valign="top">
    <h4>1. Author a Tiny <code>episode.json</code> Spec</h4>

```json
{
  "lighting_mood": "twilight",
  "monitor_ui_png": "./assets/ep01_8plans_screen.png",
  "hook_pill": {
    "kicker": "EP 01 · UX PSYCHOLOGY",
    "text": "Why more options kill sales."
  },
  "shots": [
    { "start_sec": 0.0,  "cam": "boss_speaker",    "posture": "typing" },
    { "start_sec": 7.8,  "cam": "ots_monitor",     "posture": "idle"   },
    { "start_sec": 10.4, "cam": "boss_speaker",    "rack_to_nina": [10.6, 14.5] },
    { "start_sec": 15.6, "cam": "nina_cu_explain", "look": "camera" }
  ],
  "ux_cards": [
    {
      "badge": "HICK'S LAW",
      "title": "Simplify to boost sign-ups",
      "before_stat": "8 Plans", "after_stat": "3 Plans",
      "switch_sec": 22.75
    }
  ]
}
```

<details>
<summary><b>Inspect full Episode 1 config (<code>episodes/ep01_hicks_law/episode.example.json</code>)</b></summary>
<br />
See the complete annotated timing, dialogue, mood timeline, and floating card schema in <a href="./episodes/ep01_hicks_law/episode.example.json"><code>episodes/ep01_hicks_law/episode.example.json</code></a>.
</details>

  </td>
  <td width="42%" align="center" valign="middle">
    <h4>2. Headless 1080&times;1920 3D Output</h4>
    <img src="./docs/showcase/ep01_preview.gif" width="290" alt="Episode 1 Hick's Law Live 3D Output" />
    <br />
    <sub><i>Live highlight reel: Bouncing 3-bar EQ &rarr; OTS 8-Plan Monitor &rarr; Continuous Rack Focus &rarr; Floating Elevated UX Card</i></sub>
  </td>
</tr>
</table>

---

## 5-Camera Headless Cinema Rig

Every camera angle is programmatically placed, focus-locked, and animated with subtle breathing push-in drift via `add_living_camera_drift()`—eliminating static "security camera" cuts while keeping 100% spatial desk continuity across vertical `9:16` framing:

<div align="center">
  <img src="./docs/showcase/camera_rig_5panel.jpg" width="100%" alt="5-Camera Headless Cinema Rig Gallery" />
</div>

---

## Iterative Engineering Evolution

Built as a real-world **Design Technologist case study**: every animation, lighting, visual-hierarchy, and thermal bottleneck was diagnosed on real test renders and solved permanently inside the reusable engine.

<div align="center">
  <img src="./docs/showcase/evolution_v1_to_ep01.jpg" width="100%" alt="Iterative Engineering Evolution from v1 Baseline to Episode 1 Production" />
</div>

<br />

<details>
<summary><b>View Episode 1 Full 6-Panel Automated QA Contact Sheet</b></summary>
<br />
<div align="center">
  <img src="./docs/showcase/ep01_storyboard_qa.jpg" width="88%" alt="Episode 1 6-Panel Storyboard QA Contact Sheet" />
  <br />
  <sub><i>Auto-generated on every composite pass to verify Hook Card spacing, torso turn, Rack Focus, BEFORE &rarr; THE FIX amber highlight, and face-safe caption placement in a single glance.</i></sub>
</div>
</details>

---

## System Architecture

```mermaid
flowchart LR
    A["episode.json<br/>(Dialogue, Moods, Shots, UX Cards)"] --> B["prepare_nina_audio.py<br/>Boss Intercom EQ + Chime<br/>+ Office Ambience (-28 dB)"]
    V["Raw Voice Track<br/>(.mp3 / .wav)"] --> B
    B --> C["master_48k.wav + cues.json<br/>(30 fps LED & Speech Envelopes)"]
    C --> D["render_nina_episode.py<br/>Headless Blender 5.3 EEVEE<br/>Mixamo Retarget + Mood Engine<br/>+ Rack Focus + Bouncing EQ"]
    A --> D
    S["Locked 3D Office (.blend)<br/>+ Mixamo Clips (.fbx)"] --> D
    D --> E["810x1440 JPEG Sequence<br/>(--stills / --video / --patch)"]
    E --> F["composite_nina_episode.py<br/>Lanczos 1080x1920 + Hook Card<br/>+ Elevated Above-Head UX Cards<br/>+ Face-Safe Bold Captions"]
    C --> F
    F --> G["Final Short (.mp4)<br/>1080x1920 · 30fps · 48kHz AAC<br/>+ 6-Panel QA Sheet (.jpg)"]
```

---

## Core Engineering Pillars

<table>
<tr>
  <td width="50%" valign="top">
    <h4>1. Persistent VRoid Mood &amp; Phoneme Engine</h4>
    <p><code>scripts/vrm_mood_engine.py</code> eliminates stiff 3D acting with four coupled systems:</p>
    <ul>
      <li><b>Emotional State Machine:</b> 8 grounded presets (<code>working_focused</code>, <code>relieved_happy</code>, <code>bracing_suspicious</code>, <code>upset_exasperated</code>, <code>flat_deadpan</code> w/ dimmed eye sparkles, etc.) persist cleanly across cuts with 12&ndash;16f cubic builds—never resetting to blank mannequin neutral.</li>
      <li><b>Wide-Open Mobile Phoneme Visemes:</b> Text+audio grapheme aligner maps English dialogue onto distinct <code>A/I/U/E/O/Close</code> shape keys, guarantees vertical jaw legibility on narrow vowels, caps bilabial <code>M/B/P</code> closures to &le;2 frames, and mutes resting frown shapes during speech.</li>
      <li><b>Non-Destructive Blinks:</b> Layers irregular off-beat and slow exhausted blinks via <code>max(mood_close, blink)</code> so half-lidded deadpan eyes never pop open after blinking.</li>
      <li><b>Living Secondary Physics:</b> Continuous 0.25 Hz chest/shoulder breathing, speech-synced micro-nods, eye-bone gaze leads, subtle 12.5&deg; torso turns toward the speaker (auto-locked to 0&deg; while typing), and velocity-lagged <code>J_Sec_Hair*</code> ponytail follow-through.</li>
    </ul>
  </td>
  <td width="50%" valign="top">
    <h4>2. World-Delta Mixamo &rarr; VRM Retargeting</h4>
    <p><code>scripts/render_nina_episode.py</code> retargets standard <code>Without Skin</code> Mixamo FBX mocap directly onto VRoid VRM 0.0 skeletons in pure quaternion math:</p>
    <ul>
      <li>Computes exact world-space rest-to-animated deltas <code>dw = m_anim_world @ m_rest_world.inverted()</code> and solves parent&rarr;child onto the VRM rest hierarchy—eliminating classic candy-wrapper wrist twists.</li>
      <li>Uses a seamless <b>home-row ping-pong loop</b> on <code>Typing.fbx</code> and enforces <b>cut-boundary posture switches</b> (<code>typing</code> &harr; <code>idle</code>) so hands stay centered on compact keycaps and never clip through the desk.</li>
    </ul>
    <h4>3. Elevated Dark-Mode UX Design System</h4>
    <p><code>scripts/composite_nina_episode.py</code> pairs 3D camera framing with a custom 8pt-grid Apple/Linear Monochrome + Single Warm Amber (<code>#F7BE54</code>) overlay system:</p>
    <ul>
      <li><b>Dark-on-Dark Separation:</b> Elevated charcoal surfaces (<code>#20232E</code>), 30% luminous rim hairlines, and solid warm-amber pill badges ensure instant mobile legibility over dark twilight skylines.</li>
      <li><b>Smart Caption Avoidance:</b> Automatically shifts bold outlined captions below the speaker's chin whenever an above-head UX card is active—zero face overlap.</li>
    </ul>
  </td>
</tr>
</table>

---

## Render Benchmarks

Benchmarked on an Apple Silicon MacBook rendering 606 frames (`20.2s` @ `30 fps`, `1080×1920` output) in headless Blender 5.3 EEVEE:

| Iteration | Render Strategy & Optimizations | Wall Time | Speedup |
| :--- | :--- | :---: | :---: |
| **v1 Baseline** | Per-frame `write_still=True` Python loop, 58 individual keycap meshes, 6 shadow lights, 12 samples PNG | `31m 47s` | `1.0×` |
| **v2 Engine** | Single `render(animation=True)` + `timeline_markers`, merged 1-mesh keyboard, accent shadows off, 10 samples | `11m 42s` | `2.7×` |
| **v3 Polish** | Added Contact AO shaders, smooth subdivided props, ponytail physics, breathing, phoneme visemes | `12m 26s` | `2.6×` |
| **v4 Cool-Laptop** | Disabled raytraced Fast GI, AO `samples=4`, `taa_render_samples=6`, `75%` (`810×1440`) JPEG q=95 &rarr; Lanczos `1080×1920` | **`4m 53s`** | **`6.5×`** |
| **v5 Patch Mode** | Partial range `--patch START:END` re-rendering only modified shots (~107 frames) | **`0m 46s`** | **`41.4×`** |

---

## Quickstart

### Prerequisites
- **Blender 5.3+** (headless CLI with official `VRM format` extension)
- **Python 3.10+** + `pip install -r requirements.txt` (`Pillow`)
- **FFmpeg** (H.264 / 48 kHz AAC)
- Your own local VRoid `.vrm` studio scene (`.blend`), Mixamo `Without Skin` `.fbx` clips (`Typing.fbx`, `Sitting Idle.fbx`), and dialogue audio (`.mp3` / `.wav`)

### 3-Command Episode Build
```bash
# 1. Master 48 kHz stereo audio (Boss intercom EQ + chime + room tone) & generate cues.json
python3 scripts/prepare_nina_audio.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --out-dir /tmp/ep01

# 2a. Fast 10-second 6-Still QA Gate before full render
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --out-dir /tmp/ep01/render --stills

# 2b. Cool-Laptop Full Animation Render (~4–7 min) — or `--patch 88:161` (~35s) for shot tweaks!
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --out-dir /tmp/ep01/render --video

# 3. Composite final 1080x1920 MP4 + Elevated Above-Head UX Cards + Bold Captions + 6-Panel QA Sheet
python3 scripts/composite_nina_episode.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --frames /tmp/ep01/render/frames \
  --audio /tmp/ep01/master_48k.wav \
  --out /tmp/ep01/ep01_final.mp4 \
  --qa-out /tmp/ep01/ep01_qa.jpg
```

---

## Repository Structure

```text
3d-ux-studio/
├── scripts/
│   ├── prepare_nina_audio.py       # Boss speakerphone EQ, intercom chime, room ambience & cues.json
│   ├── vrm_mood_engine.py          # VRoid Mood State Machine, phoneme aligner, breathing & hair physics
│   ├── render_nina_episode.py      # Headless Blender 5.3 episode runner (--stills / --video / --patch)
│   └── composite_nina_episode.py   # Lanczos upscale, elevated Apple/Linear UX cards, captions & QA sheet
├── episodes/
│   └── ep01_hicks_law/
│       └── episode.example.json    # Complete declarative episode spec for Episode 1 (Hick's Law)
├── docs/
│   └── showcase/                   # Adaptive dark/light Hero Banners, Evolution Strip, 5-Cam Gallery & GIF
├── requirements.txt
├── .gitignore                      # Keeps private .vrm/.blend/.fbx and raw audio/video out of Git
└── LICENSE
```

---

<div align="center">
  <sub>Designed &amp; engineered with Python, Blender EEVEE, VRoid Studio, and FFmpeg by <b>Farhana Mahbuba</b>.</sub>
</div>
