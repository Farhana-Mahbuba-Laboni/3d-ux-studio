<div align="center">

<img src="./docs/showcase/nina_avatar.jpg" width="128" height="128" alt="Nina — 3D UX Designer" style="border-radius: 50%;" />

# Nina 3D UX Studio

### Declarative Headless Blender + Python Animation Engine for Short-Form UX Storytelling

*Turn a ~30-line `episode.json` and one voice track into a 1080×1920, 30 fps 3D animated UX Short — complete with Mixamo mocap retargeting, persistent VRoid emotions, continuous Rack Focus, live audio-reactive speakerphone EQ, and animated above-head UX visual cards.*

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Blender_5.3-Headless_EEVEE-E87D0D?style=for-the-badge&logo=blender&logoColor=white" alt="Blender" />
  <img src="https://img.shields.io/badge/VRoid-VRM_0.0-FF6B9D?style=for-the-badge" alt="VRM 0.0" />
  <img src="https://img.shields.io/badge/FFmpeg-48kHz_Audio_%2B_H.264-007808?style=for-the-badge&logo=ffmpeg&logoColor=white" alt="FFmpeg" />
  <img src="https://img.shields.io/badge/License-MIT-22C55E?style=for-the-badge" alt="MIT License" />
</p>

</div>

---

## Live Output Showcase (100% Headless Python + Blender)

