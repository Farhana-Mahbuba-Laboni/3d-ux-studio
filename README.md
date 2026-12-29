<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./docs/showcase/hero_banner_dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="./docs/showcase/hero_banner_light.png" />
  <img src="./docs/showcase/hero_banner_dark.png" width="100%" alt="3D UX Studio: local Python and headless Blender EEVEE pipeline for vertical 3D shorts" />
</picture>

<br /><br />

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-2b3137?style=flat-square" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Blender-5.3_EEVEE-2b3137?style=flat-square" alt="Blender 5.3 EEVEE" />
  <img src="https://img.shields.io/badge/License-MIT-2b3137?style=flat-square" alt="MIT License" />
</p>

<p>
  <a href="#why-i-built-this">Why</a> &nbsp;&bull;&nbsp;
  <a href="#how-it-works">Demo</a> &nbsp;&bull;&nbsp;
  <a href="#pipeline">Pipeline</a> &nbsp;&bull;&nbsp;
  <a href="#camera-rig">Cameras</a> &nbsp;&bull;&nbsp;
  <a href="#iteration-log">Iterations</a> &nbsp;&bull;&nbsp;
  <a href="#benchmarks">Benchmarks</a> &nbsp;&bull;&nbsp;
  <a href="#quickstart">Quickstart</a>
</p>

</div>

---

## Why I Built This

When I tried making 30-second animated reels with 2D AI still frames, I spent more time re-rolling hallucinated frames than actually writing or designing. I wanted a deterministic, local workflow where the character, lighting, and room stay physically consistent across every cut.

**3D UX Studio** turns a small declarative `episode.json` file and a voice track into a `1080×1920` vertical MP4 using headless **Blender 5.3 EEVEE**, **VRoid Studio** (`.vrm`), **Mixamo** (`.fbx`), and **Python**.

> **Scope note:** This repo open-sources the **workflow engine** (audio cue extraction, Mixamo-to-VRM retargeting, persistent mood/viseme state machine, fast patch rendering) plus a clean neutral starter compositor so you can plug in your own character and visual identity. Character models, `.blend` sets, voices, and final show art direction remain private.

---

## How It Works

<table width="100%">
<tr>
  <td width="58%" valign="top">
    <h4>1. Episode Config (<code>episode.json</code>)</h4>

```json
{
  "lighting_mood": "twilight",
  "monitor_ui_png": "./assets/sample_monitor_ui.png",
  "hook_pill": {
    "kicker": "UX CASE STUDY",
    "lines": ["TOO MANY OPTIONS", "SLOW USERS DOWN."]
  },
  "shots": [
    { "start_sec": 0.0,  "cam": "nina_hero",       "posture": "typing", "typing_end_sec": 2.2 },
    { "start_sec": 2.75, "cam": "ots_monitor",     "posture": "idle",   "look": "monitor" },
    { "start_sec": 5.55, "cam": "boss_puck_tight", "posture": "idle",   "speaker_mood": "crimson" },
    { "start_sec": 7.20, "cam": "nina_cu_explain", "posture": "idle",   "speaker_mood": "teal" }
  ],
  "ux_cards": [
    {
      "badge": "HICK'S LAW",
      "title": "Fewer choices = faster decisions",
      "before_stat": "8 Options", "after_stat": "3 Options",
      "switch_sec": 8.8
    }
  ]
}
```

<details>
<summary>Full annotated schema (<code>episodes/ep01_hicks_law/episode.example.json</code>)</summary>
<br />
See the complete declarative timing, dialogue, mood timeline, mid-shot <code>look_changes</code>, and card config in <a href="./episodes/ep01_hicks_law/episode.example.json"><code>episodes/ep01_hicks_law/episode.example.json</code></a>.
</details>

  </td>
  <td width="42%" align="center" valign="middle">
    <h4>2. Example Output (Episode 1)</h4>
    <img src="./docs/showcase/ep01_preview.gif" width="290" alt="Rendered output preview built with this local Blender and Python workflow" />
    <br />
    <sub><i>Example episode rendered locally with this workflow (paired with a custom private studio style pass).</i></sub>
  </td>
