"""S2 — "The sea" (round 2). Source: Poshte Daryaha (PD) 4K, burned-in subtitles/logo inpainted (clean=True).

ONE SUN builds the world: a generated sun behind the clouds (soft disc, wide glow, crepuscular rays only where
the sky's own luma says the clouds are thin) rides one continuous screen track through every sky shot; over the
sea its light is a generated glitter path anchored in each shot's source space and lit by the real wave crests.
It grows through F and becomes S3's gold.

  IN    HANDOFF_12 white (2 frames). A #102: the clouds develop out of the white darkest-first; the white
        contracts into the sun's glow (the sun is the last white). The camera is locked on the single bird.
  A>B   bird to bird: the clouds part where they are thinnest (A's own luma) and B's pale sky shows through;
        B's camera is solved per frame so its lead bird sits exactly on A's bird, same size, at the cross.
        Then the tilt continues down into the waves; the sun's glitter path lies on the sea.
  B>C   the wave breaks over the frame: matte = B's whitecap foam (high luma, low saturation, sea only),
        advected toward us; C (#90) arrives through it with spray on the matte edge. Her figure is held out:
        during the whole wipe C's window is on its open sea right of her, below its horizon (her mask = 0 px
        in every wipe frame, both aspects), so no ghost of her can exist over any sky; she enters after it.
        The camera then rises along her to the shore STOP.
  C>D   red to red: zoom-push into her red cape; D (#94) is revealed through C's red, its camera solved on
        the tracked red hat band (registered to the cape's red centroid), and pulls back to the profile STOP.
        The sun stands ahead of her gaze and lights her profile edge.
  D>E   the grey post: the camera slides onto D's soft grey post; E (#116) is revealed through the post
        itself (its own grey), sliding in with the same move; the glitter path slides with E's sea.
  E     played backwards: her arms rise to their highest; the sun stands behind her hat (eclipse halo:
        the circle that becomes the moon of S6 in this same image). STOP arms.
  E>F   focus pull: the glitter sparkles open into bokeh discs as E defocuses; F (#120) focuses out of them.
  F     past the bow the sun breaks out of the clouds (disc, rays); the camera pushes into it; its glow takes
        the frame and becomes HANDOFF_23 gold (last 7 frames flat).

Stops land on REAL source frames (frozen; no flow frames within +-6 frames), the camera solved per frame on
her (LK similarity track), so screen motion is 0 within +-0.4 s.
Run:  python3 tools/s2.py            -> render (seq.render slot)
      python3 tools/s2.py still OUT.jpg t1 t2 ...   -> framing sheet (same code path)
"""
import os, sys, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seq, interp, handoffs as H

ROOT = "/Users/mosiho/Projects/Moonshid"
WORK = f"{ROOT}/footage/work/s2"
DATA = f"{WORK}/data"
FPS = 24
SIZE = {a: seq.ASPECTS[a]["out"] for a in seq.ASPECTS}      # (w, h)
ACT = H.ACT["PD"]
SW, SH = ACT[0], ACT[1]
END = 17.4
NF = int(round(END * FPS))                                  # 418 frames
T_IN = 2 / FPS                                              # HANDOFF_12 held 2 frames
T_GOLD = 17.12                                              # flat gold from here (7 frames)
WHITE = np.float32(H.HANDOFF_12["color"])
GOLD = np.float32(H.HANDOFF_23["color"])
SUNC = np.float32((255, 236, 206))                          # sunlight through overcast (warm white)

# ------------------------------------------------------------------ sources
# shot: (frame number of cache index 0, first valid index, last valid index); cache = data/q_<shot>.npz
# (the ranges exclude the source's own dissolve frames, measured by frame differences)
SHOT = {"A": (3950, 0, 19), "B": (3841, 3, 43), "C": (3277, 3, 31),
        "D": (3504, 2, 33), "E": (4466, 0, 24), "F": (4633, 3, 49)}
_LIVE = {}


class Shot:
    def __init__(self, name):
        self.name = name
        self.k0, self.lo, self.hi = SHOT[name]
        self.fr = None

    def load(self):
        if self.fr is None:
            s = seq.Source(H.PD, ACT, (self.k0 + self.lo) / FPS - .02, (self.k0 + self.hi) / FPS + .02, clean=True)
            self.fr = s.frames[: self.hi - self.lo + 1]
        return self.fr

    def at(self, idx):
        fr = self.load()
        i = float(np.clip(idx, self.lo, self.hi)) - self.lo
        if abs(i - round(i)) < 1e-3:
            return fr[int(round(i))]
        return interp.at(fr, i)

    def free(self):
        self.fr = None
        interp._cache.clear()


SHOTS = {k: Shot(k) for k in SHOT}


def _q(name):
    return np.load(f"{DATA}/q_{name}.npz")["fr"]


# ------------------------------------------------------------------ small maths
def sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def pchip(xs, ys):
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    h = np.diff(xs); d = np.diff(ys) / h
    m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    if len(xs) > 2:
        m[0] = 0.0 if d[0] * d[min(1, len(d) - 1)] <= 0 and len(d) > 1 else d[0]
        m[-1] = 0.0 if d[-1] * d[-2] <= 0 else d[-1]
        if d[0] == 0: m[0] = 0
        if d[-1] == 0: m[-1] = 0
    else:
        m[:] = d[0]

    def f(x):
        if x <= xs[0]: return float(ys[0])
        if x >= xs[-1]: return float(ys[-1])
        i = int(np.searchsorted(xs, x) - 1)
        u = (x - xs[i]) / h[i]
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u
        h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
        return float(h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1])
    return f


def path(keys):
    """keys [(t, cx, cy, z)] -> f(t) (pchip per coordinate, zoom in log space; repeated values hold still)."""
    ts = [k[0] for k in keys]
    fx = pchip(ts, [k[1] for k in keys]); fy = pchip(ts, [k[2] for k in keys])
    fz = pchip(ts, [np.log(k[3]) for k in keys])
    return lambda t: (fx(t), fy(t), float(np.exp(fz(t))))


def wfrac(a, z):
    """window size (w, h) as fractions of the source picture at zoom z (seq.window maths)."""
    r = seq.ASPECTS[a]["ratio"]
    h = SH / z; w = h * r
    if w > SW:
        w = SW / z; h = w / r
    return w / SW, h / SH


def clampc(a, cx, cy, z):
    wf, hf = wfrac(a, z)
    hx, hy = min(.5, wf / 2), min(.5, hf / 2)
    return min(max(cx, hx), 1 - hx), min(max(cy, hy), 1 - hy), z


def to_screen(a, cam, sx, sy):
    return H.screen_xy(ACT, a, cam[:3], sx, sy)


def to_src(a, cam, X, Y):
    W, Hh = SIZE[a]
    wf, hf = wfrac(a, cam[2])
    return cam[0] + (X / W - .5) * wf, cam[1] + (Y / Hh - .5) * hf


def cam_for_point(a, sx, sy, X, Y, z):
    """camera (cx, cy, z) that shows source point (sx, sy) at screen (X, Y)."""
    W, Hh = SIZE[a]
    wf, hf = wfrac(a, z)
    return sx - (X / W - .5) * wf, sy - (Y / Hh - .5) * hf, z


def gs(v, s):
    """gaussian smoothing of a 1-D series (edges held)."""
    k = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); k /= k.sum()
    return np.convolve(np.pad(np.asarray(v, float), (3 * s, 3 * s), mode="edge"), k, mode="valid")


# ------------------------------------------------------------------ tracks (from the quarter-res caches)
_TR = json.load(open(f"{DATA}/track.json"))       # LK similarity of her (C, D, E), sea (B), boat (F) vs a ref frame