<table width="100%">
<tr>
  <td width="38%" align="center" valign="middle">
    <img src="./docs/showcase/ep01_preview.gif" width="280" alt="Episode 1 Hick's Law Preview Reel" />
    <br />
    <sub><i>Episode 1 ("Hick's Law") — rendered headlessly on Apple Silicon in ~7 min</i></sub>
  </td>
  <td width="62%" valign="top">
    <h3>What This Pipeline Achieves</h3>
    <ul>
      <li><b>Zero AI Image Hallucinations:</b> 100% deterministic local 3D geometry, lighting, and character continuity — no frame-to-frame face drift, vanishing props, or AI watermarks.</li>
      <li><b>Declarative Episode Authoring:</b> Each new Short is defined by a tiny <code>episode.json</code> (~30 lines for dialogue, moods, camera cuts, Rack Focus ranges, and UX cards) instead of hand-animating in Blender's GUI.</li>
      <li><b>True Cinema Camera Language:</b> 5 locked cameras including continuous <b>Rack Focus</b> (speaker puck &harr; Nina's face), <b>Over-the-Shoulder Monitor UI</b> swaps, and a dedicated <b>UX Explanation Angle</b> with open sky above her head for floating cards.</li>
      <li><b>Expressive Character Automation:</b> Custom VRoid <b>Emotional Persistence State Machine</b>, text+audio phoneme viseme alignment, continuous 0.25 Hz breathing, eye-line tracking, subtle upper-torso turns, and spring-damped ponytail physics.</li>
      <li><b>6.5&times; Faster Cool-Laptop Rendering:</b> Engineered from <code>31m 47s</code> down to <code>4m 53s</code> (and <b>46-second partial frame patch renders</b> for instant shot revisions!).</li>
    </ul>
  </td>
</tr>
</table>

### Episode 1 End-to-End Storyboard QA Sheet (*"UX Detective: Hick's Law"*)

<div align="center">
  <img src="./docs/showcase/ep01_storyboard_qa.jpg" width="88%" alt="Episode 1 6-Panel Storyboard QA Contact Sheet" />
  <br />
  <sub><i>Automated 6-panel QA contact sheet generated on every build: Opening Bouncing EQ &rarr; Subtle Torso Turn &rarr; Continuous Rack Focus &rarr; Floating Red "Before" Card &rarr; Live Green "The Fix" Flip &rarr; Closing Punchline.</i></sub>
</div>

---

## Why I Built This

Creating animated UX design Shorts traditionally forces a frustrating tradeoff:
- **2D Generative AI workflows** suffer from constant character drift, mangled hands, disappearing background props, and "AI slop" fatigue.
- **Manual 3D animation in Blender's GUI** takes days per 30-second video.

**Nina 3D UX Studio** bridges **UX design, creative direction, and Python pipeline engineering**: build one cohesive twilight 3D office set once, lock a reusable VRoid rig + Mixamo retargeting math + procedural expression engine, and turn every future UX psychology episode into a **3-command headless build**.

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
    E --> F["composite_nina_episode.py<br/>Lanczos 1080x1920 + Hook Pill<br/>+ Floating Above-Head UX Cards<br/>+ Face-Safe Bold Captions"]
    C --> F
    F --> G["Final Short (.mp4)<br/>1080x1920 · 30fps · 48kHz AAC<br/>+ 6-Panel QA Sheet (.jpg)"]
```

---

## Engineering Highlights

<table>
<tr>
  <td width="50%" valign="top">
    <h4>1. Persistent VRoid Mood &amp; Phoneme Engine</h4>
    <p><code>scripts/vrm_mood_engine.py</code> eliminates stiff 3D acting with four coupled systems:</p>
    <ul>
      <li><b>Emotional State Machine:</b> 8 grounded presets (<code>working_focused</code>, <code>relieved_happy</code>, <code>bracing_suspicious</code>, <code>upset_exasperated</code>, <code>flat_deadpan</code> w/ dimmed eye sparkles, etc.) hold cleanly across cuts with 12&ndash;16f cubic builds — never resetting to blank mannequin neutral.</li>
      <li><b>Wide-Open Mobile Phoneme Visemes:</b> Text+audio grapheme aligner maps spoken English lines onto distinct <code>A/I/U/E/O/Close</code> shape keys, guarantees vertical jaw legibility on narrow vowels, caps bilabial <code>M/B/P</code> closures to &le;2 frames, and mutes resting frown shapes during speech so jaws never lock shut.</li>
      <li><b>Non-Destructive Blinks:</b> Layers irregular off-beat and slow exhausted blinks via <code>max(mood_close, blink)</code> so half-lidded deadpan eyes never pop open after blinking.</li>
      <li><b>Living Secondary Physics:</b> Continuous 0.25 Hz chest/shoulder breathing, speech-synced micro-nods, eye-bone gaze leads, subtle 12.5&deg; torso turns toward the speaker (auto-locked to 0&deg; while typing), and velocity-lagged <code>J_Sec_Hair*</code> ponytail follow-through.</li>
    </ul>
  </td>
  <td width="50%" valign="top">
    <h4>2. World-Delta Mixamo &rarr; VRM Retargeting</h4>
    <p><code>scripts/render_nina_episode.py</code> retargets standard <code>Without Skin</code> Mixamo FBX mocap directly onto VRoid VRM 0.0 skeletons in pure quaternion math:</p>
    <ul>
      <li>Computes exact world-space rest-to-animated deltas <code>dw = m_anim_world @ m_rest_world.inverted()</code> and solves parent&rarr;child onto the VRM rest hierarchy — eliminating classic candy-wrapper wrist twists.</li>
      <li>Enforces <b>cut-boundary posture switches</b> (<code>typing</code> &harr; <code>idle</code>) so hands never clip down through the desk mid-shot, and auto-centers keyboard keycaps directly beneath fingertips.</li>
    </ul>
    <h4>3. Cinema Cameras &amp; Floating UX Cards</h4>
    <p><code>scripts/composite_nina_episode.py</code> pairs 3D camera framing with 2D motion graphics:</p>
    <ul>
      <li><b>5 Locked Cameras:</b> <code>boss_speaker</code> (w/ continuous keyframed <code>focus_distance</code> Rack Focus), <code>ots_monitor</code> (swappable UI screen texture), <code>nina_cu</code>, <code>office_wide</code>, and <code>nina_cu_explain</code> (tilted up so Nina sits in the lower 55%, leaving dark twilight sky above her head).</li>
      <li><b>Smart Caption Avoidance:</b> Automatically shifts bold outlined captions down below Nina's chin whenever an above-head Before/After UX card is active — zero face overlap.</li>
    </ul>
  </td>
</tr>
</table>

---

## Performance & Render Optimization Benchmarks

Every optimization was benchmarked on a standard Apple Silicon MacBook rendering 606 frames (`20.2s` @ `30 fps`, `1080×1920` output) in headless Blender 5.3 EEVEE:

| Iteration | Render Strategy & Optimizations | Wall Time | Speedup |
| :--- | :--- | :---: | :---: |
| **v1 Baseline** | Per-frame `write_still=True` Python loop, 58 individual keycap meshes, 6 shadow lights, 12 samples PNG | `31m 47s` | `1.0×` |
| **v2 Engine** | Single `render(animation=True)` + `timeline_markers`, merged 1-mesh keyboard, accent shadows off, 10 samples | `11m 42s` | `2.7×` |
| **v3 Polish** | Added Contact AO shaders, smooth subdivided props, ponytail physics, breathing, phoneme visemes | `12m 26s` | `2.6×` |
| **v4 Cool-Laptop** | Disabled raytraced Fast GI, AO `samples=4`, `taa_render_samples=6`, `75%` (`810×1440`) JPEG q=95 &rarr; Lanczos `1080×1920` | **`4m 53s`** | **`6.5×`** |
| **v5 Patch Mode** | Partial range `--patch START:END` re-rendering only modified shots (~107 frames) | **`0m 46s`** | **`41.4×`** |

---

## Repository Structure

```text
nina-3d-ux-studio/
├── scripts/
│   ├── prepare_nina_audio.py       # Boss speakerphone EQ, intercom chime, room ambience & cues.json
│   ├── vrm_mood_engine.py          # VRoid Mood State Machine, phoneme aligner, breathing & hair physics
│   ├── render_nina_episode.py      # Headless Blender 5.3 episode runner (--stills / --video / --patch)
│   └── composite_nina_episode.py   # Lanczos upscale, Hook Pill, floating UX cards, captions & QA sheet
├── episodes/
│   └── ep01_hicks_law/
│       └── episode.example.json    # Complete declarative episode spec for Episode 1 (Hick's Law)
├── docs/
│   └── showcase/                   # Lightweight preview GIF, 6-panel storyboard QA & studio avatar
├── requirements.txt
├── .gitignore                      # Keeps private .vrm/.blend/.fbx and raw audio/video out of Git
└── LICENSE
```

---

## Quickstart (3-Command Episode Build)

### Prerequisites
- **Blender 5.3+** (headless CLI with official `VRM format` extension)
- **Python 3.10+** + `pip install -r requirements.txt` (`Pillow`)
- **FFmpeg** (H.264 / 48 kHz AAC)
- Your own local VRoid `.vrm` studio scene (`.blend`), Mixamo `Without Skin` `.fbx` clips (`Typing.fbx`, `Sitting Idle.fbx`), and dialogue audio (`.mp3` / `.wav`)

### Run Any Episode
```bash
# 1. Master 48 kHz stereo audio (Boss intercom EQ + chime + room tone) and generate cues.json
python3 scripts/prepare_nina_audio.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --out-dir /tmp/ep01

# 2a. Fast 10-second 6-Still QA Gate before full render
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --out-dir /tmp/ep01/render --stills

# 2b. Cool-Laptop Full Animation Render (~4–7 min) — or use `--patch 1:160` (~45s) for shot fixes!
blender -b --python scripts/render_nina_episode.py -- \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --out-dir /tmp/ep01/render --video

# 3. Composite final 1080x1920 MP4 + Floating Above-Head UX Cards + Bold Captions + 6-Panel QA Sheet
python3 scripts/composite_nina_episode.py \
  --episode episodes/ep01_hicks_law/episode.example.json \
  --cues /tmp/ep01/cues.json \
  --frames /tmp/ep01/render/frames \
  --audio /tmp/ep01/master_48k.wav \
  --out /tmp/ep01/ep01_final.mp4 \
  --qa-out /tmp/ep01/ep01_qa.jpg
```

---

<div align="center">
  <sub>Built with Python, Blender EEVEE, VRoid Studio, and FFmpeg by <b>Farhana Mahbuba</b>.</sub>
</div>
