"""S3 — Roots / the sun (ROUND 2). Source: Mastat Mikonam (MM) 4K, 3456x2160 (16:10), 25 fps, full frame, clamp=True.

Seams (none of them a dip to black; each uses >= 2 of registration / generated layer / own matte / carried light):
  gold>A   THE GOLD CONTRACTS INTO THE SUN: S2's gold (HANDOFF_23, 2 frames) becomes a generated sun disc that
           shrinks from beyond the frame onto #70's TRACKED real flare (centroid of the blown sky, per source frame);
           crepuscular rays are radial streaks of the picture's own blown sky gaps between the leaves. Under it the
           over-exposed, gold-multiplied picture falls to normal; the disc fades and the real flare takes over.
  A>B      RED TO RED, REGISTERED: A's push settles on the pomegranate in her hand; B's camera is SOLVED PER FRAME so
           the pomegranate in her bowl (circle fitted to an HSV red segmentation, both shots) lands on A's fruit with
           the same screen centre and radius; both are blurred (never two sharp hands), then B pulls back.
  B>C      the door turns first (B's turquoise door/bowl reveal C first, her face last, radial zoom blur on her face).
  C>D      the world turns over (tilt down to the basket, vertical smear, the carpet lands at -90 and turns to 0).
  D>end    THE SUNLIGHT COMES ONTO THE CARPET: a generated window-light patch (soft parallelogram with fading mullion
           shadows) lives in the carpet's source space, slides in from the upper left and grows over the field while
           the camera glides there; by the end it covers the window with exactly HANDOFF_34 v2's grade, so the last
           6 frames (H.clip(HANDOFF_34)) continue it pixel for pixel. No dim after the stop.

Shots (all checked frame by frame at 4K, only she is in them):
  A  #70 116.08-116.64 (a hidden jump cut at 116.02 and the flashes 115.60/115.64 are before it; next shot 116.72)
  B  #0  0.08-1.24     (title starts 1.32; no text in range)
  C  #61 94.44-97.20   (band shot with men up to 94.32; next shot 97.32). The chalk graffiti on the sunlit wall
                       (.70-.75, .05-.13) is painted out (wall texture cloned from (-240, -60) src px, matched in
                       gain), because the 9:16 text room is that wall.
  D  #64 103.32-104.40 (flash 102.78-102.86); 104.16-104.40 real frames, then 104.40 frozen (= HANDOFF_34's frame).
STOPS (10.4, scored in code; real source frames): door = B #0 0.92 (medium close, eyes to camera, lips closed),
carpet = 104.40 (eyes closed serenely, mouth closed; real frames 104.16-104.40 lead into it).
Camera paths are monotone cubic splines per channel, sampled into a key on every output frame (clip starts
are frame-aligned, so every rendered frame lands exactly on a key).
"""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import seq
import handoffs as H

MM = H.MM
ACT = H.ACT["MM"]                     # (3456, 2160, 0)
W, HH = ACT[0], ACT[1]
C = dict(src=MM, act=ACT, clamp=True, dedust=True)   # MM has single-frame white/blue specks: seq dedust
GOLD = H.HANDOFF_23["color"]          # (255, 218, 166)
FPS = seq.FPS
A169_CX = .495


def fr(x):
    """snap a film time to the output frame grid"""
    return round(x * FPS) / FPS


