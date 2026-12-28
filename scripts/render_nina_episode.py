"""Permanent 1-Command Declarative Blender Episode Engine for Nina 3D UX Shorts.

Driven by a tiny ~30-line episode.json (zero 450-line script rewrites per episode!).
Bakes in every production lock automatically:
  - Uses permanently locked assets/nina_ux_office.blend (smooth mouse, AO contact shadows,
    merged keycaps, bouncing 3-bar emerald speaker EQ, unified monitor+desk staging)
  - Upgraded vrm_mood_engine.py: wide-open mobile phoneme visemes, persistent gradual VRoid
    emotions, subtle 12-15 deg upper-torso turn toward Boss speaker, cubic head easing,
    real eye-line locks, continuous breathing, ponytail secondary physics
  - 5 locked cinema cameras:
      * boss_speaker    (supports continuous Rack Focus to Nina's face via `rack_focus`!)
      * ots_monitor     (Over-the-Shoulder showing custom `monitor_ui_png`!)
      * nina_cu         (standard balanced cinema close-up)
      * nina_cu_explain (tilted slightly up: Nina in lower 55%, top 40% open for floating UX cards!)
      * office_wide     (unified 30mm desk shot showing monitor + speaker + lamp together)
  - Strict cut-boundary posture switches (`typing` / `idle` — zero mid-shot desk clipping!)
  - Optional 1-click `lighting_mood`: "twilight" (default), "morning", or "rainy"
  - Cool-Laptop Fast Render defaults (75% 810x1440 JPEG q=95, 6 samples, use_fast_gi=False)
  - Supports `--stills` (6-panel QA gate), `--video` (full ~4.5m render), and `--patch S:E` (~45s)!

Usage:
  Blender -b --python render_nina_episode.py -- --episode /tmp/ep02/episode.json --cues /tmp/ep02/cues.json --out-dir /tmp/ep02/render [--stills | --video | --patch 105:130,325:405]
"""
import argparse
import bpy
import json
import math
import os
import sys
from mathutils import Vector, Quaternion, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "assets")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from vrm_mood_engine import (
    align_dialogue_visemes,
    bake_mood_and_lipsync,
    parse_tone_to_mood,
    eval_smooth_keyframes,
    eval_torso_turn,
    bake_eyes_breathing_and_hair_physics,
    add_living_camera_drift,
)

# Parse args after `--`
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--episode", required=True)
ap.add_argument("--cues", required=True)
ap.add_argument("--out-dir", required=True)
ap.add_argument("--stills", action="store_true")
ap.add_argument("--video", action="store_true")
ap.add_argument("--patch", default="", help="Comma-separated frame ranges e.g. 105:130,325:405")
args = ap.parse_args(argv)

MODE = "patch" if args.patch else ("video" if args.video else "stills")
os.makedirs(args.out_dir, exist_ok=True)

with open(args.episode, "r") as f:
    ep = json.load(f)
with open(args.cues, "r") as f:
    cues = json.load(f)

FPS = int(cues["fps"])
TOTAL_FRAMES = int(cues["total_frames"])
BOSS_LED = cues["boss_led_frames"]
RAW_NINA_LIP = cues["nina_lipsync"]
SUBS = cues["subtitles"]
NINA_DIALOGUE = [s for s in SUBS if s["speaker"].lower() != "boss"]
NINA_LIP, SPEECH_ENERGY = align_dialogue_visemes(TOTAL_FRAMES, FPS, RAW_NINA_LIP, NINA_DIALOGUE)

BLEND_IN = ep.get("blend_set", os.path.join(ASSET_DIR, "nina_ux_office.blend"))
MIXAMO_DIR = ep.get("mixamo_dir", "/Users/farhanamahbuba/Downloads/3d-ux-studio/local_studio/mixamo")
TYPING_FBX = ep.get("typing_fbx", os.path.join(MIXAMO_DIR, "Typing.fbx"))
IDLE_FBX = ep.get("idle_fbx", os.path.join(MIXAMO_DIR, "Sitting Idle.fbx"))
if not os.path.exists(TYPING_FBX):
    TYPING_FBX = "/tmp/nina_pilot/Typing.fbx"
if not os.path.exists(IDLE_FBX):
    IDLE_FBX = "/tmp/nina_pilot/Sitting Idle.fbx"

# ---------------------------------------------------------------------------
# 1. Open Locked Office Set + Optional Custom Monitor UI + Lighting Mood
# ---------------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=BLEND_IN)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100 if MODE == "stills" else int(ep.get("render_scale_pct", 75))
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES
if hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 10 if MODE == "stills" else int(ep.get("samples", 6))
if hasattr(scene.eevee, "use_fast_gi"):
    scene.eevee.use_fast_gi = False

