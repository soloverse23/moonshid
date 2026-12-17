"""Seam contracts between the sequences of the site film (binding; see DIRECTION.md section 2).

Every boundary is either a flat colour or a FROZEN SOURCE FRAME with a fixed camera per aspect.
  * the EARLIER sequence ENDS on it: its last >= HOLD_OUT frames (24 fps) are exactly this frame,
    rendered as the top layer at alpha 1 with no fx (no gain, glow, blur, tint, grain);
  * the LATER sequence STARTS from it: its first >= HOLD_IN frames are exactly this frame, then it
    eases out of it (smoothstep keys, so the first move is gentle).
The concat cut is then invisible, and each side owns its own creative move into / out of the still.

Use the dicts directly as seq clips, adding only "f" (film in/out), e.g.
    import handoffs as H
    seq_list.append(H.clip(H.HANDOFF_34, 11.80, 12.10))     # S3's last 0.30 s
    seq_list.insert(0, H.clip(H.HANDOFF_34, 0.0, 0.25))      # S4's first 0.25 s
Never edit these values from a sequence file. If a contract must change, the supervisor changes it here
and both neighbours re-render.

Source facts (verified on the 4K files, 2026-12-16):
  GE 24 fps, scope letterbox, act (3840, 1796, 182)
  PD 24 fps, full frame (3840, 2160, 0); burned subtitles + JINGOOL logo -> clean=True
  MM 25 fps, 3456x2160 full frame (16:10); credits 0:01-0:09 and 2:31-3:10; white flash frames at many cuts
  FS 24 fps, 3840x2160 with a 22 px border and ~120 px ROUNDED corners -> act (3700, 2030, 65, 70) (x0 = 70)
  BG 25 fps, letterbox, act (3840, 1644, 258); title card 0:00-0:03.7
seq.Source reads the true frame rate of each file, so source seconds are real seconds on 25 fps files too.
"""
import copy

SRC = "/Users/mosiho/Projects/Moonshid/footage/src"
GE = f"{SRC}/GE_full_4k.webm"
PD = f"{SRC}/PD_full_4k.webm"
MM = f"{SRC}/MM_full_4k.webm"
FS = f"{SRC}/FS_full_4k.webm"
BG = f"{SRC}/BG_full_4k.webm"

ACT = {
    "GE": (3840, 1796, 182),
    "PD": (3840, 2160, 0),
    "MM": (3456, 2160, 0),
    "FS": (3700, 2030, 65, 70),     # inside the rounded corners at every zoom >= 1
    "BG": (3840, 1644, 258),
}

HOLD_OUT = 6     # frames the earlier sequence holds the handoff, identical, at its very end
HOLD_IN = 2      # frames the later sequence starts with, identical, before it moves

# ---------------------------------------------------------------------------------------------
# ROUND 2 (2026-12-17, DIRECTION.md section 10). A handoff may now carry a CONSTANT grade in "fx"
# (single-key lists). H.clip copies it, so both sides render the identical frame; it is part of the
# contract (never animate it inside the hold). After HOLD_IN the later side may ease it away.

# T0 — the hero push-in (S0). The site zooms the living loop with CSS for T0 (core.js heroCam) and
# tools/s0_render.py renders film_*.mov with the SAME maths (watch film). Values are frame fractions
# of the hero picture; e = p ** EXP, z = 1 + (zmax - 1) * e, slide toward target by min(1, e * SLIDE).
# The hero builder may move target/zmax (it owns the image); the site reads them from timeline.js.
HERO_T0 = dict(T=2.5, EXP=1.9, SLIDE=1.3,
               aspects={"916": dict(target=(.5, .501), zmax=2.6),
                        "169": dict(target=(.615, .501), zmax=4.2)})

# T0 | S1 — the first light of the night. GE #16 @78.875 frozen: black, one vertical red neon bar.
# T0 ends in black with ONLY this bar lit (the site: its red-neon wordmark collapses into the bar's
# exact geometry, STREAK_01; the hero film_*.mov: its last >= HOLD_OUT frames are this clip rendered
# by seq). S1 starts on it and builds the night out of the bar's light. No fx.
HANDOFF_01 = dict(src=GE, act=ACT["GE"], s=(78.875, 78.875),
                  cam={"916": [(0, .86, .50, 1.0)],      # window x .73-.99; nothing but the bar is lit
                       "169": [(0, .78, .50, 2.0)]})     # round 2 (supervisor): was (.66,.50,1.25), which kept a
                                                         # red-lit profile (#16 is a Never shot) and a door line in
                                                         # the window; now only the bar is lit (stray R <= 50, mean 4)
# the bar in OUTPUT px (measured on the seq render, R>180 & G<80): top (x, y), bottom (x, y), width
STREAK_01 = {"916": dict(top=(724, 28), bottom=(652, 932), w=59),
             "169": dict(top=(1520, 0), bottom=(1465, 508), w=64)}   # round 2: re-measured for the new 169 cam
NEON_RED = (229, 0, 1)       # the bar's core colour (the hero wordmark's neon matches it)

# S1 | S2 — the overcast sky. S1 pushes into the white glaze of a plate and burns to it; S2's clouds
# develop out of it.
HANDOFF_12 = dict(color=(238, 242, 247))

# S2 | S3 — the sun. Flat warm gold (already rendered at the end of S2: tools/s2.py GOLD).
# S3 develops the pomegranate tree's sun flare (MM #70) out of it: exposure/glow/warmth fall to normal.
HANDOFF_23 = dict(color=(255, 218, 166))