# ------------------------------------------------------------------------------------------ camera maths
def pchip(ts, vs, t):
    """monotone cubic (Fritsch-Carlson) through (ts, vs), zero slope at both ends, constant outside."""
    ts = np.asarray(ts, float); vs = np.asarray(vs, float)
    if t <= ts[0]:
        return float(vs[0])
    if t >= ts[-1]:
        return float(vs[-1])
    n = len(ts)
    h = np.diff(ts); d = np.diff(vs) / h
    m = np.zeros(n)
    for k in range(1, n - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    k = int(np.searchsorted(ts, t) - 1)
    s = (t - ts[k]) / h[k]
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s
    h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
    return float(h00 * vs[k] + h10 * h[k] * m[k] + h01 * vs[k + 1] + h11 * h[k] * m[k + 1])


class Path:
    """cam path: per channel a list of (T_film, value) keys; zoom is interpolated in log space."""

    def __init__(self, cx, cy, z, rot=None, nominal=None):
        self.ch = dict(cx=cx, cy=cy, z=[(t, np.log(v)) for t, v in z], rot=rot)
        self.nominal = nominal      # aspect: z keys are "nominal" (see real_z)

    def at(self, T):
        z = float(np.exp(pchip(*zip(*self.ch["z"]), T)))
        if self.nominal:
            z = real_z(self.nominal, z)
        v = [pchip(*zip(*self.ch["cx"]), T), pchip(*zip(*self.ch["cy"]), T), z]
        if self.ch["rot"] is not None:
            v.append(pchip(*zip(*self.ch["rot"]), T))
        return tuple(v)

    def keys(self, f0, f1):
        n = int(round((f1 - f0) * FPS))
        return [(k / FPS,) + self.at(f0 + k / FPS) for k in range(n + 1)]


def real_z(aspect, zn):
    """seq.window switches from the height-limited to the width-limited window at the z where the window
    becomes wider than the picture (16:9 on MM: z = 1.111), and the scale JUMPS there (0.556 -> 0.617 output px
    per source px). A nominal zoom zn (always height-limited maths: scale = zn * ow / (HH * r)) is mapped to the
    real z that gives that scale, so a zoom-out through that point stays continuous (z in (1.0, 1.111) is skipped)."""
    r = seq.ASPECTS[aspect]["ratio"]; ow = seq.ASPECTS[aspect]["out"][0]
    if HH * r / zn <= W:
        return zn
    return zn * ow / (HH * r) * W / ow


def win_size(aspect, z):
    r = seq.ASPECTS[aspect]["ratio"]
    h = HH / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    return w, h


def eff_cam(aspect, v, clamp=True):
    """the camera seq actually uses (clamp applied on the unrotated window, like seq.render)"""
    cx, cy, z = v[:3]
    if clamp:
        w, h = win_size(aspect, z)
        hx, hy = min(.5, w / W / 2), min(.5, h / HH / 2)
        cx, cy = min(max(cx, hx), 1 - hx), min(max(cy, hy), 1 - hy)
    return (cx, cy, z) + tuple(v[3:])


def to_screen(aspect, v, sx, sy):
    """output px of source point (sx, sy) (fractions) under cam v = (cx, cy, z[, rot]) — seq.window maths"""
    cx, cy, z = v[:3]
    rot = v[3] if len(v) > 3 else 0.0
    w, h = win_size(aspect, z)
    ow, oh = seq.ASPECTS[aspect]["out"]
    s = ow / w
    a = np.deg2rad(rot); ca, sa = np.cos(a), np.sin(a)
    dx, dy = (sx - cx) * W, (sy - cy) * HH
    return ow / 2 + s * (ca * dx + sa * dy), oh / 2 + s * (-sa * dx + ca * dy)


def cam_for(aspect, src_pt, scr_pt, scale):
    """cam (cx, cy, z) that puts src_pt (fractions) at output px scr_pt with `scale` output px per source px"""
    ow, oh = seq.ASPECTS[aspect]["out"]
    r = seq.ASPECTS[aspect]["ratio"]
    z = HH * r / (ow / scale)          # window width ow/scale (<= W) gives the same window in both regimes
    w, h = win_size(aspect, z)
    return (src_pt[0] - (scr_pt[0] / ow - .5) * w / W, src_pt[1] - (scr_pt[1] / oh - .5) * h / HH, z)


def scale_of(aspect, z):
    return seq.ASPECTS[aspect]["out"][0] / win_size(aspect, z)[0]


def corners(aspect, v):
    """source-px corners of the (rotated) window"""
    cx, cy, z = v[:3]
    rot = v[3] if len(v) > 3 else 0.0
    w, h = win_size(aspect, z)
    a = np.deg2rad(rot); ca, sa = np.cos(a), np.sin(a)
    out = []
    for ex, ey in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        ox, oy = ex * w / 2, ey * h / 2           # offset in un-rotated source px
        out.append((cx * W + ca * ox - sa * oy, cy * HH + sa * ox + ca * oy))
    return out




# ------------------------------------------------------------------------------------------ the film
def _lerp_table(tab, t):
    """linear interpolation in a table [(t, v1, v2, ...)], clamped at the ends"""
    ts = [r[0] for r in tab]
    return tuple(float(np.interp(t, ts, [r[k] for r in tab])) for k in range(1, len(tab[0])))


def sm01(x):
    return seq.smooth(x)


# --- A: #70 pomegranate under the sun (film 0 - 2.58), source 116.08 -> 116.64 (0.22x)
A_F = (0.0, fr(2.6))
A_S = (116.08, 116.64)
# the real sun flare: centroid of the blown sky (luma > 205 in the upper-left 50 % x 60 %), per source frame,
# 3-tap smoothed; its blown area has an equivalent radius of ~300-350 src px
_FL = [(116.08, .370, .281), (116.12, .359, .292), (116.16, .370, .294), (116.20, .366, .305), (116.24, .370, .314),
       (116.28, .372, .330), (116.32, .372, .347), (116.36, .371, .363), (116.40, .373, .379), (116.44, .374, .383),
       (116.48, .371, .367), (116.52, .364, .330), (116.56, .357, .293), (116.60, .354, .267), (116.64, .350, .249)]
FLARE = [(_FL[k][0],) + tuple(np.mean([_FL[j][c] for j in range(max(0, k - 1), min(len(_FL), k + 2))])
                              for c in (1, 2)) for k in range(len(_FL))]
SUN_R_SRC = 170                       # generated disc radius (src px): ~.55 x the flare's blown radius
# circle fitted to the HSV red segmentation (hue <= 8 or >= 170, sat > 110), convex hull, min enclosing circle
FRUIT_A = [(116.40, .5385, .6349, 276), (116.44, .5385, .6370, 276), (116.48, .5446, .6199, 285),
           (116.52, .5281, .5945, 289), (116.56, .5244, .5564, 263), (116.60, .5154, .5260, 260),
           (116.64, .5057, .5193, 251)]
FRUIT_B = [(0.08, .5127, .7887, 126), (0.16, .5133, .7913, 127), (0.24, .5139, .7920, 128), (0.32, .5145, .7923, 129)]

PA = {"916": Path(cx=[(0, .44), (1.2, .46), (1.95, .53), (A_F[1], .51)],      # the flare stays in frame
                  cy=[(0, .36), (1.2, .46), (1.95, .57), (A_F[1], .53)],      # until the disc hands over
                  z=[(0, 1.22), (1.3, 1.28), (1.95, 1.5), (A_F[1], 2.2)]),
      "169": Path(cx=[(0, .36), (1.3, .45), (1.95, .50), (A_F[1], A169_CX)],
                  cy=[(0, .36), (1.3, .50), (1.95, .56), (A_F[1], .52)],
                  z=[(0, 1.15), (1.3, 1.2), (1.95, 1.4), (A_F[1], 2.3)])}


def a_src(T):
    return A_S[0] + (A_S[1] - A_S[0]) * min(max(T, A_F[0]), A_F[1]) / (A_F[1] - A_F[0])


def flare_screen(a, T):
    v = eff_cam(a, PA[a].at(T))
    x, y = to_screen(a, v, *_lerp_table(FLARE, a_src(T)))
    return x, y, SUN_R_SRC * scale_of(a, v[2])


# --- B: #0 bowl in front of the blue door. B1 film 2.3 -> DOOR, source 0.08 -> 0.92 (the pull-back from the
# fruit up to her eyes), B2 DOOR -> end of the cross, source 0.92 -> 1.24. STOP door = B at 0.92 (a real frame):
# medium close, eyes to camera, lips closed, the hat clear of the eyes (ROUND 2 fix: #61 is too wide for a stop).
DOOR = 132 / FPS                       # film 5.5
X_F = (fr(5.95), fr(6.45))             # the B>C cross (the camera is still until DOOR + .4)
X_F_END = X_F[1]
B_F = (fr(2.3), X_F_END)
B1_F, B1_S = (B_F[0], DOOR), (0.08, 0.92)
B1A_F, B1A_S = (B_F[0], fr(3.4)), (0.08, 0.50)     # her blink (0.36-0.44) passes while her face is still above frame
B1B_F, B1B_S = (fr(3.4), DOOR), (0.50, 0.92)
B2_F, B2_S = (DOOR, X_F_END), (0.92, 1.24)
B_S = (0.08, 1.24)
FACE_STOP = (.49, .27)                 # between her eyes in B at 0.92 (src fractions)
FACE_B = (.50, .32)                    # face point (between the eyes) in B
FACE_C = (.497, .31)                   # the same in C (#61); hat widths 968 / 294 source px (x3.3)


def b_src(T):
    F, S = (B1A_F, B1A_S) if T <= B1A_F[1] else (B1B_F, B1B_S) if T <= DOOR else (B2_F, B2_S)
    return S[0] + (S[1] - S[0]) * (T - F[0]) / (F[1] - F[0])


def fruit_a_screen(a, T):
    v = eff_cam(a, PA[a].at(min(T, A_F[1])))
    x, y, r = _lerp_table(FRUIT_A, a_src(T))
    sx, sy = to_screen(a, v, x, y)
    return sx, sy, r * scale_of(a, v[2])


class RegPath:
    """B's camera. Until A's last frame it is SOLVED per frame: B's pomegranate (centre + radius) lands on A's
    pomegranate on screen. After it, a monotone spline continues from the solved camera into the pull-back
    (B keeps pulling back through the cross; once its edges have turned to C it lurches on past z=1)."""

    def __init__(self, a, cx, cy, z, nominal=None):
        self.a = a
        s = self.solve(A_F[1])
        self.tail = Path(cx=[(A_F[1], s[0])] + cx, cy=[(A_F[1], s[1])] + cy, z=[(A_F[1], s[2])] + z, nominal=nominal)

    def solve(self, T):
        x, y, r = fruit_a_screen(self.a, T)
        bx, by, br = _lerp_table(FRUIT_B, b_src(T))
        return cam_for(self.a, (bx, by), (x, y), r / br)

    def at(self, T):
        return self.solve(T) if T <= A_F[1] + 1e-9 else self.tail.at(T)

    def keys(self, f0, f1):
        n = int(round((f1 - f0) * FPS))
        return [(k / FPS,) + self.at(f0 + k / FPS) for k in range(n + 1)]


# the pull-back rises from the fruit to her eyes and settles on the stop framing by DOOR - .45: 9:16 z 1.0
# (scale .89, no upscale) with her face in the left third and the door/wall strip right of the hat as the room;
# 16:9 z 1.55 (scale .78) face left-centre, the shaded ochre wall right of the door as the room. Still until
# DOOR + .4, then it lurches back through the cross (same B zooms at the middle/end of the cross as round 1).
X_MID = (X_F[0] + X_F[1]) / 2
HOLD = (fr(DOOR - .45), fr(DOOR + .4))
STOP_CAM = {"916": (.565, .50, 1.0), "169": (.609, .341, 1.55)}
_s9, _s1 = STOP_CAM["916"], STOP_CAM["169"]
PB = {"916": RegPath("916", cx=[(3.6, .52)] + [(T, _s9[0]) for T in HOLD] + [(X_F[1], .53)],
                     cy=[(3.6, .60), (4.4, .52)] + [(T, _s9[1]) for T in HOLD] + [(X_F[1], .50)],
                     z=[(3.3, 1.9), (4.3, 1.12)] + [(T, _s9[2]) for T in HOLD + (X_F[0] + 3 / FPS,)]
                     + [(X_MID, .675), (X_F[1], .40)]),     # z >= 1 (no rim outside the picture) for 3 frames
      "169": RegPath("169", cx=[(3.6, .55)] + [(T, _s1[0]) for T in HOLD] + [(X_F[1], .50)],
                     cy=[(3.6, .55)] + [(T, _s1[1]) for T in HOLD] + [(X_F[1], .45)],
                     z=[(3.3, 1.95), (4.3, 1.62)] + [(T, _s1[2]) for T in HOLD] + [(X_MID, 1.14), (X_F[1], 1.03)],
                     nominal="169")}

# --- the B>C cross. The door turns first (B's turquoise door and the bowl area reveal C first),
# her face crosses last, under a radial zoom blur centred on her face (the pull-back lurches outward).
C_ZMID = {"916": 2.05, "169": 3.15}    # C's zoom at the middle of the cross: <= 1.83 output px per source px
SCALE_CAP = 1.85

# --- C: #61 she stands in the blue door. Two clips on one camera path:
#   C1 5.96-7.00 source 95.44-96.48 (~1x)  the pull-back to the wide door
#   C3 7.00-8.54 source 96.48-97.20 (0.47x)  the tilt down to the basket
C1_F, C1_S = (X_F[0], 168 / FPS), (95.72 + 19 / 25 - (168 / FPS - X_F[0]) * 24 / 25, 95.72 + 19 / 25)
C3_F, C3_S = (168 / FPS, fr(8.55)), (95.72 + 19 / 25, 97.20)
BASKET = (.375, .865)                  # the red fruit in the basket at her feet (source fractions)
# 9:16: z 1.0 has no headroom, so she stands in the LEFT third (face x ~285 px) and the sunlit ochre wall right
# of the door is the text room. 16:9: a medium-wide frame, the door left of centre, the sunlit wall on the right.
DOOR_CAM = {"916": (.58, .50, 1.0), "169": (.55, .41, 1.4)}


def _b_logv(a, T, dt=.04):
    return (np.log(PB[a].at(T + dt)[2]) - np.log(PB[a].at(T - dt)[2])) / (2 * dt)


def _c_path(a, stop, tilt, rot):
    """C's camera. Zoom: its own strictly decreasing log path through the cross, with B's log-zoom velocity
    at the middle of the cross. Position: her face where B's face is on screen (face point only)."""
    v = max(_b_logv(a, X_MID), -.9)
    zk = [(T, C_ZMID[a] * np.exp(v * (T - X_MID))) for T in (X_F[0], X_MID, X_F[1])]
    pk = []
    for T, z in zk:
        p = to_screen(a, eff_cam(a, PB[a].at(T)), *FACE_B)
        pk.append((T,) + cam_for(a, FACE_C, p, scale_of(a, z))[:2])
    return Path(cx=[(t, x) for t, x, _ in pk] + [(k[0], k[1]) for k in stop + tilt],
                cy=[(t, y) for t, _, y in pk] + [(k[0], k[2]) for k in stop + tilt],
                z=zk + [(k[0], k[3]) for k in stop + tilt], rot=rot)


_d9, _d1 = DOOR_CAM["916"], DOOR_CAM["169"]
PC = {"916": _c_path("916", [(6.95,) + _d9, (7.08, _d9[0], _d9[1], _d9[2] * 1.02)],
                     [(7.65, .45, .64, 1.4), (8.3, .379, .835, 3.3), (8.55, .377, .836, 3.55)],
                     rot=[(7.0, 0), (7.85, 0), (8.55, 8)]),
      "169": _c_path("169", [(6.95,) + _d1, (7.08, _d1[0], _d1[1], _d1[2] * 1.02)],
                     [(7.65, .45, .66, 1.75), (8.3, .379, .845, 4.3), (8.55, .377, .85, 4.7)],
                     rot=[(7.0, 0), (7.85, 0), (8.55, 8)])}

# --- D: #64 she lies on the red carpet. D1 lands (flow-slowed), D2 real frames 104.16-104.40, then 104.40 frozen
# (the stop and the glide). STOP carpet = 104.40 at film 9.875 (real frames from 9.54 on; camera still from 9.45).
D1_F, D1_S = (fr(8.25), 229 / FPS), (103.32, 104.16)
D2_F, D2_S = (229 / FPS, 235 / FPS), (104.16, 104.40)
GLIDE = (fr(10.3), fr(11.95))           # leave the stop .. settle on HANDOFF_34
FZ_F = (D2_F[1], GLIDE[1])
HOLD_F = (GLIDE[1], GLIDE[1] + 6 / FPS)  # 6 frames of HANDOFF_34, untouched
CARPET = 237 / FPS
H34 = {a: H.HANDOFF_34["cam"][a][0][1:] for a in ("916", "169")}
H34_PT = {a: H34[a][:2] for a in H34}   # the field point the glide brings to the centre of the frame
# landing: rotated -90 on the sunlit carpet above her hat (the brightest red of the shot), then the world
# turns back to 0 while the camera pulls back to her
_PD = {"916": Path(cx=[(8.25, .44), (9.2, .38), (9.45, .372), (10.0, .372)],
                   cy=[(8.25, .16), (8.8, .40), (9.2, .49), (9.45, .50), (10.0, .50)],
                   z=[(8.25, 2.4), (8.8, 1.75), (9.2, 1.06), (9.45, 1.0), (10.0, 1.0)],
                   rot=[(8.25, -90), (9.2, 0), (10.0, 0)]),
       "169": Path(cx=[(8.25, .36), (9.2, .39), (9.45, .387), (10.0, .387)],
                   cy=[(8.25, .225), (8.6, .31), (9.2, .42), (9.45, .43), (10.0, .43)],
                   z=[(8.25, 4.0), (8.8, 2.75), (9.2, 1.5), (9.45, 1.44), (10.0, 1.44)],
                   rot=[(8.25, -90), (9.2, 0), (10.0, 0)])}


def _profile(T, T0, T1, acc=.4, dec=.55):
    """0..1 progress with a raised-cosine trapezoid velocity (accelerate, cruise, decelerate)"""
    if T <= T0:
        return 0.0
    if T >= T1:
        return 1.0
    n = 400
    ts = np.linspace(T0, T1, n + 1)
    v = np.ones(n + 1)
    a = ts - T0; d = T1 - ts
    v = np.where(a < acc, .5 - .5 * np.cos(np.pi * a / acc), v)
    v = np.where(d < dec, np.minimum(v, .5 - .5 * np.cos(np.pi * d / dec)), v)
    c = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2)])
    return float(np.interp(T, ts, c / c[-1]))