</tr>
</table>

---

## Pipeline

```mermaid
flowchart TD
    subgraph S1["1 · Audio & Cues"]
        direction LR
        A["episode.json"] --> P["prepare_nina_audio.py"]
        V["Voice Track"] --> P
        P --> C["master_48k.wav + cues.json"]
    end

    subgraph S2["2 · Headless Blender Render"]
        direction LR
        S["Studio .blend + Mixamo .fbx"] --> R["render_nina_episode.py"]
        C --> R
        R --> F["810×1440 JPEG Frames"]
    end

    subgraph S3["3 · Composite & Export"]
        direction LR
        F --> M["composite_nina_episode.py"]
        M --> O["1080×1920 MP4 + 6-Panel QA"]
    end
```

### Key modules
- **Audio mastering & cue extraction (`scripts/prepare_nina_audio.py`):** Applies speakerphone EQ (`380 Hz–3.2 kHz`) to off-screen Boss lines, layers optional keyboard typing SFX synced to `typing_end_sec` and quiet room tone, and exports 30 fps speech RMS + speaker LED envelopes to `cues.json`.
- **Mood state machine & lip-sync (`scripts/vrm_mood_engine.py`):** Holds persistent VRoid moods (`working_focused`, `curious_skeptical`, `earnest_explain`, `relieved_happy`, `bracing_suspicious`, `smug_smirk`, `flat_deadpan`) across cuts via cubic ramps instead of snapping to blank neutral. Couples a grapheme-to-viseme aligner with 30 fps speech RMS, caps bilabial `M/B/P` closures at 2 frames, mutes resting frown shapes during speech, and layers ponytail velocity lag.
- **Mixamo-to-VRM retargeting (`scripts/render_nina_episode.py`):** Retargets Mixamo `Without Skin` `.fbx` clips onto VRM 0.0 / 1.0 armatures using world-space quaternion deltas (`dw = m_anim_world @ m_rest_world.inverted()`) solved parent-to-child. Supports mid-shot `look_changes`, `typing_end_sec` key-rest, step-held speaker mood colors, and `--patch START:END` partial re-renders.
- **Starter compositor (`scripts/composite_nina_episode.py`):** Lanczos-upscales `810×1440` EEVEE frames to `1080×1920`, renders clean neutral hook/info overlays and speaker-coded subtitles, exports a 6-panel QA contact sheet, and muxes H.264 + 48 kHz AAC via FFmpeg.

---

## Camera Rig

Nine telephoto cameras are defined in Python inside the locked studio scene (`nina_hero`, `nina_cu_explain`, `nina_cu`, `nina_side_profile`, `desk_overhead_angle`, `boss_speaker`, `boss_puck_tight`, `ots_monitor`, and `office_wide`). Each shot picks a camera by name in `episode.json` and adds gentle push-in drift via `add_living_camera_drift()` while keeping props locked to the same world coordinates.

<div align="center">
  <img src="./docs/showcase/camera_rig_gallery.jpg" width="100%" alt="Six of the nine locked camera angles in the 3D studio scene" />
</div>

---

## Iteration Log

The first test pass took almost 32 minutes on a laptop and had stiff faces, floating props, and clipped clothing. Each version targeted specific render-time or rigging issues caught in frame review and folded the fixes directly into the scripts.

<div align="center">
  <img src="./docs/showcase/evolution_v1_to_v3.jpg" width="100%" alt="Pipeline progression from v1 baseline to v2 mood pass to v3 final pipeline" />
</div>

<br />

<details>
<summary>View 6-panel QA contact sheet generated on export</summary>
<br />
<div align="center">
  <img src="./docs/showcase/ep01_storyboard_qa.jpg" width="88%" alt="6-panel QA contact sheet verifying framing, overlays, and captions" />
  <br />
  <sub><i>Generated automatically on every composite run to check framing, monitor screen art, expressions, overlays, and caption clearance before publishing.</i></sub>
</div>
</details>

---

## Benchmarks

