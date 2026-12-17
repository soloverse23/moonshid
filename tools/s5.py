"""S5 — The stage. Source: Bogzarad (BG) 4K, 25 fps, letterbox act (3840, 1644, 258), clamp=True.
Dark stage, cyan-white beams through haze, her blue hat and denim. No band member is ever in frame.

Seams (none of them a dip to black):
  in    OUT OF THE FOG: the first frames are HANDOFF_45 (flat fog 222,226,231). BG #0 is born from it,
        overexposed and cooled to the fog's colour, framed on the brightest beam crossing; exposure falls
        and the beams, then her silhouette, then her face walk out of the haze. STOP walk (she in the X of
        the beams, hat on). The site's text arrives through the beams (luma reveal; WALK_REVEAL).
  A>B   RED TO RED (push-through): as she walks into the lens the camera crash-pushes into her red lips
        (z x6-7.5, radial blur 22, shutter blur); B is registered on them (lips position, scale and angle,
        cam rot +3.3 released by 0.55 s), crosses in 2 frames inside the blur, and pulls back out of the red
        onto her face. At the crossing zoom B's eyes are above the frame: only one mouth, never two faces.
  B>C   BEAM WIPE: B's camera eases left onto the X of beams while she walks out of frame right; the beams
        bloom; C (she alone, arms open in the fan of beams) arrives overexposed through B's brightest beams
        first (luma matte, soft .3) and settles. STOP rays.
  C>D   INTO THE LIGHT: C's beams bloom to near-white; D is born inside its own stage-light flare (the
        cut hides in the white), the flare decays around her.
  D>out FOLLOW HER FINGER: D is the REAL frame 120.84 (no interpolation: flow tore the flare and her hair):
        she points straight at the light. The flare of 120.68 is rebuilt as a stage light screened onto the
        source around the disc, wide and blown at first, condensing onto the disc. The camera goes from her
        face along her arm to the finger tip and pushes into the disc, settling exactly on HANDOFF_56; held.

Band members: BG #0 (4.4-10.9), #1 (10.96-12.68) and #98 (169.96-172.12) contain only her (checked at 4K
frame by frame; the guitarist cut at 12.72 and the man at 172.16 are outside the ranges, with margins).
#61: a male guitarist (and a lit headstock) at x < .12 -> the window's left edge stays > .15 in both aspects.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import seq
import handoffs as H

BG = H.BG
ACT = H.ACT["BG"]                       # (3840, 1644, 258)
ACT_IN = (3840, 1640, 260)              # rows 258 and 1901 of the 4K file are half-black: keep them out of zooms
C = dict(src=BG, act=ACT_IN, clamp=True)
FOG = H.HANDOFF_45["color"]
COOL = (.93, .97, 1.04)                 # stage haze pushed toward the fog's cool white


def pchip(keys, t):
    """Monotone cubic (Fritsch-Carlson) through keys [(t, v...)]: velocity is continuous through the keys
    (no stop-and-go as with per-segment smoothstep), with no overshoot and zero slope at local extremes and
    at repeated values (so a held key really holds)."""
    import numpy as np
    T = np.array([k[0] for k in keys], float); V = np.array([k[1:] for k in keys], float)
    if t <= T[0]:
        return tuple(V[0])
    if t >= T[-1]:
        return tuple(V[-1])
    h = np.diff(T); d = np.diff(V, axis=0) / h[:, None]
    m = np.zeros_like(V)
    for i in range(1, len(T) - 1):
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            hm = (w1 + w2) / (w1 / a + w2 / b)
        m[i] = np.where(a * b > 0, hm, 0)
    m[0], m[-1] = 0, 0                       # ease in at the first key and out at the last
    i = int(np.searchsorted(T, t) - 1); i = max(0, min(i, len(T) - 2))
    u = (t - T[i]) / h[i]
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    v = h00 * V[i] + h10 * h[i] * m[i] + h01 * V[i + 1] + h11 * h[i] * m[i + 1]
    return tuple(v)


def _hybrid_at(src, st, region):
    """Source frame at fractional time: optical flow (interp.at) for her, a plain cross-blend inside
    `region` (x0, x1, y0, y1, feather; fractions) where a light flare changes shape faster than any flow
    can follow (flow tears the soft glow into hard-edged blocks there)."""
    import numpy as np
    fl = src.at(st)
    i = (st - src.start) * src.fps; k = int(np.floor(i)); a = i - k
    n = len(src.frames)
    if a < 1e-3 or k + 1 >= n:
        return fl
    bl = src.frames[k].astype(np.float32) * (1 - a) + src.frames[k + 1].astype(np.float32) * a
    if "mask" not in src.__dict__:
        h, w = fl.shape[:2]; x0, x1, y0, y1, fe = region
        xs = np.linspace(0, 1, w, dtype=np.float32); ys = np.linspace(0, 1, h, dtype=np.float32)
        mx = np.clip((xs - x0) / fe + .5, 0, 1) * np.clip((x1 - xs) / fe + .5, 0, 1)
        my = np.clip((ys - y0) / fe + .5, 0, 1) * np.clip((y1 - ys) / fe + .5, 0, 1)
        src.mask = (my[:, None] * mx[None, :])[..., None]
    return (fl.astype(np.float32) * (1 - src.mask) + bl * src.mask).astype(np.uint8)


def _flare(img, fl, amp, rad):
    """Screen a soft stage-light glow onto the source picture (computed at 1/4 size, upsampled)."""
    import numpy as np, cv2
    H, W = img.shape[:2]
    h, w = H // 4, W // 4
    xs = (np.arange(w, dtype=np.float32) + .5) / w - fl["xy"][0]
    ys = ((np.arange(h, dtype=np.float32) + .5) / h - fl["xy"][1]) * H / W
    k = fl.get("stretch", 1.0)
    d2 = (xs[None, :] / k) ** 2 + ys[:, None] ** 2
    g = np.exp(-d2 / (rad * rad)) * amp
    G = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    col = np.float32(fl["color"])
    f = img.astype(np.float32)
    out = 255 - (255 - f) * (255 - col * G) / 255
    return np.clip(out + .5, 0, 255).astype(np.uint8)


def _lift(img, lift, amp):
    """Shadow lift inside a feathered ellipse (source space): out = in * (1 + (g-1) * amp * mask * w(Y)),
    w = 1 under luma 30, easing to 0 by luma 95, so the brim shadow opens and lit skin / lips do not move."""
    import numpy as np
    import cv2
    (px, py), (rx, ry), g = lift["xy"], lift["ax"], lift["gain"]
    pad = int(max(rx, ry) * 1.6)
    x0, x1 = max(0, int(px - rx - pad)), min(img.shape[1], int(px + rx + pad))
    y0, y1 = max(0, int(py - ry - pad)), min(img.shape[0], int(py + ry + pad))
    m = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.ellipse(m, (int(px - x0), int(py - y0)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), .35 * min(rx, ry))
    out = img.astype(np.float32, copy=True)
    c = out[y0:y1, x0:x1]
    Y = c.mean(axis=2)
    u = np.clip((Y - 30) / 65, 0, 1)
    w = 1 - u * u * (3 - 2 * u)
    c *= (1 + (g - 1) * amp * m * w)[..., None]
    return out


def live(clip, tmap=None, blend_region=None, shutter=None, flare=None, cam_warp=None, src_warp=None, lift=None):
    """A src clip rendered through seq's fn hook so that (a) the camera follows a monotone cubic path
    through its keys (pchip) and (b) optionally the source time follows keyframes tmap [(t, src_s)]
    (monotone cubic, zero slope at the ends), so a slow-down eases to a dead stop on an exact source frame.
    shutter [(t, frames)]: true camera motion blur. The window is rendered at several instants spread over
    `frames` output frames around t along the camera path and averaged (whip pans smear along the pan,
    pushes smear radially), with no dark edges (unlike a box blur padded with black).
    cam keys may carry a 5th value, rot (degrees, as seq.window).
    flare dict(xy=(sx, sy), color=(r, g, b), amp=[(t, a)], rad=[(t, r)], stretch=k): a stage-light flare
    screened onto the SOURCE picture before the window (so camera moves and shutter blur carry it): a
    gaussian glow centred on source point xy, radius r (fraction of the picture width), horizontal stretch k.
    lift dict(xy=(px, py), ax=(rx, ry), gain=g, amp=[(t, a)]): a soft shadow lift on the SOURCE picture
    (feathered ellipse in act pixels; only the dark tones are raised, lit skin is left as it is).
    fx, alpha, wipe and clamp behave as for any clip."""
    import numpy as np
    c = dict(clip)
    src, act, cam, cl, clean = c.pop("src"), c.pop("act"), c.pop("cam"), c.pop("clamp", False), c.pop("clean", False)
    s = c.pop("s")
    dur = c["f"][1] - c["f"][0]
    st = {}

    def src_t(t):
        if src_warp:
            t = src_warp(t)
        return pchip(tmap, t)[0] if tmap else s[0] + (s[1] - s[0]) * t / dur

    def fn(t, aspect, size, base):
        if "src" not in st:
            st["src"] = S = seq.Source(src, act, s[0], s[1], clean)
            if act[2] == 258:           # full letterbox act: its half-black first/last rows would be dragged
                S.frames = [f.copy() for f in S.frames]     # into the picture by the flow warp
                for f in S.frames:
                    f[:2] = f[2]; f[-2:] = f[-3]
        img = _hybrid_at(st["src"], src_t(t), blend_region) if blend_region else st["src"].at(src_t(t))
        if flare:
            amp = seq.kf(flare["amp"], t, 0)
            if amp > 1e-3:
                key = ("flare", round(t, 5))
                if st.get("fkey") != key:       # same picture for both aspects of this frame
                    st["fkey"], st["fimg"] = key, _flare(img, flare, amp, seq.kf(flare["rad"], t, .1))
                img = st["fimg"]
        if lift:
            la = seq.kf(lift["amp"], t, 0)
            if la > 1e-3:
                key = ("lift", round(t, 5))
                if st.get("lkey") != key:       # same picture for both aspects of this frame
                    st["lkey"], st["limg"] = key, _lift(img, lift, la)
                img = st["limg"]

        def win(tt):
            v = pchip(cam[aspect], cam_warp(tt) if cam_warp else tt)
            cx, cy, z = v[:3]
            if cl:
                cx, cy = seq.clamp(img, aspect, cx, cy, z)
            return seq.window(img, aspect, cx, cy, z, v[3] if len(v) > 3 else 0.0)
        sh = seq.kf(shutter, t, 0) if shutter else 0
        if sh > 0.05:
            # enough samples that consecutive copies are <= ~3 px apart in the output
            (ax, ay, az), (bx, by, bz) = [pchip(cam[aspect], (cam_warp or (lambda x: x))(t + d * sh / seq.FPS))[:3]
                                          for d in (-.5, .5)]
            ow, oh = seq.ASPECTS[aspect]["out"]
            sc = oh * az / img.shape[0]                    # output px per source px
            move = np.hypot((bx - ax) * img.shape[1], (by - ay) * img.shape[0]) * sc + abs(bz / az - 1) * max(ow, oh) / 2
            n = int(min(61, max(3, move / 3))) | 1
            acc = None
            for j in range(n):
                w = win(t + (j / (n - 1) - .5) * sh / seq.FPS).astype(np.float32)
                acc = w if acc is None else acc + w
            out = acc / n
        else:
            out = win(t)
        if aspect == "169" and t >= dur - 1.5 / seq.FPS:
            st.clear()                  # free the decoded frames after the clip's last frame
        return out, None
    c["fn"] = fn
    if cam_warp:
        c["warp"] = cam_warp            # camera time warp (track / seam-mark export reads it)
    c["s"], c["cam"], c["act"], c["clamp"], c["src_t"] = s, cam, act, cl, src_t   # for previews / track export
    return c


# --- A: BG #0, she walks toward the camera through crossing beams (src 5.10 -> 9.00, speed-ramped) -------
# her x (body / face centre) over source time: 5.0-6.0 .52 | 6.4 .49 | 7.0 .52 | 7.6 .57 | 8.0 .58 |
# 8.4 face (.55,.24) | 8.6 (.52,.24) | 8.8 (.50,.25) | 9.0 (.48,.28), face ~.088 wide.
# Time: a slow walk (~0.55x) that nearly rests at the stop (0.35x over 3.0-3.8: full figure, hat, the beams
# crossing behind her), then a speed ramp (~2.5x) as she strides into the lens while the camera crash-pushes
# into her red lips. Landmarks at src 8.68 (4K, fractions): eyes (.494,.228) (.524,.226), lips centre
# (.511,.285), lips 90 px wide, eye-mid -> lips 99 px.
LIPS_A = (.511, .285)
# round 2 fix: leaving the walk hold the crash-push used to kick in within 3 frames. A's CAMERA time is
# warped over [3.80, 4.42] (phi = t0 + L*(2u^2 - u^3): phi' = 0 at 3.80, phi = t and phi' = 1 at 4.42), so
# the push starts over ~8 frames; her walk (source time) and the red-to-red crossing at 4.42 (position,
# scale, speed) are unchanged.
WARP_A = (3.80, 4.42)


def WARP(t):
    t0, t1 = WARP_A
    if t <= t0 or t >= t1:
        return t
    L = t1 - t0; u = (t - t0) / L
    return t0 + L * (2 * u * u - u ** 3)


def WARP_SRC(t):
    """Her walk leaving the hold: half speed on the first frames (phi'(3.80) = .5), phi = t at 4.42."""
    t0, t1 = WARP_A
    if t <= t0 or t >= t1:
        return t
    L = t1 - t0; u = (t - t0) / L
    return t0 + L * (u - .5 * u * (1 - u) ** 2)


WALK_REST = 5.10 + 52 / 25                # real frame 180 (first decoded frame is 128)
A = live(dict(C, s=(5.10, 9.00), f=(0.0, 4.75),
              cam={"916": [(0, .53, .5, 1.15), (1.5, .52, .5, 1.0), (3.0, .51, .5, 1.0), (3.8, .51, .5, 1.008),
                           (4.05, .515, .42, 1.5), (4.25, .512, .33, 2.6), (4.42, .511, .2937, 6.0),
                           (4.75, .511, .2937, 7.5)],
                   "169": [(0, .47, .47, 1.15), (1.7, .445, .5, 1.0), (3.80, .45, .5, 1.0), (4.05, .49, .40, 1.5),
                           (4.25, .505, .33, 2.7), (4.42, .511, .275, 7.5), (4.75, .511, .275, 9.0)]},
              fx=dict(gain=[(0, 2.4), (0.45, 2.1), (1.6, 1.0)],
                      glow=[(0, .9), (1.5, 0)],
                      tint=[(0, *COOL), (1.6, 1, 1, 1)],
                      blur=[(3.95, 0), (4.25, 9), (4.42, 22), (4.75, 26)])),
         shutter=[(3.85, 0), (4.3, 1.6), (4.75, 1.6)], cam_warp=WARP, src_warp=WARP_SRC,
         # round 2 fix (review): the beam lights her lips but her eyes sit in the brim's shadow (eye median 17).
         # A soft shadow lift on the upper face (source px at src 7.20; eyes ~(2138, 444)), x2.1 on dark tones
         # only, in over 2.55-3.00 and out over 3.80-3.98 as the crash-push starts: her gaze reads at the stop.
         lift=dict(xy=(2136, 452), ax=(115, 66), gain=2.1, amp=[(2.55, 0), (3.0, 1), (3.8, 1), (3.98, 0)]),
         # round 2: the walk stop RESTS on the real frame 180 (src 7.20; Source index 52 = 7.18): the only frames
         # of the walk where the beam catches her face (face-box luma 39 vs 20-22 before 7.0), sharpest (0.91),
         # calm (face diff 6.5). Held exactly over 3.00-3.80 (stop +-0.4 s, <= 1 px/frame), reached by a gentle
         # catch-up walk from 1.5 s (0.8x avg instead of 0.57x); from 3.80 the original ramp into the lips.
         tmap=[(0, 5.10), (1.5, 6.0), (3.0, WALK_REST), (3.8, WALK_REST), (4.42, 8.68), (4.75, 9.0)])


# --- B: BG #1, close-up under the blue hat, eyes closed, beams behind (src 10.96 -> 12.68) ----------------
# RED TO RED: at the crossing (film 4.42, B src 11.08) B's lips are registered on A's (same output position,
# scale and angle; B's camera carries rot +3.3 deg, released by 0.55 s). B's lips at 11.08: centre (.583,.571),
# 182 px wide; its closed eyes are 292 px above them -> at the crossing zoom they are above the frame, and A's
# eyes are under 22 px of blur, so no frame shows two faces. B then pulls back out of the red onto her face.
# face centre x: 11.08 .57 | 11.22 .615 | 11.48 .54 | 11.72 .455 | 11.96 .50 | 12.12 .58 | 12.28 .645 |
# 12.48 .71 (hat .53-.89) | 12.68 hat .59-.96. Ending: the camera eases left onto the X of beams while she
# walks out of frame right (9:16 out by ~6.30, 16:9 by ~6.55); C floods in through those beams.
B = live(dict(C, s=(10.96, 12.68), f=(4.30, 6.75),
              cam={"916": [(0, .583, .589, 2.96, 3.3), (.12, .583, .589, 2.96, 3.3), (.30, .60, .53, 1.7, 1.2),
                           (.55, .585, .47, 1.12, .2), (.74, .545, .47, 1.05, 0), (1.10, .47, .47, 1.05, 0),
                           (1.6, .43, .49, 1.06, 0), (2.45, .20, .53, 1.08, 0)],
                   "169": [(0, .583, .551, 3.71, 3.3), (.12, .583, .551, 3.71, 3.3), (.30, .59, .51, 2.0, 1.2),
                           (.55, .565, .48, 1.15, .2), (1.10, .52, .47, 1.06, 0), (1.6, .46, .49, 1.15, 0),
                           (2.45, .26, .55, 1.5, 0)]},
              fx=dict(alpha=[(.09, 0), (.17, 1)], blur=[(0, 24), (.12, 22), (.55, 0)],
                      gain=[(1.85, 1), (2.45, 1.8)], glow=[(1.85, 0), (2.45, .6)])),
         tmap=[(-.2, 10.96), (.12, 11.08), (1.6, 12.04), (2.45, 12.68)])

# --- C: BG #98, she alone, full figure, arms open in the fan of beams (src 170.02-171.94) -----------------
# round 2: the rays stop RESTS on the real frame 4262 (src 170.48; Source index 11 = 170.46): arms wide open
# in the fan of beams, lips closed, eyes closed with the head tipped back (the old stop at ~170.92 was
# mid-syllable with the arms already closing). The stop moves 7.60 -> 7.35; held exactly over 6.95-7.75
# (stop +-0.4 s). Through live(): the camera keys hold or are smoothstep-shaped, so pchip == the old kf.
RAYS_REST = 170.02 + 11 / 25
CC = live(dict(C, s=(170.02, 171.94), f=(6.20, 9.20),
          wipe=dict(keys=[(.05, 0), (.45, 1)], soft=.3),
          cam={"916": [(0, .47, .5, 1.0), (3.0, .47, .5, 1.0)],
               "169": [(0, .50, .5, 1.05), (1.4, .50, .5, 1.0), (3.0, .50, .5, 1.0)]},
          fx=dict(gain=[(.05, 1.8), (.6, 1.0), (2.4, 1), (2.95, 3.4)],
                  glow=[(.05, .6), (.6, 0), (2.3, 0), (2.95, 1)])),
          tmap=[(0, 170.02), (0.75, RAYS_REST), (1.55, RAYS_REST), (3.0, 171.50)])

# --- D: BG #61 at 120.84, the real frame (no interpolation): she points straight at the white disc ---------
# 120.84 (4K fractions): face (.42,.25), hat x .16-.34, shoulder (.58,.62), hand (.83,.72), finger tip
# (.869,.71), disc (.897,.494) r ~.022 of the width. The guitarist is at x < .12: the window's left edge stays
# > .23 (16:9) / > .30 (9:16). The flare of 120.68 is rebuilt as a light: a stage flare screened onto the
# source around the disc, wide and blown at first (C's white continues into it), condensing onto the disc while
# the camera follows her gesture: her face -> along the arm -> the finger tip -> into the light.
D0, D1 = 9.12, 11.05
BEAM_WHITE = (232, 246, 252)            # (round 1 name: LIGHT; LIGHT is now the site export)
D = live(dict(C, act=ACT, s=(120.84, 120.84), f=(D0, D1),
              cam={"916": [(0, .42, .42, 1.0), (.35, .43, .43, 1.05), (1.0, .82, .58, 1.3), (1.62, .897, .494, 2.8)],
                   "169": [(0, .58, .47, 1.1), (.45, .60, .475, 1.18), (1.0, .78, .54, 1.9), (1.62, .897, .494, 4.0)]},
              fx=dict(gain=[(0, 1.6), (.6, 1.0)], glow=[(0, .8), (.8, 0)])),
         shutter=[(.35, 0), (.68, 1.0), (1.1, .9), (1.45, 0)],
         flare=dict(xy=(.897, .494), color=BEAM_WHITE, stretch=1.5,
                    amp=[(0, 1.0), (.8, .62), (1.4, 0)], rad=[(0, .42), (.85, .30), (1.4, .05)]))
# camera and picture are both at rest on the handoff from D0 + 1.62 = 10.74; the frozen handoff takes over
# at 10.75 (identical pixels) and holds to the end (18 frames).
# the light between C and D: C's beams bloom into it, D's flare is born out of it (the cut sits inside)
FLARE = dict(color=BEAM_WHITE, f=(8.85, 9.55), fx=dict(alpha=[(0, 0), (.28, 1), (.34, 1), (.7, 0)]))

S5 = [
    A, B, CC, D, FLARE,
    # the fog (S4's last state) on top: exactly the handoff for 2+ frames, then it thins into the haze
    H.clip(H.HANDOFF_45, 0.0, 0.9, fx=dict(alpha=[(0.085, 1), (0.9, 0)])),
    H.clip(H.HANDOFF_56, D1 - 0.30, D1 + 0.45),    # the disc, frozen: last >= 6 frames are exactly the handoff
]

STOPS = {"walk": 3.4, "rays": 7.35}
DUR = D1 + 0.45

# Text rooms (output px x, y, w, h), measured on the rendered stop frames (luma 0-255 inside the box).
# Type colour: warm white (#f4efe6); every room wants the 0.35 radial vignette of DIRECTION 5.2 except where noted.
#  walk 916: the dark haze band above her hat (mean 60, p90 90, max 114; re-measured on the final render): kicker + "Five songs, five worlds." on one
#            line. The video tiles go in TILE_ROOM: a bottom band on its own scrim (TILE_SCRIM), not over her body;
#            the band covers the jacket hem and her hands, p90 167). No stage floor is ever in frame in BG #0.
#       169: the beam haze left of her (mean 143, p90 182): bright, this is where the luma reveal happens;
#            the vignette is needed here.
#  rays 916: the dark haze above her hat (mean 46, max 125).  169: lower-left haze (mean 59, p90 94).
TEXT_ROOM = {
    "walk": {"916": (80, 40, 920, 180), "169": (80, 360, 560, 520)},
    "rays": {"916": (80, 40, 920, 190), "169": (80, 660, 620, 360)},
}
# Five video tiles. 9:16: she fills the frame at the walk stop (z1.0 is the source's full height, no floor is
# ever in frame), so the tiles do NOT sit on her body: they are a one-row horizontal snap-scroller in the bottom
# band, on their own scrim (TILE_SCRIM: a dark gradient rising from the bottom edge, ink #14110f, 0.78 -> 0).
TILE_ROOM = {"walk": {"916": (40, 1660, 1000, 220), "169": (80, 360, 560, 520)}}
TILE_SCRIM = {"walk": {"916": dict(box=(0, 1500, 1080, 420), color="#14110f", alpha=(0.78, 0.0), direction="to top"),
                       "169": None}}

# Site choreography hooks. walk: the copy is revealed through the beams (luma reveal, the same formula as
# seq wipe) between reveal[0] and reveal[1], and leaves before the push-through starts (exit).
TEXT_FX = {
    "walk": {"mode": "luma-reveal", "reveal": (2.80, 3.20), "exit": (3.62, 3.95)},
    "rays": {"mode": "fade", "reveal": (6.80, 7.10), "exit": (7.60, 7.95)},
}


def _cam_at(c, aspect, t):
    """(cx, cy, z) actually used by clip c at clip time t (after clamp), for track export."""
    if "fn" in c:
        cx, cy, z = pchip(c["cam"][aspect], c.get("warp", lambda x: x)(t))[:3]
    else:
        cx, cy, z = seq.kf(c["cam"][aspect], t)[:3]
    if c.get("clamp"):
        W, H = c["act"][0], c["act"][1]
        cx, cy = seq.clamp(_Shape(H, W), aspect, cx, cy, z)
    return cx, cy, z


class _Shape:
    """Stand-in with .shape for seq.clamp (it only reads the picture size)."""
    def __init__(self, H, W):
        self.shape = (H, W, 3)


def _xy(act, aspect, cam, sx, sy):
    W, H = act[0], act[1]
    r = seq.ASPECTS[aspect]["ratio"]; out = seq.ASPECTS[aspect]["out"]
    cx, cy, z = cam
    h = H / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    return (sx * W - (cx * W - w / 2)) * out[0] / w, (sy * H - (cy * H - h / 2)) * out[1] / h, w


def _tracks():
    """TRACKS = {stop: {aspect: [(film_t, x, y, s, blur, rot), ...]}}: every frame from 1.2 s before to 1.2 s
    after the stop. The anchor is the source point under the centre of the text room at the stop frame."""
    clips = {"walk": A, "rays": CC}
    T = {}
    for stop, ts in STOPS.items():
        c = clips[stop]; f0 = c["f"][0]
        T[stop] = {}
        for a in ("916", "169"):
            x, y, w, h = TEXT_ROOM[stop][a]
            cam0 = _cam_at(c, a, ts - f0)
            out = seq.ASPECTS[a]["out"]
            W, Hh = c["act"][0], c["act"][1]
            # invert: output (ox, oy) -> source fraction
            r = seq.ASPECTS[a]["ratio"]; hh = Hh / cam0[2]; wpx = hh * r
            sx = (cam0[0] * W - wpx / 2 + (x + w / 2) * wpx / out[0]) / W
            sy = (cam0[1] * Hh - hh / 2 + (y + h / 2) * hh / out[1]) / Hh
            rows = []
            for k in range(int(round((ts - 1.2) * seq.FPS)), int(round((ts + 1.2) * seq.FPS)) + 1):
                ft = k / seq.FPS; t = ft - f0
                cam = _cam_at(c, a, t)
                ox, oy, _ = _xy(c["act"], a, cam, sx, sy)
                blur = seq.kf(c.get("fx", {}).get("blur"), t, 0)
                rows.append((round(ft, 4), round(float(ox), 1), round(float(oy), 1), round(float(cam[2] / cam0[2]), 4),
                             round(float(blur), 2), 0.0))
            T[stop][a] = rows
    return T


TRACKS = _tracks()


# --- round-2 exports (DIRECTION 10.5.6) --------------------------------------------------------------------
DATA = "/Users/mosiho/Projects/Moonshid/footage/work/s5/data"
OUT = "/Users/mosiho/Projects/Moonshid/footage/work/s5/out"


def _load_light():
    import json
    p = f"{DATA}/light.json"
    return json.load(open(p)) if os.path.exists(p) else {}


LIGHT = _load_light()        # {stop: {aspect: [[t, x, y, r, g, b, k]]}} measured on the render (python3 s5.py light)


def _mark(_unused, pts, t0, t1, a):
    """[[t, x, y, s, rot, blur]] of source point(s) of a live clip: pts = [(t_from, (sx, sy)), ...] (the
    point may hand over, e.g. A's lips -> B's lips at the registered crossing)."""
    rows = []; z0 = None
    for k in range(int(round(t0 * seq.FPS)), int(round(t1 * seq.FPS)) + 1):
        ft = k / seq.FPS
        cc, (sx, sy) = [(cl, p) for tt, cl, p in pts if ft >= tt][-1]
        t = ft - cc["f"][0]
        v = pchip(cc["cam"][a], cc.get("warp", lambda x: x)(t))
        cam = _cam_at(cc, a, t)
        ox, oy, _ = _xy(cc["act"], a, cam, sx, sy)
        z0 = z0 or cam[2]
        rows.append([round(ft, 4), round(float(ox), 1), round(float(oy), 1), round(float(cam[2] / z0), 4),
                     round(float(v[3]) if len(v) > 3 else 0.0, 2),
                     round(float(seq.kf(cc.get("fx", {}).get("blur"), t, 0)), 2)])
    return rows


def _seam_marks():
    import json
    spec = {
        "s5-fog": ((0.0, 1.6), "burn", "LIGHT", [(0.0, A, (.53, .47))]),            # the beam crossing
        "s5-lips": ((4.05, 4.75), "smear", "RED", [(0.0, A, LIPS_A), (4.42, B, (.583, .571))]),
        "s5-beams": ((6.20, 6.75), "wipe", "BEAM", [(0.0, CC, (.47, .38))]),
        "s5-light": ((9.12, 10.74), "smear", "MOON", [(0.0, D, (.897, .494))]),      # her finger -> the disc
    }
    out = {}
    for name, ((t0, t1), mode, word, pts) in spec.items():
        d = {"t": (t0, t1), "mode": mode, "word": word}
        pts3 = [(tt, cl, p) for tt, cl, p in pts]
        for a in ("916", "169"):
            d[a] = _mark(None, pts3, t0, t1, a)
        out[name] = d
    return json.loads(json.dumps(out, default=float))


def trim_marks(marks):
    """Keep only the frames where the mark is on screen (within 5 % of the frame) in BOTH aspects; "t" follows."""
    for d in marks.values():
        ok = None
        for a in ("916", "169"):
            ow, oh = seq.ASPECTS[a]["out"]
            o = [(-.05 * ow <= r[1] <= 1.05 * ow) and (-.05 * oh <= r[2] <= 1.05 * oh) for r in d[a]]
            ok = o if ok is None else [p and q for p, q in zip(ok, o)]
        i0 = ok.index(True) if True in ok else 0
        i1 = len(ok) - ok[::-1].index(True) if True in ok else len(ok)
        for a in ("916", "169"):
            d[a] = d[a][i0:i1]
        d["t"] = (d["916"][0][0], d["916"][-1][0])
    return marks


SEAM_MARKS = trim_marks(_seam_marks())

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "light":
        from s4 import measure_light
        os.makedirs(DATA, exist_ok=True)
        measure_light(OUT, STOPS, TEXT_ROOM, f"{DATA}/light.json")
        print("LIGHT written")
        sys.exit()
    d = seq.render(S5, "/Users/mosiho/Projects/Moonshid/footage/work/s5/out", "film")
    print("S5 duration", d)