def sim(name, idx):
    """(s, tx, ty): ref-frame fractions -> frame idx fractions (x' = s x + tx)."""
    tr = _TR[name]["sim"]
    lo, hi = SHOT[name][1], SHOT[name][2]
    i = float(np.clip(idx, lo, hi)); i0 = int(np.floor(i)); i1 = min(hi, i0 + 1); u = i - i0
    a, b = np.array(tr[i0]), np.array(tr[i1])
    return tuple(a * (1 - u) + b * u)


def stab(name, idx, cam):
    """camera given in the ref frame's coordinates -> camera on frame idx (same content on screen)."""
    s, tx, ty = sim(name, idx)
    return (s * cam[0] + tx, s * cam[1] + ty, cam[2] / s)


def _birds(f, ymax):
    g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32)
    bg = cv2.medianBlur(g.astype(np.uint8), 15).astype(np.float32)
    r = bg - g; r[int(ymax * 540):] = 0
    n, lab, st, cen = cv2.connectedComponentsWithStats((r > 18).astype(np.uint8))
    return [(cen[i][0] / 960, cen[i][1] / 540, st[i, 4]) for i in range(1, n) if st[i, 4] >= 3]


def _track_bird(name, start_xy, ymax):
    lo, hi = SHOT[name][1], SHOT[name][2]
    fr = _q(name)
    p = start_xy; out = {}
    for i in range(lo, hi + 1):
        c = [b for b in _birds(fr[i], ymax) if abs(b[0] - p[0]) < .03 and abs(b[1] - p[1]) < .03]
        if c:
            b = max(c, key=lambda b: b[2]); p = (b[0], b[1]); out[i] = (b[0], b[1], b[2])
        else:
            out[i] = (p[0], p[1], out.get(i - 1, (0, 0, 0))[2])
    ks = sorted(out)
    xs = gs(np.array([out[k][0] for k in ks]), 2); ys = gs(np.array([out[k][1] for k in ks]), 2)
    area = float(np.median([out[k][2] for k in ks]))
    return dict(zip(ks, zip(xs, ys))), area


BIRD_A, BIRD_A_AREA = _track_bird("A", (.413, .502), .9)
BIRD_B, BIRD_B_AREA = _track_bird("B", (.66, .339), .45)
BIRD_SCALE = float(np.sqrt(BIRD_B_AREA / BIRD_A_AREA))     # B's bird is this much bigger in its source


def bird(tab, idx):
    ks = sorted(tab); i = float(np.clip(idx, ks[0], ks[-1])); i0 = int(np.floor(i)); i1 = min(ks[-1], i0 + 1)
    u = i - i0
    return tab[i0][0] * (1 - u) + tab[i1][0] * u, tab[i0][1] * (1 - u) + tab[i1][1] * u


def _red_band():
    """D: centroid of the red hat band (y < .27; the earrings are lower) per cache index."""
    fr = _q("D"); out = {}
    for i in range(SHOT["D"][1], SHOT["D"][2] + 1):
        c = fr[i][int(.10 * 540):int(.27 * 540)].astype(int)
        m = (c[..., 0] > c[..., 1] * 1.6) & (c[..., 0] > c[..., 2] * 1.4) & (c[..., 0] > 60)
        ys, xs = np.nonzero(m)
        out[i] = (xs.mean() / 960, .10 + ys.mean() / 540)
    return out


BAND_D = _red_band()

# ------------------------------------------------------------------ timing (film seconds)
AB = (1.80, 2.70)          # clouds part, bird on bird
BC = (4.20, 5.05)          # the foam wipe
CD = (7.05, 7.80)          # red to red
DE = (9.95, 10.95)        # the grey post (D pans right from 9.9; E comes in behind the post's right edge)
EF = (13.30, 13.80)        # into the sun: E pushes into it and defocuses, F opens from its own sun
STOPS = {"shore": 6.30, "profile": 9.40, "arms": 12.40}
STOP_IDX = {"shore": ("C", 19), "profile": ("D", 10), "arms": ("E", 3)}
SPAN = {"A": (0.0, AB[1]), "B": (AB[0], BC[1]), "C": (BC[0], CD[1]), "D": (CD[0], DE[1]),
        "E": (DE[0], EF[1]), "F": (EF[0], END)}

# source index maps (cache index). Stops: real frame held +-0.25 s (pchip eases into and out of the hold).
TM = {
    "A": pchip([0.0, AB[1]], [0, 19]),
    "B": pchip([AB[0], BC[1]], [3, 43]),
    "C": pchip([BC[0], 6.05, 6.55, CD[1]], [3, 19, 19, 31]),
    "D": pchip([CD[0], 9.15, 9.65, DE[1]], [3, 10, 10, 15]),
    "E": pchip([DE[0], 12.15, 12.65, EF[1]], [24, 3, 3, 0.3]),
    "F": pchip([EF[0], END], [3, 49]),
}


def sidx(name, T):
    v = TM[name](T)
    st = STOP_IDX
    for k, (n, i) in st.items():
        if n == name and abs(T - STOPS[k]) <= .25 + 1e-6:
            return float(i)
    return v


# ------------------------------------------------------------------ cameras
# A: locked on the bird (screen point BIRD_XY), slow push.
BIRD_XY = {"916": (540, 800), "169": (820, 430)}
ZA = {"916": (1.20, 1.42), "169": (1.25, 1.50)}


def camA(T, a):
    i = sidx("A", T)
    bx, by = bird(BIRD_A, i)
    u = np.clip(T / AB[1], 0, 1)
    z = ZA[a][0] * (ZA[a][1] / ZA[a][0]) ** u
    X, Y = BIRD_XY[a]
    return cam_for_point(a, bx, by, X, Y + 40 * u, z)


# B: bird-locked at the cross (registered to A's bird, same size), then tilts down into the waves.
B_END = {"916": (.60, .722, 1.80), "169": (.50, .722, 1.80)}     # sea only (the horizon just above the frame)


def camB(T, a):
    i = sidx("B", T)
    bx, by = bird(BIRD_B, i)
    zl = ZA[a][1] / BIRD_SCALE
    X, Y = BIRD_XY[a]
    lock = cam_for_point(a, bx, by, X, Y + 40, zl)
    u = sm((T - AB[1] + .05) / (4.30 - AB[1]))
    e = B_END[a]
    # zoom geometric, position linear (in the bird-locked frame the bird drifts up and out)
    z = zl * (e[2] / zl) ** u
    return clampc(a, lock[0] + (e[0] - lock[0]) * u, lock[1] + (e[1] - lock[1]) * u, z)