ZG = {"916": 1.3, "169": 0.8}       # zoom timing exponent of the glide (lower = zoom earlier)


class GlidePath:
    """D's camera: the landing path, then the glide that brings the field point to the frame centre in a straight
    screen line while the zoom moves in log space. The clamp pins the window to the picture edge for part of
    the way, so the progress is re-timed on the field point's ACTUAL (clamped) screen path: its speed follows
    the trapezoid profile exactly."""

    def __init__(self, a, base):
        self.a, self.base = a, base
        self.c0 = eff_cam(a, base.at(GLIDE[0]))
        x, y = to_screen(a, self.c0, *H34_PT[a])
        ow, oh = seq.ASPECTS[a]["out"]
        self.s0 = (x - ow / 2, y - oh / 2)
        self.ug = np.linspace(0, 1, 801)
        P = np.array([to_screen(a, eff_cam(a, self._cam(u)), *H34_PT[a]) for u in self.ug])
        A = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        self.arc = A / A[-1]

    def _cam(self, u):
        g = u ** ZG[self.a]
        z = float(np.exp((1 - g) * np.log(self.c0[2]) + g * np.log(H34[self.a][2])))
        s = scale_of(self.a, z)
        cx = H34_PT[self.a][0] - (1 - u) * self.s0[0] / s / W
        cy = H34_PT[self.a][1] - (1 - u) * self.s0[1] / s / HH
        return (cx, cy, z, 0.0)

    def at(self, T):
        if T <= GLIDE[0]:
            return self.base.at(T)
        q = _profile(T, *GLIDE)
        return self._cam(float(np.interp(q, self.arc, self.ug)))

    def keys(self, f0, f1):
        n = int(round((f1 - f0) * FPS))
        return [(k / FPS,) + self.at(f0 + k / FPS) for k in range(n + 1)]


