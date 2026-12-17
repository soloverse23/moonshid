"""S1 — Night / the voice (round 2). Source: Ghame Eshgh (GE) 4K, 24 fps, act (3840, 1796, 182).
The light of the night is carried from shape to shape; every seam is drawn by a generated light that lives
in the picture, registered on measured shapes (data: footage/work/s1/data/*.json, `python3 s1.py prep`).

  IN   0-2.0   "the neon lights her". H.HANDOFF_01 (2 frames), then GE #16 live from 78.875: black and the
               red bar. The bar's light peels off as a generated leaning band of NEON_RED (~.35 W, the bar's own
               lean) that slides left across the frame; it is a light AND a matte: B (#9) appears only through
               its own lit pixels where the band is or has passed, tinted by it, while the bar empties into it.
  B    0.1-6.1 #9 red face, eyes open to the light. STOP red 3.2917 = source 48.125 (frame 1155), the real frame
               held +-0.42 s (all stops), slow approach and exit (pchip).
  B>C  4.5-6.2 "catchlights become the city": B's speculars (top 0.3 % luma) become generated bokeh discs that
               grow as B defocuses, then travel to the measured positions/radii/colours of C's own brightest
               bokeh (paired left to right); C develops under them through its highlights (luma matte).
  C    4.9-8.3 #21 night road at 1x (real frames): the bokeh string and the headlight, she moves into the
               lights, then the camera dives into the tracked headlight cluster (data c21_head) with a
               generated flare. 916: no pan across the dark: window A follows her face, window B sits on the
               headlight; the headlight's beam opens as a band at its own height and B fills the frame through
               it (6.70-7.06), then B pushes in (mean luma >= 35, std >= 44 every frame 6.5-7.3).
  C>D  6.6-8.5 "into the headlight": halo + horizontal amber streak centred on the tracked headlight, sized so
               >= 30 % of the frame keeps structure; D (#19) arrives through its own highlights (the amber wall
               and the rim), and the streak slides onto D's rim light at her eye line and burns out into it.
  D    7.6-11  #19 amber profile. STOP amber 9.2917 = source 96.875 (frame 2325), lashes rim-lit.
  D>E  9.9-11.2 "lamps become plates": local maxima of D's amber light become discs that grow as D defocuses,
               then each travels to a plate of E (circles refined on E, tracked by phase correlation) and takes
               its radius and colour; E's porcelain appears inside the discs first.
  E    10.2-15.4 #32 the plates and her red-lit face. 916: lands on the plates; the central saucer's glaze
               opens as a disc onto her face (lit eye ~.38 W); at OUT her catchlight opens as a disc registered
               onto the saucer's rim, which pushes into the glaze. STOP plates 12.7917 = source 164.5 (frame 3948), eyes open with catchlights.
  OUT  13.2-15.6 169: push into the palest saucer (central plate), its registered rim grows past the frame as a
               ring of light; 916: the same ring on the saucer's rim (RINGS 916).
               Exposure/glow rise and cool to H.HANDOFF_12; last 6 frames = H.clip(H.HANDOFF_12).
Exports: STOPS, TEXT_ROOM, TRACKS, RINGS, LIGHT (incl. 'lightband'), SEAM_MARKS.
`python3 s1.py prep` measures data; `python3 s1.py stills PREFIX t ...` writes stills; `python3 s1.py` renders.
"""
import os, sys, json, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import seq
import handoffs as H

GE = H.GE
ACT = H.ACT["GE"]
W, HH = ACT[0], ACT[1]
FPS = 24
DATA = "/Users/mosiho/Projects/Moonshid/footage/work/s1/data"
OUT = "/Users/mosiho/Projects/Moonshid/footage/work/s1/out"
END = 15.6                       # 374 frames
NEON = np.float32(H.NEON_RED)
WHITE = np.float32(H.HANDOFF_12["color"])


def F(k):                        # film time of frame k
    return k / FPS


def smooth(x):
    x = min(1.0, max(0.0, float(x)))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return smooth((t - a) / (b - a))


def lerp(a, b, u):
    return a + (b - a) * u


def pchip(xs, ys):
    """Monotone cubic (Fritsch-Carlson) time remap: no speed jumps, flat at plateaus."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs); d = np.diff(ys) / h
    m = np.zeros_like(ys)
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]
    if len(xs) > 2:
        m[0] = 0 if d[0] == 0 else m[0]
        m[-1] = 0 if d[-1] == 0 else m[-1]

    def f(x):
        x = float(x)
        if x <= xs[0]:
            return float(ys[0])
        if x >= xs[-1]:
            return float(ys[-1])
        i = int(np.searchsorted(xs, x) - 1)
        t = (x - xs[i]) / h[i]
        h00, h10 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t
        h01, h11 = -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        return float(h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1])
    return f


def keys(ks, t):
    """[(t, v...)] -> value, smoothstep between keys (seq.kf)."""
    return seq.kf(ks, t)


# ------------------------------------------------------------------------------------------------
# geometry (seq.window maths, no rotation in S1)
def win_geom(aspect, cx, cy, z):
    r = seq.ASPECTS[aspect]["ratio"]; out = seq.ASPECTS[aspect]["out"]
    h = HH / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    s = out[0] / w
    return s, (cx * W - w / 2, cy * HH - h / 2), (w, h)


def eff_cam(aspect, cam):
    cx, cy, z = cam[:3]
    cx, cy = seq.clamp(np.empty((HH, W, 1), np.uint8), aspect, cx, cy, z)
    return cx, cy, z


def to_screen(aspect, cam, fx, fy):
    s, (x1, y1), _ = win_geom(aspect, *eff_cam(aspect, cam))
    return (fx * W - x1) * s, (fy * HH - y1) * s


def to_src(aspect, cam, ox, oy):
    s, (x1, y1), _ = win_geom(aspect, *eff_cam(aspect, cam))
    return (ox / s + x1) / W, (oy / s + y1) / HH


def scale_of(aspect, cam):
    return win_geom(aspect, *eff_cam(aspect, cam))[0]   # output px per act px


SHUTTER = 0.5


def motion_blur(img, aspect, cam0, cam1):
    """Directional camera blur from the screen motion of the window centre's source point (180 deg)."""
    o = np.array(seq.ASPECTS[aspect]["out"], float) / 2
    p = to_src(aspect, cam0, *o)
    q = np.array(to_screen(aspect, cam1, *p))
    d = q - o
    L = float(np.hypot(*d)) * SHUTTER
    if L < 2:
        return img
    k = max(1, int(L / 24))
    h, w = img.shape[:2]
    sm = cv2.resize(img, (w // k, h // k), interpolation=cv2.INTER_AREA) if k > 1 else img
    n = max(3, int(round(L / k)) | 1)
    ker = np.zeros((n, n), np.float32)
    c = n // 2; ang = np.arctan2(d[1], d[0])
    for i in range(n):
        u = i - c
        ker[int(round(c + u * np.sin(ang))), int(round(c + u * np.cos(ang)))] = 1
    ker /= ker.sum()
    sm = cv2.filter2D(sm, -1, ker, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR) if k > 1 else sm


def luma(img):
    return img[..., 0] * .299 + img[..., 1] * .587 + img[..., 2] * .114


def screen(base, light):
    return 255 - (255 - base) * (255 - np.clip(light, 0, 255)) / 255


# ------------------------------------------------------------------------------------------------
# GE fn-layer: own decoded range (frame-grid aligned), time remap, camera, motion blur, optional matte
_LAYERS = []
STILL = False


class GELayer:
    def __init__(self, name, s, f, ts, cam, matte=None, post=None):
        self.name, self.s, self.f, self.ts, self.cam = name, s, f, ts, cam
        self.matte, self.post = matte, post
        self.src = None; self.cache = (None, None)
        self.a0 = np.floor(s[0] * FPS + 1e-6) / FPS          # decode start on the frame grid
        _LAYERS.append(self)

    def free(self):
        self.src = None; self.cache = (None, None)

    def frame(self, st):
        if self.cache[0] == st:
            return self.cache[1]
        if STILL:
            k0 = np.floor((st - 0.0) * FPS + 1e-6) / FPS
            if self.src is None or not (self.src.start - 1e-6 <= st <= self.src.start + (len(self.src.frames) - 1) / FPS + 1e-6):
                self.src = seq.Source(GE, ACT, k0, k0 + 2 / FPS)
        elif self.src is None:
            self.src = seq.Source(GE, ACT, self.a0, self.s[1] + 1 / FPS)
        img = self.src.at(st)
        self.cache = (st, img)
        return img

    def render(self, T, aspect):
        st = self.ts(T)
        img = self.frame(st)
        cam = eff_cam(aspect, self.cam(T, aspect))
        out = seq.window(img, aspect, *cam).astype(np.float32)
        out = motion_blur(out, aspect, cam, eff_cam(aspect, self.cam(T + 1 / FPS, aspect)))
        if self.post:
            out = self.post(T, aspect, out)
        return out

    def __call__(self, t, aspect, size, base):
        T = self.f[0] + t
        for L in _LAYERS:
            if L is not self and L.src is not None and T > L.f[1] + 1e-6:
                L.free()
        out = self.render(T, aspect)
        am = self.matte(T, aspect, base, out) if self.matte else None
        return out, am


def clip(layer, **kw):
    return dict(fn=layer, f=layer.f, **kw)


def fnclip(fn, f, **kw):
    return dict(fn=fn, f=f, **kw)


def load(name):
    p = f"{DATA}/{name}.json"
    return json.load(open(p)) if os.path.exists(p) else None


# ================================================================================================
# TIMING (film seconds; frame-grid values where real source frames must land)
T_H01 = F(2)                     # HANDOFF_01 frames 0, 1
T_RED = F(79); T_RED0, T_RED1 = F(69), F(89)          # STOP red 3.2917 (one real frame held +-0.42 s)
T_AMB = F(223); T_AMB0, T_AMB1 = F(213), F(233)       # STOP amber 9.2917
T_PLT = F(307); T_PLT0, T_PLT1 = F(297), F(317)       # STOP plates 12.7917
T_H12 = F(368)                   # HANDOFF_12: frames 368-373
STOPS = {"red": round(T_RED, 4), "amber": round(T_AMB, 4), "plates": round(T_PLT, 4)}
SRC_STOP = {"red": 48.125, "amber": 96.875, "plates": 164.5}

# ---------------------------------------------------------------- IN: #16, the bar
BAR = H.STREAK_01


def bar_x(aspect, y):
    b = BAR[aspect]; (x0, y0), (x1, y1) = b["top"], b["bottom"]
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


def cam16(T, a):
    return H.HANDOFF_01["cam"][a][0][1:]


def post16(T, a, img):
    """the bar empties into the band (0.22 -> 1.25); everything else of #16 (a faint red-lit figure and door
    line in the 16:9 window) goes first (0.09 -> 0.40), so no second face is ever lit next to B's"""
    m = ((img[..., 0] > 120) & (img[..., 1] < 80)).astype(np.float32)
    m = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)), (0, 0), 4)
    bar = m * (img[..., 0] > 0) * 0 + m
    if a == "169":                           # the door line at x ~583 is not the bar
        bar[:, :1100] = 0
    k = bar * (1 - ramp(T, 0.22, 1.25)) + (1 - bar) * (1 - ramp(T, 0.085, 0.22))
    return img * k[..., None]


