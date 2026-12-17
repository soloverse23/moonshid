"""S3 — Roots / the sun. Source: Mastat Mikonam (MM) 4K, 3456x2160 (16:10), 25 fps, full frame, clamp=True.

Seams (none of them a dip to black):
  gold>A   the gold IS the sun: S2's flat gold (HANDOFF_23) sits on top for 2 frames, then thins away to reveal
           the pomegranate tree shot against the sun. Under it, an adjustment layer multiplies the picture by
           gold/255, so the blown highlights of the over-exposed frame (gain 2.6, glow 1) are EXACTLY the gold:
           the flare develops out of the colour. Exposure, bloom and the gold grade fall to normal by ~1.3 s
           (the mirror of S2's ending). The camera drifts from the bright sky onto her hand and the fruit.
  A>B      red to red: push into the pomegranate (z x2.5+) with blur rising; B is born blurred inside the red
           fruit in her bowl at the same screen scale, and focus returns.
  B>C      one continuous pull-back across the cut: B pulls back from the fruit to her face and the blue door;
           C (wide: she stands in the blue door) enters matched on her face/hat (same screen point, same size,
           ~x2.9 the zoom) while BOTH are still pulling back, so the zoom carries straight through the dissolve
           and keeps going until the whole door is revealed. STOP door.
  C>D      the world turns over: a tilt down to the fruit at her feet accelerates, smeared by a vertical motion
           blur (an adjustment layer over the composite); out of the smear we land on the red carpet rotated
           -90 deg, which turns back to 0 while the blur clears and the camera pulls back to her lying on it.
           STOP carpet (rot exported in TRACKS: the carpet line rotates in with the landing).
  D>end    glide up-left off her hat onto the sunlit carpet field and settle exactly on HANDOFF_34. The live clip
           runs to 104.40 inside the glide, then the frozen 104.40 continues on the same camera path (the switch
           is pixel-identical), and the last 9 frames are H.clip(HANDOFF_34) untouched.

Shots (all checked frame by frame at 4K, only she is in them):
  A  #70 116.08-116.64 (a hidden jump cut at 116.02 and the flashes 115.60/115.64 are before it; next shot 116.72)
  B  #0  0.08-1.24     (title starts 1.32; no text in range)
  C  #61 94.44-97.20   (band shot with men up to 94.32; next shot 97.32). Graffiti on the wall (.70-.75, .10-.14)
                       is kept outside every window.
  D  #64 103.32-104.40 (flash 102.78-102.86); frozen 104.40.
Camera paths are monotone cubic splines per channel (independent timing for rot / zoom / pan, no stops at
intermediate keys), sampled into a key on every output frame (clip starts are frame-aligned, so every rendered
frame lands exactly on a key).
"""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import seq
import handoffs as H

MM = H.MM
ACT = H.ACT["MM"]                     # (3456, 2160, 0)
W, HH = ACT[0], ACT[1]
C = dict(src=MM, act=ACT, clamp=True)
GOLD = H.HANDOFF_23["color"]          # (255, 218, 166)
FPS = seq.FPS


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

    def __init__(self, cx, cy, z, rot=None):
        self.ch = dict(cx=cx, cy=cy, z=[(t, np.log(v)) for t, v in z], rot=rot)

    def at(self, T):
        v = [pchip(*zip(*self.ch["cx"]), T), pchip(*zip(*self.ch["cy"]), T),
             float(np.exp(pchip(*zip(*self.ch["z"]), T)))]
        if self.ch["rot"] is not None:
            v.append(pchip(*zip(*self.ch["rot"]), T))
        return tuple(v)

    def keys(self, f0, f1):
        n = int(round((f1 - f0) * FPS))
        return [(k / FPS,) + self.at(f0 + k / FPS) for k in range(n + 1)]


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
# --- A: #70 pomegranate under the sun (film 0 - 2.6), source 116.08 -> 116.64 (0.22x)
A_F = (0.0, fr(2.6))
A_S = (116.08, 116.64)
PA = {"916": Path(cx=[(0, .38), (1.0, .53), (1.95, .565), (2.6, .545)],
                  cy=[(0, .34), (1.0, .52), (1.95, .61), (2.6, .52)],
                  z=[(0, 1.22), (1.3, 1.3), (1.95, 1.5), (2.6, 3.7)]),
      "169": Path(cx=[(0, .36), (1.3, .45), (1.95, .50), (2.6, .495)],
                  cy=[(0, .36), (1.3, .50), (1.95, .58), (2.6, .52)],
                  z=[(0, 1.15), (1.3, 1.2), (1.95, 1.4), (2.6, 3.1)])}