# Optional custom Monitor UI screenshot swap (e.g. cluttered checkout / broken dashboard)
custom_mon = ep.get("monitor_ui_png")
if custom_mon and os.path.exists(custom_mon):
    mat_scr = bpy.data.materials.get("Monitor_UX_Screen")
    if mat_scr and mat_scr.use_nodes:
        tex = next((n for n in mat_scr.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
        if tex:
            img = bpy.data.images.load(custom_mon, check_existing=True)
            img.pack()
            tex.image = img

# Optional 1-click Lighting Mood ("twilight" default, "morning", "rainy")
l_mood = ep.get("lighting_mood", "twilight").lower()
if l_mood == "morning":
    for ln, en, col in (
        ("Light_TwilightWin", 58.0, (1.0, 0.94, 0.84)),
        ("Light_WarmKey", 10.5, (1.0, 0.96, 0.90)),
        ("Light_ArchLamp", 10.0, (1.0, 0.88, 0.72)),
    ):
        lo = bpy.data.objects.get(ln)
        if lo and lo.data:
            lo.data.energy = en
            lo.data.color = col
    scene.view_settings.exposure = -0.05
elif l_mood == "rainy":
    for ln, en, col in (
        ("Light_TwilightWin", 30.0, (0.58, 0.72, 0.95)),
        ("Light_WarmKey", 6.5, (0.85, 0.90, 1.0)),
        ("Light_ArchLamp", 26.0, (1.0, 0.78, 0.52)),
    ):
        lo = bpy.data.objects.get(ln)
        if lo and lo.data:
            lo.data.energy = en
            lo.data.color = col
    scene.view_settings.exposure = -0.22

nina_arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
face_mesh = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name == 'Face')

nina_arm.rotation_mode = 'XYZ'
nina_base_rot = nina_arm.rotation_euler.copy()
for pb in nina_arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
    pb.location = Vector((0, 0, 0))
bpy.context.view_layer.update()

BONE_MAP = [
    ("mixamorig:Hips", "J_Bip_C_Hips"),
    ("mixamorig:Spine", "J_Bip_C_Spine"),
    ("mixamorig:Spine1", "J_Bip_C_Chest"),
    ("mixamorig:Spine2", "J_Bip_C_UpperChest"),
    ("mixamorig:Neck", "J_Bip_C_Neck"),
    ("mixamorig:Head", "J_Bip_C_Head"),
    ("mixamorig:LeftUpLeg", "J_Bip_L_UpperLeg"),
    ("mixamorig:LeftLeg", "J_Bip_L_LowerLeg"),
    ("mixamorig:LeftFoot", "J_Bip_L_Foot"),
    ("mixamorig:RightUpLeg", "J_Bip_R_UpperLeg"),
    ("mixamorig:RightLeg", "J_Bip_R_LowerLeg"),
    ("mixamorig:RightFoot", "J_Bip_R_Foot"),
    ("mixamorig:LeftShoulder", "J_Bip_L_Shoulder"),
    ("mixamorig:LeftArm", "J_Bip_L_UpperArm"),
    ("mixamorig:LeftForeArm", "J_Bip_L_LowerArm"),
    ("mixamorig:LeftHand", "J_Bip_L_Hand"),
    ("mixamorig:RightShoulder", "J_Bip_R_Shoulder"),
    ("mixamorig:RightArm", "J_Bip_R_UpperArm"),
    ("mixamorig:RightForeArm", "J_Bip_R_LowerArm"),
    ("mixamorig:RightHand", "J_Bip_R_Hand"),
]
for side_m, side_v in (("Left", "L"), ("Right", "R")):
    for fm, fv in (("Thumb", "Thumb"), ("Index", "Index"), ("Middle", "Middle"),
                   ("Ring", "Ring"), ("Pinky", "Little")):
        for seg in (1, 2, 3):
            BONE_MAP.append((f"mixamorig:{side_m}Hand{fm}{seg}", f"J_Bip_{side_v}_{fv}{seg}"))

nina_world_rot = nina_arm.matrix_world.to_3x3().normalized()
nina_rest_world, nina_rest_local_rel = {}, {}
for _, v_name in BONE_MAP:
    db = nina_arm.data.bones.get(v_name)
    if not db:
        continue
    rw = (nina_world_rot @ db.matrix_local.to_3x3()).normalized()
    nina_rest_world[v_name] = rw
    prw = (nina_world_rot @ db.parent.matrix_local.to_3x3()).normalized() if db.parent else nina_world_rot
    nina_rest_local_rel[v_name] = (prw.inverted() @ rw).normalized()


def sample_mixamo_clip(fbx_path, sample_frames, pingpong_span=None):
    existing = set(bpy.data.objects.keys())
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    new_objs = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in existing]
    m_arm = next(o for o in new_objs if o.type == 'ARMATURE')
    m_arm.rotation_mode = 'XYZ'
    m_arm.rotation_euler = (m_arm.rotation_euler.x, 0.0, nina_base_rot.z)
    bpy.context.view_layer.update()

    m_world_rot = m_arm.matrix_world.to_3x3().normalized()
    m_rest_world = {
        m_name: (m_world_rot @ m_arm.data.bones[m_name].matrix_local.to_3x3()).normalized()
        for m_name, _ in BONE_MAP if m_name in m_arm.data.bones
    }
    act = m_arm.animation_data.action if m_arm.animation_data else None
    f_min, f_max = (int(act.frame_range[0]), int(act.frame_range[1])) if act else (1, 1)
    span = max(1, f_max - f_min)

    clip_deltas = {}
    for f_req in sample_frames:
        if pingpong_span and pingpong_span < span:
            # Smooth seamless ping-pong within centered home-row window (0..N..0) so hands never drift off compact keyboards!
            cyc = pingpong_span * 2
            pos = (f_req - 1) % cyc
            off = pos if pos <= pingpong_span else (cyc - pos)
            mf = f_min + off
        else:
            mf = f_min + ((f_req - 1) % span)
        scene.frame_set(mf)
        bpy.context.view_layer.update()
        frame_d = {}
        for m_name, v_name in BONE_MAP:
            pb = m_arm.pose.bones.get(m_name)
            if pb and m_name in m_rest_world:
                m_anim_w = (m_arm.matrix_world @ pb.matrix).to_3x3().normalized()
                frame_d[v_name] = (m_anim_w @ m_rest_world[m_name].inverted()).normalized()
        clip_deltas[f_req] = frame_d

    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    if act and act.users == 0:
        bpy.data.actions.remove(act)
    bpy.context.view_layer.update()
    return clip_deltas