# S3 | S4 — the carpet. MM #64 (she lies on the red carpet, top-down), 104.40 s, camera on the PURE,
# SUNLIT carpet field to the upper left of her hat (nothing of her in either window; the right half of
# the carpet is in deep shadow, do not use it). Pattern only, rot 0.
# S3 glides off her onto this field and settles; S4 turns it and locks its medallions onto the
# painted mandala behind her in FS #53, then pulls back to reveal her face inside the circle.
# ROUND 2: same frame and cameras, plus a constant SUNLIT grade (round 1 ended S3 at mean luma ~26, a dim
# after the carpet stop). S3 brings the light onto the field during its glide; S4 starts graded (its
# pattern-lock matte normalises luma, so the lock is unaffected) and may ease the grade away after HOLD_IN.
HANDOFF_34 = dict(src=MM, act=ACT["MM"], s=(104.40, 104.40),
                  cam={"916": [(0, .15, .32, 1.9)],      # window x .057-.243, y .057-.583 (hat starts x .32)
                       "169": [(0, .15, .20, 4.0)]},     # window x .011-.289, y .075-.325
                  fx=dict(gain=[(0, 1.7)], tint=[(0, 1.06, 1.0, .92)]))

# S4 | S5 — the fog. Flat pale haze = the measured fog bank of FS #55 / #65 (x .03-.20, y .20-.45:
# mean 221,224,228). S4 drifts off her into the fog bank and lifts exposure to this; S5 is born from
# it as the brightest beam of BG #0's stage haze, then exposure falls and the beams and her silhouette
# walk out of it.
HANDOFF_45 = dict(color=(222, 226, 231))

# S5 | S6 — the light. BG #61, 120.84 s: she points at a stage light that has just flared and
# condensed into a hard white disc (centre .897, .494 of the active picture, ~165 px across in 4K).
# The window holds ONLY the disc and the dark cyan haze (her finger tip at ~(.865, .72) and the
# male guitarist at x < .06 are both outside). S5 follows her finger into the disc and settles here;
# S6 cools it, gives it a surface and it becomes the moon.
HANDOFF_56 = dict(src=BG, act=ACT["BG"], s=(120.84, 120.84),
                  cam={"916": [(0, .897, .494, 2.8)],    # window x .855-.939, y .315-.673; disc ~46% of width
                       "169": [(0, .897, .494, 4.0)]})   # window x .802-.992, y .369-.619; disc ~40% of height
ORB_56 = {"916": (542, 962, 270), "169": (962, 541, 217)}   # disc centre and radius in OUTPUT px at the handoff
                                                            # (approximate; S6 measures the rendered frame)

# ---------------------------------------------------------------------------------------------
# S6 ending — the film's final frame and the site's resting state for Contact.
# PD #116 (from behind, both hands raised to the sea; S2's signature image) at 186.76 s, now at night:
# day-for-night grade, the picture zoomed OUT (z < 1) so it floats in a generated night sky that is
# feathered into its edges, and the moon placed above her hat, between her raised hands.
# The site draws its Contact button exactly over MOON (output px: cx, cy, r).
ENDING = dict(src=PD, act=ACT["PD"], clean=True, s=(186.76, 186.76),
              cam={"916": [(0, .45, .32, .62)],     # picture spans out y ~579-1770; hat top ~781, hands ~y 1140
                   "169": [(0, .50, .36, .86)]})    # picture spans out x ~135-1785, y ~205-1080; hat top ~363
MOON_END = {"916": (540, 450, 150), "169": (854, 175, 100)}
NIGHT = (8, 12, 22)          # the generated night-sky base colour (top of frame); S6 may add a gradient
END_HOLD = 1.0               # seconds the very last frame is held unchanged at the end of S6

ALL = {"01": HANDOFF_01, "12": HANDOFF_12, "23": HANDOFF_23, "34": HANDOFF_34, "45": HANDOFF_45, "56": HANDOFF_56}


def clip(h, f0, f1, **extra):
    """A seq clip of handoff h on film time (f0, f1). Only the handoff's own constant fx (contract grade);
    add nothing else: the handoff must render identically on both sides."""
    c = copy.deepcopy(h)
    c["f"] = (f0, f1)
    c.update(extra)
    return c


def screen_xy(act, aspect, cam_key, sx, sy):
    """Output pixel of a point (sx, sy) given in fractions of the active picture, for a camera
    key (cx, cy, z) — the same maths as seq.window (no clamp). Use it to place composited elements
    (the moon) and to export text tracks for the site."""
    import seq
    W, H = act[0], act[1]
    r = seq.ASPECTS[aspect]["ratio"]
    out = seq.ASPECTS[aspect]["out"]
    cx, cy, z = cam_key
    h = H / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    x1 = cx * W - w / 2; y1 = cy * H - h / 2
    return (sx * W - x1) * out[0] / w, (sy * H - y1) * out[1] / h


def verify(a_dir, b_dir, frames=HOLD_IN):
    """Check a seam after both sides rendered: last frame of A == first `frames` frames of B
    (per aspect, mean abs difference in 8-bit). Prints and returns the worst value (should be < 0.5)."""
    import subprocess, numpy as np
    worst = 0.0
    for a in ("916", "169"):
        w, h = (1080, 1920) if a == "916" else (1920, 1080)
        def grab(path, sel):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", sel, "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(float)
        A = f"{a_dir}/film_{a}.mov"; B = f"{b_dir}/film_{a}.mov"
        n = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", A],
                               capture_output=True, text=True).stdout)
        last = grab(A, f"select=eq(n\\,{n - 1})")
        for k in range(frames):
            d = np.abs(last - grab(B, f"select=eq(n\\,{k})")).mean()
            worst = max(worst, d)
            print(f"{a}: A[-1] vs B[{k}] mean abs diff {d:.3f}")
    return worst


if __name__ == "__main__":
    for k, h in ALL.items():
        print(k, {x: v for x, v in h.items() if x != "src"})
    print("end", ENDING["s"], MOON_END)