PD = {a: GlidePath(a, _PD[a]) for a in ("916", "169")}


def cam(paths, f):
    return {a: paths[a].keys(*f) for a in ("916", "169")}


# ------------------------------------------------------------------------------------------ generated layers
def gold_grade(t, aspect, size, base):
    """multiply the picture by gold/255: blown highlights become exactly the S2 gold"""
    return np.clip(base, 0, 255) * (np.float32(GOLD) / 255), None


SUN_CORE = np.float32((255, 247, 228))
SUN_GLOW = np.float32((255, 200, 130))
SUN_F = (0.0, fr(2.0))
SUN_CONTRACT = (2 / FPS, 1.15)          # the gold contracts onto the flare
SUN_FADE = (1.1, 1.95)                  # the disc hands over to the real flare


def _radial_streak(img, centre, spread, n=14):
    """outward radial blur (streaks away from centre)"""
    h, w = img.shape[:2]
    acc = np.zeros_like(img)
    for k in range(n):
        s = 1 + spread * k / (n - 1)
        M = np.float32([[1 / s, 0, centre[0] * (1 - 1 / s)], [0, 1 / s, centre[1] * (1 - 1 / s)]])
        acc += cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return acc / n


def sun_state(a, t):
    """screen centre, radius, contraction e, fade of the generated sun at film time t"""
    x, y, rs = flare_screen(a, t)
    ow, oh = seq.ASPECTS[a]["out"]
    rbig = 1.35 * max(np.hypot(x - cx, y - cy) for cx in (0, ow) for cy in (0, oh))
    e = sm01((t - SUN_CONTRACT[0]) / (SUN_CONTRACT[1] - SUN_CONTRACT[0]))
    r = float(np.exp((1 - e) * np.log(rbig) + e * np.log(rs)))
    fade = 1 - sm01((t - SUN_FADE[0]) / (SUN_FADE[1] - SUN_FADE[0]))
    return x, y, r, e, fade


def sun_in(t, aspect, size, base):
    """the gold contracts into a sun disc sitting on the tracked real flare; rays from the blown sky gaps"""
    ow, oh = size
    x, y, R, e, fade = sun_state(aspect, t)
    q = 4
    sw, sh = ow // q, oh // q
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    d = np.hypot(xx * q + q / 2 - x, yy * q + q / 2 - y)
    fw = .2 * R + 3
    disc = np.clip((R - d) / fw + .5, 0, 1)
    disc = disc * disc * (3 - 2 * disc)
    glow = .6 * e * np.exp(-np.maximum(d - R, 0) / (1.1 * R))
    inner = np.clip(1 - d / max(R, 1), 0, 1) ** 1.4
    col = (np.float32(GOLD) + (e * inner)[..., None] * (SUN_CORE - np.float32(GOLD)))
    col = col * disc[..., None] + SUN_GLOW * (1 - disc[..., None])
    alpha = np.maximum(disc, glow) * fade
    # god rays: the picture's own blown sky between the leaves, streaked outward from the sun
    kr = .7 * sm01((t - .25) / .45) * (1 - sm01((t - 1.25) / .6))
    small = cv2.resize(base, (sw, sh), interpolation=cv2.INTER_AREA)
    if kr > .01:
        L = small.max(axis=2)
        m = np.clip((L - 215) / 40, 0, 1).astype(np.float32)
        rays = _radial_streak(m, (x / q, y / q), .55)
        rays = cv2.GaussianBlur(rays, (0, 0), 1.5) * kr
    else:
        rays = np.zeros((sh, sw), np.float32)
    lay = small * (1 - alpha[..., None]) + col * alpha[..., None]
    lay = 255 - (255 - lay) * (1 - rays[..., None] * (np.float32(GOLD) / 255))     # screen the rays on
    # composite at full res: the low-frequency layer is upsampled; the picture's own detail stays where the
    # disc does not cover it (full cover = exactly the layer, i.e. the flat gold)
    up = cv2.resize(lay, (ow, oh), interpolation=cv2.INTER_LINEAR)
    aup = cv2.resize(alpha.astype(np.float32), (ow, oh), interpolation=cv2.INTER_LINEAR)
    sm_up = cv2.resize(small, (ow, oh), interpolation=cv2.INTER_LINEAR)
    return up + (base - sm_up) * (1 - np.clip(aup, 0, 1))[..., None], None


_STASH = {}


def stash_b(t, aspect, size, base):
    """remember B alone (C is laid over it next); changes nothing"""
    _STASH[aspect] = base.copy()
    return base, None


XP = [(0, 0), (X_F[1] - X_F[0] - 1 / FPS, 1)]      # cross progress, t relative to X_F[0]
X_SOFT = .55