# ---------------------------------------------------------------------------
# 2. Parse Declarative Shots, Postures, Look Targets & Subtle Torso Turns!
# ---------------------------------------------------------------------------
shots = ep["shots"]  # [{start_sec, cam, posture("typing"|"idle"), look("monitor"|"speaker"|"camera"|"ceiling"), rack_focus_sec?}]
cut_frames = sorted(set([max(1, int(round(s["start_sec"] * FPS)) + 1) for s in shots] + [1]))
STEP = 3
SAMPLE_FRAMES = sorted(set(
    list(range(1, TOTAL_FRAMES + 1, STEP))
    + cut_frames
    + [max(1, f - 1) for f in cut_frames]
    + [TOTAL_FRAMES]
))

# Keep Typing.fbx smoothly ping-ponged within its centered home-row window (frames 1..88)
typing_deltas = sample_mixamo_clip(TYPING_FBX, SAMPLE_FRAMES, pingpong_span=87)
idle_deltas = sample_mixamo_clip(IDLE_FBX, SAMPLE_FRAMES)

# Look target presets: (head_pitch, head_yaw, head_roll), (eye_pitch, eye_yaw), torso_yaw_deg
# Verified VRM world axes: +torso_yaw / +head_yaw / +eye_yaw ALL turn cleanly toward +X (Boss speakerphone)!
LOOK_PRESETS = {
    "monitor":    ((5.0, -12.0,  0.0), (4.0,  -8.0),  -6.0),
    "speaker":    ((7.5, +14.0, -2.0), (8.0, +10.0), +22.0),  # torso + chin + eyes ALL lock directly onto speaker!
    "camera":     ((1.0,  +2.0,  0.0), (-1.0, +1.0),  +2.0),
    "side_smirk": ((1.5,  -8.0, +4.5), (+1.5, +13.0), +4.0),  # reference-matched playful side-eye smirk!
    "ceiling":    ((-9.0,  0.0,  2.0), (-7.0,  0.0),  +4.0),
}

# Build steady per-shot head, eye, and upper-torso keyframes (hold steady inside each shot so gaze NEVER drifts!)
# Also supports smooth mid-shot "look_changes": [{"at_sec": 2.2, "look": "speaker", "blend_sec": 0.45}]!
head_kfs, eye_kfs, torso_kfs = [], [], []
for idx, s in enumerate(shots):
    sf = max(1, int(round(s["start_sec"] * FPS)) + 1)
    ef = max(sf, int(round(shots[idx + 1]["start_sec"] * FPS))) if idx + 1 < len(shots) else TOTAL_FRAMES
    lk = s.get("look", "speaker")
    h_e, e_e, t_y = LOOK_PRESETS.get(lk, LOOK_PRESETS["speaker"])
    if "head_roll" in s:
        h_e = (h_e[0], h_e[1], float(s["head_roll"]))

    # Start of shot: lock immediately at cut boundary (zero cross-shot upward eye drift!)
    head_kfs.append((sf, h_e))
    eye_kfs.append((sf, e_e))
    torso_kfs.append((sf, t_y))

    cur_h, cur_e, cur_t = h_e, e_e, t_y
    for lc in s.get("look_changes", []):
        at_f = max(sf + 1, int(round(float(lc["at_sec"]) * FPS)) + 1)
        bl_f = max(4, int(round(float(lc.get("blend_sec", 0.42)) * FPS)))
        nlk = lc.get("look", "speaker")
        nh_e, ne_e, nt_y = LOOK_PRESETS.get(nlk, LOOK_PRESETS["speaker"])
        if "head_roll" in lc:
            nh_e = (nh_e[0], nh_e[1], float(lc["head_roll"]))
        # Hold steady right up until at_f, then smoothly turn over bl_f frames (eyes lead by 3 frames!)
        head_kfs.append((at_f, cur_h))
        head_kfs.append((min(ef, at_f + bl_f), nh_e))
        eye_kfs.append((max(sf, at_f - 3), cur_e))
        eye_kfs.append((min(ef, at_f + max(3, bl_f - 4)), ne_e))
        torso_kfs.append((at_f, cur_t))
        torso_kfs.append((min(ef, at_f + bl_f), nt_y))
        cur_h, cur_e, cur_t = nh_e, ne_e, nt_y

    # Hold steady right up to the last frame of this shot
    if ef > head_kfs[-1][0]:
        head_kfs.append((ef, cur_h))
    if ef > eye_kfs[-1][0]:
        eye_kfs.append((ef, cur_e))
    if ef > torso_kfs[-1][0]:
        torso_kfs.append((ef, cur_t))