# --- B: #0 bowl in front of the blue door (film 2.3 - 4.5), source 0.08 -> 1.24 (0.53x)
B_F = (fr(2.3), fr(4.5))
B_S = (0.08, 1.24)
FRUIT_B = (.51, .78)
FACE_B, HAT_B = (.50, .32), 968        # face point and hat width (source px)
FACE_C, HAT_C = (.497, .31), 294       # the same in C (#61)
RATIO_BC = 3.3                         # C screen scale = B scale * 3.3 for the same size (hat 3.3, door 2.7)
PB = {"916": Path(cx=[(2.3, .51), (3.6, .505), (4.6, .50)],
                  cy=[(2.3, .775), (3.6, .62), (4.6, .45)],
                  z=[(2.3, 4.4), (3.3, 2.2), (4.6, 1.0)]),
      "169": Path(cx=[(2.3, .51), (3.6, .505), (4.6, .50)],
                  cy=[(2.3, .775), (3.6, .60), (4.6, .45)],
                  z=[(2.3, 3.9), (3.3, 2.0), (4.6, 1.0)])}

# --- C: #61 she stands in the blue door (film 4.0 - 8.4), source 94.44 -> 97.20 (0.63x). STOP door 6.6
C_F = (fr(4.0), fr(8.4))
C_S = (94.44, 97.20)
DOOR = 6.6


def _c_path(a, stop, tilt):
    """C's camera: matched to B (same face point and size) through the dissolve, then on to the stop."""
    ks = []
    for T in (4.0, 4.15, 4.3, 4.45):
        vb = eff_cam(a, PB[a].at(T))
        p = to_screen(a, vb, *FACE_B)
        ks.append((T,) + cam_for(a, FACE_C, p, scale_of(a, vb[2]) * RATIO_BC))
    pts = ks + [stop[0], stop[1]] + tilt
    return Path(cx=[(k[0], k[1]) for k in pts], cy=[(k[0], k[2]) for k in pts], z=[(k[0], k[3]) for k in pts])


PC = {"916": _c_path("916", [(6.25, .485, .50, 1.0), (7.0, .485, .50, 1.02)],
                     [(8.1, .38, .76, 2.1), (8.6, .372, .84, 3.0)]),
      "169": _c_path("169", [(6.25, .48, .57, 1.2), (7.0, .48, .57, 1.22)],
                     [(8.1, .385, .76, 2.1), (8.6, .375, .84, 3.0)])}

# --- D: #64 she lies on the red carpet (film 8.1 - 11.2 live, then frozen 104.40). STOP carpet 10.0
D_F = (fr(8.1), fr(11.2))
D_S = (103.32, 104.40)
FZ_F = (D_F[1], fr(11.625))
HOLD_F = (FZ_F[1], fr(12.0))
CARPET = 10.0
H34 = {a: H.HANDOFF_34["cam"][a][0][1:] for a in ("916", "169")}
PD = {"916": Path(cx=[(8.1, .27), (9.6, .40), (10.4, .40), (11.6, H34["916"][0])],
                  cy=[(8.1, .52), (9.6, .50), (10.4, .50), (11.6, H34["916"][1])],
                  z=[(8.1, 2.4), (9.6, 1.0), (10.4, 1.03), (11.6, H34["916"][2])],
                  rot=[(8.1, -90), (9.45, 0), (11.6, 0)]),
      "169": Path(cx=[(8.1, .26), (9.7, .40), (10.4, .40), (11.6, H34["169"][0])],
                  cy=[(8.1, .50), (9.7, .45), (10.4, .45), (11.6, H34["169"][1])],
                  z=[(8.1, 3.2), (9.7, 1.4), (10.4, 1.44), (11.6, H34["169"][2])],
                  rot=[(8.1, -90), (9.35, 0), (11.6, 0)])}


def cam(paths, f):
    return {a: paths[a].keys(*f) for a in ("916", "169")}