# C (ref coords of frame 17): below the horizon during the wipe, rises along her to the shore stop, then the
# push into the red cape.
CAM_C = {
    # during the wipe the window is free sea right of her (x .67-.89, below the horizon): she is never in it;
    # then the camera finds her (pan left) and rises to the shore stop
    "916": path([(BC[0], .79, .645, 1.30), (BC[1], .775, .64, 1.28), (5.90, .555, .50, 1.05), (6.75, .555, .50, 1.05),
                 (7.05, .53, .46, 1.25), (7.45, .50, .355, 2.6), (CD[1], .50, .36, 3.2)]),
    "169": path([(BC[0], .815, .62, 2.60), (BC[1], .81, .615, 2.55), (5.90, .60, .46, 1.25), (6.75, .60, .46, 1.25),
                 (7.05, .57, .44, 1.45), (7.45, .50, .355, 3.0), (CD[1], .50, .36, 3.8)]),
}
CAM_D = {   # (ref coords of frame 19); the first keys are replaced by the band registration
    # the whip eases in (a slow first 4.5 % by 10.10, then pchip's acceleration): no one-frame kick off the stop
    "916": path([(8.75, .345, .45, 1.0), (9.9, .345, .45, 1.0), (10.10, .3758, .45, 1.0043), (DE[1], 1.03, .45, 1.10)]),
    "169": path([(8.75, .49, .50, 1.35), (9.9, .49, .50, 1.35), (10.10, .5206, .4978, 1.3604),
                 (DE[1], 1.17, .45, 1.60)]),    # post edge off-frame at rest
}
CAPE = (.487, .37)       # C's cape red centroid (ref coords); her face (y < .21) is out of the window at the cross
D_ZIN = {"916": 1.7, "169": 2.0}
E_PUSH = 12.85
E_PUSH_Z = {"916": 2.4 / .72, "169": 3.0}
CAM_E = {
    # 9:16 at z .83 (both raised hands in frame): the picture's bottom on the frame's bottom, the sky above
    # it extended from its own top rows (window_ext)
    "916": path([(DE[0], .22, .3472, .72), (11.95, .478, .3472, .72), (12.85, .478, .3472, .72)]),
    # 16:9: E arrives close on the sea left of her (she is not in the visible part while D's face is), then
    # opens out to the whole gesture
    "169": path([(DE[0], .14, .50, 3.6), (10.95, .25, .49, 2.3), (11.95, .485, .36, 1.0), (12.85, .485, .36, 1.0)]),
}
CAM_F = {
    # F opens from its own sun (registered on E's, same screen point and size), pulls back to the boat, then
    # pushes past the bow into the sun
    "916": path([(EF[0], .605, .215, 3.33), (EF[1] + .05, .605, .215, 3.15), (14.9, .52, .47, 1.0), (15.4, .52, .46, 1.02),
                 (16.4, .595, .27, 2.0), (T_GOLD, .605, .215, 3.4)]),
    "169": path([(EF[0], .605, .215, 3.0), (EF[1] + .05, .605, .215, 2.85), (14.9, .51, .48, 1.0), (15.4, .52, .46, 1.04),
                 (16.4, .59, .27, 2.1), (T_GOLD, .605, .215, 3.4)]),
}


def cam_ref(name, T, a):
    """camera in the shot's REF coordinates (for C, D, E, F; screen positions of ref-space anchors)."""
    if name == "C":
        return CAM_C[a](T)
    if name == "D":
        c = CAM_D[a](T)
        # entry: registered on the red band, at the screen point where C's cape centroid is at the cross
        u = sm((T - CD[0] - .20) / (8.75 - CD[0] - .20))
        reg = d_reg(T, a)
        return (reg[0] + (c[0] - reg[0]) * u, reg[1] + (c[1] - reg[1]) * u, reg[2] * (c[2] / reg[2]) ** u)
    if name == "E":
        c = CAM_E[a](T)
        if T > E_PUSH:   # rise over her hat into the sun (centred on it when E leaves)
            u = sm((T - E_PUSH) / (EF[0] + .2 - E_PUSH)); ax, ay = SUN.anc["E", a]; zt = c[2] * E_PUSH_Z[a]
            c = (c[0] + (ax - c[0]) * u, c[1] + (ay - c[1]) * u, c[2] * (zt / c[2]) ** u)
        return c
    if name == "F":
        return CAM_F[a](T)


def d_reg(T, a):
    """D camera (ref coords) putting the tracked band at the cape's screen position, zoom D_ZIN."""
    i = sidx("D", T)
    ks = sorted(BAND_D); i0 = int(np.clip(round(i), ks[0], ks[-1]))
    bx, by = BAND_D[i0]
    s, tx, ty = sim("D", i0)
    rx, ry = (bx - tx) / s, (by - ty) / s                # band in ref coords
    capecam = CAM_C[a](CD[1])
    X, Y = to_screen(a, capecam, CAPE[0], CAPE[1])
    return cam_for_point(a, rx, ry, X, Y, D_ZIN[a])


def cam(name, T, a):
    """actual camera on the frame being shown."""
    if name == "A":
        return clampc(a, *camA(T, a))
    if name == "B":
        return camB(T, a)
    return lim(name, T, a, stab(name, sidx(name, T), cam_ref(name, T, a)))


def lim(name, T, a, c):
    if name != "E":                      # never wider than the picture (stab's scale took D to z .995 in 9:16:
        c = (c[0], c[1], max(c[2], 1.0))  # 3-14 black rows at the bottom of the profile stop)
    if name == "D" and T > 9.9:          # the whip onto the post may leave the picture sideways (that side is
        hf = wfrac(a, c[2])[1]           # E's), never vertically
        return c[0], min(max(c[1], hf / 2), 1 - hf / 2), c[2]
    if name == "E":
        wf, hf = wfrac(a, c[2])
        return min(max(c[0], wf / 2), 1 - wf / 2), min(c[1], 1 - hf / 2), c[2]     # x clamped; sky may extend
    return clampc(a, *c)


def pic(name, T, a, src=None):
    f = src if src is not None else SHOTS[name].at(sidx(name, T))
    cx, cy, z = cam(name, T, a)
    if name == "E":
        return window_ext(f, a, cx, cy, z), (cx, cy, z)
    return seq.window(f, a, cx, cy, z).astype(np.float32), (cx, cy, z)