head_kfs = sorted(head_kfs, key=lambda x: x[0])
eye_kfs = sorted(eye_kfs, key=lambda x: x[0])
torso_kfs = sorted(torso_kfs, key=lambda x: x[0])
if head_kfs[-1][0] < TOTAL_FRAMES:
    head_kfs.append((TOTAL_FRAMES, head_kfs[-1][1]))
if eye_kfs[-1][0] < TOTAL_FRAMES:
    eye_kfs.append((TOTAL_FRAMES, eye_kfs[-1][1]))
if torso_kfs[-1][0] < TOTAL_FRAMES:
    torso_kfs.append((TOTAL_FRAMES, torso_kfs[-1][1]))


def shot_for_frame(fr):
    active = shots[0]
    for s in shots:
        sf = max(1, int(round(s["start_sec"] * FPS)) + 1)
        if sf <= fr:
            active = s
        else:
            break
    return active


def posture_for_frame(fr):
    return shot_for_frame(fr).get("posture", "idle")


def typing_delta_for_frame(fr):
    """If a typing shot sets `typing_end_sec`, smoothly rest hands on top of keys after that second!"""
    sh = shot_for_frame(fr)
    end_s = sh.get("typing_end_sec")
    if end_s is not None:
        end_fr = max(1, int(round(float(end_s) * FPS)) + 1)
        if fr >= end_fr:
            # Find nearest sampled typing frame <= end_fr so fingers rest cleanly on top of keys
            rest_fr = min(typing_deltas.keys(), key=lambda k: abs(k - end_fr))
            return typing_deltas[rest_fr]
    return typing_deltas[fr]


def solve_and_keyframe_nina(frame, delta_map, is_typing=False):
    t = frame / float(FPS)
    sp_e = SPEECH_ENERGY[min(frame - 1, len(SPEECH_ENERGY) - 1)]
    head_e = eval_smooth_keyframes(frame, head_kfs)
    # Keep torso square to keyboard while typing so fingers never swing off keycaps!
    torso_yaw = 0.0 if is_typing else eval_torso_turn(frame, torso_kfs)

    breath = math.sin(t * 1.65)
    sway = math.sin(t * 0.72)
    talk_nod = (3.2 * sp_e * math.sin(t * 11.2)) if sp_e > 0.14 else 0.0
    talk_tilt = (2.2 * sp_e * math.cos(t * 6.8)) if sp_e > 0.14 else 0.0

    solved_world = {}
    for _, v_name in BONE_MAP:
        pb = nina_arm.pose.bones.get(v_name)
        db = nina_arm.data.bones.get(v_name)
        if not pb or not db or v_name not in delta_map:
            continue
        delta_w = delta_map[v_name]
        if v_name == "J_Bip_C_Hips":
            delta_w = Quaternion((1, 0, 0, 0)).slerp(delta_w.to_quaternion(), 0.30).to_matrix()
        target_w = (delta_w @ nina_rest_world[v_name]).normalized()

        if db.parent and db.parent.name in solved_world:
            parent_w = solved_world[db.parent.name]
        elif db.parent:
            parent_w = (nina_world_rot @ db.parent.matrix_local.to_3x3()).normalized()
        else:
            parent_w = nina_world_rot

        rest_under_parent = (parent_w @ nina_rest_local_rel[v_name]).normalized()
        local_q = (rest_under_parent.inverted() @ target_w).to_quaternion().normalized()

        # Clear natural upper-torso turn distributed across Spine -> Chest -> UpperChest!
        # In VRM Y-up spine local space, +yaw turns Nina's chest toward +X (Boss speakerphone)!
        if v_name == "J_Bip_C_Spine":
            local_q = (local_q @ Euler((0.0, math.radians(+torso_yaw * 0.25), 0.0), 'XYZ').to_quaternion()).normalized()
        elif v_name == "J_Bip_C_Chest":
            local_q = (local_q @ Euler((0.0, math.radians(+torso_yaw * 0.40), 0.0), 'XYZ').to_quaternion()).normalized()
        elif v_name == "J_Bip_C_UpperChest":
            # Mixamo Sitting Idle already has natural subtle breathing; keep synthetic chest pitch tiny (0.25 deg) so clothes never shift/jiggle!
            br_q = Euler((math.radians(breath * 0.25), math.radians(+torso_yaw * 0.35 + sway * 0.35), 0.0), 'XYZ').to_quaternion()
            local_q = (local_q @ br_q).normalized()
        elif v_name in ("J_Bip_L_Shoulder", "J_Bip_R_Shoulder"):
            # Zero artificial shoulder Z-pumping (stops white sleeve sliding through green vest on every breath!)
            pass
        elif v_name in ("J_Bip_L_UpperArm", "J_Bip_R_UpperArm") and not is_typing:
            # Tiny 4.5 deg outward arm clearance in idle shots so loose white sleeves rest cleanly outside the green vest!
            sgn = 1.0 if "_L_" in v_name else -1.0
            local_q = (local_q @ Euler((0.0, 0.0, math.radians(sgn * 4.5)), 'XYZ').to_quaternion()).normalized()
        elif v_name == "J_Bip_C_Head":
            local_q = Quaternion((1, 0, 0, 0)).slerp(local_q, 0.32)
            add_q = Euler(
                (math.radians(head_e[0] + talk_nod + breath * 0.6),
                 math.radians(head_e[1] + sway * 0.8),
                 math.radians(head_e[2] + talk_tilt)), 'XYZ'
            ).to_quaternion()
            local_q = (local_q @ add_q).normalized()

        pb.rotation_quaternion = local_q
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        solved_world[v_name] = (rest_under_parent @ local_q.to_matrix()).normalized()