# ------------------------------------------------------------------------------------------ adjustment layers
def gold_grade(t, aspect, size, base):
    """multiply the picture by gold/255: blown highlights become exactly the S2 gold"""
    return np.clip(base, 0, 255) * (np.float32(GOLD) / 255), None


VB_F = (fr(7.7), fr(8.75))
VBLUR = [(0, 0), (8.22 - VB_F[0], 150), (VB_F[1] - VB_F[0], 0)]   # px (9:16), t relative to VB_F[0]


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


S3 = [
    # A — #70 the sun through the pomegranate tree; over-exposed, gold-graded, falling to normal
    dict(C, s=A_S, f=A_F, cam=cam(PA, A_F),
         fx=dict(gain=[(0, 2.6), (1.25, 1.0)], glow=[(0, 1.0), (1.35, 0)], blur=[(2.05, 0), (2.6, 24)])),
    dict(fn=gold_grade, f=(0.0, fr(1.4)), fx=dict(alpha=[(0, 1), (.12, 1), (1.4, 0)])),
    # S2's gold on top: exactly HANDOFF_23 for the first 2 frames, then it thins away
    H.clip(H.HANDOFF_23, 0.0, fr(0.75), fx=dict(alpha=[(0, 1), (2 / FPS, 1), (.7, 0)])),
    # B — #0 born blurred inside the red fruit, pulls back to her face and the door
    dict(C, s=B_S, f=B_F, cam=cam(PB, B_F),
         fx=dict(alpha=[(0, 0), (.3, 1)], blur=[(0, 24), (.75, 0)])),
    # C — #61 matched on her through the dissolve, keeps pulling back. STOP door; then tilts to the fruit
    dict(C, s=C_S, f=C_F, cam=cam(PC, C_F), fx=dict(alpha=[(0, 0), (.45, 1)])),
    # D — #64 the world turns over: rotated -90 -> 0 on the carpet. STOP carpet; glide to the field
    dict(C, s=D_S, f=D_F, cam=cam(PD, D_F),
         fx=dict(alpha=[(0, 0), (.25, 1)], blur=[(0, 26), (.95, 0)])),
    dict(fn=vblur, f=VB_F),
    # D frozen at 104.40 (pixel-identical to the live clip's last frame) finishing the glide
    dict(C, s=(104.40, 104.40), f=FZ_F, cam=cam(PD, FZ_F)),
    # HANDOFF_34 untouched (9 frames)
    H.clip(H.HANDOFF_34, *HOLD_F),
]

STOPS = {"door": DOOR, "carpet": CARPET}

# text rooms (output px x, y, w, h), measured on the rendered stop frames
TEXT_ROOM = {
    "door": {"916": (90, 110, 900, 330), "169": (1190, 36, 640, 230)},
    "carpet": {"916": (60, 1580, 600, 300), "169": (80, 300, 520, 600)},
}
# source anchor point (fractions of the MM picture) inside each text room, on the scenery
ANCHOR = {"door": {"916": (.485, .13), "169": (.80, .22)},
          "carpet": {"916": (.27, .84), "169": (.15, .47)}}
_CLIP = {"door": (PC, C_F, 4), "carpet": (PD, D_F, 5)}


def _tracks():
    out = {}
    for stop, T0 in STOPS.items():
        paths, f, ci = _CLIP[stop]
        blur = S3[ci].get("fx", {}).get("blur")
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


def check_rotation():
    """every rotated D window must stay on the carpet (inside the picture, off the dark top-right corner)"""
    bad = []
    for a in ("916", "169"):
        for k in range(int(D_F[0] * FPS), int(HOLD_F[1] * FPS)):
            T = k / FPS
            v = eff_cam(a, PD[a].at(T))
            for x, y in corners(a, v):
                if not (-0.5 <= x <= W + .5 and -0.5 <= y <= HH + .5):
                    bad.append((a, round(T, 3), round(x), round(y)))
            poly = np.float32(corners(a, v))
            if cv2.pointPolygonTest(poly, (.93 * W, .09 * HH), False) >= 0:
                bad.append((a, round(T, 3), "dark corner"))
    return bad


if __name__ == "__main__":
    print("rotation check:", check_rotation() or "ok")
    d = seq.render(S3, "/Users/mosiho/Projects/Moonshid/footage/work/s3/out", "film")
    print("S3 duration", d)