L16 = GELayer("16", (78.875, 80.9), (T_H01, 1.70), lambda T: 78.875 + (T - T_H01), cam16, post=post16)

# the band: centre x at the frame's mid height (output px), leaning like the bar, width .35 W
BAND_T = (0.10, 1.80)


def band_x(T, a):
    w = seq.ASPECTS[a]["out"][0]
    xm = bar_x(a, seq.ASPECTS[a]["out"][1] / 2)
    return lerp(xm, -0.30 * w, ramp(T, 0.22, BAND_T[1]))


def band_I(T):
    return ramp(T, BAND_T[0], 0.42) * (1 - ramp(T, 1.45, 2.05))


def band_fields(T, a):
    """(L, P) maps at output size: L = band light 0..1, P = 'the band has passed here' 0..1."""
    w, h = seq.ASPECTS[a]["out"]
    b = BAR[a]; (x0, y0), (x1, y1) = b["top"], b["bottom"]
    lean = (x1 - x0) / (y1 - y0)
    ys = np.arange(0, h, 4, np.float32)[:, None]; xs = np.arange(0, w, 4, np.float32)[None, :]
    xc = band_x(T, a) + (ys - h / 2) * lean
    hw = 0.175 * w
    d = (xs - xc) / hw
    L = np.exp(-2.2 * d * d)
    P = np.clip(0.5 + 0.5 * d, 0, 1); P = P * P * (3 - 2 * P)
    L = cv2.resize(L, (w, h), interpolation=cv2.INTER_LINEAR)
    P = cv2.resize(P, (w, h), interpolation=cv2.INTER_LINEAR)
    return L, P


# ---------------------------------------------------------------- B: #9 red face
TS_B = pchip([0.08, 2.35, T_RED0, T_RED1, 4.35, 6.15], [46.05, 47.80, 48.125, 48.125, 48.30, 49.35])
CAM_B = {"916": [(0.10, .565, .49, 1.06), (2.85, .552, .49, 1.035), (3.75, .552, .49, 1.047), (6.1, .556, .48, 1.10)],
         "169": [(0.10, .500, .50, 1.11), (2.85, .530, .50, 1.15), (3.75, .530, .50, 1.163), (6.1, .535, .50, 1.22)]}
FX_B_BLUR = [(4.50, 0.0), (5.40, 42.0)]


def camB(T, a):
    return keys(CAM_B[a], T)


def postB(T, a, img):
    bl = keys(FX_B_BLUR, T)
    if bl > 0.5:
        img = defocus(img, bl)
    if a == "169":                            # the red key reads (gain only: black stays black)
        img = img * 1.16
    if T < 2.2:                               # lit by the band: the band's red light on her
        L, P = band_fields(T, a)
        I = band_I(T)
        img = img * (1 + 0.55 * I * L)[..., None]
    return img


def matteB(T, a, base, img):
    if T >= 2.0:
        return None
    L, P = band_fields(T, a)
    lit = np.clip((luma(img) - 3.0) / 34.0, 0, 1)
    q = ramp(T, 0.35, 1.75)
    m = lit * np.clip(1.7 * band_I(T) * L + q * P, 0, 1)
    return np.maximum(m, ramp(T, 1.55, 1.98))