for fr in SAMPLE_FRAMES:
    p = posture_for_frame(fr)
    is_t = (p == "typing")
    solve_and_keyframe_nina(fr, typing_delta_for_frame(fr) if is_t else idle_deltas[fr], is_typing=is_t)

bake_eyes_breathing_and_hair_physics(
    nina_arm=nina_arm, total_frames=TOTAL_FRAMES, fps=FPS,
    head_keyframes=head_kfs, eye_keyframes=eye_kfs, speech_energy=SPEECH_ENERGY, step=2,
)

# Zero-clip keyboard calibration: scan ALL typing frames for the lowest fingertip Z so fingers NEVER mesh with keycaps!
typing_frs = [fr for fr in SAMPLE_FRAMES if posture_for_frame(fr) == "typing"]
if typing_frs:
    tip_bones = [
        "J_Bip_L_Index2", "J_Bip_L_Middle2", "J_Bip_L_Ring2", "J_Bip_L_Little2",
        "J_Bip_R_Index2", "J_Bip_R_Middle2", "J_Bip_R_Ring2", "J_Bip_R_Little2",
    ]
    min_tip_z = 999.0
    min_x, max_x, ys_all = 999.0, -999.0, []
    for tfr in typing_frs[::2]:
        scene.frame_set(tfr)
        bpy.context.view_layer.update()
        for tb in tip_bones:
            pb = nina_arm.pose.bones.get(tb)
            if pb:
                wpos = nina_arm.matrix_world @ pb.tail
                min_tip_z = min(min_tip_z, wpos.z)
                min_x = min(min_x, wpos.x)
                max_x = max(max_x, wpos.x)
                ys_all.append(wpos.y)
    # Top of Keyboard_Keys_Merged sits at ~0.770m when kb_pivot.z = 0.746 -> keep lowest fingertip cleanly >= 0.784m!
    target_min_z = 0.784
    if min_tip_z < 900.0:
        dz_nina = max(-0.025, min(0.055, target_min_z - min_tip_z))
        nina_arm.location.z += dz_nina
        bpy.context.view_layer.update()
        mid_x = 0.5 * (min_x + max_x)
        avg_y = sum(ys_all) / max(1, len(ys_all))
        kb_pivot = bpy.data.objects.get("Keyboard_Pivot")
        if kb_pivot:
            # Center full-size widened keyboard strictly on the exact midpoint between outermost left & right pinkies!
            kb_pivot.location = Vector((mid_x, avg_y + 0.014, 0.742))

scene.frame_set(min(TOTAL_FRAMES, 60))
bpy.context.view_layer.update()
eyes_mid = (
    (nina_arm.matrix_world @ nina_arm.pose.bones['J_Adj_L_FaceEye'].head) +
    (nina_arm.matrix_world @ nina_arm.pose.bones['J_Adj_R_FaceEye'].head)
) * 0.5
focus_empty = bpy.data.objects.get("Focus_Nina_Eyes")
if focus_empty:
    focus_empty.location = eyes_mid

# ---------------------------------------------------------------------------
# 3. Animate Boss Speakerphone LED + Sleek Chunky 3-Bar EQ + Red-vs-Blue Moods!
# ---------------------------------------------------------------------------
m_led = bpy.data.materials.get("Boss_Speaker_LED")
led_em_node = next((n for n in m_led.node_tree.nodes if n.type == 'EMISSION'), None) if (m_led and m_led.use_nodes) else None
m_eq = bpy.data.materials.get("Boss_Speaker_EQ_Mat")
eq_em_node = next((n for n in m_eq.node_tree.nodes if n.type == 'EMISSION'), None) if (m_eq and m_eq.use_nodes) else None
l_spk = bpy.data.objects.get("Light_BossSpeakerLED")
eq_bars = [bpy.data.objects.get(f"BossSpeaker_EQ_{i}") for i in range(3)]

def speaker_mood_for_frame(fr):
    active = shots[0]
    for s in shots:
        sf = max(1, int(round(s["start_sec"] * FPS)) + 1)
        if sf <= fr:
            active = s
        else:
            break
    if active.get("speaker_mood"):
        return active["speaker_mood"].lower()
    if l_mood == "morning" or active.get("cam") == "nina_cu_explain":
        return "teal"
    return "crimson"