def door_matte(t, aspect, size, base):
    """B back on top of C, except where the cross has already turned: B's turquoise door and the bowl/lower
    frame turn first, her face and hat last."""
    B = _STASH[aspect]
    h, w = B.shape[:2]
    sm = cv2.resize(B, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    r, g, b = sm[..., 0], sm[..., 1], sm[..., 2]
    door = np.clip(((b - r) - 15) / 40, 0, 1) * np.clip(((g - r) - 5) / 30, 0, 1)
    yy = np.linspace(0, 1, sm.shape[0])[:, None]
    low = np.clip((yy - .5) / .35, 0, 1) ** 1.5 * .6 * np.ones_like(door)
    L = np.maximum(door, low).astype(np.float32)
    # outside B's picture (B zooms out past z=1 late in the cross): turn first
    v = eff_cam(aspect, PB[aspect].at(X_F[0] + t))
    (x0, y0), (x1, y1) = to_screen(aspect, v, 0, 0), to_screen(aspect, v, 1, 1)
    xs = np.arange(sm.shape[1])[None, :] * 8 + 4; ys = np.arange(sm.shape[0])[:, None] * 8 + 4
    out = ((xs < x0 + 12) | (xs > x1 - 12) | (ys < y0 + 12) | (ys > y1 - 12)).astype(np.float32)
    L = np.maximum(L, out)
    yb = to_screen(aspect, v, .5, .58)[1]          # B's bowl and hands: turn with the door, not with her face
    bowl = np.clip((ys - yb) / 60, 0, 1) * np.ones_like(L)
    L = np.maximum(L, bowl)
    L = cv2.GaussianBlur(L, (0, 0), 3)
    L = cv2.resize(L, (w, h), interpolation=cv2.INTER_LINEAR)
    p = seq.kf(XP, t, 0)
    reveal = np.clip((p * (1 + X_SOFT) - (1 - L)) / X_SOFT, 0, 1)
    # outside B's picture there is nothing of B to keep: C shows there at once (no black rim)
    out = cv2.resize(cv2.GaussianBlur(out, (0, 0), 2), (w, h), interpolation=cv2.INTER_LINEAR)
    reveal = np.maximum(reveal, np.clip(out * 1.5, 0, 1) * min(1.0, p / .12))
    # B's bowl and hands leave a little earlier than the door (review: no ghost of the fruit over C's torso)
    bowl = cv2.resize(cv2.GaussianBlur(bowl.astype(np.float32), (0, 0), 3), (w, h), interpolation=cv2.INTER_LINEAR)
    reveal = np.maximum(reveal, bowl * min(1.0, p / .2))
    return B, 1 - reveal


def face_alpha(a, t):
    """C's alpha at her face during the cross (L = 0 there: not door, not low frame, inside B's picture)"""
    p = seq.kf(XP, t, 0)
    return float(np.clip((p * (1 + X_SOFT) - 1) / X_SOFT, 0, 1))


ZB = {"916": [(0, 0), (X_MID - X_F[0] + .08, .11), (X_F[1] - X_F[0] + .14, 0)],
      "169": [(0, 0), (X_MID - X_F[0] + .08, .06), (X_F[1] - X_F[0] + .14, 0)]}
ZB_F = (X_F[0] + 1 / FPS, fr(X_F[1] + .14))


def _zoom_blur(img, centre, spread):
    """radial zoom blur: mean of copies scaled 1..1+spread about centre (streaks outward)"""
    h, w = img.shape[:2]
    rmax = max(np.hypot(centre[0] - x, centre[1] - y) for x in (0, w) for y in (0, h))
    n = int(np.clip(rmax * spread / 2.5, 3, 40))
    acc = np.zeros_like(img)
    for k in range(n):
        s = 1 + spread * k / (n - 1)
        M = np.float32([[s, 0, centre[0] * (1 - s)], [0, s, centre[1] * (1 - s)]])
        acc += cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n


def zoomblur(t, aspect, size, base):
    s = seq.kf(ZB[aspect], t, 0)
    if s < .004:
        return base, None
    c = to_screen(aspect, eff_cam(aspect, PB[aspect].at(X_MID)), *FACE_B)
    return _zoom_blur(np.clip(base, 0, 255).astype(np.float32), c, s), None


# the chalk graffiti on the sunlit wall of #61 (src px, with the source camera's drift as margin)
GRAF = (2385, 95, 2615, 320)
GRAF_DX, GRAF_DY = -240, -60            # plain sunlit wall up-left of it (the 9:16 window ends right of it)


WALL_LIFT = 1.15                        # the sun on the ochre wall a touch brighter (carries the oxblood spray)
WALL_RECT = (.595, -.05, .84, .37)      # src fractions, soft edges
WALL_SOFT = .045


def src_of(aspect, v, X, Y):
    """inverse of to_screen: source fractions of output px arrays X, Y under cam v"""
    cx, cy, z = v[:3]
    rot = v[3] if len(v) > 3 else 0.0
    s = scale_of(aspect, z)
    ow, oh = seq.ASPECTS[aspect]["out"]
    a = np.deg2rad(rot); ca, sa = np.cos(a), np.sin(a)
    u, w = (X - ow / 2) / s, (Y - oh / 2) / s
    return cx + (ca * u - sa * w) / W, cy + (sa * u + ca * w) / HH


def _wall_mask(aspect, v, size, q=8):
    ow, oh = size
    yy, xx = np.mgrid[0:oh // q, 0:ow // q].astype(np.float32)
    sx, sy = src_of(aspect, v, xx * q + q / 2, yy * q + q / 2)
    x0, y0, x1, y1 = WALL_RECT
    def ramp(d):
        r = np.clip(d / WALL_SOFT, 0, 1)
        return r * r * (3 - 2 * r)
    m = ramp(sx - x0) * ramp(x1 - sx) * ramp(sy - y0) * ramp(y1 - sy)
    return cv2.resize(m.astype(np.float32), (ow, oh), interpolation=cv2.INTER_LINEAR)


def make_wall_clean(f0):
    """C layer: the sunlit wall lifted a touch (fixed in source space), and the chalk graffiti painted out with
    the wall up-left of it (same frame, so grain and drift match)."""
    def wall_clean(t, aspect, size, base):
        T = f0 + t
        v = eff_cam(aspect, PC[aspect].at(T))
        ow, oh = size
        base = base * (1 + (WALL_LIFT - 1) * _wall_mask(aspect, v, size))[..., None]
        x0, y0, x1, y1 = GRAF
        pts = np.float32([to_screen(aspect, v, x / W, y / HH) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
        if pts[:, 0].max() < -40 or pts[:, 0].min() > ow + 40 or pts[:, 1].max() < -40 or pts[:, 1].min() > oh + 40:
            return base, None
        s = scale_of(aspect, v[2])
        q0 = np.array(to_screen(aspect, v, x0 / W, y0 / HH))
        q1 = np.array(to_screen(aspect, v, (x0 + GRAF_DX) / W, (y0 + GRAF_DY) / HH))
        sv = q1 - q0
        M = np.float32([[1, 0, sv[0]], [0, 1, sv[1]]])
        shifted = cv2.warpAffine(base, M, (ow, oh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                                 borderMode=cv2.BORDER_REFLECT)
        m = np.zeros((oh, ow), np.float32)
        cv2.fillConvexPoly(m, pts.astype(np.int32), 1.0)
        fe = max(3.0, 26 * s)
        m = cv2.GaussianBlur(m, (0, 0), fe)
        # match the local gain: ring around the box, base vs shifted
        ring = (cv2.GaussianBlur(m, (0, 0), 2 * fe) > .02) & (m < .02)
        if ring.sum() > 50:
            g = base[ring].mean(0) / np.maximum(shifted[ring].mean(0), 1)
            shifted = shifted * np.float32(g)
        m = np.clip(m * 1.15, 0, 1)[..., None]
        return base * (1 - m) + shifted * m, None
    return wall_clean


# auto-exposure along a seam: keeps the mean luma on a smooth log path between two measured end levels (weight 0
# at the ends, so it cannot step), so a passage through shade never reads as a dip and rebound (10.1.3).
#   B>C: the bright blurred bowl -> her face in the door's shade -> the sunlit wall
#   C>D: the turn passes the shaded basket and lands on the sunlit carpet
def make_exposure_flow(F, L, lo=.7, hi=1.4):
    def exposure_flow(t, aspect, size, base):
        T = F[0] + t
        u = (T - F[0]) / (F[1] - F[0])
        l0, l1 = L[aspect]
        target = l0 * (l1 / l0) ** sm01(u)
        w = sm01((T - F[0]) / .3) * (1 - sm01((T - (F[1] - .3)) / .3))
        m = float(cv2.resize(base, (size[0] // 8, size[1] // 8), interpolation=cv2.INTER_AREA).mean())
        g = float(np.clip(target / max(m, 1), lo, hi)) ** w
        return base * g, None
    return exposure_flow


EF_B = (fr(2.75), HOLD[0])
EF_B_L = {"916": (125.0, 84.0), "169": (123.0, 60.0)}   # end level: B's own mean at the stop (measured)
EF_BC = (X_F[0], fr(7.3))
EF_BC_L = {"916": (84.0, 70.0), "169": (60.0, 83.0)}
EF_F = (fr(7.3), fr(9.45))
EF_L = {"916": (70.0, 46.5), "169": (83.0, 50.0)}


VB_F = (fr(7.65), fr(8.8))
VBLUR = [(0, 0), (8.12 - VB_F[0], 90), (VB_F[1] - VB_F[0], 0)]   # px (9:16), t relative to VB_F[0]


def vblur(t, aspect, size, base):
    """vertical motion blur of the composite (the tilt down / the landing)"""
    L = seq.kf(VBLUR, t, 0) * (1.0 if aspect == "916" else 0.6)
    if L < 2:
        return base, None
    k = max(1, int(L / 40))
    small = cv2.resize(base, (base.shape[1] // k, base.shape[0] // k), interpolation=cv2.INTER_AREA) if k > 1 else base
    n = max(3, int(L / k) | 1)
    small = cv2.filter2D(small, -1, np.ones((n, 1), np.float32) / n, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(small, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_LINEAR), None


def glide_speed(aspect, T):
    """output px / frame of the field point at film time T (and its direction)"""
    p0 = np.array(to_screen(aspect, eff_cam(aspect, PD[aspect].at(T - .5 / FPS)), *H34_PT[aspect]))
    p1 = np.array(to_screen(aspect, eff_cam(aspect, PD[aspect].at(T + .5 / FPS)), *H34_PT[aspect]))
    return p1 - p0


def _screen_affine(aspect, v):
    """2x3 source-px -> output-px affine of an unrotated cam v (seq.window maths, clamp applied by caller)"""
    cx, cy, z = v[:3]
    w, h = win_size(aspect, z)
    ow, oh = seq.ASPECTS[aspect]["out"]
    s = ow / w
    return np.array([[s, 0, ow / 2 - s * cx * W], [0, s, oh / 2 - s * cy * HH], [0, 0, 1]])


def glide_blur(t, aspect, size, base):
    """camera shutter blur along the glide: the frame re-projected to the camera at T +- 1/4 frame and averaged
    (a 180 degree shutter), so pan and zoom both smear the right way and nothing strobes"""
    T = GLIDE[0] + t
    d = glide_speed(aspect, T)
    if np.hypot(*d) < 4:
        return base, None
    A0 = _screen_affine(aspect, eff_cam(aspect, PD[aspect].at(T)))
    inv = np.linalg.inv(A0)
    n = int(np.clip(np.hypot(*d) / 3, 3, 11)) | 1
    acc = np.zeros_like(base)
    for k in range(n):
        dt = (k / (n - 1) - .5) * .5 / FPS
        M = (_screen_affine(aspect, eff_cam(aspect, PD[aspect].at(T + dt))) @ inv)[:2].astype(np.float32)
        acc += cv2.warpAffine(base, M, (base.shape[1], base.shape[0]), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REFLECT)
    return acc / n, None


# --- the sunlight comes onto the carpet: a window-light patch in the carpet's source space
SUN_GAIN = np.float32(H.HANDOFF_34["fx"]["gain"][0][1]) * np.float32(H.HANDOFF_34["fx"]["tint"][0][1:])
LP_C0, LP_C1 = (.20, .16), (.15, .32)    # patch centre (src fractions): enters from the upper left, ends on H34
LP_S0, LP_S1 = 70.0, 1250.0              # half-size (src px)
LP_SHEAR, LP_ASPECT, LP_SOFT = .32, 1.25, .38
LP_T = (GLIDE[0], GLIDE[1] - .4)   # grows over this span; complete before the camera settles


def light_state(T):
    g = sm01((T - LP_T[0]) / (LP_T[1] - LP_T[0]))
    c = (LP_C0[0] + (LP_C1[0] - LP_C0[0]) * g, LP_C0[1] + (LP_C1[1] - LP_C0[1]) * g)
    s = float(np.exp(np.log(LP_S0) + (np.log(LP_S1) - np.log(LP_S0)) * g ** .6))
    mull = .55 * (1 - sm01(g / .72))
    on = sm01((T - LP_T[0]) / .25)
    return c, s, mull, on, g


def _soft_box(r):
    x = np.clip((r - (1 - LP_SOFT)) / LP_SOFT, 0, 1)
    return 1 - x * x * (3 - 2 * x)


def light_mask(aspect, T, size, q=4):
    v = eff_cam(aspect, PD[aspect].at(T))
    ow, oh = size
    c, s, mull, on, g = light_state(T)
    sc = scale_of(aspect, v[2])
    yy, xx = np.mgrid[0:oh // q, 0:ow // q].astype(np.float32)
    X = v[0] * W + (xx * q + q / 2 - ow / 2) / sc
    Y = v[1] * HH + (yy * q + q / 2 - oh / 2) / sc
    u, w = X - c[0] * W, Y - c[1] * HH
    u2 = u - LP_SHEAR * w
    m = _soft_box(np.abs(u2) / s) * _soft_box(np.abs(w) / (s * LP_ASPECT))
    if mull > .002:     # window mullions: a cross of soft shadow bars, gone by g = .72
        bar = np.exp(-(u2 / (.045 * s)) ** 2) + np.exp(-((w + .18 * s * LP_ASPECT) / (.045 * s)) ** 2)
        m = m * (1 - mull * np.clip(bar, 0, 1))
    return m * on


LP_AMB = .5                              # bounce light: the whole room brightens with the patch


def ambient(T):
    return LP_AMB * sm01((T - LP_T[0]) / .9)


def sunlight(t, aspect, size, base):
    T = GLIDE[0] + t
    m = light_mask(aspect, T, size)
    amb = ambient(T)
    if m.max() <= 0 and amb <= 0:
        return base, None
    m = cv2.resize(m, size, interpolation=cv2.INTER_LINEAR)
    m = amb + (1 - amb) * m
    if m.min() >= 1:
        return base * SUN_GAIN, None
    return base * (1 + m[..., None] * (SUN_GAIN - 1)), None


D_BLUR = [(0, 22), (.9, 0)]

S3 = [
    # A — #70 the sun through the pomegranate tree; over-exposed, gold-graded, falling to normal
    dict(C, s=A_S, f=A_F, cam=cam(PA, A_F),
         fx=dict(gain=[(0, 2.6), (1.25, 1.0)], glow=[(0, 1.0), (1.35, 0)], blur=[(2.05, 0), (A_F[1], 22)])),
    dict(fn=gold_grade, f=(0.0, fr(1.4)), fx=dict(alpha=[(0, 1), (.12, 1), (1.4, 0)])),
    # the gold contracts into the sun on the real flare; rays through the leaves
    dict(fn=sun_in, f=SUN_F),
    # S2's gold on top: exactly HANDOFF_23 for the first 2 frames
    H.clip(H.HANDOFF_23, 0.0, 2 / FPS),
    # B — #0 registered on A's pomegranate (solved camera), born blurred inside the red, pulls back to her face
    dict(C, s=B1A_S, f=B1A_F, cam=cam(PB, B1A_F),
         fx=dict(alpha=[(0, 0), (.3, 1)], blur=[(0, 24), (1.0, 0)])),
    dict(C, s=B1B_S, f=B1B_F, cam=cam(PB, B1B_F)),
    dict(C, s=B2_S, f=B2_F, cam=cam(PB, B2_F)),                      # STOP door at B2's first frame (0.92)
    dict(fn=stash_b, f=X_F),
    # C — #61 under B: the door turns first, then she does; one camera path over three speeds
    dict(C, s=C1_S, f=C1_F, cam=cam(PC, C1_F)),
    dict(fn=make_wall_clean(C1_F[0]), f=C1_F),
    dict(fn=door_matte, f=X_F),
    dict(fn=zoomblur, f=ZB_F),
    dict(fn=make_exposure_flow(EF_B, EF_B_L, .85, 1.25), f=EF_B),
    dict(C, s=C3_S, f=C3_F, cam=cam(PC, C3_F), fx=dict(blur=[(1.2, 0), (1.55, 14)], gain=[(.85, 1.0), (1.3, 1.35)])),
    dict(fn=make_wall_clean(C3_F[0]), f=C3_F),
    dict(fn=make_exposure_flow(EF_BC, EF_BC_L, .85, 1.25), f=EF_BC),
    # D — #64 the world turns over: rotated -90 -> 0 on the carpet
    dict(C, s=D1_S, f=D1_F, cam=cam(PD, D1_F),
         fx=dict(alpha=[(0, 0), (.25, 1)], blur=D_BLUR, gain=[(0, 1.15), (.55, 1.0)])),
    dict(fn=vblur, f=VB_F),
    dict(C, s=D2_S, f=D2_F, cam=cam(PD, D2_F)),                      # real frames into the stop
    dict(fn=make_exposure_flow(EF_F, EF_L), f=EF_F),
    # D frozen at 104.40 (= HANDOFF_34's frame): STOP carpet, then the glide to the field
    dict(C, s=(104.40, 104.40), f=FZ_F, cam=cam(PD, FZ_F), dedust=False),
    dict(fn=sunlight, f=GLIDE),
    dict(fn=glide_blur, f=GLIDE),
    # HANDOFF_34 v2 untouched (6 frames)
    H.clip(H.HANDOFF_34, *HOLD_F),
]

STOPS = {"door": DOOR, "carpet": CARPET}
STOP_SOURCE = {"door": 0.92, "carpet": 104.40}

# text rooms (output px x, y, w, h). door (B #0 @0.92): 9:16 the strip right of the hat brim (turquoise door
# edge + shaded ochre wall, source x .635-.735, y .03-.42); 16:9 the shaded ochre wall right of the door
# (source x .725-.95, y .03-.33). Both are in shade (luma ~70): light glyphs (chalk), not oxblood.
# carpet: the carpet field (9:16 lower left, 16:9 left).
ROOM_SRC = {"door": {"916": (.635, .03, .735, .245), "169": (.74, .03, .95, .24)}}   # above the "19A" plate
TEXT_ROOM = {"door": {}, "carpet": {"916": (40, 1180, 380, 600), "169": (80, 300, 520, 600)}}
for _a in ("916", "169"):
    _v = eff_cam(_a, PB[_a].at(DOOR))
    _x0, _y0 = to_screen(_a, _v, *ROOM_SRC["door"][_a][:2]); _x1, _y1 = to_screen(_a, _v, *ROOM_SRC["door"][_a][2:])
    _ow, _oh = seq.ASPECTS[_a]["out"]
    _x0, _y0, _x1, _y1 = max(0, _x0), max(0, _y0), min(_ow - 24, _x1), min(_oh, _y1)
    TEXT_ROOM["door"][_a] = (int(round(_x0)), int(round(_y0)), int(round(_x1 - _x0)), int(round(_y1 - _y0)))


def _room_anchor(stop, a, T):
    """source point under the centre of the text room at the stop"""
    x, y, w, h = TEXT_ROOM[stop][a]
    paths = PB if stop == "door" else PD
    v = eff_cam(a, paths[a].at(T))
    sc = scale_of(a, v[2]); ow, oh = seq.ASPECTS[a]["out"]
    return v[0] + (x + w / 2 - ow / 2) / sc / W, v[1] + (y + h / 2 - oh / 2) / sc / HH


ANCHOR = {s: {a: _room_anchor(s, a, STOPS[s]) for a in ("916", "169")} for s in STOPS}
_CLIP = {"door": (PB, B1_F, None), "carpet": (PD, D1_F, D_BLUR)}


def _tracks():
    out = {}
    for stop, T0 in STOPS.items():
        paths, f, blur = _CLIP[stop]
        out[stop] = {}
        for a in ("916", "169"):
            z0 = eff_cam(a, paths[a].at(T0))[2]
            rows = []
            for k in range(int(round((T0 - 1.2) * FPS)), int(round((T0 + 1.2) * FPS)) + 1):
                T = k / FPS
                v = eff_cam(a, paths[a].at(T))
                x, y = to_screen(a, v, *ANCHOR[stop][a])
                b = seq.kf(blur, T - f[0], 0) if blur else 0.0
                rows.append((round(T, 4), round(float(x), 1), round(float(y), 1), round(float(v[2] / z0), 4),
                             round(float(b), 2), round(float(v[3]) if len(v) > 3 else 0.0, 2)))
            out[stop][a] = rows
    return out


TRACKS = _tracks()

# LIGHT {stop: {aspect: [[t, x, y, r, g, b, k]]}}: the dominant light near the room, every frame +-1.2 s.
# door: soft shade light on the wall beside her (room centre; colour = the room's measured mean at B 0.92).
# carpet: the window light from the upper left at the stop (k .3), then the generated sun patch (its centre,
# k grows with its cover of the frame).
WALL_RGB = {"916": (87, 69, 41), "169": (82, 64, 39)}
SUN_RGB = (255, 226, 186)


def _light():
    out = {"door": {}, "carpet": {}}
    for a in ("916", "169"):
        out["door"][a] = [[r[0], r[1], r[2]] + list(WALL_RGB[a]) + [0.5] for r in TRACKS["door"][a]]
        rows = []
        size = seq.ASPECTS[a]["out"]
        for k in range(int(round((CARPET - 1.2) * FPS)), int(round((CARPET + 1.2) * FPS)) + 1):
            T = k / FPS
            v = eff_cam(a, PD[a].at(T))
            c, s, mull, on, g = light_state(T)
            if T < LP_T[0]:
                x, y = to_screen(a, v, .10, .10)        # the window light falls from the upper left
                cov = 0.0
            else:
                x, y = to_screen(a, v, *c)
                cov = float(light_mask(a, T, size, q=16).mean())
            rows.append([round(T, 4), round(float(x), 1), round(float(y), 1)] + list(SUN_RGB) + [round(.3 + .7 * cov, 3)])
        out["carpet"][a] = rows
    return out


LIGHT = _light()


# SEAM_MARKS {seam: {t, mode, word, aspect: [[t, x, y, s, rot, blur]]}}: the motion a seam word must ride.
def _seam_marks():
    def rows(T0, T1, fnc):
        return [[round(k / FPS, 4)] + [round(float(x), 2) for x in fnc(k / FPS)]
                for k in range(int(round(T0 * FPS)), int(round(T1 * FPS)) + 1)]
    out = {}
    out["s3-gold"] = dict(t=(0.0, 1.2), mode="burn", word="GOLD", **{
        a: rows(0.0, 1.2, lambda T, a=a: (lambda s: (s[0], s[1], s[2] / flare_screen(a, T)[2], 0, 0))(sun_state(a, T)))
        for a in ("916", "169")})

    def red(a, T):
        if T <= A_F[1]:
            x, y, r = fruit_a_screen(a, T)
            b = seq.kf([(2.05, 0), (A_F[1], 22)], T, 0)
        else:
            v = eff_cam(a, PB[a].at(T)); bx, by, br = _lerp_table(FRUIT_B, b_src(T))
            x, y = to_screen(a, v, bx, by); r = br * scale_of(a, v[2])
            b = seq.kf([(0, 24), (.75, 0)], T - B_F[0], 0)
        return x, y, r / fruit_a_screen(a, A_F[1])[2], 0, b
    out["s3-red"] = dict(t=(2.0, 3.1), mode="smear", word="ROOTS", **{a: rows(2.0, 3.1, lambda T, a=a: red(a, T))
                                                                      for a in ("916", "169")})

    def door(a, T):
        v = eff_cam(a, PC[a].at(T)); x, y = to_screen(a, v, *FACE_C)
        return x, y, scale_of(a, v[2]) / scale_of(a, eff_cam(a, PC[a].at(X_F[1]))[2]), 0, \
            40 * seq.kf(ZB[a], T - X_F[0], 0)
    out["s3-door"] = dict(t=(X_F[0], X_F[1] + .14), mode="wipe", word="DOOR",
                          **{a: rows(X_F[0], X_F[1] + .14, lambda T, a=a: door(a, T)) for a in ("916", "169")})

    def turn(a, T):
        paths = PC if T < D1_F[0] else PD
        v = eff_cam(a, paths[a].at(T)); x, y = to_screen(a, v, *(BASKET if T < D1_F[0] else (.30, .30)))
        return x, y, 1.0, v[3] if len(v) > 3 else 0.0, seq.kf(VBLUR, T - VB_F[0], 0) * (1 if a == "916" else .6)
    out["s3-turn"] = dict(t=(7.65, 9.2), mode="smear", word="TURN",
                          **{a: rows(7.65, 9.2, lambda T, a=a: turn(a, T)) for a in ("916", "169")})

    def light(a, T):
        v = eff_cam(a, PD[a].at(T)); c, s, mull, on, g = light_state(T)
        x, y = to_screen(a, v, *c)
        return x, y, s * scale_of(a, v[2]) / 1000, -np.degrees(np.arctan(LP_SHEAR)), \
            float(np.hypot(*glide_speed(a, T)))
    out["s3-light"] = dict(t=(GLIDE[0], GLIDE[1]), mode="burn", word="LIGHT",
                           **{a: rows(GLIDE[0], GLIDE[1], lambda T, a=a: light(a, T)) for a in ("916", "169")})
    return out


SEAM_MARKS = _seam_marks()


def _inside(a, v, extra=()):
    bad = []
    for x, y in corners(a, v):
        if not (-0.5 <= x <= W + .5 and -0.5 <= y <= HH + .5):
            bad.append((round(x), round(y)))
    poly = np.float32(corners(a, v))
    for p in extra:
        if cv2.pointPolygonTest(poly, (p[0] * W, p[1] * HH), False) >= 0:
            bad.append("dark corner")
    return bad


def check_rotation():
    """every rotated window (C3's turn, D's landing) stays inside the picture; D's stays off the dark corner"""
    bad = []
    for a in ("916", "169"):
        for k in range(int(round(C3_F[0] * FPS)), int(round(C3_F[1] * FPS))):
            T = k / FPS
            b = _inside(a, eff_cam(a, PC[a].at(T)))
            bad += [(a, "C", round(T, 3), x) for x in b]
        for k in range(int(round(D1_F[0] * FPS)), int(round(HOLD_F[1] * FPS))):
            T = k / FPS
            b = _inside(a, eff_cam(a, PD[a].at(T)), extra=((.93, .09),))
            bad += [(a, "D", round(T, 3), x) for x in b]
    return bad


def check_c_zoom():
    """C's zoom strictly decreases from the cross to the door stop; C's magnification stays <= SCALE_CAP"""
    bad = []
    for a in ("916", "169"):
        zs = [PC[a].at(k / FPS)[2] for k in range(int(round(X_F[0] * FPS)), int(round(6.95 * FPS)) + 1)]
        bad += [(a, "z not decreasing", k) for k in range(1, len(zs)) if not zs[k] < zs[k - 1]]
        s = scale_of(a, PC[a].at(X_MID)[2])        # her face crosses in the second half of the cross
        if s > SCALE_CAP:
            bad.append((a, "C scale", round(s, 2)))
    return bad


def check_graffiti():
    """windows of C that contain the graffiti box (the layer paints it out there)"""
    hits = []
    for a in ("916", "169"):
        for k in range(int(round(C1_F[0] * FPS)), int(round(C3_F[1] * FPS))):
            v = eff_cam(a, PC[a].at(k / FPS))
            xs = [to_screen(a, v, x / W, y / HH) for x in GRAF[::2] for y in GRAF[1::2]]
            ow, oh = seq.ASPECTS[a]["out"]
            if any(0 <= x <= ow and 0 <= y <= oh for x, y in xs):
                hits.append((a, k))
    return hits


if __name__ == "__main__":
    r, z = check_rotation(), check_c_zoom()
    print("rotation check:", r or "ok")
    print("C zoom check:", z or "ok")
    assert not r and not z
    d = seq.render(S3, "/Users/mosiho/Projects/Moonshid/footage/work/s3/out", "film")
    print("S3 duration", d)
