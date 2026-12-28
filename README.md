<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/showcase/hero_banner_dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="./docs/showcase/hero_banner_light.png" />
  <img src="./docs/showcase/hero_banner_dark.png" width="100%" alt="3D UX Studio: Python and headless Blender EEVEE pipeline for vertical 3D UX Shorts" />
</picture>

<br /><br />

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-2b3137?style=flat-square" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Blender-5.3_EEVEE-2b3137?style=flat-square" alt="Blender 5.3 EEVEE" />
  <img src="https://img.shields.io/badge/License-MIT-2b3137?style=flat-square" alt="MIT License" />
</p>

<p>
  <a href="#how-it-works">Demo</a> &nbsp;&bull;&nbsp;
  <a href="#camera-rig">Camera Rig</a> &nbsp;&bull;&nbsp;
  <a href="#iteration-log">Iteration Log</a> &nbsp;&bull;&nbsp;
  <a href="#pipeline">Pipeline</a> &nbsp;&bull;&nbsp;
  <a href="#benchmarks">Benchmarks</a> &nbsp;&bull;&nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp;&bull;&nbsp;
  <a href="#limitations">Limitations</a>
</p>

</div>

---

## How It Works

I built this pipeline to produce 30-second 3D UX explainers (a designer at her desk talking to an off-screen boss on speakerphone) without spending days hand-keyframing in Blender's UI or fighting frame-to-frame drift in 2D AI video tools.

Each episode is defined by a small `episode.json` file plus a raw voice recording, then compiled into a `1080×1920` vertical MP4 in three commands.

<table width="100%">
<tr>
  <td width="58%" valign="top">
    <h4>1. Episode Config (<code>episode.json</code>)</h4>

```json
{
  "lighting_mood": "twilight",
  "visual_style": "perfect_blue",
  "monitor_ui_png": "./assets/ep01_8plans_screen.png",
  "hook_pill": {
    "kicker": "UX CASE FILE",
    "lines": ["8 PLANS KILLED", "THEIR SIGN-UPS."]
  },
  "shots": [
    { "start_sec": 0.0,  "cam": "nina_hero",       "posture": "typing", "look": "monitor", "typing_end_sec": 2.35, "speaker_mood": "crimson" },
    { "start_sec": 7.55, "cam": "ots_monitor",     "posture": "idle",   "look": "monitor", "speaker_mood": "crimson" },
    { "start_sec": 14.4, "cam": "boss_puck_tight", "posture": "idle",   "look": "camera",  "speaker_mood": "crimson" },
    { "start_sec": 15.4, "cam": "nina_cu_explain", "posture": "idle",   "look": "camera",  "speaker_mood": "teal" }
  ],
  "ux_cards": [
    {
      "mode": "grid_before_to_after",
      "badge": "UX CASE FILE", "law": "HICK'S LAW",
      "title_lines": ["CUT 8 PLANS TO 3."],
      "before_count": 8, "after_count": 3, "highlight_tag": "[ MAIN PICK ]"
    }
  ]
}
```

<details>
<summary>Full Episode 1 example (<code>episodes/ep01_hicks_law/episode.example.json</code>)</summary>
<br />
See the annotated timing, dialogue lines, mood timeline, and UX card config in <a href="./episodes/ep01_hicks_law/episode.example.json"><code>episodes/ep01_hicks_law/episode.example.json</code></a>.
</details>

  </td>
  <td width="42%" align="center" valign="middle">
    <h4>2. Rendered 1080&times;1920 Output</h4>
    <img src="./docs/showcase/ep01_preview.gif" width="290" alt="Episode 1 Hick's Law rendered preview" />
    <br />
    <sub><i>Highlight loop: opening hook &amp; typing turn, over-the-shoulder monitor, glowing glass Lightboard sketch, crimson-to-gold fix reveal, and final smirk.</i></sub>
  </td>
</tr>
</table>

---

## Camera Rig

Nine telephoto cinema cameras are set up in Python inside the locked office scene (`nina_ux_office.blend`): `nina_hero`, `nina_cu_explain`, `nina_cu`, `nina_side_profile`, `desk_overhead_angle`, `boss_speaker` (with optional `focus_on_nina` or `rack_to_nina`), `boss_puck_tight`, `ots_monitor`, and `office_wide`. Every cut adds subtle push-in drift via `add_living_camera_drift()`, while desk props and step-held speakerphone mood colors (`crimson` vs. `teal`) stay physically consistent across angles.

<div align="center">
  <img src="./docs/showcase/camera_rig_5panel.jpg" width="100%" alt="Five fixed camera angles in the locked 3D office scene" />
</div>

---

## Iteration Log