SPEAKER_PALETTES = {
    "crimson": ((0.96, 0.14, 0.28, 1.0), (1.0, 0.36, 0.46, 1.0), (0.96, 0.16, 0.30)),
    "amber":   ((1.0, 0.44, 0.16, 1.0),  (1.0, 0.72, 0.30, 1.0), (1.0, 0.52, 0.22)),
    "teal":    ((0.14, 0.84, 0.72, 1.0), (0.30, 0.94, 0.84, 1.0), (0.16, 0.82, 0.72)),
}

last_sm = None
last_pal = None
for fr in range(1, TOTAL_FRAMES + 1):
    sm = speaker_mood_for_frame(fr)
    if sm != last_sm:
        if last_pal is not None and fr > 1:
            # Hold previous mood cleanly up to fr-1 so Blender never blends crimson -> teal across shots!
            pr, pe, pl = last_pal
            if led_em_node:
                led_em_node.inputs["Color"].default_value = pr
                led_em_node.inputs["Color"].keyframe_insert(data_path="default_value", frame=fr - 1)
            if eq_em_node:
                eq_em_node.inputs["Color"].default_value = pe
                eq_em_node.inputs["Color"].keyframe_insert(data_path="default_value", frame=fr - 1)
            if l_spk and l_spk.data:
                l_spk.data.color = pl
                l_spk.data.keyframe_insert(data_path="color", frame=fr - 1)
        ring_c, eq_c, lt_c = SPEAKER_PALETTES.get(sm, SPEAKER_PALETTES["crimson"])
        if led_em_node:
            led_em_node.inputs["Color"].default_value = ring_c
            led_em_node.inputs["Color"].keyframe_insert(data_path="default_value", frame=fr)
        if eq_em_node:
            eq_em_node.inputs["Color"].default_value = eq_c
            eq_em_node.inputs["Color"].keyframe_insert(data_path="default_value", frame=fr)
        if l_spk and l_spk.data:
            l_spk.data.color = lt_c
            l_spk.data.keyframe_insert(data_path="color", frame=fr)
        last_sm = sm
        last_pal = (ring_c, eq_c, lt_c)

    raw_v = BOSS_LED[min(fr - 1, len(BOSS_LED) - 1)]
    is_active = raw_v > 0.12
    if led_em_node:
        led_em_node.inputs["Strength"].default_value = (0.35 + (raw_v ** 1.25) * 3.15) if is_active else 0.06
        led_em_node.inputs["Strength"].keyframe_insert(data_path="default_value", frame=fr)
    if l_spk and l_spk.data:
        l_spk.data.energy = (0.18 + (raw_v ** 1.25) * 2.20) if is_active else 0.03
        l_spk.data.keyframe_insert(data_path="energy", frame=fr)
    for bi, bar in enumerate(eq_bars):
        if not bar:
            continue
        if is_active:
            wave = 0.55 + 0.45 * abs(math.sin(fr * (0.55 + bi * 0.23) + bi * 1.4))
            sz = max(0.14, min(1.05, raw_v * wave * (0.68, 1.00, 0.76)[bi]))
        else:
            sz = 0.015
        bar.scale = Vector((1.25, 1.25, sz))
        bar.keyframe_insert(data_path="scale", frame=fr)

# ---------------------------------------------------------------------------
# 4. Auto-Build Persistent Mood Timeline from episode.json + Natural Off-Beat Blinks
# ---------------------------------------------------------------------------
mood_events = []
if ep.get("moods"):
    for m in ep["moods"]:
        mf = max(1, int(round(float(m["start_sec"]) * FPS)) + 1)
        mood_events.append((mf, parse_tone_to_mood(m["mood"], m["mood"]), int(m.get("blend_frames", 12))))
else:
    mood_events.append((1, "working_focused", 1))
    for sub in SUBS:
        if sub.get("mood"):
            mf = max(1, int(round(float(sub["start"]) * FPS)) - 4)
            mood_events.append((mf, parse_tone_to_mood(sub["mood"]), 12))

# Irregular natural off-beat blinks every ~1.8-2.4s across episode
blink_events = []
bf = 36
while bf < TOTAL_FRAMES - 12:
    blink_events.append((bf, 2))
    bf += 58 + ((bf * 17) % 24)
if ep.get("slow_blink_sec"):
    blink_events.append((int(round(float(ep["slow_blink_sec"]) * FPS)), 6))

bake_mood_and_lipsync(
    face_mesh=face_mesh, total_frames=TOTAL_FRAMES,
    mood_events=mood_events, lipsync_frames=NINA_LIP,
    blink_events=blink_events, speech_energy=SPEECH_ENERGY,
    default_transition_frames=12,
)