Measured on an Apple Silicon MacBook rendering a 606-frame (`20.2s` at `30 fps`, output `1080×1920`) benchmark pass in headless Blender 5.3 EEVEE:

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
- Local assets (not committed to Git): your `.blend` studio scene with a VRM 0.0 or 1.0 character, Mixamo `Without Skin` `.fbx` clips (`Typing.fbx`, `Sitting Idle.fbx`), and a voice recording (`.mp3` or `.wav`)

### Run an Episode
```bash
# 1. Process audio (Boss speakerphone EQ, room tone) and extract cues.json
python3 scripts/prepare_nina_audio.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --out-dir /tmp/ep_demo

# 2a. Render quick QA stills (~10s) to verify framing and moods before committing to video
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep_demo/cues.json \
  --out-dir /tmp/ep_demo/render --stills

# 2b. Full render (~4 to 7 min) or re-render specific frame ranges with --patch 1:150 (~45s)
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep_demo/cues.json \
  --out-dir /tmp/ep_demo/render --video

# 3. Upscale, composite starter overlays + captions, mux audio, and save 6-panel QA sheet
python3 scripts/composite_nina_episode.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep_demo/cues.json \
  --frames /tmp/ep_demo/render/frames \
  --audio /tmp/ep_demo/master_48k.wav \
  --out /tmp/ep_demo/demo_final.mp4 \
  --qa-out /tmp/ep_demo/demo_qa.jpg
```

---

## Limitations

- **Seated desk-explainer scope:** `render_nina_episode.py` is built specifically for a seated character (`Typing` / `Sitting Idle`) talking at a desk and expects matching camera/prop names in your template `.blend`. Treat it as a reference workflow to adapt rather than a general standing/walking full-body animation engine.
- **Bring your own assets:** Private `.vrm` models, `.blend` scenes, Mixamo `.fbx` clips, and voice audio are excluded via `.gitignore`. Point `episode.example.json` to your own local files.
- **Tested environment:** Built and benchmarked on macOS (Apple Silicon Metal) with Blender 5.3. Font paths in `composite_nina_episode.py` default to macOS/Linux sans-serif fonts with fallback to Pillow's default font.
- **English heuristic lip-sync:** `align_dialogue_visemes()` uses English spelling-to-viseme rules coupled to audio RMS rather than forced phonetic alignment. It holds up well at mobile sizes, though non-English lines or rapid tongue-twisters will look less exact.
- **Headless VRM add-on quirk:** In headless Blender, calling `bpy.ops.wm.read_factory_settings()` disables installed extensions including `VRM format`. The runner opens the template `.blend` directly instead.

---

## Repository Layout

```text
3d-ux-studio/
├── scripts/
│   ├── prepare_nina_audio.py       # Speakerphone EQ, room tone & 30 fps cues.json
│   ├── vrm_mood_engine.py          # VRoid mood state machine, visemes & hair lag
│   ├── render_nina_episode.py      # Headless Blender 5.3 runner (--stills / --video / --patch)
│   └── composite_nina_episode.py   # Clean starter compositor (upscale, overlays, captions & QA)
├── episodes/
│   └── ep01_hicks_law/
│       └── episode.example.json    # Declarative episode schema example
├── docs/
│   └── showcase/                   # Dark/light banners, v1-to-v3 strip, camera gallery & GIF
├── requirements.txt
├── .gitignore
└── LICENSE
```

---

## License

- **Source code (`scripts/`, `episodes/`):** [MIT License](./LICENSE).
- **Characters & artwork (`docs/showcase/`):** **All Rights Reserved** (&copy; 2026 Farhana Mahbuba Laboni). The MIT license does not apply to character designs, Nina's visual likeness, 3D office renders, or showcase media; these may not be reused, redistributed, or used for AI/ML training without written permission. See [docs/showcase/LICENSE.txt](./docs/showcase/LICENSE.txt).

---

<div align="center">
  <sub>Built by <b>Farhana Mahbuba</b> · Code: MIT · Artwork &amp; Characters: All Rights Reserved</sub>
</div>