The first test pass took almost 32 minutes on a laptop and had stiff faces, floating props, and clipped fingers. Each subsequent pass targeted a concrete bug caught during frame review and folded the fix back into the scripts.

<div align="center">
  <img src="./docs/showcase/evolution_v1_to_ep01.jpg" width="100%" alt="Progression from v1 baseline to v3 mood pass to Episode 1" />
</div>

<br />

<details>
<summary>View Episode 1 6-panel QA contact sheet</summary>
<br />
<div align="center">
  <img src="./docs/showcase/ep01_storyboard_qa.jpg" width="88%" alt="Episode 1 6-panel QA contact sheet" />
  <br />
  <sub><i>Generated on every composite pass to check hook headline, monitor UI, speakerphone turn, glowing Lightboard sketch, final smirk, and caption clearance before exporting.</i></sub>
</div>
</details>

---

## Pipeline

```mermaid
flowchart LR
    A["episode.json<br/>(dialogue, moods, shots, cards)"] --> B["prepare_nina_audio.py<br/>intercom EQ, chime, room tone"]
    V["Voice Track<br/>(.mp3 / .wav)"] --> B
    B --> C["master_48k.wav + cues.json<br/>(30 fps LED & speech envelopes)"]
    C --> D["render_nina_episode.py<br/>Blender 5.3 EEVEE<br/>Mixamo retarget + mood engine"]
    A --> D
    S["Office Set (.blend)<br/>+ Mixamo Clips (.fbx)"] --> D
    D --> E["810x1440 JPEG frames<br/>(--stills / --video / --patch)"]
    E --> F["composite_nina_episode.py<br/>Lanczos 1080x1920, UX cards,<br/>captions + 6-panel QA sheet"]
    C --> F
    F --> G["Final Short (.mp4)<br/>1080x1920, 30fps, 48kHz AAC"]
```

### Mood state machine & lip-sync (`scripts/vrm_mood_engine.py`)
VRoid characters snap back to blank neutral if shape keys are driven independently per beat. `vrm_mood_engine.py` tracks active mood presets (`working_focused`, `curious_skeptical`, `earnest_explain`, `relieved_happy`, `bracing_suspicious`, `smug_smirk`, `upset_exasperated`, `flat_deadpan`) across cuts using cubic ramps and holds per-shot gaze steady to prevent unwanted eye drift.

For lip-sync, a grapheme-to-viseme aligner combines the written English line with the 30 fps speech RMS envelope to key `A/I/U/E/O/Close` shape keys. Narrow vowels include a vertical jaw component so mouth motion reads clearly on phone screens, bilabial `M/B/P` closures cap at 2 frames, resting frown keys mute during speech, and blinks use `max(mood_close, blink)` so half-lidded expressions stay intact. Secondary motion layers subtle chest breathing (letting Mixamo idle breathing drive naturally without cloth jiggle), smooth mid-shot `look_changes` toward the speakerphone, and velocity-lagged `J_Sec_Hair*` ponytail movement.

### Mixamo to VRM retargeting (`scripts/render_nina_episode.py`)
Standard `Without Skin` Mixamo `.fbx` clips are retargeted onto VRM 0.0 / 1.0 bones using world-space rest-to-animated quaternion deltas (`dw = m_anim_world @ m_rest_world.inverted()`) solved parent-to-child to avoid twisted wrists. Typing loops ping-pong on the home row with `typing_end_sec` key-rest support, and posture changes (`typing` vs. `idle`) only happen on camera cuts so hands never clip through the desk mid-shot.

### 35mm optical pass, glowing Lightboard & captions (`scripts/composite_nina_episode.py`)
The compositor upscales `810×1440` JPEGs to `1080×1920` via Lanczos, applies a 1997 cel-anime 35mm optical pass (subtle `1 px` RGB chromatic fringe, midnight cobalt shadow lift, crimson/teal atmosphere, light-only halation, and animated film grain), and draws transparent above-head **glowing Lightboard** diagrams (`Futura Condensed` headlines, `Menlo` monospace tags, stroke-by-stroke wireframe boxes with 5 fps anime line-boil, crimson `X` slash, and warm gold `[ MAIN PICK ]` loop) synced to acoustic keyboard typing and glass-marker SFX in `prepare_nina_audio.py`, paired with sharp-corner Criterion ivory subtitles.

---

## Benchmarks

Measured on an Apple Silicon MacBook rendering 606 frames (`20.2s` at `30 fps`, final output `1080×1920`) in headless Blender 5.3 EEVEE:

| Pass | Changes Tested | Wall Time | Speedup |
| :--- | :--- | :---: | :---: |
| **v1 Baseline** | Per-frame `write_still=True` Python loop, 58 keycap meshes, 6 shadow lights, 12 samples PNG | `31m 47s` | `1.0×` |
| **v2 Engine** | Single `render(animation=True)` + `timeline_markers`, merged 1-mesh keyboard, accent shadows off, 10 samples | `11m 42s` | `2.7×` |
| **v3 Polish** | Added contact AO shaders, subdivided props, ponytail lag, breathing, phoneme visemes | `12m 26s` | `2.6×` |
| **v4 Cool-Laptop** | Disabled raytraced Fast GI, AO `samples=4`, `taa_render_samples=6`, 75% (`810×1440`) JPEG q=95 &rarr; Lanczos `1080×1920` | **`4m 53s`** | **`6.5×`** |
| **v5 Patch Mode** | Partial range `--patch START:END` re-rendering only edited shots (~107 frames) | **`0m 46s`** | **`41.4×`** |

---

## Quickstart

### Requirements
- Blender 5.3+ with the official `VRM format` extension installed
- Python 3.10+ and `pip install -r requirements.txt` (`Pillow`)
- FFmpeg (`libx264` + `aac`)
- Local assets (not committed to Git): your `.blend` studio scene with a VRM 0.0 character, Mixamo `Without Skin` `.fbx` clips (`Typing.fbx`, `Sitting Idle.fbx`), and voice audio (`.mp3` or `.wav`)

### Run an Episode
```bash
# 1. Process audio (Boss speakerphone EQ, chime, office ambience) and extract cues.json
python3 scripts/prepare_nina_audio.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --out-dir /tmp/ep01

# 2a. Render 6 quick QA stills (~10s) to verify framing and moods before committing to video
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --out-dir /tmp/ep01/render --stills

# 2b. Full render (~4 to 7 min) or re-render specific frame ranges with --patch 88:161 (~35s)
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --out-dir /tmp/ep01/render --video

# 3. Upscale, draw hook/UX cards and captions, mux audio, and save 6-panel QA sheet
python3 scripts/composite_nina_episode.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --frames /tmp/ep01/render/frames \
  --audio /tmp/ep01/master_48k.wav \
  --out /tmp/ep01/ep01_final.mp4 \
  --qa-out /tmp/ep01/ep01_qa.jpg
```

---

## Limitations

- **Bring your own assets:** Private `.vrm` models, `.blend` scenes, Mixamo `.fbx` clips, and voice audio are excluded via `.gitignore`. Paths in `episode.example.json` need to point to your local files.
- **Tested environment:** Built and benchmarked on macOS (Apple Silicon Metal) with Blender 5.3. Font paths in `composite_nina_episode.py` default to macOS system fonts (`Avenir Next.ttc`) with fallback to Pillow's default font if unavailable on Linux/Windows.
- **English heuristic lip-sync:** `align_dialogue_visemes()` uses English spelling-to-viseme rules coupled to audio RMS rather than forced phonetic alignment. It holds up well at mobile sizes, though non-English lines or fast tongue-twisters will look less exact.
- **Headless VRM add-on quirk:** In headless Blender, calling `bpy.ops.wm.read_factory_settings()` disables installed extensions including `VRM format`. The runner opens the template `.blend` directly instead.

---

## Repository Layout

```text
3d-ux-studio/
├── scripts/
│   ├── prepare_nina_audio.py       # Boss intercom EQ, chime, room tone & cues.json
│   ├── vrm_mood_engine.py          # VRoid mood state machine, visemes, breathing & hair lag
│   ├── render_nina_episode.py      # Headless Blender 5.3 runner (--stills / --video / --patch)
│   └── composite_nina_episode.py   # Lanczos upscale, UX cards, captions & 6-panel QA sheet
├── episodes/
│   └── ep01_hicks_law/
│       └── episode.example.json    # Annotated Episode 1 (Hick's Law) config
├── docs/
│   └── showcase/                   # Dark/light banners, iteration strip, 5-cam gallery & GIF
├── requirements.txt
├── .gitignore
└── LICENSE
```

---

## License

- **Source code (`scripts/`, `episodes/`):** [MIT License](./LICENSE).
- **Characters & artwork (`docs/showcase/`):** **All Rights Reserved** (&copy; 2026 Farhana Mahbuba). The MIT license does not apply to character designs, Nina's visual likeness, 3D office renders, or showcase media; these may not be reused, redistributed, or used for AI/ML training without written permission. See [docs/showcase/LICENSE.txt](./docs/showcase/LICENSE.txt).

---

<div align="center">
  <sub>Built by <b>Farhana Mahbuba</b> · Code: MIT · Artwork &amp; Characters: All Rights Reserved</sub>
</div>