# ---------------------------------------------------------------------------
# 5. Setup All 5 Locked Cinema Cameras (Including nina_cu_explain for Above-Head UX Cards!)
# ---------------------------------------------------------------------------
def point_at(obj, target_vec):
    obj.rotation_euler = (Vector(target_vec) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def ensure_cam(name):
    c = bpy.data.objects.get(name)
    if not c:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(c)
    return c

spk_obj = bpy.data.objects["BossSpeaker_Base"]
spk_pos = spk_obj.location
mon_scr = bpy.data.objects["Monitor_Screen"]

c_boss = ensure_cam("Cam_BossSpeaker_CU")
c_ots = ensure_cam("Cam_OTS_Monitor")
c_wide = ensure_cam("Cam_Office_Wide")
c_cu = ensure_cam("Cam_Nina_CU")
c_exp = ensure_cam("Cam_Nina_CU_Explain")
c_hero = ensure_cam("Cam_Nina_Hero_68")
c_puck = ensure_cam("Cam_BossPuck_Tight")
c_prof = ensure_cam("Cam_Nina_SideProfile")
c_high = ensure_cam("Cam_Desk_Overhead")

boss_base = (spk_pos.x + 0.19, spk_pos.y - 0.54, spk_pos.z + 0.21)
c_boss.location = Vector(boss_base)
c_boss.data.lens = 48.0
c_boss.data.dof.use_dof = True
c_boss.data.dof.focus_object = None
c_boss.data.dof.aperture_fstop = 2.6
point_at(c_boss, (spk_pos.x - 0.11, spk_pos.y + 0.10, spk_pos.z + 0.14))

# Tight clean Boss speakerphone insert (no blurry Nina head floating at top of frame!)
puck_base = (spk_pos.x + 0.24, spk_pos.y - 0.36, spk_pos.z + 0.24)
c_puck.location = Vector(puck_base)
c_puck.data.lens = 62.0
c_puck.data.dof.use_dof = True
c_puck.data.dof.focus_object = spk_obj
c_puck.data.dof.aperture_fstop = 3.2
point_at(c_puck, (spk_pos.x - 0.01, spk_pos.y + 0.02, spk_pos.z + 0.01))

# Intimate 58mm Satoshi Kon 3/4 side-profile (clear of monitor & lamp, glasses catching monitor glow!)
prof_base = (-1.05, -0.45, eyes_mid.z + 0.02)
c_prof.location = Vector(prof_base)
c_prof.data.lens = 58.0
c_prof.data.dof.use_dof = True
c_prof.data.dof.focus_object = focus_empty
c_prof.data.dof.aperture_fstop = 4.2
point_at(c_prof, (eyes_mid.x + 0.04, eyes_mid.y - 0.02, eyes_mid.z - 0.12))

# High-angle 40mm designer desk shot (typing hands + mechanical keyboard + crimson speaker puck + mug!)
high_base = (0.62, -1.42, 1.66)
c_high.location = Vector(high_base)
c_high.data.lens = 40.0
c_high.data.dof.use_dof = True
c_high.data.dof.focus_object = None
c_high.data.dof.focus_distance = 1.22
c_high.data.dof.aperture_fstop = 4.8
point_at(c_high, (-0.04, -0.52, 0.80))

ots_base = (0.46, 0.34, 1.36)
c_ots.location = Vector(ots_base)
c_ots.data.lens = 38.0
c_ots.data.dof.use_dof = True
c_ots.data.dof.focus_object = mon_scr
c_ots.data.dof.aperture_fstop = 4.0
point_at(c_ots, (-0.38, -0.72, 1.05))

wide_base = (0.72, -2.14, 1.35)
c_wide.location = Vector(wide_base)
c_wide.data.lens = 35.0
c_wide.data.dof.use_dof = True
c_wide.data.dof.focus_object = focus_empty
c_wide.data.dof.aperture_fstop = 5.6
point_at(c_wide, (eyes_mid.x + 0.05, eyes_mid.y - 0.16, eyes_mid.z - 0.16))

# Satoshi Kon 82mm Telephoto Tension Close-Up (flattens perspective into 1997 cel painting!)
cu_base = (0.22, -1.78, eyes_mid.z + 0.02)
c_cu.location = Vector(cu_base)
c_cu.data.lens = 82.0
c_cu.data.dof.use_dof = True
c_cu.data.dof.focus_object = focus_empty
c_cu.data.dof.aperture_fstop = 4.0
point_at(c_cu, (eyes_mid.x - 0.01, eyes_mid.y, eyes_mid.z - 0.04))

# Signature Frame-3 Composed 68mm Telephoto (Nina framed calmly in lower 55%, generous negative space above!)
exp_base = (0.12, -2.05, eyes_mid.z - 0.05)
c_exp.location = Vector(exp_base)
c_exp.data.lens = 68.0
c_exp.data.dof.use_dof = True
c_exp.data.dof.focus_object = focus_empty
c_exp.data.dof.aperture_fstop = 4.5
point_at(c_exp, (eyes_mid.x - 0.01, eyes_mid.y, eyes_mid.z + 0.16))

# Sharp Frame-0 Composed 68mm Desk Hero (Nina + full crimson speaker + keyboard framed cleanly!)
hero_base = (0.40, -2.42, eyes_mid.z + 0.02)
c_hero.location = Vector(hero_base)
c_hero.data.lens = 64.0
c_hero.data.dof.use_dof = True
c_hero.data.dof.focus_object = focus_empty
c_hero.data.dof.aperture_fstop = 7.1
point_at(c_hero, (eyes_mid.x + 0.08, eyes_mid.y - 0.22, eyes_mid.z - 0.07))

# Calm, hypnotic slow cinema creep drift (zero frantic whip-zooms!)
CAM_MAP = {
    "nina_hero":           (c_hero, hero_base, (-0.012, 0.045,  0.002)),
    "nina_side_profile":   (c_prof, prof_base, ( 0.014, 0.030,  0.002)),
    "desk_overhead_angle": (c_high, high_base, (-0.015, 0.030, -0.010)),
    "boss_speaker":        (c_boss, boss_base, (-0.015, 0.035, -0.006)),
    "boss_puck_tight":     (c_puck, puck_base, (-0.010, 0.020, -0.004)),
    "ots_monitor":         (c_ots,  ots_base,  (-0.020, -0.035, -0.005)),
    "office_wide":         (c_wide, wide_base, (-0.020, 0.045, -0.006)),
    "nina_cu":             (c_cu,   cu_base,   (-0.010, 0.045,  0.002)),
    "nina_cu_explain":     (c_exp,  exp_base,  (-0.010, 0.040,  0.002)),
}

# Build timeline markers + living camera drift + optional Rack Focus keyframes automatically!
scene.timeline_markers.clear()
drift_buckets = {k: [] for k in CAM_MAP}
dist_spk = (Vector(boss_base) - spk_pos).length
dist_nina = (Vector(boss_base) - eyes_mid).length

def kf_boss_dof(fr, dist):
    c_boss.data.dof.focus_distance = dist
    c_boss.data.dof.keyframe_insert(data_path="focus_distance", frame=fr)

kf_boss_dof(1, dist_spk)
for i, s in enumerate(shots):
    sf = max(1, int(round(s["start_sec"] * FPS)) + 1)
    ef = (int(round(shots[i + 1]["start_sec"] * FPS)) if i + 1 < len(shots) else TOTAL_FRAMES)
    cname = s["cam"]
    cam_obj, base_xyz, delta_xyz = CAM_MAP[cname]
    scene.timeline_markers.new(f"Cut_{sf}", frame=sf).camera = cam_obj
    drift_buckets[cname].append((sf, max(sf + 1, ef), base_xyz, delta_xyz))

    # Optional Rack Focus or clean sharp-on-Nina lock for boss_speaker shots
    if cname == "boss_speaker":
        if s.get("focus_on_nina"):
            kf_boss_dof(max(1, sf - 1), dist_nina)
            kf_boss_dof(sf, dist_nina)
            kf_boss_dof(ef, dist_nina - 0.02)
        else:
            kf_boss_dof(sf, dist_spk)
            if s.get("rack_to_nina"):
                rs, re = s["rack_to_nina"]
                rf0 = int(round(rs * FPS))
                rf1 = int(round(re * FPS))
                kf_boss_dof(max(sf, rf0 - 10), dist_spk - 0.02)
                kf_boss_dof(rf0, dist_nina)
                kf_boss_dof(rf1, dist_nina - 0.02)
                kf_boss_dof(min(ef, rf1 + 12), dist_spk - 0.03)
            kf_boss_dof(ef, dist_spk - 0.05)

for cname, ranges in drift_buckets.items():
    if ranges:
        add_living_camera_drift(CAM_MAP[cname][0], ranges)

blend_out = os.path.join(args.out_dir, "episode_animated.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print(f"Saved animated episode .blend: {blend_out}")

# ---------------------------------------------------------------------------
# 6. Render Stills (QA Gate), Full Cool-Laptop Animation, or Fast Patch Ranges!
# ---------------------------------------------------------------------------
if MODE == "stills":
    scene.render.image_settings.file_format = 'PNG'
    # Pick up to 6 evenly spaced key shots automatically!
    pick_frs = [max(1, int(round((shots[i]["start_sec"] + 0.5) * FPS))) for i in range(len(shots))]
    while len(pick_frs) < 6:
        pick_frs.append(int(TOTAL_FRAMES * (len(pick_frs) + 1) / 7))
    pick_frs = sorted(set(min(TOTAL_FRAMES, f) for f in pick_frs))[:6]
    for idx, fr in enumerate(pick_frs, 1):
        scene.frame_set(fr)
        # Find active marker camera
        active_cam = c_boss
        for m in sorted(scene.timeline_markers, key=lambda x: x.frame):
            if m.frame <= fr and m.camera:
                active_cam = m.camera
        scene.camera = active_cam
        out_png = os.path.join(args.out_dir, f"qa_{idx:02d}_f{fr:04d}.png")
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f"Rendered QA still {idx}: {out_png}")
else:
    frames_dir = os.path.join(args.out_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 95
    scene.render.use_file_extension = True
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    if MODE == "patch":
        for seg in args.patch.split(","):
            fs, fe = [int(x) for x in seg.strip().split(":")]
            scene.frame_start = max(1, fs)
            scene.frame_end = min(TOTAL_FRAMES, fe)
            print(f"Patch-rendering frames {scene.frame_start}..{scene.frame_end}...")
            bpy.ops.render.render(animation=True)
    else:
        scene.frame_start = 1
        scene.frame_end = TOTAL_FRAMES
        bpy.ops.render.render(animation=True)
    print("Finished rendering episode frames!")