def defocus(img, r):
    """Lens-like defocus: highlights bloom into discs (a disc kernel on a 1/k image), not a gaussian smear."""
    k = max(1, int(r / 10))
    h, w = img.shape[:2]
    sm = cv2.resize(img, (w // k, h // k), interpolation=cv2.INTER_AREA) if k > 1 else img
    rr = max(1.0, r / k)
    n = int(2 * np.ceil(rr) + 1)
    yy, xx = np.mgrid[:n, :n] - n // 2
    ker = np.clip(rr + 0.5 - np.hypot(xx, yy), 0, 1).astype(np.float32)
    ker /= ker.sum()
    sm = cv2.filter2D(sm, -1, ker, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR) if k > 1 else sm


LB = GELayer("B#9", (46.05, 49.40), (0.08, 6.15), TS_B, camB, matte=matteB, post=postB)


def band_layer(t, a, size, base):
    T = BAND_T[0] + t
    L, P = band_fields(T, a)
    I = band_I(T)
    light = (L * I)[..., None] * NEON[None, None, :] * 0.42
    core = (L ** 6 * I * ramp(T, 0.10, 0.30) * (1 - ramp(T, 0.30, 0.75)))[..., None] * np.float32((150, 70, 70))   # the bar's hot core peeling off
    return screen(base, light + core), None


# ---------------------------------------------------------------- C: #21 night road (1x, real frames)
C_T0, C_S0 = F(117), 103.5       # film 4.875 <-> source 103.5 (frame 2484)


def ts_C(T):
    return C_S0 + (T - C_T0)


HEAD = load("c21_head")          # [(src_t, x, y, r)] the headlight cluster (largest blob + neighbours)


def head_at(st):
    if not HEAD:
        return (.23, .615, .02)
    a = np.array(HEAD, float)
    i = np.clip(np.searchsorted(a[:, 0], st), 1, len(a) - 1)
    u = np.clip((st - a[i - 1, 0]) / (a[i, 0] - a[i - 1, 0]), 0, 1)
    return tuple(a[i - 1, 1:] * (1 - u) + a[i, 1:] * u)


C_DIVE = (6.75, 7.80)            # the beam opens + push into the headlight
CAM_C = {"916": [(4.875, .535, .45, 1.04), (5.85, .525, .47, 1.0), (6.35, .505, .47, 1.0), (7.00, .615, .47, 1.025)],   # A: her face (she drifts right)
         "169": [(4.875, .505, .50, 1.03), (6.40, .500, .50, 1.0), (6.75, .505, .50, 1.0)]}
ZDIVE = {"916": 2.2, "169": 2.8}


PATH_C = {"916": [(6.75, .545, .47, 1.0), (6.98, .33, .58, 1.20), (7.30, .27, .62, 1.55)],
          "169": [(6.75, .505, .50, 1.0), (7.30, .32, .58, 1.45)]}
# 916 (fix): no pan across the dark. Two windows of the same #21 frame: A on her face, B on the tracked
# headlight (born at source 105.375). The headlight's horizontal beam opens as a band at its own height and
# B fills the frame through it; then B pushes into the light. BEAM916 = (start, full)
BEAM916 = (6.70, 7.06)
SW916 = 6.84                     # the dominant camera (flare, exports) switches A -> B here


def beam_open(T):
    return smooth(ramp(T, *BEAM916))


def camC_A(T):
    return keys(CAM_C["916"], T)


def camC_B(T):
    hx, hy, _ = head_at(ts_C(min(T, C_DIVE[1] + .3)))
    return hx, hy, ZDIVE["916"] ** ramp(T, 6.95, C_DIVE[1])


def camC(T, a):
    if a == "916":
        return camC_A(T) if T < SW916 else camC_B(T)
    if T <= C_DIVE[0]:
        return keys(CAM_C[a], T)
    cx, cy, z = keys(PATH_C[a], T)
    u = ramp(T, 6.98, 7.45)                        # then lock onto the tracked headlight and push
    hx, hy, _ = head_at(ts_C(min(T, C_DIVE[1] + .3)))
    z = z * (ZDIVE[a] / PATH_C[a][-1][3]) ** ramp(T, PATH_C[a][-1][0], C_DIVE[1])
    return lerp(cx, hx, u), lerp(cy, hy, u), z


def beam916(T):
    """(y centre, half height) in output px of the 916 beam band (B's headlight height)."""
    hx, hy, _ = head_at(ts_C(T))
    yc = to_screen("916", camC_B(T), hx, hy)[1]
    return yc, 1300.0 * beam_open(T) ** 1.5


def matte_luma(pr, soft=0.35, floor=0.0):
    """luma matte of the layer's own picture: its highlights first (pr 0 -> 1)."""
    def m(T, a, base, img):
        p = pr(T)
        if p >= 1:
            return None
        L = luma(img)
        L = cv2.resize(cv2.GaussianBlur(cv2.resize(L, (L.shape[1] // 8, L.shape[0] // 8), interpolation=cv2.INTER_AREA),
                                        (0, 0), 3), (L.shape[1], L.shape[0]))
        L = np.clip(L / max(30.0, np.percentile(L, 99.5)), 0, 1)
        return np.clip((p * (1 + soft) - (1 - L)) / soft, 0, 1) * (1 - floor) + floor * p
    return m


PR_C = lambda T: ramp(T, 5.05, 6.00)
LIPS_C = [(103.5, .26, .70), (103.75, .21, .665), (104.0, .22, .56), (104.25, .28, .52), (104.5, .38, .51),
          (104.75, .47, .565), (105.0, .49, .57), (105.25, .57, .60), (105.5, .64, .62)]   # measured (red lips)


def lips_C(st):
    a = np.array(LIPS_C)
    return float(np.interp(st, a[:, 0], a[:, 1])), float(np.interp(st, a[:, 0], a[:, 2]))


def matteC(T, a, base, img):
    m = matte_luma(PR_C, 0.40, 0.0)(T, a, base, img)
    hold = 1 - ramp(T, 5.85, 6.20)            # her face in C is held back until B has gone (no double face)
    if m is None or hold <= 0:
        return m
    h, w = img.shape[:2]
    lx, ly = lips_C(ts_C(T))
    cx, cy = to_screen(a, camC(T, a), lx - .035, ly - .10)
    sc = scale_of(a, camC(T, a))
    e = np.zeros((h // 4, w // 4), np.float32)
    cv2.ellipse(e, (int(cx / 4), int(cy / 4)), (int(.115 * W * sc / 4), int(.40 * HH * sc / 4)), 0, 0, 360, 1.0, -1)
    e = cv2.resize(cv2.GaussianBlur(e, (0, 0), 10), (w, h), interpolation=cv2.INTER_LINEAR)
    return m * (1 - hold * e)
def smooth_arr(x):
    return x * x * (3 - 2 * x)


class C916(GELayer):
    """916: A (her face) and B (the headlight) windows of the same frame, joined by the opening beam."""
    def render(self, T, aspect):
        if aspect != "916" or not (BEAM916[0] <= T < BEAM916[1]):
            return GELayer.render(self, T, aspect)
        img = self.frame(self.ts(T))

        def view(camf):
            c0, c1 = eff_cam(aspect, camf(T)), eff_cam(aspect, camf(T + 1 / FPS))
            return motion_blur(seq.window(img, aspect, *c0).astype(np.float32), aspect, c0, c1)
        w, h = seq.ASPECTS[aspect]["out"]
        yc, hh = beam916(T)
        d = np.abs(np.arange(h, dtype=np.float32) - yc)
        m = smooth_arr(np.clip((hh - d) / 170.0 + 0.5, 0, 1))[:, None, None]
        edge = (np.exp(-((d - hh) / 70.0) ** 2) * 0.16 * (1 - ramp(T, 6.98, BEAM916[1])))[:, None, None]
        out = view(camC_A) * (1 - m) + view(camC_B) * m + edge * np.float32((255, 176, 84))
        out = np.minimum(out, 255)
        return self.post(T, aspect, out) if self.post else out


LC = C916("C#21", (103.5, 106.5), (C_T0, 8.35), ts_C, camC, matte=matteC,
             post=lambda T, a, img: (defocus(img, 30 * (1 - ramp(T, 5.1, 5.95))) if T < 5.95 else img))

# ---------------------------------------------------------------- B>C: catchlights become the city
BC_T = (4.50, 6.25)
BSPEC = load("b9_spec")          # [(x, y, r_px_act, R, G, B, weight)] at source TS_B(4.5)
CBOK = load("c21_bokeh")         # [(x, y, r_px_act, R, G, B, weight)] at source ts_C(BC_LAND)
BC_LAND = 5.80


def disc_field(w, h, discs, k=2):
    """discs: [(x, y, r, (R,G,B), I)] output px -> RGB light (soft discs, faint onion ring), at 1/k size."""
    sw, sh = w // k, h // k
    acc = np.zeros((sh, sw, 3), np.float32)
    for x, y, r, col, I in discs:
        if I <= 0.003 or r <= 0.3:
            continue
        x, y, r = x / k, y / k, max(0.8, r / k)
        x0, x1 = int(max(0, x - r - 3)), int(min(sw, x + r + 4)); y0, y1 = int(max(0, y - r - 3)), int(min(sh, y + r + 4))
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot(xx - x, yy - y)
        edge = max(0.8, 0.10 * r)
        a = np.clip((r - d) / edge + 0.5, 0, 1)
        ring = np.exp(-((d - 0.86 * r) / max(0.6, 0.10 * r)) ** 2)
        a = a * (0.72 + 0.28 * ring)
        acc[y0:y1, x0:x1] += a[..., None] * (np.float32(col) * I)[None, None, :]
    return cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)


def pair_lr(src, dst):
    """pair two point lists by order left -> right (equal counts: the longer is thinned evenly)."""
    n = min(len(src), len(dst))
    def thin(l):
        l = sorted(l, key=lambda q: q[0])
        if len(l) == n:
            return l
        idx = np.round(np.linspace(0, len(l) - 1, n)).astype(int)
        return [l[i] for i in idx]
    return list(zip(thin(src), thin(dst)))


_BC = {}


def bc_plan(a):
    """screen-space pairs for B>C, cached per aspect: B speculars (at the seam's start camera) -> C bokeh."""
    if a in _BC:
        return _BC[a]
    w, h = seq.ASPECTS[a]["out"]
    camb, camc = camB(BC_T[0], a), camC(BC_LAND, a)
    def inside(l, cam, pad=0):
        res = []
        for x, y, r, R, G, B, wt in l:
            ox, oy = to_screen(a, cam, x, y)
            if -pad <= ox <= w + pad and -pad <= oy <= h + pad:
                res.append((ox, oy, r * scale_of(a, cam), (R, G, B), wt))
        return res
    s = sorted(inside(BSPEC or [], camb), key=lambda q: -q[4])[:9]
    d = sorted(inside(CBOK or [], camc, 40), key=lambda q: -q[4])[:9]
    _BC[a] = pair_lr(s, d) if s and d else []
    return _BC[a]


def bc_discs(T, a):
    res = []
    grow = ramp(T, 4.50, 5.30); move = ramp(T, 5.20, BC_LAND); fade = 1 - ramp(T, 5.85, 6.25)
    I = ramp(T, 4.50, 4.72) * fade
    for (sx, sy, sr, scol, _), (dx, dy, dr, dcol, _) in bc_plan(a):
        r0 = max(2.5, sr); r1 = max(14.0, 0.75 * dr + 10)
        r = lerp(lerp(r0, r1, grow), max(4.0, dr), move)
        col = np.float32(scol) * (1 - move) + np.float32(dcol) * move
        col = col * 255.0 / max(60.0, float(col.max()))
        # energy: a small speck is hot, a grown disc is dimmer (bokeh), the landed disc matches the bulb
        e = lerp(1.0, 0.55, grow) * lerp(1.0, 1.0, move)
        res.append((lerp(sx, dx, move), lerp(sy, dy, move), r, col, I * e))
    return res


def bc_layer(t, a, size, base):
    T = BC_T[0] + t
    light = disc_field(size[0], size[1], bc_discs(T, a))
    return screen(base, light), None


# ---------------------------------------------------------------- D: #19 amber profile
TS_D = pchip([7.55, T_AMB0, T_AMB1, 10.30, 11.05], [95.96, 96.875, 96.875, 97.02, 97.12])
CAM_D = {"916": [(7.55, .290, .45, 1.30), (8.85, .286, .537, 1.08), (9.75, .286, .537, 1.093), (11.0, .282, .52, 1.14)],
         "169": [(7.55, .330, .42, 1.40), (8.85, .4155, .50, 1.0), (9.75, .4155, .50, 1.012), (11.0, .41, .49, 1.08)]}
EYE_D = (0.262, 0.392)           # lashes / rim at the eye line (source fractions, at the stop frame)
EDGE_D = [(95.95, .316), (96.03, .313), (96.12, .29), (96.20, .255), (96.28, .233), (96.37, .229), (96.45, .249),
          (96.53, .264), (96.62, .247), (96.70, .243), (96.78, .249), (96.87, .257)]   # measured wall/profile edge


def eye_D(T):
    """the rim point at her eye line, following the measured profile edge of the source frame"""
    a = np.array(EDGE_D)
    return float(np.interp(TS_D(T), a[:, 0], a[:, 1])) + .005, EYE_D[1] - .04


def camD(T, a):
    return keys(CAM_D[a], T)


PR_D = lambda T: ramp(T, 7.62, 8.30)
FX_D_BLUR = [(9.95, 0.0), (10.65, 34.0)]


def postD(T, a, img):
    bl = keys(FX_D_BLUR, T)
    return defocus(img, bl) if bl > 0.5 else img


LD = GELayer("D#19", (95.96, 97.13), (7.55, 11.05), TS_D, camD, matte=matte_luma(PR_D, 0.40, 0.0), post=postD)

# ---------------------------------------------------------------- C>D: the flare
FL_T = (6.55, 8.55)


def flare_layer(t, a, size, base):
    T = FL_T[0] + t
    w, h = size
    hx, hy, hr = head_at(ts_C(min(T, 8.3)))
    cc = camC(min(T, 8.3), a)
    px, py = to_screen(a, cc, hx, hy)
    if a == "916":                    # the light rides from beyond A's left edge onto B's headlight as the beam opens
        ax, ay = to_screen(a, camC_A(T), hx, hy); bx, by = to_screen(a, camC_B(min(T, 8.3)), hx, hy)
        v = smooth(ramp(T, BEAM916[0], 6.92))
        px, py = lerp(ax, bx, v), lerp(ay, by, v)
        cc = camC_B(min(T, 8.3))
    ex, ey = to_screen(a, camD(T, a), *eye_D(T))
    land = ramp(T, 7.70, 8.20)
    x, y = lerp(px, ex, land), lerp(py, ey, land)
    I = ramp(T, FL_T[0] if a == "169" else 6.58, 7.25 if a == "169" else 6.92) * (1 - ramp(T, 8.00, 8.40))
    z = cc[2]
    k = 4
    sw, sh = w // k, h // k
    yy, xx = np.mgrid[:sh, :sw].astype(np.float32)
    dx, dy = (xx - x / k), (yy - y / k)
    R = (0.06 + 0.10 * ramp(T, 6.6, 7.6)) * w / k * (1 - 0.5 * land)
    halo = np.exp(-(dx * dx + dy * dy) / (2 * R * R)) * 0.55 + np.exp(-(dx * dx + dy * dy) / (2 * (R * 3.0) ** 2)) * 0.12
    th = max(1.0, (5.0 + 6.0 * ramp(T, 6.8, 7.6)) / k * (1 - 0.4 * land))
    Ls = w / k * (0.16 + 0.20 * ramp(T, 6.7, 7.5)) * (1 - 0.85 * land)
    if a == "916":                    # the beam reaches into frame ahead of the turning camera
        Ls *= 1 + 2.0 * (1 - ramp(T, 6.95, 7.35))
    streak = (np.exp(-(dy * dy) / (2 * th * th)) + 0.30 * np.exp(-(dy * dy) / (2 * (4 * th) ** 2))) * np.exp(-np.abs(dx) / Ls)
    amber = np.float32((255, 168, 70)); hot = np.float32((255, 236, 200))
    light = (halo[..., None] * (amber * 0.75 + hot * 0.25) * (1 - land * 0.6) + streak[..., None] * (amber * 0.8 + hot * 0.2) * 1.15)
    # veiling glare: the headlight floods the lens before the camera reaches it (no dark pan)
    Rv = 0.55 * w / k
    vx, vy = dx - (min(max(px, 0.05 * w), 0.95 * w) - x) / k, dy        # glare enters from the light's side
    veil = np.exp(-(vx * vx + vy * vy) / (2 * Rv * Rv)) * (0.14 if a == "916" else 0.12) \
        * ramp(T, 6.62, 6.86) * (1 - ramp(T, 7.15, 7.55))
    light = light * I + veil[..., None] * amber
    light = cv2.resize(light, (w, h), interpolation=cv2.INTER_LINEAR)
    return screen(base, light), None


# ---------------------------------------------------------------- E: #32 plates and her face
TS_E = pchip([10.20, 11.60, T_PLT0, T_PLT1, 15.40], [162.425, 163.825, 164.5, 164.5, 165.10])
SAUCER = load("e32_saucer")      # {"x", "y", "r"} central saucer at source 164.5 (r in act px)
EYE_E = load("e32_eye")          # {"x", "y"} her catchlight (left eye in the image) at 164.5
CAM_E = {"916": [(10.20, .262, .50, 1.04), (11.02, .262, .50, 1.0), (11.92, .772, .50, 1.0), (13.25, .772, .50, 1.0)],
         "169": [(10.20, .515, .50, 1.04), (11.0, .520, .50, 1.0), (13.25, .520, .50, 1.0)]}
OUT_T = (13.25, 15.30)
ZOUT = {"916": 2.2, "169": 3.6}


def plate_shift(st):
    """phase-correlation translation of the plate wall at source st relative to 164.5 (fractions)."""
    tr = load_cache("e32_track")
    if not tr:
        return 0.0, 0.0
    a = np.array(tr, float)
    return float(np.interp(st, a[:, 0], a[:, 1])), float(np.interp(st, a[:, 0], a[:, 2]))


_CACHE = {}


def load_cache(name):
    if name not in _CACHE:
        _CACHE[name] = load(name)
    return _CACHE[name]


def out_target(a, st):
    if a == "169":
        s = SAUCER or {"x": .171, "y": .543}
        dx, dy = plate_shift(st)
        return s["x"] + dx, s["y"] + dy
    e = EYE_E or {"x": .673, "y": .288}
    if "track" in e:                         # the catchlight, measured on every source frame
        t = np.array(e["track"]); st = min(max(st, 164.33), 164.96)     # reliable span (top-hat > 150)
        return float(np.interp(st, t[:, 0], t[:, 1])), float(np.interp(st, t[:, 0], t[:, 2]))
    dx, dy = plate_shift(st)
    return e["x"] + dx, e["y"] + dy


# 916 (round 2): three windows on the same #32 frame, joined by circles. P the plates (D>E lands here);
# IR1 the central saucer's glaze opens as a disc onto F, her face (lit eye at ~.38 W, .31 H); IR2 her catchlight
# opens as a disc that is registered onto the saucer's rim in P2, which then pushes into the glaze.
CAM_P916 = [(10.20, .262, .50, 1.04), (11.02, .262, .50, 1.0), (12.0, .256, .50, 1.03)]
CAM_F916 = [(11.20, .712, .47, 1.12), (T_PLT0, .704, .4717, 1.06), (T_PLT1, .704, .4717, 1.072), (14.2, .700, .47, 1.10)]
IR1 = (11.20, 11.98)
IR2 = (13.30, 14.20)
ZP2 = (1.30, 3.4)
F_LIFT = 0.58                    # F's tone: gamma on the red key (black stays ~black, no clipping; mean >= 45)


def saucer_src(st):
    s = SAUCER or {"x": .175, "y": .548, "r": 350}
    dx, dy = plate_shift(st)
    return s["x"] + dx, s["y"] + dy, s["r"]


def eye_src(st):
    e = EYE_E or {"x": .674, "y": .289}
    if "track" in e:
        t = np.array(e["track"]); st = min(max(st, 164.33), 164.96)
        return float(np.interp(st, t[:, 0], t[:, 1])), float(np.interp(st, t[:, 0], t[:, 2]))
    dx, dy = plate_shift(st)
    return e["x"] + dx, e["y"] + dy


def camP(T):
    return keys(CAM_P916, T)


def camF(T):
    return keys(CAM_F916, T)


def camP2(T):
    sx, sy, _ = saucer_src(TS_E(T))
    return sx, sy, ZP2[0] * (ZP2[1] / ZP2[0]) ** ramp(T, 13.95, 15.30)


def iris916(T):
    """(k, x, y, r, rim) of the 916 circle: k 1 = P->F (from the saucer's glaze), 2 = F->P2 (her catchlight
    onto the saucer's rim); rim = (x, y, r) of the registered saucer rim when it is the ring of light."""
    a = "916"; diag = float(np.hypot(*seq.ASPECTS[a]["out"])) * 0.56
    if IR1[0] <= T < IR1[1]:
        u = (T - IR1[0]) / (IR1[1] - IR1[0])
        cam = eff_cam(a, camP(T)); sx, sy, sr = saucer_src(TS_E(T))
        x, y = to_screen(a, cam, sx, sy); rs = sr * scale_of(a, cam)
        r = pchip([0, .38, .52, 1], [2, rs * .97, rs * 1.08, diag * 1.05])(u)
        return 1, x, y, r, (x, y, rs)
    if IR2[0] <= T < IR2[1]:
        u = (T - IR2[0]) / (IR2[1] - IR2[0])
        cf = eff_cam(a, camF(T)); ex, ey = to_screen(a, cf, *eye_src(TS_E(T)))
        cp = eff_cam(a, camP2(T)); sx, sy, sr = saucer_src(TS_E(T))
        px, py = to_screen(a, cp, sx, sy); rs = sr * scale_of(a, cp)
        v = smooth(min(1.0, u / .42))
        r = pchip([0, .42, .58, 1], [3, rs * .98, rs * 1.08, diag * 1.1])(u)
        return 2, lerp(ex, px, v), lerp(ey, py, v), r, (px, py, rs)
    return None


def camE(T, a):
    if a == "916":                   # the dominant view (exports, D>E landing)
        if T < IR1[0] + .45 * (IR1[1] - IR1[0]):
            return camP(T)
        if T < IR2[0] + .42 * (IR2[1] - IR2[0]):
            return camF(T)
        return camP2(T)
    cx, cy, z = keys(CAM_E[a], T)
    u = ramp(T, *OUT_T)
    if u > 0:
        tx, ty = out_target(a, TS_E(T))
        u2 = smooth(min(1, u * 1.25)) * (1.0 if a == "169" else 0.55)   # 916: keep her face in the window
        cx, cy = lerp(cx, tx, u2), lerp(cy, ty, u2)
        z = z * (ZOUT[a] / z) ** u
    return cx, cy, z


FX_E = dict(gain=[(13.9 - 10.2, 1.0), (15.33 - 10.2, 2.6)], glow=[(13.6 - 10.2, 0.0), (15.33 - 10.2, 0.9)],
            tint=[(14.0 - 10.2, 1, 1, 1), (15.33 - 10.2, .93, 1.0, 1.12)])

DSEED = load("d19_seeds")        # [(x, y, R, G, B, w)] amber light maxima at source TS_D(10.0)
PLATES = load("e32_plates")      # [(x, y, r_act)] at source 164.5
DE_T = (9.90, 11.25)
DE_LAND = 10.95


_DE = {}


def plates_at(st):
    dx, dy = plate_shift(st)
    return [(x + dx, y + dy, r) for x, y, r in (PLATES or [])]


def de_plan(a):
    if a in _DE:
        return _DE[a]
    w, h = seq.ASPECTS[a]["out"]
    camd, came = camD(DE_T[0], a), camE(DE_LAND, a)
    st = TS_E(DE_LAND)
    dst = []
    for x, y, r in plates_at(st):
        ox, oy = to_screen(a, came, x, y)
        rr = r * scale_of(a, came)
        if -0.4 * rr <= ox <= w + 0.4 * rr and -0.4 * rr <= oy <= h + 0.4 * rr:
            dst.append((ox, oy, rr, (255, 226, 180), 1.0))
    src = []
    for x, y, R, G, B, wt in (DSEED or []):
        ox, oy = to_screen(a, camd, x, y)
        if 0 <= ox <= w and 0 <= oy <= h:
            src.append((ox, oy, 4.0, (R, G, B), wt))
    # farthest-point sampling of the seeds down to the number of plates
    if src and dst:
        pick = [max(src, key=lambda q: q[4])]
        while len(pick) < min(len(dst), len(src)):
            pick.append(max(src, key=lambda q: min(np.hypot(q[0] - p[0], q[1] - p[1]) for p in pick)))
        _DE[a] = pair_lr(pick, dst)
    else:
        _DE[a] = []
    return _DE[a]


def de_discs(T, a):
    res = []
    grow = ramp(T, DE_T[0], 10.55); move = ramp(T, 10.35, DE_LAND); fade = 1 - ramp(T, 10.95, DE_T[1])
    I = ramp(T, DE_T[0], 10.15) * fade
    for (sx, sy, sr, scol, _), (dx, dy, dr, dcol, _) in de_plan(a):
        r = lerp(lerp(sr, 40.0, grow), dr, move)
        col = np.float32(scol) * (1 - move) + np.float32(dcol) * move
        res.append((lerp(sx, dx, move), lerp(sy, dy, move), r, col, I * lerp(0.75, 0.42, move)))
    return res


def de_layer(t, a, size, base):
    T = DE_T[0] + t
    return screen(base, disc_field(size[0], size[1], de_discs(T, a), k=4)), None


FACE_E = (0.80, 0.55)            # her face centre in #32 (source fractions at 164.5)


def matteE(T, a, base, img):
    if T >= 11.35:
        return None
    w, h = seq.ASPECTS[a]["out"]
    m = np.zeros((h // 4, w // 4), np.float32)
    grow = ramp(T, 10.40, 11.05)
    for x, y, r, col, I in de_discs(T, a):
        cv2.circle(m, (int(x / 4), int(y / 4)), max(1, int(r / 4 * (0.6 + 0.4 * grow))), 1.0, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 6)
    m = np.clip(m * ramp(T, 10.30, 10.90) + ramp(T, 10.80, 11.20), 0, 1)
    hold = 1 - ramp(T, 11.00, 11.35)          # her face comes only after D's face has gone (never two faces)
    if hold > 0:
        dx, dy = plate_shift(TS_E(T)); cam = camE(T, a); sc = scale_of(a, cam)
        fx, fy = to_screen(a, cam, FACE_E[0] + dx, FACE_E[1] + dy)
        e = np.zeros_like(m)
        cv2.ellipse(e, (int(fx / 4), int(fy / 4)), (int(.20 * W * sc / 4), int(.55 * HH * sc / 4)), 0, 0, 360, 1.0, -1)
        m = m * (1 - hold * cv2.GaussianBlur(e, (0, 0), 12))
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)


def postE(T, a, img):
    if T < 11.1:
        img = defocus(img, 18 * (1 - ramp(T, 10.45, 11.10)))
    return img


class E916(GELayer):
    """916: P / F / P2 windows of the same source frame, composited through iris916's disc."""
    def render(self, T, aspect):
        if aspect != "916":
            return GELayer.render(self, T, aspect)
        img = self.frame(self.ts(T))

        def view(camf, lift=False):
            c0, c1 = eff_cam(aspect, camf(T)), eff_cam(aspect, camf(T + 1 / FPS))
            o = motion_blur(seq.window(img, aspect, *c0).astype(np.float32), aspect, c0, c1)
            return 255 * np.clip(o / 255, 0, 1) ** F_LIFT if lift else o
        ir = iris916(T)
        if ir is None:
            out = view(camP) if T < IR1[0] else view(camF, True) if T < IR2[0] else view(camP2)
        else:
            k, x, y, r, _ = ir
            w, h = seq.ASPECTS[aspect]["out"]
            yy, xx = np.mgrid[:h // 4, :w // 4].astype(np.float32)
            m = np.clip((r / 4 - np.hypot(xx - x / 4, yy - y / 4)) / 3.0 + 0.5, 0, 1)
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
            a_, b_ = (view(camP), view(camF, True)) if k == 1 else (view(camF, True), view(camP2))
            out = a_ * (1 - m) + b_ * m
        return self.post(T, aspect, out) if self.post else out


LE = E916("E#32", (162.42, 165.12), (10.20, 15.40), TS_E, camE, matte=matteE, post=postE)


def rim916(T):
    """(x, y, r, I) of the 916 ring of light: the iris edge, locked onto the saucer's rim once they meet,
    then the rim pushes past the frame with P2."""
    ir = iris916(T)
    if ir is not None:
        k, x, y, r, (sx, sy, rs) = ir
        if k == 1:
            u = (T - IR1[0]) / (IR1[1] - IR1[0])
            return (x, y, r, ramp(u, 0, .2) * (1 - ramp(u, .55, .95)))
        u = (T - IR2[0]) / (IR2[1] - IR2[0])
        return (x, y, r, ramp(u, 0, .25)) if u < .42 else (sx, sy, rs, 1.0)
    if T >= IR2[1]:
        cp = eff_cam("916", camP2(T)); sx, sy, sr = saucer_src(TS_E(T))
        x, y = to_screen("916", cp, sx, sy)
        return (x, y, sr * scale_of("916", cp), 1.0)
    return None


def ring916(T, w, h, k, xx, yy):
    rm = rim916(T)
    if rm is None:
        return np.zeros((h // k, w // k, 3), np.float32)
    x, y, r, I = rm
    d = np.hypot(xx - x / k, yy - y / k); r = r / k
    ring = np.exp(-((d - r) / max(2.0, 0.06 * r)) ** 2) * 0.85
    glaze = np.clip(1 - d / max(r, 1), 0, 1) ** 0.6 * 0.35 * ramp(T, 14.2, 15.2)
    return (ring * I + glaze)[..., None] * np.float32((255, 240, 222))


def out_layer(t, a, size, base):
    """the registered circle of light: 169 the saucer's rim ring growing past the frame; 916 the iris edge
    locked onto the saucer's rim (rim916), pushed past the frame."""
    T = OUT_T[0] + t
    w, h = size
    k = 4
    yy, xx = np.mgrid[:h // k, :w // k].astype(np.float32)
    if a == "169":
        cam = camE(T, a)
        x, y = to_screen(a, cam, *out_target(a, TS_E(T)))
        u = ramp(T, 13.35, 15.25)
        d = np.hypot(xx - x / k, yy - y / k)
        r = (SAUCER or {"r": 355})["r"] * scale_of(a, cam) / k
        ring = np.exp(-((d - r) / max(2.0, 0.07 * r)) ** 2) * 0.9 + np.clip(1 - d / r, 0, 1) ** 0.6 * 0.35 * u
        light = ring[..., None] * np.float32((255, 240, 222)) * ramp(T, 13.35, 14.0)
    else:
        light = ring916(T, w, h, k, xx, yy)
    light = cv2.resize(light, (w, h), interpolation=cv2.INTER_LINEAR)
    return screen(base, light), None


def iris1_layer(t, a, size, base):
    """916 IR1: the ring of light on the disc that opens from the saucer's glaze onto her face."""
    if a != "916":
        return base, None
    w, h = size
    yy, xx = np.mgrid[:h // 4, :w // 4].astype(np.float32)
    light = cv2.resize(ring916(IR1[0] + t, w, h, 4, xx, yy), (w, h), interpolation=cv2.INTER_LINEAR)
    return screen(base, light), None


# ================================================================================================
S1 = [
    H.clip(H.HANDOFF_01, 0.0, T_H01),
    clip(L16),
    clip(LB, fx=dict(alpha=[(5.45 - 0.08, 1.0), (5.90 - 0.08, 0.0)])),
    fnclip(band_layer, (BAND_T[0], 2.10)),
    clip(LC, fx=dict(alpha=[(7.80 - C_T0, 1.0), (8.10 - C_T0, 0.0)])),
    fnclip(bc_layer, BC_T),
    clip(LD, fx=dict(alpha=[(10.75 - 7.55, 1.0), (11.00 - 7.55, 0.0)])),
    fnclip(flare_layer, FL_T),
    clip(LE, fx=FX_E),
    fnclip(de_layer, DE_T),
    fnclip(out_layer, (OUT_T[0], 15.34)),
    fnclip(iris1_layer, IR1),
    dict(color=tuple(float(x) for x in WHITE), f=(14.95, T_H12), fx=dict(alpha=[(0, 0.0), (T_H12 - 14.95, 0.97)])),
    H.clip(H.HANDOFF_12, T_H12, END),
]



# ================================================================================================
# EXPORTS for the site (output px, sequence seconds)
# text rooms measured on the stop frames (p90 luma under each box, both aspects: see report)
TEXT_ROOM = {
    # 916: the dark band under her chin and jaw; 169: the dark left half (her hair and the night), face right
    "red": {"916": (40, 1560, 1000, 330), "169": (90, 160, 860, 760)},
    # 916: the shadowed brow and hair above her eye (p90 luma 5-15); 169: the dark right third beyond her cheek
    "amber": {"916": (430, 40, 620, 420), "169": (1330, 170, 540, 740)},
    # 916: tight portrait: the dark band of hair/brow above her eyes; 169: the dark hair column between the
    # plates and her face, plus the ring on the central saucer (RINGS)
    "plates": {"916": {"box": (70, 30, 940, 250)}, "169": {"box": (880, 80, 260, 920)}},
}
_STOP_LAYER = {"red": LB, "amber": LD, "plates": LE}


def _layer_blur(stop, T):
    if stop == "red":
        return keys(FX_B_BLUR, T)
    if stop == "amber":
        return keys(FX_D_BLUR, T)
    return 18 * (1 - ramp(T, 10.45, 11.10)) if T < 11.1 else 0.0


def _room_centre(v):
    b = v["box"] if isinstance(v, dict) else v
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def _frames_around(t0, span=1.2):
    return [k / FPS for k in range(int(round((t0 - span) * FPS)), int(round((t0 + span) * FPS)) + 1)]


def _tracks():
    """TRACKS {stop: {aspect: [(t, x, y, s, blur, rot)]}}: the room centre pinned to the scenery (the stop
    layer's camera; E also follows the source camera's own pan, measured on the plates)."""
    tr = {}
    for stop, t0 in STOPS.items():
        L = _STOP_LAYER[stop]; tr[stop] = {}
        for a in ("916", "169"):
            cam0 = L.cam(t0, a)
            px, py = to_src(a, cam0, *_room_centre(TEXT_ROOM[stop][a]))
            sh0 = plate_shift(TS_E(t0)) if stop == "plates" else (0, 0)
            z0 = eff_cam(a, cam0)[2]; rows = []
            for T in _frames_around(t0):
                if not (L.f[0] <= T < L.f[1]):
                    continue
                if stop == "plates" and a == "916" and not (IR1[1] <= T < IR2[0]):
                    continue                      # 916: the face window F only (the irises change view)
                sh = plate_shift(TS_E(T)) if stop == "plates" else (0, 0)
                cam = L.cam(T, a)
                x, y = to_screen(a, cam, px + sh[0] - sh0[0], py + sh[1] - sh0[1])
                rows.append((round(T, 4), round(x, 1), round(y, 1), round(eff_cam(a, cam)[2] / z0, 4),
                             round(float(_layer_blur(stop, T)), 2), 0.0))
            tr[stop][a] = rows
    return tr


def _rings():
    """RINGS {plates: {169: [(t, cx, cy, r_disc, r_outer)]}}: the central saucer's measured circle on screen."""
    rows = []
    s = SAUCER or {"x": .175, "y": .548, "r": 350}
    trk = np.array(load_cache("e32_track") or [[0, 0, 0, 1]], float)
    for T in _frames_around(T_PLT):
        st = TS_E(T); dx, dy = plate_shift(st)
        rr = float(np.interp(st, trk[:, 0], trk[:, 3])) if len(trk) > 1 else 1.0
        cam = camE(T, "169")
        x, y = to_screen("169", cam, s["x"] + dx, s["y"] + dy)
        r = s["r"] * rr * scale_of("169", cam)
        rows.append((round(T, 4), round(x, 1), round(y, 1), round(r, 1), round(r * 1.12, 1)))
    # 916: the saucer is not in the face window at the stop; its ring is the OUT: the iris edge from her
    # catchlight, locked onto the saucer's rim at ~13.68, then pushed past the frame (r_outer = r * 1.12)
    r916 = []
    for k in range(int(np.ceil(IR2[0] * FPS)), int(15.30 * FPS) + 1):
        rm = rim916(k / FPS)
        if rm:
            r916.append((round(k / FPS, 4), round(rm[0], 1), round(rm[1], 1), round(rm[2], 1), round(rm[2] * 1.12, 1)))
    return {"plates": {"169": rows, "916": r916}}


def _light():
    """LIGHT {stop: {aspect: [[t, x, y, r, g, b, k]]}}: the dominant light near the room, every frame +-1.2 s;
    'lightband': the IN band (x at mid height, k = intensity)."""
    out = {}
    tube = (0.827, 0.411)                                   # B's red neon tube (measured)
    for stop, t0 in STOPS.items():
        out[stop] = {}
        for a in ("916", "169"):
            rows = []
            for T in _frames_around(t0):
                if stop == "red":
                    x, y = to_screen(a, camB(T, a), *tube); col, k = tuple(H.NEON_RED), 1.0
                elif stop == "amber":
                    x, y = to_screen(a, camD(T, a), *eye_D(T)); col, k = (255, 160, 60), 1.0
                elif a == "916":
                    if T < IR2[0]:
                        x, y = to_screen(a, camF(T), *eye_src(TS_E(T))); col, k = (255, 110, 50), 1.0
                    else:
                        rm = rim916(T) or (540, 960, 0, 1)
                        x, y = rm[0], rm[1]; col, k = (242, 181, 104), 1.0 + 1.5 * ramp(T, OUT_T[0], OUT_T[1])
                else:
                    tx, ty = out_target(a, TS_E(T))
                    x, y = to_screen(a, camE(T, a), tx, ty)
                    col = (242, 181, 104) if a == "169" else (255, 110, 50)
                    k = 1.0 + 1.5 * ramp(T, OUT_T[0], OUT_T[1])
                rows.append([round(T, 4), round(x, 1), round(y, 1), *[int(c) for c in col], round(k, 3)])
            out[stop][a] = rows
    out["lightband"] = {}
    for a in ("916", "169"):
        h = seq.ASPECTS[a]["out"][1]
        out["lightband"][a] = [[round(k / FPS, 4), round(band_x(k / FPS, a), 1), round(h / 2, 1), *[int(c) for c in H.NEON_RED],
                                round(band_I(k / FPS), 3)] for k in range(int(BAND_T[0] * FPS), int(2.05 * FPS) + 1)]
    return out


def _seam_marks():
    """SEAM_MARKS {seam: {"t": (t0, t1), "mode": ..., aspect: [[t, x, y, s, rot, blur]]}}: the motion a mark rides."""
    def rows(t0, t1, fn):
        return [[round(k / FPS, 4)] + [round(float(v), 2) for v in fn(k / FPS)] for k in
                range(int(np.ceil(t0 * FPS)), int(t1 * FPS) + 1)]
    marks = {}
    lean = {a: float(np.degrees(np.arctan2(BAR[a]["bottom"][0] - BAR[a]["top"][0], BAR[a]["bottom"][1] - BAR[a]["top"][1])))
            for a in ("916", "169")}
    marks["in"] = {"t": (0.25, 1.75), "mode": "wipe", "word": "NIGHT"}
    marks["bc"] = {"t": (4.6, 6.1), "mode": "burn", "word": "VOICE"}
    marks["cd"] = {"t": (6.8, 8.2), "mode": "smear", "word": "LIGHT"}
    marks["de"] = {"t": (10.0, 11.1), "mode": "wipe", "word": "LAMPS"}
    marks["out"] = {"t": (13.4, 15.2), "mode": "burn", "word": "SKY"}
    for a in ("916", "169"):
        h = seq.ASPECTS[a]["out"][1]
        marks["in"][a] = rows(0.25, 1.75, lambda T: (band_x(T, a), h / 2, 1.0, lean[a], 0.0))
        def bc(T):
            d = bc_discs(T, a) or [(0, 0, 1, 0, 0)]
            return (np.mean([q[0] for q in d]), np.mean([q[1] for q in d]), np.mean([q[2] for q in d]) / 20.0, 0.0,
                    keys(FX_B_BLUR, T))
        marks["bc"][a] = rows(4.6, 6.1, bc)
        def cd(T):
            hx, hy, _ = head_at(ts_C(min(T, 8.3))); cc = camC(min(T, 8.3), a)
            px, py = to_screen(a, cc, hx, hy); ex, ey = to_screen(a, camD(T, a), *eye_D(T))
            u = ramp(T, 7.70, 8.20)
            return (lerp(px, ex, u), lerp(py, ey, u), cc[2], 0.0, 0.0)
        marks["cd"][a] = rows(6.8, 8.2, cd)
        def de(T):
            d = de_discs(T, a) or [(0, 0, 1, 0, 0)]
            return (np.mean([q[0] for q in d]), np.mean([q[1] for q in d]), np.mean([q[2] for q in d]) / 40.0, 0.0,
                    keys(FX_D_BLUR, T))
        marks["de"][a] = rows(10.0, 11.1, de)
        def oo(T):
            if a == "916":
                rm = rim916(T) or (540, 960, 300, 1)
                return (rm[0], rm[1], rm[2] / 300.0, 0.0, 0.0)
            cam = camE(T, a); x, y = to_screen(a, cam, *out_target(a, TS_E(T)))
            return (x, y, cam[2], 0.0, 0.0)
        marks["out"][a] = rows(13.4, 15.2, oo)
    return marks


_plain = lambda d: json.loads(json.dumps(d, default=float))
TRACKS = _plain(_tracks())
RINGS = _plain(_rings())
LIGHT = _plain(_light())
SEAM_MARKS = _plain(_seam_marks())

# ================================================================================================
# PREP: measurements on the source (half resolution unless stated), written to footage/work/s1/data
def _dec(t0, t1, scale=2):
    w, h = W // scale, HH // scale
    a0 = np.floor(t0 * FPS + 1e-6) / FPS
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a0:.3f}", "-i", GE, "-t", f"{t1 - a0:.3f}", "-vf",
                          f"crop={W}:{HH}:0:{ACT[2]}" + (f",scale={w}:{h}" if scale > 1 else ""),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    return a0, fr


def _blobs(img, mask, minA, maxA, circ=0.0):
    n, lab, st, cen = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    h, w = mask.shape
    out = []
    for k in range(1, n):
        A = st[k, 4]
        if not (minA <= A <= maxA):
            continue
        if circ:
            cnts, _ = cv2.findContours((lab == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            P = cv2.arcLength(cnts[0], True)
            if P <= 0 or 4 * np.pi * A / (P * P) < circ:
                continue
        col = img[lab == k].mean(axis=0)
        out.append([cen[k][0] / w, cen[k][1] / h, float(np.sqrt(A / np.pi)), *[float(c) for c in col],
                    float(A * luma(col[None, None, :].astype(np.float32))[0, 0])])
    return out


def prep():
    os.makedirs(DATA, exist_ok=True)
    def save(name, v):
        json.dump(v, open(f"{DATA}/{name}.json", "w"), indent=0, default=float)
        print(name, (len(v) if isinstance(v, list) else v))
    # B speculars: under the red key light the glints are the WHITE pixels (G+B high): top 0.3 %, plus the
    # red neon tube (the scene's light) as one more source
    st = TS_B(BC_T[0]); a0, fr = _dec(st, st + 0.05, 1); f = fr[int(round((st - a0) * FPS))].astype(np.float32)
    # (the picture is pure red: a glint is a local peak of R over its surroundings -> white top-hat)
    R = cv2.GaussianBlur(f[..., 0], (0, 0), 1.5)
    wh = (R - cv2.morphologyEx(R, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))) * (R > 120)
    wh[:, :int(.42 * W)] = 0; wh[:, int(.70 * W):] = 0          # her face only (the tube is added below)
    thr = np.percentile(wh[:, int(.42 * W):int(.70 * W)], 99.7)
    m = cv2.dilate((wh >= thr).astype(np.uint8), np.ones((7, 7), np.uint8))
    sp = sorted(_blobs(f, m, 6, 40000), key=lambda q: -q[6])[:12]
    tube = (f[..., 0] > 150) & (f[..., 1] < 70); tube[:, :int(.7 * W)] = 0
    sp += [q for q in _blobs(f, cv2.dilate(tube.astype(np.uint8), np.ones((9, 9), np.uint8)), 400, 10 ** 6)][:1]
    print("B spec thr", round(float(thr), 1), "src", round(st, 3)); save("b9_spec", sp)
    # C bokeh at the landing (half res), round bright blobs
    st = ts_C(BC_LAND); a0, fr = _dec(st, st + 0.05); f = fr[int(round((st - a0) * FPS))].astype(np.float32)
    L = cv2.GaussianBlur(luma(f), (0, 0), 1.5)
    bk = _blobs(f, L > 150, 12, 9000, circ=0.55)
    for q in bk:
        q[2] *= 2.0 * 1.15                                    # half res -> act px; threshold edge -> disc edge
    save("c21_bokeh", sorted(bk, key=lambda q: -q[6])[:14])
    # C headlight cluster track
    a0, fr = _dec(105.2, 106.6); tr = []
    for i, f in enumerate(fr):
        f = f.astype(np.float32); L = cv2.GaussianBlur(luma(f), (0, 0), 2)
        L[:int(.42 * L.shape[0])] = 0; L[int(.78 * L.shape[0]):] = 0; L[:, int(.45 * L.shape[1]):] = 0
        bl = _blobs(f, L > 235, 30, 10 ** 6)
        if not bl:
            continue
        big = max(bl, key=lambda q: q[2])
        grp = [q for q in bl if abs(q[0] - big[0]) < .12 and abs(q[1] - big[1]) < .08]
        wsum = sum(q[2] ** 2 for q in grp)
        x = sum(q[0] * q[2] ** 2 for q in grp) / wsum; y = sum(q[1] * q[2] ** 2 for q in grp) / wsum
        tr.append([round(a0 + i / FPS, 4), round(x, 4), round(y, 4), round(np.sqrt(wsum) * 2 / W, 4)])
    # temporal smoothing (the cluster's centroid jumps when a lamp joins): 5-frame moving average
    a = np.array(tr); k = 5
    for j in (1, 2):
        a[:, j] = np.convolve(np.pad(a[:, j], k // 2, mode="edge"), np.ones(k) / k, mode="valid")
    save("c21_head", a.round(4).tolist())
    # D seeds: amber light maxima
    st = TS_D(DE_T[0]); a0, fr = _dec(st, st + 0.05); f = fr[int(round((st - a0) * FPS))].astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    Lb = cv2.GaussianBlur(luma(f), (0, 0), 6)
    amb = (r > 150) & (g > 60) & (b < 90)
    seeds = []
    h, w = amb.shape
    for y in np.arange(.03, .98, .035):
        for x in np.arange(.01, .6, .02):
            yi, xi = int(y * h), int(x * w)
            if amb[yi, xi] and Lb[yi, xi] > 90:
                c = f[yi, xi]
                seeds.append([round(x, 4), round(y, 4), *[float(v) for v in c], float(Lb[yi, xi])])
    save("d19_seeds", seeds)
    # E: plates refined by a radial edge search, the plate-wall track, the catchlight
    a0, fr = _dec(162.42, 165.15)
    i_ref = int(round((164.5 - a0) * FPS)); ref = fr[i_ref].astype(np.float32)
    Lr = cv2.GaussianBlur(luma(ref), (0, 0), 2); h, w = Lr.shape
    guess = [(.050, .13, .24), (.345, .20, .25), (.171, .543, .19), (.060, .92, .20), (.335, .82, .22)]
    plates = []
    for gx, gy, gr in guess:
        cx, cy, R = gx * w, gy * h, gr * h
        for _ in range(3):
            rad, pts = [], []
            for ang in np.linspace(0, 2 * np.pi, 48, endpoint=False):
                rs = np.linspace(.55 * R, 1.45 * R, 60)
                xs, ys = cx + rs * np.cos(ang), cy + rs * np.sin(ang)
                ok = (xs >= 0) & (xs < w - 1) & (ys >= 0) & (ys < h - 1)
                if ok.sum() < 50:
                    continue
                v = Lr[ys[ok].astype(int), xs[ok].astype(int)]
                gidx = int(np.argmin(np.diff(v)))
                rad.append(rs[ok][gidx]); pts.append((xs[ok][gidx], ys[ok][gidx]))
            if len(pts) < 10:
                break
            P = np.array(pts)
            A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]; bb = (P ** 2).sum(1)
            sol, *_ = np.linalg.lstsq(A, bb, rcond=None)
            ncx, ncy = sol[0], sol[1]; nR = float(np.median(np.hypot(P[:, 0] - ncx, P[:, 1] - ncy)))
            if np.hypot(ncx - cx, ncy - cy) > .3 * R or not (.6 * R < nR < 1.4 * R):
                break
            cx, cy, R = ncx, ncy, nR
        mm = np.zeros_like(Lr); cv2.circle(mm, (int(cx), int(cy)), int(R * .8), 1, -1)
        plates.append([round(cx / w, 4), round(cy / h, 4), round(R * 2, 1), round(float(Lr[mm > 0].mean()), 1)])
    save("e32_plates", [p[:3] for p in plates])
    sauc = max([p for p in plates if .1 < p[0] < .25], key=lambda p: p[3])
    save("e32_saucer", {"x": sauc[0], "y": sauc[1], "r": sauc[2], "luma": sauc[3]})
    # the plate wall's motion: the saucer's circle refitted on every frame (radial edge search) -> shift
    def fit(Lf, cx, cy, R):
        for _ in range(3):
            pts = []
            for ang in np.linspace(0, 2 * np.pi, 48, endpoint=False):
                rs = np.linspace(.6 * R, 1.4 * R, 60)
                xs, ys = cx + rs * np.cos(ang), cy + rs * np.sin(ang)
                ok = (xs >= 0) & (xs < w - 1) & (ys >= 0) & (ys < h - 1)
                if ok.sum() < 50:
                    continue
                v = Lf[ys[ok].astype(int), xs[ok].astype(int)]
                gi = int(np.argmin(np.diff(v))); pts.append((xs[ok][gi], ys[ok][gi]))
            P = np.array(pts); A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
            sol, *_ = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)
            d = np.hypot(P[:, 0] - sol[0], P[:, 1] - sol[1]); keep = np.abs(d - np.median(d)) < .12 * R
            sol, *_ = np.linalg.lstsq(A[keep], (P[keep] ** 2).sum(1), rcond=None)
            cx, cy, R = sol[0], sol[1], float(np.median(np.hypot(P[keep, 0] - sol[0], P[keep, 1] - sol[1])))
        return cx, cy, R
    s0 = (sauc[0] * w, sauc[1] * h, sauc[2] / 2); tr = []; cur = s0
    order = list(range(i_ref, len(fr))) + list(range(i_ref - 1, -1, -1))
    res = {}
    for i in order:
        if i == i_ref - 1:
            cur = s0
        cur = fit(cv2.GaussianBlur(luma(fr[i].astype(np.float32)), (0, 0), 2), *cur)
        res[i] = cur
    for i in range(len(fr)):
        cx, cy, R = res[i]
        tr.append([round(a0 + i / FPS, 4), round(cx / w - s0[0] / w, 5), round(cy / h - s0[1] / h, 5), round(R * 2 / (s0[2] * 2), 4)])
    a = np.array(tr); k = 5
    for j in (1, 2, 3):
        a[:, j] = np.convolve(np.pad(a[:, j], k // 2, mode="edge"), np.ones(k) / k, mode="valid")
    save("e32_track", a.round(5).tolist())
    # catchlight (full res): the strongest luma top-hat near her left eye, tracked frame by frame 164.3 -> 165.15
    a1, fr1 = _dec(164.3, 165.15, 1); trk = []; px, py = .6729, .2884
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
    for i, f in enumerate(fr1):
        x0, y0 = int((px - .02) * W), int((py - .03) * HH)
        L = luma(f[y0:y0 + int(.06 * HH), x0:x0 + int(.04 * W)].astype(np.float32))
        th = L - cv2.morphologyEx(L, cv2.MORPH_OPEN, ker)
        yy, xx = np.unravel_index(np.argmax(th), th.shape)
        px, py = (x0 + xx) / W, (y0 + yy) / HH
        trk.append([round(a1 + i / FPS, 4), round(px, 5), round(py, 5), round(float(th[yy, xx]), 1)])
    a = np.array(trk); k = 3
    for j in (1, 2):
        a[:, j] = np.convolve(np.pad(a[:, j], k // 2, mode="edge"), np.ones(k) / k, mode="valid")
    save("e32_eye", {"x": float(np.interp(164.5, a[:, 0], a[:, 1])), "y": float(np.interp(164.5, a[:, 0], a[:, 2])),
                     "track": a.round(5).tolist()})


def frame_at(T, aspects=("916", "169")):
    """one composited film frame (the seq.render inner loop), for stills and checks"""
    frames = {a: np.zeros((seq.ASPECTS[a]["out"][1], seq.ASPECTS[a]["out"][0], 3), np.float32) for a in aspects}
    for c in S1:
        f0, f1 = c["f"]
        if not (f0 - 1e-6 <= T < f1):
            continue
        t = T - f0
        alpha = seq.kf(c.get("fx", {}).get("alpha"), t, 1)
        src_img = None
        if "src" in c:
            st = c["s"][0] + (c["s"][1] - c["s"][0]) * (t / (f1 - f0))
            src_img = seq.Source(c["src"], c["act"], st, st + 0.05).frames[0]
        for a in aspects:
            spec = seq.ASPECTS[a]; am = None
            if "fn" in c:
                img, am = c["fn"](t, a, spec["out"], frames[a]); img = np.asarray(img, np.float32)
            elif src_img is None:
                img = np.empty((spec["out"][1], spec["out"][0], 3), np.float32); img[:] = c["color"]
            else:
                v = seq.kf(c["cam"][a], t)
                cx, cy = seq.clamp(src_img, a, *v[:3]) if c.get("clamp") else v[:2]
                img = seq.window(src_img, a, cx, cy, v[2]).astype(np.float32)
            img = seq.effects(img, c, t)
            base = frames[a]
            if am is not None:
                k = alpha * np.asarray(am, np.float32)[..., None]
                frames[a] = base * (1 - k) + img * k
            else:
                frames[a] = base * (1 - alpha) + img * alpha
    return {a: np.clip(frames[a], 0, 255).astype(np.uint8) for a in aspects}


def structure(im):
    """fraction of 24 px tiles that are NOT flattened by light (flat = bright mean > 170 and std < 5)"""
    g = luma(im.astype(np.float32)); h, w = g.shape; n = 24
    g = g[:h // n * n, :w // n * n].reshape(h // n, n, w // n, n)
    return float(1 - ((g.std(axis=(1, 3)) < 5) & (g.mean(axis=(1, 3)) > 170)).mean())


def stills(prefix, times):
    """contact sheets: 9:16 tiles 180x320, 16:9 tiles 320x180, labelled; also prints mean luma"""
    global STILL
    STILL = True
    tiles = {"916": [], "169": []}
    for T in times:
        fr = frame_at(T)
        for a, im in fr.items():
            tw, th = (180, 320) if a == "916" else (320, 180)
            sm = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
            cv2.putText(sm, f"{T:.2f}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, .38, (255, 255, 0), 1)
            tiles[a].append(sm)
            cv2.imwrite(f"{prefix}_{a}_{T:.3f}.png", cv2.cvtColor(im, cv2.COLOR_RGB2BGR)) if "--full" in sys.argv else None
        print(f"{T:.3f} mean 916 {fr['916'].mean():.1f} 169 {fr['169'].mean():.1f}  structure "
              f"{structure(fr['916']):.2f} {structure(fr['169']):.2f}", flush=True)
    for a, l in tiles.items():
        cols = 6 if a == "916" else 4
        while len(l) % cols:
            l.append(np.zeros_like(l[0]))
        rows = [np.hstack(l[i:i + cols]) for i in range(0, len(l), cols)]
        cv2.imwrite(f"{prefix}_{a}.jpg", cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "prep":
    prep()
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "stills":
    stills(sys.argv[2], [float(x) for x in sys.argv[3:] if not x.startswith("--")])

if __name__ == "__main__" and len(sys.argv) == 1:
    d = seq.render(S1, OUT, "film")
    print("S1 duration", d)
    for a in ("916", "169"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{OUT}/film_{a}.mov", "-c:v", "libx264", "-crf", "18",
                        "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
                        f"/Users/mosiho/Projects/Moonshid/footage/work/s1/watch_s1_{a}.mp4"], check=True)