def window_ext(img, a, cx, cy, z):
    """seq.window maths, but rows above the picture continue its own sky (edge rows, softened)."""
    Hs, Ws = img.shape[:2]
    W, Hh = SIZE[a]
    wf, hf = wfrac(a, z)
    w, h = wf * Ws, hf * Hs
    x1 = cx * Ws - w / 2; y1 = cy * Hs - h / 2
    sx, sy = W / w, Hh / h
    if y1 >= 0:
        return seq.window(img, a, cx, cy, z).astype(np.float32)
    k = max(1, int(1 / sx))
    src = cv2.resize(img, (Ws // k, Hs // k), interpolation=cv2.INTER_AREA) if k > 1 else img
    M = np.float32([[sx * k, 0, -x1 * sx], [0, sy * k, -y1 * sy]])
    out = cv2.warpAffine(src, M, (W, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    top = int(np.ceil(-y1 * sy))                       # output rows above the picture
    band = min(Hh, top + 160)
    soft = blur(out[:band], 60)
    yy = np.arange(band, dtype=np.float32)[:, None, None]
    kk = sm((top + 40 - yy) / 160.0)                   # 1 well above the picture edge, 0 inside it
    out[:band] = out[:band] * (1 - kk) + soft * kk
    return out


# ------------------------------------------------------------------ keys and masks (screen space)
def luma(img):
    return (img[..., 0] * .2126 + img[..., 1] * .7152 + img[..., 2] * .0722) / 255


def satm(img):
    return (img.max(axis=2) - img.min(axis=2)) / 255


def her_mask(img, grow=0):
    """her (hat, hair, cape, skirt, skin) as one soft mask: dark | red | warm skin, largest components."""
    Y = luma(img); r, g, b = img[..., 0], img[..., 1], img[..., 2]
    m = ((Y < .20) | ((r > g * 1.45) & (r > 55)) | ((r > g + 14) & (g > b) & (r > 95))).astype(np.uint8)
    hh, ww = m.shape
    s = cv2.resize(m, (ww // 4, hh // 4), interpolation=cv2.INTER_AREA)
    s = cv2.morphologyEx(s, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(s, 8)
    keep = np.zeros_like(s)
    if n > 1:
        big = st[1:, cv2.CC_STAT_AREA].max()
        for j in range(1, n):
            if st[j, cv2.CC_STAT_AREA] > .08 * big:
                keep[lab == j] = 1
    if grow:
        keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
    k = cv2.resize(keep.astype(np.float32), (ww, hh), interpolation=cv2.INTER_LINEAR)
    return np.clip(cv2.GaussianBlur(k, (0, 0), 3), 0, 1)


HZ = {"B": .468, "C": .095, "E": .47, "F": .362}       # source horizon rows (E: the soft sea/sky boundary)


def hz_screen(name, c, a):
    return to_screen(a, c, .5, HZ[name])[1]


# ------------------------------------------------------------------ generated layers
def screen(img, light):
    return 255 - (255 - img) * (255 - np.clip(light, 0, 255)) / 255


def radial_blur(m, cx, cy, n=14, k=.55):
    """light streaks from (cx, cy): average of the map scaled toward the centre (crepuscular rays)."""
    hh, ww = m.shape
    acc = np.zeros_like(m)
    for j in range(n):
        s = 1 - k * j / n
        M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
        acc += cv2.warpAffine(m, cv2.invertAffineTransform(M), (ww, hh), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT)
    return acc / n


_SPK = {}


def spark_tex():
    """glints in SOURCE space (960x540): short horizontal sparkles, placed with each shot's camera."""
    if "t" not in _SPK:
        rng = np.random.default_rng(23)
        d = (rng.random((540, 960)) > .993).astype(np.float32) * rng.uniform(.35, 1, (540, 960)).astype(np.float32)
        d = cv2.filter2D(d, -1, np.ones((1, 7), np.float32) / 3)
        _SPK["t"] = np.clip(cv2.GaussianBlur(d, (0, 0), sigmaX=1.0, sigmaY=.4), 0, 1)
    return _SPK["t"]


def sun_state(T, a):
    """the ONE sun: screen (x, y), disc radius, break-out (0 hidden .. 1 clear), glow strength, colour."""
    return SUN.state(T, a)


class Sun:
    """Screen track = the sun anchored in each shot's source space (it rides the camera), cross-blended
    over each seam (so the track is one continuous curve)."""
    # anchors: screen position at a reference time per shot and aspect -> source anchor (in ref coords)
    REF = {   # shot: (ref film time, {aspect: (X, Y)})
        "A": (1.2, {"916": (800, 430), "169": (1430, 300)}),
        "B": (2.7, {"916": (820, 250), "169": (1420, 170)}),
        "C": (6.3, {"916": (900, 70), "169": (1560, 60)}),
        "D": (9.4, {"916": (150, 330), "169": (330, 170)}),
        "E": (12.4, {"916": (478, 470), "169": (900, 175)}),
        "F": "src",
    }
    E_SUN = (.452, .03)         # E: behind her hat's crown (high in the sky between her raised hands; E pushes into it)
    F_SUN = (.605, .215)         # F: in the sky above the bow; the push ends centred on it

    def __init__(self):
        self.anc = {}
        for a in SIZE:
            self.anc["F", a] = self.F_SUN
        for k, v in self.REF.items():
            if v == "src":
                continue
            t0, d = v
            for a, (X, Y) in d.items():
                c = self.ref_cam(k, t0, a)
                self.anc[k, a] = to_src(a, c, X, Y)

    def ref_cam(self, k, T, a):
        if k in ("A", "B"):
            return cam(k, T, a)
        return lim(k, T, a, cam_ref(k, T, a))

    def pos(self, k, T, a):
        if k in ("A", "B"):
            return to_screen(a, cam(k, T, a), *self.anc[k, a])
        return to_screen(a, self.ref_cam(k, T, a), *self.anc[k, a])

    def mult(self, k, T, a):
        """the sun's size follows the camera zoom of the shot (E's push into it, F)."""
        if k == "E":
            return cam_ref("E", T, a)[2] / cam_ref("E", STOPS["arms"], a)[2]
        if k == "F":
            return cam_ref("F", T, a)[2]
        return 1.0

    def state(self, T, a):
        segs = [("A", None), ("B", AB), ("C", BC), ("D", CD), ("E", DE), ("F", EF)]
        cur = "A"; x, y = self.pos("A", T, a); mult = 1.0
        for k, sp in segs[1:]:
            if T >= sp[0]:
                u = sm((T - sp[0]) / (sp[1] - sp[0]))
                x2, y2 = self.pos(k, T, a)
                m2 = self.mult(k, T, a)
                x, y = x + (x2 - x) * u, y + (y2 - y) * u
                mult = mult + (m2 - mult) * u
                cur = k
        W, Hh = SIZE[a]
        sc = Hh / 1920 if a == "916" else Hh / 1080 * .75
        r = 34 * sc * mult
        brk = .18; glow = .55; col = SUNC.copy()
        if T >= 14.6:      # F: the sun breaks out of the clouds, the camera pushes into it, it becomes gold
            u = sm((T - 14.6) / 1.4)
            brk = .18 + .82 * u; glow = .55 + .65 * u
            g = sm((T - 15.6) / (T_GOLD - 15.6))
            col = SUNC * (1 - g) + GOLD * g
        if T < 1.4:        # IN: the white contracts into the sun's glow
            pass
        return dict(x=x, y=y, r=r, brk=brk, glow=glow, col=col, shot=cur)


def sun_layer(img, T, a, skyk, st, white=0.0):
    """glow + disc behind the clouds + crepuscular rays, keyed on the sky (screen space)."""
    W, Hh = SIZE[a]
    q = 4
    w4, h4 = W // q, Hh // q
    x, y, r = st["x"] / q, st["y"] / q, st["r"] / q
    xx = np.arange(w4, dtype=np.float32)[None, :]; yy = np.arange(h4, dtype=np.float32)[:, None]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    small = cv2.resize(img, (w4, h4), interpolation=cv2.INTER_AREA)
    L = luma(small)
    k4 = cv2.resize(skyk, (w4, h4), interpolation=cv2.INTER_AREA)
    # thin clouds = brighter than the local sky (the sky's own luma)
    Lb = cv2.GaussianBlur(L, (0, 0), 3)
    Lm = cv2.GaussianBlur(L, (0, 0), 30)
    thin = np.clip((Lb - Lm) / .06 + .5, 0, 1) * k4
    R = max(r, 1.0)
    glow_w = np.exp(-(d / (R * 5.5)) ** 2) * .55 + 1 / (1 + (d / (R * 2.2)) ** 2) * .45
    disc = sm((R - d) / (R * (.25 + .9 * (1 - st["brk"]))) + .5)
    halo = np.exp(-(d / (R * 1.6)) ** 2)
    vis = st["brk"] + (1 - st["brk"]) * (.15 + .85 * thin)
    core = (disc * vis * (.15 + .85 * st["brk"]) + halo * .35 * vis)
    src = thin * np.exp(-(d / (R * 9)) ** 2) * (.4 + .6 * st["brk"])
    rays = radial_blur(src, x, y, n=16, k=.6) * 1.6
    light = (glow_w * st["glow"] * (.35 + .65 * k4) + core * k4 + rays * k4 * .8)
    if white > 0:
        light = light + white
    light = cv2.resize(cv2.GaussianBlur(light, (0, 0), 1.0), (W, Hh), interpolation=cv2.INTER_CUBIC)
    return light


def glitter(img, T, a, name, c, st, her, k=1.0):
    """the sun's path on the sea: widening toward us below the sun's x, lit by the real crests + glints
    placed in the shot's source space."""
    W, Hh = SIZE[a]
    hy = hz_screen(name, c, a)
    if hy > Hh - 4:
        return np.zeros((Hh, W), np.float32)
    xx = np.arange(W, dtype=np.float32)[None, :]; yy = np.arange(Hh, dtype=np.float32)[:, None]
    below = np.clip((yy - hy) / 6, 0, 1)
    dep = np.clip((yy - hy) / max(1.0, Hh * .9), 0, 1)
    wid = st["r"] * 1.4 + .22 * np.clip(yy - hy, 0, None) + 8
    pathw = np.exp(-((xx - st["x"]) / wid) ** 2) * below * (1 - dep) ** 1.6
    Y = luma(img)
    sea = (1 - her) * below
    nY = cv2.GaussianBlur(Y, (0, 0), sigmaX=9, sigmaY=3)
    hp = np.clip((Y - nY) * 14, 0, 1) ** 1.3 * sea
    crest = np.clip((Y - .50) / .30, 0, 1) ** 2 * sea
    spk = seq.window((spark_tex() * 255).astype(np.uint8)[..., None].repeat(3, 2), a, *c)[..., 0].astype(np.float32) / 255
    spk = spk * np.clip((Y - .35) / .25, 0, 1) * sea
    g = pathw * (.10 * sea + .55 * crest + 1.1 * hp) + np.exp(-((xx - st["x"]) / (.7 * wid)) ** 2) * below * (1 - dep) * 2.0 * spk
    return g * k


# ------------------------------------------------------------------ the world
_FRAMECACHE = {}


def src_frame(name, T):
    key = (name, round(T * FPS))
    if key not in _FRAMECACHE:
        if len(_FRAMECACHE) > 6:
            _FRAMECACHE.pop(next(iter(_FRAMECACHE)))
        _FRAMECACHE[key] = SHOTS[name].at(sidx(name, T))
    return _FRAMECACHE[key]


def _free_done(T):
    for k, (f0, f1) in SPAN.items():
        if T > f1 + .05 and SHOTS[k].fr is not None:
            SHOTS[k].free()
            for kk in [x for x in _FRAMECACHE if x[0] == k]:
                _FRAMECACHE.pop(kk)


def P(name, T, a):
    return pic(name, T, a, src_frame(name, T))


def sky_key(img, hy=None):
    Y = luma(img); s = satm(img)
    k = np.clip((Y - .38) / .22, 0, 1) * np.clip((.30 - s) / .15, 0, 1)
    if hy is not None:
        Hh = img.shape[0]
        yy = np.arange(Hh, dtype=np.float32)[:, None]
        k = k * np.clip((hy - yy) / 12, 0, 1)
    return cv2.GaussianBlur(k, (0, 0), 2)


def zoom_blur(img, cx, cy, amt, n=8):
    if amt < .004:
        return img
    hh, ww = img.shape[:2]
    acc = np.zeros_like(img)
    for j in range(n):
        s = 1 + amt * j / (n - 1)
        M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
        acc += cv2.warpAffine(img, M, (ww, hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return acc / n


def blur(img, s):
    if s < .5:
        return img
    k = max(1, int(s / 6))
    hh, ww = img.shape[:2]
    sm_ = cv2.resize(img, (ww // k, hh // k), interpolation=cv2.INTER_AREA) if k > 1 else img
    sm_ = cv2.GaussianBlur(sm_, (0, 0), s / k)
    return cv2.resize(sm_, (ww, hh), interpolation=cv2.INTER_LINEAR)


def bokeh(m, r):
    """disc-kernel blur (out-of-focus highlights open into discs)."""
    if r < 1:
        return m
    k = int(2 * r + 1)
    ker = np.zeros((k, k), np.float32); cv2.circle(ker, (k // 2, k // 2), int(r), 1, -1, cv2.LINE_AA)
    ker /= ker.sum()
    q = 2
    s = cv2.resize(m, (m.shape[1] // q, m.shape[0] // q), interpolation=cv2.INTER_AREA)
    kq = cv2.resize(ker, (max(3, k // q) | 1, max(3, k // q) | 1), interpolation=cv2.INTER_AREA); kq /= kq.sum()
    return cv2.resize(cv2.filter2D(s, -1, kq), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR)


def world(t, a, size, base):
    T = t + T_IN
    out = _world(T, a)
    if a == "169":
        _free_done(T)
    return out, None


DBG = {}


def _world(T, a):
    W, Hh = SIZE[a]
    st = sun_state(T, a)
    xx = np.arange(W, dtype=np.float32)[None, :]; yy = np.arange(Hh, dtype=np.float32)[:, None]
    light_k = 1.0
    white = 0.0
    sea_g = np.zeros((Hh, W), np.float32)
    # ---------------- A (+ develop out of the white) and A>B
    if T < AB[1]:
        A, cA = P("A", T, a)
        A = A * 1.0
        # develop: darkest first; the sun's surroundings are the last white
        dev = sm((T - T_IN) / 1.45)
        La = cv2.GaussianBlur(luma(cv2.resize(A, (W // 8, Hh // 8), interpolation=cv2.INTER_AREA)), (0, 0), 3)
        La = (La - La.min()) / max(1e-3, La.max() - La.min())
        La = cv2.resize(La, (W, Hh), interpolation=cv2.INTER_CUBIC)
        dsun = np.sqrt((xx - st["x"]) ** 2 + (yy - st["y"]) ** 2)
        near = np.exp(-(dsun / (Hh * .30)) ** 2)
        order = np.clip(.75 * La + .45 * near, 0, 1.2)
        s_ = .55
        m = np.clip((dev * (1.2 + s_) - order) / s_, 0, 1)
        m = sm(m)
        img = WHITE * (1 - m[..., None]) + A * m[..., None]
        white = (1 - dev) ** 1.5 * 0      # the white is in the develop matte itself
        skyk = sky_key(img)
        if T >= AB[0]:
            B, cB = P("B", T, a)
            p = sm((T - AB[0]) / (AB[1] - AB[0]))
            # clouds part where they are thinnest: brightest of A first; the bird pair crosses at once
            Lr = cv2.resize(cv2.GaussianBlur(cv2.resize(luma(A), (W // 8, Hh // 8), interpolation=cv2.INTER_AREA), (0, 0), 4),
                            (W, Hh), interpolation=cv2.INTER_CUBIC)
            Lr = (Lr - Lr.min()) / max(1e-3, Lr.max() - Lr.min())
            hyB = hz_screen("B", cB, a)
            # B's sky: where A's clouds are thinnest first; B's sea: rises from the bottom like the tilt
            msky = sm(np.clip((p * 1.6 - (1 - Lr)) / .6, 0, 1)) * np.clip((hyB + 30 - yy) / 60, 0, 1)
            line = Hh + 200 - (Hh + 200 - hyB + 40) * min(1.0, p / .75)
            Lw = luma(blur(B, 6))
            msea = sm((yy - line + 260 * (Lw - .45)) / 140.0) * np.clip((yy - hyB + 30) / 60, 0, 1)
            mb = np.maximum(msky, msea)
            bx, by = BIRD_XY[a][0], BIRD_XY[a][1] + 40
            db = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2 * 60.0 ** 2)))
            mb = mb * (1 - db) + db * sm((p - .40) / .25)
            if p >= 1:
                mb = np.ones_like(mb)
            img = img * (1 - mb[..., None]) + B * mb[..., None]
            skyk = sky_key(img, hyB) * mb + skyk * (1 - mb)
            herB = np.zeros((Hh, W), np.float32)
            sea_g = glitter(B, T, a, "B", cB, st, herB) * mb
        DBG["m"] = None
    # ---------------- B and B>C
    elif T < BC[1]:
        B, cB = P("B", T, a)
        hyB = hz_screen("B", cB, a)
        img = B
        skyk = sky_key(B, hyB)
        sea_g = glitter(B, T, a, "B", cB, st, np.zeros((Hh, W), np.float32))
        if T >= BC[0]:
            p = np.clip((T - BC[0]) / (BC[1] - BC[0]), 0, 1)
            C, cC = P("C", T, a)
            img, skyk, sea_g = foam_wipe(B, C, cB, cC, p, T, a, st, sea_g, skyk, hyB)
    # ---------------- C and C>D
    elif T < CD[1]:
        C, cC = P("C", T, a)
        herC = her_mask(C, 9)
        hyC = hz_screen("C", cC, a)
        img = C
        skyk = sky_key(C, hyC) * (1 - herC)
        sea_g = glitter(C, T, a, "C", cC, st, herC)
        if T >= CD[0] - .05:
            img, skyk, sea_g = red_cross(C, cC, T, a, st, skyk, sea_g)
    # ---------------- D and D>E
    elif T < DE[1]:
        D, cD = P("D", T, a)
        herD = her_mask(D, 5)
        img = D
        skyk = sky_key(D) * (1 - herD)
        sea_g = np.zeros((Hh, W), np.float32)
        if T < CD[1] + .05:
            pass
        if T >= DE[0]:
            img, skyk, sea_g = post_wipe(D, cD, T, a, st, skyk)
    # ---------------- E and E>F
    elif T < EF[1]:
        E, cE = P("E", T, a)
        v = whip(T) if T < DE[1] + .45 else 0
        if v > 2:
            L = int(v) | 1
            E = cv2.filter2D(E, -1, np.ones((1, L), np.float32) / L, borderType=cv2.BORDER_REFLECT)
        herE = her_mask(E, 7)
        hyE = hz_screen("E", cE, a)
        img = E
        skyk = sky_key(E, hyE) * (1 - herE)
        sea_g = glitter(E, T, a, "E", cE, st, herE, .8)
        if T >= EF[0]:
            img, skyk, sea_g = focus_pull(E, cE, T, a, st, skyk, sea_g, herE)
    # ---------------- F
    else:
        F, cF = P("F", T, a)
        hyF = hz_screen("F", cF, a)
        img = F
        skyk = sky_key(F, hyF)
        boat = (yy > to_screen(a, cF, .5, .50)[1]).astype(np.float32)
        sea_g = glitter(F, T, a, "F", cF, st, boat)
    # ---------------- the sun and its light on the sea
    L = sun_layer(img, T, a, skyk, st)
    glint = cv2.GaussianBlur(sea_g, (0, 0), .8)
    lightmap = L[..., None] * st["col"] + glint[..., None] * st["col"] * .85
    if 9.92 < T < 10.80:   # the whip: the sun's light smears into a horizontal streak across the frame
        u = (T - 9.92) / (10.80 - 9.92)
        A = (.55 if a == "916" else .30) * np.sin(np.pi * u) ** 1.2
        ys = np.clip(st["y"], Hh * .2, Hh * .6)
        streak = A * np.exp(-((yy - ys) / (.30 * Hh)) ** 2) * (.75 + .25 * np.cos(2 * np.pi * (xx / W - u)))
        lightmap = lightmap + streak[..., None] * SUNC
    out = screen(img, lightmap)
    if CD[0] < T < CD[1] + .3:   # red to red: the red catches the light, a warm bloom carries the cut (no dim)
        u = (T - CD[0]) / (CD[1] + .3 - CD[0])
        k = (.95 if a == "916" else .30) * np.sin(np.pi * u) ** 1.2
        q = 8
        bl = cv2.resize(cv2.GaussianBlur(cv2.resize(out, (W // q, Hh // q), interpolation=cv2.INTER_AREA), (0, 0), 5),
                        (W, Hh), interpolation=cv2.INTER_LINEAR)
        out = screen(out, bl * k * np.float32((1.25, 1.0, .9)))
    if T >= 16.2:      # F: the sun's light takes the frame and becomes the gold; the picture stays legible in
        # the gold (graded into it) and goes flat only in the last 2 frames before the hold
        w = sm((T - 16.2) / (17.0 - 16.2))
        Ln = luma(out)[..., None]
        tgt = np.clip(GOLD * (.86 + .55 * (Ln - Ln.mean())), 0, 255)
        out = out * (1 - w) + tgt * w
        f = sm((T - 16.80) / (T_GOLD - 1 / FPS - 16.80))        # lands on the gold (no snap at the hold)
        out = out * (1 - f) + GOLD * f
    return np.clip(out, 0, 255)


def foam_wipe(B, C, cB, cC, p, T, a, st, sea_g, skyk, hyB):
    """the wave breaks over the frame: B's whitecap foam (sea only), advected toward us, spreads and C (free
    sea right of her) comes through it; the spreading edge is white water."""
    W, Hh = SIZE[a]
    yy = np.arange(Hh, dtype=np.float32)[:, None]
    q = 4
    Bs = cv2.resize(B, (W // q, Hh // q), interpolation=cv2.INTER_AREA)
    Y = luma(Bs); s = satm(Bs)
    ys = np.arange(Hh // q, dtype=np.float32)[:, None] * q
    seaB = np.broadcast_to(np.clip((ys - hyB - 15) / 20, 0, 1), Y.shape)
    lo_, hi_ = np.percentile(Y[seaB > .5], [80, 99.5]) if (seaB > .5).any() else (.5, .7)
    foam = np.clip((Y - lo_) / max(.02, hi_ - lo_), 0, 1) * np.clip((.32 - s) / .12, 0, 1) * seaB
    adv = (T - BC[0]) * Hh * .10 / q
    foam = cv2.warpAffine(foam, np.float32([[1, 0, 0], [0, 1, adv]]), (W // q, Hh // q), borderMode=cv2.BORDER_REPLICATE)
    foam = cv2.GaussianBlur(foam, (0, 0), 1.2)
    # the front of the breaking wave: a line running toward us (down the screen), its edge shaped by B's own
    # foam (it reaches further where the whitecaps are), C is behind it
    Hq = Hh // q
    # smooth enough that the front never steepens into thin glowing contours or islands (|dfront/dy| ~ 1)
    fsm = cv2.GaussianBlur(foam, (0, 0), sigmaX=14, sigmaY=10)
    K = .16 * Hq
    yf = -K + p ** 1.15 * (Hq + 2.2 * K)
    yq = np.arange(Hq, dtype=np.float32)[:, None]
    soft = .05 * Hq
    xq = np.arange(W // q, dtype=np.float32)[None, :] / (W // q)
    und = .10 * K * (np.sin(2 * np.pi * (1.3 * xq + .7 * p)) + .6 * np.sin(2 * np.pi * (3.1 * xq - 1.3 * p) + 1.7)
                     + .35 * np.sin(2 * np.pi * (7.3 * xq + 2.1 * p) + .4))
    m = sm((yf - yq + 1.7 * K * (fsm - .3) + und) / soft)
    m = cv2.resize(m, (W, Hh), interpolation=cv2.INTER_CUBIC)
    if p >= 1:
        m = np.ones_like(m)
    img = B * (1 - m[..., None]) + C * m[..., None]
    # white water riding the front: B's own foam texture, carried with it
    edge = np.clip(m * (1 - m) * 4, 0, 1) * (1 - sm((p - .85) / .15)) * .35   # a breath of white, no rim line
    band = np.exp(-((yq - yf - 1.7 * K * (fsm - .3) - und) / (.05 * Hq)) ** 2)
    rng = np.random.default_rng(5)
    key = ("spray", foam.shape)
    if key not in _SPK:
        n = rng.random((Hq // 2 + 1, W // q // 2 + 1)).astype(np.float32)
        n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 1.2), (W // q, Hq), interpolation=cv2.INTER_CUBIC)
        _SPK[key] = np.clip((n - n.mean()) / (n.std() * 2.5) + .5, 0, 1)[:foam.shape[0], :foam.shape[1]]
    spray = _SPK[key]
    tex = cv2.resize(np.clip(np.maximum(foam * 1.3, spray * .8), 0, 1) * band, (W, Hh), interpolation=cv2.INTER_CUBIC)
    img = screen(img, (np.clip(edge * .3 + tex * .38, 0, 1))[..., None] * np.float32((232, 238, 240)) * (1 - sm((p - .85) / .15)))
    her = her_mask(C, 9)
    DBG["herwipe"] = (her, m)
    hyC = hz_screen("C", cC, a)
    skyk = skyk * (1 - m) + sky_key(C, hyC) * (1 - her) * m
    gC = glitter(C, T, a, "C", cC, st, her)
    sea_g = sea_g * (1 - m) + gC * m
    return img, skyk, sea_g


def red_cross(C, cC, T, a, st, skyk, sea_g):
    """push into the red cape; D appears through C's red, its red hat band registered on the cape."""
    W, Hh = SIZE[a]
    p = sm((T - 7.40) / (CD[1] - 7.40))
    zb = .10 * sm((T - CD[0]) / .4) * (1 - sm((T - CD[1] + .15) / .15))
    X, Y = to_screen(a, CAM_C[a](CD[1]), .485, .335)
    Cz = zoom_blur(C, W / 2, Hh * .5, zb)
    if p <= 0:
        return Cz, skyk, sea_g
    D, cD = P("D", T, a)
    Dz = zoom_blur(D, W / 2, Hh * .5, zb * (1 - p))
    # D grows out of its own red hat band, which is registered on C's red cape (red on red); her face in D
    # is reached last, when C (whose face is outside the window) has gone
    q = 4
    Ds = cv2.resize(D, (W // q, Hh // q), interpolation=cv2.INTER_AREA)
    r, g, b = Ds[..., 0], Ds[..., 1], Ds[..., 2]
    redD = ((r > np.maximum(g, b) * 1.5) & (r > 60)).astype(np.uint8)
    redD = cv2.morphologyEx(redD, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    dist = cv2.distanceTransform(1 - redD, cv2.DIST_L2, 5) if redD.any() else np.full(redD.shape, 1e3, np.float32)
    dmax = max(8.0, float(dist.max()))
    soft = .22 * dmax
    m = sm((p * (dmax + soft) - dist) / soft)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 1.0), (W, Hh), interpolation=cv2.INTER_CUBIC)
    if p >= 1:
        m = np.ones_like(m)
    # where D is not red (her cheek, the sky), C's cape print would sit on her skin as a double exposure:
    # there C melts into its own soft red as the front comes, so only red meets red in sharp detail
    kk = sm((p - .10) / .45) * (1 - cv2.resize(cv2.GaussianBlur(redD.astype(np.float32), (0, 0), 2.0), (W, Hh),
                                                 interpolation=cv2.INTER_LINEAR))
    if kk.max() > .01:
        Cz = Cz + (blur(Cz, .03 * W) - Cz) * kk[..., None]
    img = Cz * (1 - m[..., None]) + Dz * m[..., None]
    herD = her_mask(D, 5)
    skyk = skyk * (1 - m) + sky_key(D) * (1 - herD) * m
    return img, skyk, sea_g * (1 - m)


def whip(T):
    """horizontal motion-blur length (output px) of the whip onto the post and E's slide-in."""
    return 60 * np.sin(np.pi * sm((T - 9.95) / (DE[1] + .45 - 9.95)))


POST_EDGE = .815      # D: inside the soft grey post's right half (source x; its bright fringe .85-.92 never shows)


def post_wipe(D, cD, T, a, st, skyk):
    """foreground wipe: the camera whips right; E is behind the post's right edge and slides in with it."""
    W, Hh = SIZE[a]
    E, cE = P("E", T, a)
    xx = np.arange(W, dtype=np.float32)[None, :]
    wf, _ = wfrac(a, cD[2])
    xs = cD[0] + (xx / W - .5) * wf                       # source x of each screen column in D
    m = np.broadcast_to(sm((xs - POST_EDGE) / .05 + .5), (Hh, W)).astype(np.float32)
    # motion blur with the whip (both pictures), strongest mid-way
    v = whip(T)
    if v > 2:
        L = int(v) | 1
        ker = np.ones((1, L), np.float32) / L
        D = cv2.filter2D(D, -1, ker, borderType=cv2.BORDER_REFLECT)
        E = cv2.filter2D(E, -1, ker, borderType=cv2.BORDER_REFLECT)
    img = D * (1 - m[..., None]) + E * m[..., None]
    herE = her_mask(E, 7)
    hyE = hz_screen("E", cE, a)
    skyk = skyk * (1 - m) + sky_key(E, hyE) * (1 - herE) * m
    sea_g = glitter(E, T, a, "E", cE, st, herE, .8) * m
    return img, skyk, sea_g


def focus_pull(E, cE, T, a, st, skyk, sea_g, herE):
    """the sun flares as E defocuses; F opens out of the sun's light (a disc of light growing from the sun) and
    focuses; E's glints open into bokeh discs on the way."""
    W, Hh = SIZE[a]
    p = sm((T - EF[0]) / (EF[1] - EF[0]))
    bE = 40 * sm(p / .55)
    F, cF = P("F", T, a)
    bF = 40 * (1 - sm((p - .40) / .60))
    Eb = blur(E, bE); Fb = blur(F, bF)
    xx = np.arange(W, dtype=np.float32)[None, :]; yy = np.arange(Hh, dtype=np.float32)[:, None]
    d = np.sqrt((xx - st["x"]) ** 2 + (yy - st["y"]) ** 2)
    diag = np.hypot(max(st["x"], W - st["x"]), max(st["y"], Hh - st["y"]))
    u = sm((T - EF[0]) / (EF[1] - EF[0]) * 1.1 - .05)      # one ease over the whole seam (no 3-frame swell)
    R = u * diag * 1.45
    m = sm((R - d) / max(1.0, .45 * R) + .25) * (u > 0)
    if p >= 1:
        m = np.ones_like(d)
    img = Eb * (1 - m[..., None]) + Fb * m[..., None]
    # the flare that carries the cut: strongest on the growing edge of the light
    fl = np.sin(np.pi * p) * (.30 * np.exp(-(d / (diag * .55)) ** 2) + .35 * np.exp(-((d - R * .85) / (.25 * diag + 1)) ** 2))
    img = screen(img, fl[..., None] * st["col"])
    hyF = hz_screen("F", cF, a)
    boat = (yy > to_screen(a, cF, .5, .50)[1]).astype(np.float32)
    gF = glitter(F, T, a, "F", cF, st, boat)
    g = sea_g * (1 - m) + gF * m
    g = bokeh(g, 14 * np.sin(np.pi * min(1, p * 1.05))) * (1 + 3 * np.sin(np.pi * p))
    skyk = blur(skyk * (1 - m) + sky_key(F, hyF) * m, 4)
    return img, skyk, g


# ------------------------------------------------------------------ the sequence
SUN = Sun()
S2 = [
    H.clip(H.HANDOFF_12, 0.0, 3 / FPS),
    dict(fn=world, f=(T_IN, END)),
    H.clip(H.HANDOFF_23, T_GOLD, END),
]


# ------------------------------------------------------------------ exports for the site (assemble.py -> timeline.js)
def _cam_eff(name, T, a):
    """(actual cam, content scale on screen) for a shot at T."""
    c = cam(name, T, a)
    if name in ("A", "B"):
        return c, c[2]
    s = sim(name, sidx(name, T))[0]
    return c, c[2] / s


def _anchor_xy(name, T, a, ref_xy):
    """screen position of a point given in the shot's REF frame coordinates."""
    c = cam(name, T, a)
    if name in ("A", "B"):
        return to_screen(a, c, *ref_xy)
    s, tx, ty = sim(name, sidx(name, T))
    return to_screen(a, c, s * ref_xy[0] + tx, s * ref_xy[1] + ty)


def _blur_at(name, T):
    if name == "D" and T > 9.9:
        return round(float(whip(T)), 1)
    if name == "E":
        b = float(whip(T)) if T < DE[1] + .45 else 0.0
        if T >= EF[0]:
            b = max(b, 40 * float(sm(sm((T - EF[0]) / (EF[1] - EF[0])) / .55)))
        return round(b, 1)
    return 0.0


STOP_SHOT = {"shore": "C", "profile": "D", "arms": "E"}
# anchor of each track = the scenery under its TEXT_ROOM centre at the stop (REF-frame source coords), so the
# type rides the very surf / sky it sits on: shore = the surf beside her, profile = the sky ahead of her gaze,
# arms = the sky between her raised hands, above the hat


def _anchor_ref(st_, a):
    name, ts = STOP_SHOT[st_], STOPS[st_]
    x, y, w, h = TEXT_ROOM[st_][a]
    sx, sy = to_src(a, cam(name, ts, a), x + w / 2, y + h / 2)
    if name in ("A", "B"):
        return sx, sy
    s, tx, ty = sim(name, sidx(name, ts))
    return (sx - tx) / s, (sy - ty) / s


def _frames_around(ts):
    f0 = max(0, int(round((ts - 1.2) * FPS))); f1 = min(NF - 1, int(round((ts + 1.2) * FPS)))
    return [k / FPS for k in range(f0, f1 + 1)]


def _tracks():
    out = {}
    for st_, ts in STOPS.items():
        name = STOP_SHOT[st_]; out[st_] = {}
        for a in SIZE:
            _, z0 = _cam_eff(name, ts, a)
            rows = []
            for T in _frames_around(ts):
                if not (SPAN[name][0] <= T < SPAN[name][1]):
                    continue
                x, y = _anchor_xy(name, T, a, _anchor_ref(st_, a))
                _, z = _cam_eff(name, T, a)
                rows.append((round(T, 4), round(float(x), 1), round(float(y), 1), round(float(z / z0), 4), _blur_at(name, T), 0.0))
            out[st_][a] = rows
    return out


def _light():
    out = {}
    for st_, ts in STOPS.items():
        out[st_] = {}
        for a in SIZE:
            rows = []
            for T in _frames_around(ts):
                sst = sun_state(T, a)
                k = sst["glow"] * (.6 + .4 * sst["brk"])
                rows.append([round(T, 4), round(float(sst["x"]), 1), round(float(sst["y"]), 1)] + [int(v) for v in sst["col"]] + [round(float(k), 3)])
            out[st_][a] = rows
    return out


def _seam_marks():
    """the motion a seam mark (a short graffiti word) must ride: [t, x, y, s, rot, blur] per frame."""
    def rows(t0, t1, fn):
        return {a: [[round(k / FPS, 4)] + [round(float(v), 2) for v in fn(k / FPS, a)]
                    for k in range(int(np.ceil(t0 * FPS)), int(np.floor(t1 * FPS)) + 1)] for a in SIZE}
    def sunrow(T, a, s=1.0, b=0.0):
        st = sun_state(T, a); return (st["x"], st["y"], s, 0, b)
    M = {}
    # IN: burned out of the white, at the sun (the last white)
    M["in"] = dict(t=(T_IN, 1.45), mode="burn", **rows(T_IN, 1.45, lambda T, a: sunrow(T, a)))
    # A>B: rides the registered bird through the tilt
    def ab(T, a):
        X, Y = BIRD_XY[a]; return (X, Y + 40, 1.0, 0, 0)
    M["ab"] = dict(t=AB, mode="smear", **rows(*AB, ab))
    # B>C: rides the breaking wave's front (screen y of the front, centre x)
    def bc(T, a):
        p = np.clip((T - BC[0]) / (BC[1] - BC[0]), 0, 1); Hh = SIZE[a][1]; K = .16
        yf = (-K + p ** 1.15 * (1 + 2.2 * K)) * Hh
        return (SIZE[a][0] / 2, yf, 1.0, 0, 0)
    M["bc"] = dict(t=BC, mode="wipe", **rows(*BC, bc))
    # C>D: on the red (cape -> hat band), scaled with the push
    def cd(T, a):
        c, z = _cam_eff("C", T, a); _, z0 = _cam_eff("C", CD[0], a)
        x, y = _anchor_xy("C", T, a, CAPE)
        return (x, y, z / z0, 0, 0)
    M["cd"] = dict(t=CD, mode="smear", **rows(*CD, cd))
    # D>E: rides the post's edge in the whip
    def de(T, a):
        c = cam("D", T, a); wf, _ = wfrac(a, c[2])
        x = (POST_EDGE - c[0]) / wf * SIZE[a][0] + SIZE[a][0] / 2
        return (x, SIZE[a][1] * .5, 1.0, 0, whip(T))
    M["de"] = dict(t=(10.2, DE[1]), mode="wipe", **rows(10.2, DE[1], de))
    # E>F: burned into the bokeh at the sun
    M["ef"] = dict(t=EF, mode="burn", **rows(*EF, lambda T, a: sunrow(T, a, 1.0, _blur_at("E", T))))
    # F -> gold: burned in the sun as it takes the frame
    M["gold"] = dict(t=(16.2, T_GOLD - .3), mode="burn", **rows(16.2, T_GOLD - .3, lambda T, a: sunrow(T, a, sun_state(T, a)["r"] / sun_state(16.2, a)["r"])))
    return M


# TEXT_ROOM (output px x, y, w, h), measured on the rendered stop frames at -0.5/0/+0.5 s: her mask clear, WCAG
# ratio of ink #14110f against the room's 5th-percentile luminance (worst of the three frames) noted per room.
# All rooms take DARK type. Use only where a line adds meaning (DIRECTION 13.2): none is an obligation.
TEXT_ROOM = {
    "shore": {"916": (660, 920, 400, 500),      # the surf right of her, 6.0:1
              "169": (40, 440, 480, 480)},      # the surf left of her, 6.5:1
    "profile": {"916": (40, 0, 520, 360),       # the pale sky above the brim, 15:1 (the post fills the side she faces)
                "169": (240, 330, 220, 320)},   # the sky between the post and her gaze (one short line), 13:1
    "arms": {"916": (90, 160, 900, 420), "169": (560, 40, 800, 280)},   # the sky above the hat, 5.9 / 5.8:1
}
TEXT_COLOR = {"shore": "dark", "profile": "dark", "arms": "dark"}
TRACKS = _tracks()
LIGHT = _light()
SEAM_MARKS = _seam_marks()
RINGS = {"arms": {a: (round(float(sun_state(STOPS["arms"], a)["x"]), 1), round(float(sun_state(STOPS["arms"], a)["y"]), 1),
                      300.0 if a == "916" else 200.0) for a in SIZE}}


# ------------------------------------------------------------------ stills (same code path, no render slot)
def still(times, out_jpg):
    from PIL import Image, ImageDraw
    rows = {"916": [], "169": []}
    for T in times:
        for a in ("916", "169"):
            if T < T_IN:
                img = np.zeros((SIZE[a][1], SIZE[a][0], 3), np.float32) + WHITE
            elif T >= T_GOLD:
                img = np.zeros((SIZE[a][1], SIZE[a][0], 3), np.float32) + GOLD
            else:
                img = _world(T, a)
            tw, th = (200, 356) if a == "916" else (320, 180)
            im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS)
            ImageDraw.Draw(im).text((3, 3), f"{T:.2f}", fill=(255, 255, 0))
            rows[a].append(im)
    n = len(times)
    S = Image.new("RGB", (max(n * 202, (n // 2 + n % 2) * 322), 358 + 2 * 182), (40, 40, 40))
    for i, im in enumerate(rows["916"]):
        S.paste(im, (i * 202, 0))
    for i, im in enumerate(rows["169"]):
        S.paste(im, ((i % ((n + 1) // 2)) * 322, 358 + (i // ((n + 1) // 2)) * 182))
    S.save(out_jpg, quality=86)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "still":
        still([float(v) for v in sys.argv[3:]], sys.argv[2])
    else:
        d = seq.render(S2, f"{WORK}/out", "film")
        print("S2 duration", d)
