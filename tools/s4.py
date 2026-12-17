"""S4 — Poetry / music. Source: Fele Sharab (FS) 4K, 24 fps, act (3700, 2030, 65, 70) inside the
22 px border and the ~120 px rounded corners; clamp=True and z >= 1 everywhere (rotation phases are
checked corner by corner by check_geometry()). Winter: one gentle S-curve contrast lift and a cool
tint over the whole sequence (GRADE), her maroon coat and black hat kept rich.

Seams (none of them a dip to black):
  in    HANDOFF_34: S3's frozen sunlit carpet field (MM #64 @104.40). 3 identical frames, then the
        carpet starts to TURN (cam rot 0 -> 20 deg) while the camera pushes in (916 z 1.9 -> 2.65,
        169 z 4.0 -> 5.3; every rotated window corner stays inside the carpet, nothing of her).
  A     PATTERN LOCK into FS #53 (she sings in front of a painted mandala). The mandala's orange
        rosette ring (right side, x ~.75) arrives THROUGH THE CARPET'S OWN BRIGHT MOTIFS: the matte
        keys on the carpet's motif luma AND the mandala's own warm/saturated rosettes (so rosettes land
        on medallions first and the pale disc / grey band come last), smoothstep, soft, blurred after
        the upsample; A is warmed toward the carpet (tint 1.15,.95,.85) until the lock is done. The FS window turns with the carpet (same rot
        track) and pushes with it (same zoom curve, rosettes ~ the carpet motifs' size).
        Then the rotation UNWINDS to 0 while the camera pulls back from the ring to her face inside
        the circle: the mandala becomes a halo. The FS camera is locked to the mandala through an
        ECC registration of #53 (person masked out; footage/work/s4/data/track53.json), so the ring
        stays put on screen while she moves. STOP mandala 3.2 (her face in the pale disc; ring text
        locks to the disc: RINGS / TRACKS).
  A>B   HALO -> HAT BRIM, circle to circle: the pale disc (light) around her face becomes the black
        hat (dark) around her face in #21. B's camera is solved per frame so her measured face
        (FACE_B, eyes+mouth) sits on the screen point of her face in A at nearly the same size; the
        hat brim then lands on the halo. B arrives through A's DARKEST pixels first (hair, turtleneck:
        dark lands on the black hat), her face ellipse is held back and crosses only in the last ~2
        frames, with both layers blurred (A 0->12 px, B 10->0 px): never two sharp faces at once.
  B>C   RACK FOCUS: B's soft forest (and she) blur away while C's bare trees come out of the same
        blur into sharp lace; her hat stays near the same screen point (C starts zoomed on her hat
        and keeps pulling back). STOP forest 7.4 (she centred, white sky and branch lace above); around
        the stop the camera is locked to the forest (data/track13.json), so only she moves.
  C>D   SKY TO SKY: C tilts up-left into the white sky and branch lace; D (#38, low angle) is born in
        its own clean pale sky right of her and the camera travels across her hat to the guitar neck
        (916: a right-to-left pan sky -> hat -> guitar; 169: the full low-angle composition).
  D>E   MAROON WIPE, coat to coat: D pushes into the LIT shoulder ridge of the coat while its exposure
        lifts (gain 1.35, glow .08: no dip to dark); E (#55) starts zoomed into her own coat (pocket
        chain) and appears through D's maroon first (smooth 1/2-res redness matte + time floor), so
        maroon lands on maroon; then E pulls back and settles on her (11.45-11.85) before the drift.
  out   E drifts LEFT off her into the fog bank (x ~.14-.20, y ~.25); exposure, glow and blur rise
        until the frame is the flat fog: HANDOFF_45 (222,226,231), held for the last 8 frames.

Every FS clip is a `fn` layer (FSLayer below): it owns its decoded source, a smooth time remap
(monotone cubic, so slow-motion ramps have no speed jumps; D and E play at exactly 1.0x on the source
frame grid, so no optical-flow frame is ever invented where the wind and the camera move fast), the
per-aspect camera, the common grade, a directional camera motion blur (180-degree shutter, from the
camera's own on-screen velocity) and its optional matte. seq.py is untouched by S4.
Data: footage/work/s4/data/track53.json (mandala ECC track), track13.json (forest LK track),
hat21.json (hat silhouette of #21, for reference). `python3 s4.py check` verifies every window
(rotation included) stays inside the act picture; `python3 s4.py stills PREFIX t...` writes stills.
"""
import os, sys, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import seq
import handoffs as H

FS = H.FS
ACT = H.ACT["FS"]                     # (3700, 2030, 65, 70)
W, HH = ACT[0], ACT[1]
DATA = "/Users/mosiho/Projects/Moonshid/footage/work/s4/data"
OUT = "/Users/mosiho/Projects/Moonshid/footage/work/s4/out"


# ------------------------------------------------------------------------------------------------
# helpers
def smooth(x):
    return seq.smooth(x)


def lerp(a, b, u):
    return a + (b - a) * u


def glerp(a, b, u):              # zoom interpolates geometrically (constant perceived speed)
    return float(np.exp(lerp(np.log(a), np.log(b), u)))


def pchip(xs, ys):
    """Monotone cubic (Fritsch-Carlson) through the points -> f(x). Used for source-time remaps."""
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    h = np.diff(xs); d = np.diff(ys) / h
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    for k in range(1, len(xs) - 1):
        if d[k - 1] * d[k] <= 0:
            m[k] = 0
        else:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])

    def f(x):
        x = min(max(x, xs[0]), xs[-1])
        k = min(np.searchsorted(xs, x, side="right") - 1, len(xs) - 2)
        t = (x - xs[k]) / h[k]
        h00, h10 = (1 + 2 * t) * (1 - t) ** 2, t * (1 - t) ** 2
        h01, h11 = t * t * (3 - 2 * t), t * t * (t - 1)
        return float(h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1])
    return f


def smoother(x):
    """Quintic smootherstep: zero velocity AND acceleration at both ends (no kick leaving a hold)."""
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def hold_remap(f, t_stop, F, ta, tb, h=0.25, quintic=False):
    # quintic=True: quintic Hermite, zero acceleration at the hold's edges (~8-frame ease, no 3-frame kick)
    """Round-2 stop hold (DIRECTION 10.4 C5): g(t) == F (an EXACT source frame time of the layer's decode)
    on [t_stop - h, t_stop + h]; C1 cubic Hermite eases from f at ta into F and from F back onto f at tb
    (f's own slope matched at both ends); g == f outside [ta, tb], so nothing beyond the window changes."""
    d = 1e-3
    slope = lambda t: (f(t + d) - f(t - d)) / (2 * d)
    a1, b0 = t_stop - h, t_stop + h
    ya, ma, yb, mb = f(ta), slope(ta), f(tb), slope(tb)

    def herm(t, t0, t1, y0, m0, y1, m1):
        L = t1 - t0; u = (t - t0) / L
        if quintic:
            return ((1 - 10 * u ** 3 + 15 * u ** 4 - 6 * u ** 5) * y0 + (u - 6 * u ** 3 + 8 * u ** 4 - 3 * u ** 5) * L * m0
                    + (-4 * u ** 3 + 7 * u ** 4 - 3 * u ** 5) * L * m1 + (10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5) * y1)
        return ((2 * u ** 3 - 3 * u ** 2 + 1) * y0 + (u ** 3 - 2 * u ** 2 + u) * L * m0
                + (-2 * u ** 3 + 3 * u ** 2) * y1 + (u ** 3 - u ** 2) * L * m1)

    def g(t):
        if t <= ta or t >= tb:
            return f(t)
        if t < a1:
            return herm(t, ta, a1, ya, ma, F, 0.0)
        if t <= b0:
            return F
        return herm(t, b0, tb, F, 0.0, yb, mb)
    return g


def src_frame_t(s0, frame, fps=24):
    """Source time (as the layer's seq.Source started at s0 indexes it) of the REAL frame number `frame`:
    ffmpeg's accurate seek starts at the first frame with pts >= s0 (checked on FS: 0.0 difference)."""
    return s0 + (frame - int(np.ceil(s0 * fps - 1e-6))) / fps


def win_geom(aspect, cx, cy, z, rot=0.0, wh=None):
    """(A, tvec): output px = A @ source px + tvec — exactly seq.window's mapping (wh: another act size)."""
    W, HH = wh if wh else (globals()["W"], globals()["HH"])
    r = seq.ASPECTS[aspect]["ratio"]; out = seq.ASPECTS[aspect]["out"]
    h = HH / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    sx, sy = out[0] / w, out[1] / h
    a = np.deg2rad(rot); ca, sa = np.cos(a), np.sin(a)
    A = np.array([[sx * ca, sx * sa], [-sy * sa, sy * ca]])
    tvec = np.array([out[0] / 2, out[1] / 2]) - A @ np.array([cx * W, cy * HH])
    return A, tvec, (w, h)


def eff_cam(aspect, cam, clamp=True):
    """The camera seq would really use: clamp only when not rotated (rotation is checked separately)."""
    cx, cy, z = cam[:3]; rot = cam[3] if len(cam) > 3 else 0.0
    if clamp and abs(rot) < 1e-6:
        cx, cy = seq.clamp(np.empty((HH, W, 1), np.uint8), aspect, cx, cy, z)
    return cx, cy, z, rot


def to_screen(aspect, cam, px, py, clamp=True):
    A, tv, _ = win_geom(aspect, *eff_cam(aspect, cam, clamp))
    return A @ np.array([px, py]) + tv


# common FS grade: a gentle S-curve contrast lift (no clipping), a touch of saturation, cool tint
GRADE = dict(k=0.11, sat=1.04, tint=(0.985, 1.0, 1.022))


def grade(img):
    x = img.astype(np.float32) / 255.0
    x = x - GRADE["k"] * np.sin(2 * np.pi * x) / (2 * np.pi)
    g = x.mean(axis=2, keepdims=True)
    x = g + (x - g) * GRADE["sat"]
    x = x * np.float32(GRADE["tint"])
    return np.clip(x * 255.0, 0, 255)


E_GAIN, E_TINT = 1.0, (0.984, 0.972, 0.964)   # E's graded fog (225.5,232.5,239.5) -> HANDOFF_45 (222,226,231)

# ------------------------------------------------------------------------------------------------
# FS fn-layer: own source, time remap, camera function, grade, optional matte from the layers below
_LAYERS = []
STILL = False                    # True: decode only the frames a still needs


class FSLayer:
    def __init__(self, name, s, f, ts, cam, matte=None, clamp=True):
        self.name, self.s, self.f, self.ts, self.cam = name, s, f, ts, cam
        self.matte, self.clamp = matte, clamp
        self.gain = None                 # optional {aspect: [(film T, gain)]} (round 2: lock luma)
        self.src = None; self.cache = (None, None)
        _LAYERS.append(self)

    def free(self):
        self.src = None; self.cache = (None, None)

    def frame(self, st):
        if self.cache[0] == st:
            return self.cache[1]
        if STILL:
            if self.src is None or not (self.src.start <= st <= self.src.start + (len(self.src.frames) - 1) / self.src.fps):
                self.src = seq.Source(FS, ACT, max(self.s[0], st - 0.05), min(self.s[1] + 0.05, st + 0.05))
        elif self.src is None:
            self.src = seq.Source(FS, ACT, self.s[0], self.s[1])
        img = self.src.at(st)
        self.cache = (st, img)
        return img

    def __call__(self, t, aspect, size, base):
        T = self.f[0] + t
        for L in _LAYERS:                     # free every FS layer whose time is over
            if L is not self and L.src is not None and T > L.f[1] + 1e-6:
                L.free()
        T = self.f[0] + t
        st = self.ts(T)
        img = self.frame(st)
        cx, cy, z, rot = eff_cam(aspect, self.cam(T, aspect, st), self.clamp)
        out = grade(seq.window(img, aspect, cx, cy, z, rot))
        if self.gain and aspect in self.gain:
            out = out * np.float32(seq.kf(self.gain[aspect], T, 1.0))
        out = motion_blur(out, aspect, (cx, cy, z, rot), eff_cam(aspect, self.cam(T + 1 / 24, aspect, st), self.clamp))
        am = self.matte(T, aspect, base, out) if self.matte else None
        return out, am


SHUTTER = 0.5                    # 180-degree shutter


def motion_blur(img, aspect, cam0, cam1):
    """Directional camera motion blur: the screen displacement over one frame of the source point under
    the window centre (pan / tilt component), times the shutter. Nothing below 2 px."""
    A0, t0, _ = win_geom(aspect, *cam0)
    A1, t1, _ = win_geom(aspect, *cam1)
    p = np.linalg.inv(A0) @ (np.array(seq.ASPECTS[aspect]["out"], float) / 2 - t0)
    d = (A1 @ p + t1) - (A0 @ p + t0)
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
        x, y = int(round(c + u * np.cos(ang))), int(round(c + u * np.sin(ang)))
        ker[y, x] = 1
    ker /= ker.sum()
    sm = cv2.filter2D(sm, -1, ker, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR) if k > 1 else sm


def clip(layer, **kw):
    return dict(fn=layer, f=layer.f, **kw)


# ------------------------------------------------------------------------------------------------
# A — the carpet turns (HANDOFF_34) and locks onto the mandala (FS #53)
ROT_MAX = 20.0
T_HOLD = 0.09                    # frames 0..2 are the untouched handoff
T_LOCK = 1.80                    # rotation and push peak; the unwind + pull-back starts
T_UNW = 2.55                     # unwind done, at the stop framing
MMZ = {"916": (1.9, 2.65), "169": (4.0, 5.3)}


def rot_A(T):
    if T <= T_HOLD:
        return 0.0
    if T <= T_LOCK:
        return ROT_MAX * smooth((T - T_HOLD) / (T_LOCK - T_HOLD))
    return ROT_MAX * (1 - smooth((T - T_LOCK) / (T_UNW - T_LOCK)))


def zmm(T, a):
    z0, z1 = MMZ[a]
    return z0 + (z1 - z0) * smooth((T - T_HOLD) / (T_LOCK - T_HOLD))


K_LOCK = 0.8                     # FS zoom = 0.8 x the carpet zoom: rosettes ~ the carpet motifs, and the
                                 # (shallow-focus) mandala stays as crisp as it can


h34 = H.HANDOFF_34["cam"]
MM_CLIP = H.clip(H.HANDOFF_34, 0.0, 1.75, cam={
    a: [(0,) + tuple(h34[a][0][1:]) + (0.0,), (T_HOLD,) + tuple(h34[a][0][1:]) + (0.0,),
        (T_LOCK, h34[a][0][1], h34[a][0][2], MMZ[a][1], ROT_MAX)] for a in ("916", "169")})

# mandala in the reference frame of the track (#53 @138.883): pale disc and rosette ring
RING_C = (0.4525, 0.494)         # fractions of the act picture
R_DISC = 0.369                   # x act height: the pale disc's edge (the halo)
R_ROSE = 0.48                    # the orange rosette ring (its centre line)
def load_track(name):
    d = json.load(open(f"{DATA}/{name}"))
    return np.array([e["t"] for e in d["T"]]), np.array([e["M"] for e in d["T"]]), d["sc"]


TRACK53 = load_track("track53.json")   # #53: ECC on the mandala, person masked, ref 138.883
TRACK13 = load_track("track13.json")   # #13: LK + RANSAC on the branch lace, ref 40.75


def track_M(st, tr=TRACK53):
    """Similarity (full-res px) mapping source frame at st -> reference frame."""
    tt, mm, sc = tr
    M = np.array([np.interp(st, tt, mm[:, i, j]) for i in range(2) for j in range(3)]).reshape(2, 3)
    M[:, 2] /= sc                 # sub-res translation -> full-res (the linear part is scale free)
    return M


def ref_to_src(st, X, Y, z, rot, tr=TRACK53):
    """A camera given in reference-frame coordinates -> the camera on the frame at source time st."""
    M = track_M(st, tr)
    s = np.hypot(M[0, 0], M[1, 0]); a = np.degrees(np.arctan2(M[1, 0], M[0, 0]))
    Mi = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
    p = Mi @ np.array([X * W, Y * HH, 1.0])
    return p[0] / W, p[1] / HH, z * s, rot - a


# source-time remap of #53: slow (0.43x) under the lock (only the soft mandala is in the window), fast
# (1.7x, no interpolation) through the unwind/pull-back where she moves most, then very slow on her
# stillest frames (138.70-138.86, face centred in the disc, looking at us) through the stop and the seam,
# so the optical-flow interpolation never has to invent a large motion (no ghosting).
_TS_A0 = pchip([0.30, 1.80, 2.62, 3.30, 4.60], [136.85, 137.68, 138.58, 138.80, 138.875])   # peak 1.37x
# round 2: the mandala stop RESTS on the real frame 3332 (138.833 s): eyes open straight into the lens with a
# catchlight, lips closed (scored over 138.33-138.92: sharpness 0.97 of the range's best, lid change 0.04);
# she lifts her gaze into it on the approach (flow only there) and holds it for +-0.4 s (still: <= 1 px/frame).
A_REST = src_frame_t(136.83, 3332)                     # 138.83
TS_A = hold_remap(_TS_A0, 3.2, A_REST, 2.20, 3.80, h=0.4)
A_LOCK = (0.75, 0.45)            # rosette ring, right of her (clear of her hair at every used frame)
# 916: the widest the 9:16 window can be (z 1, full picture height): the pale disc arches over her head
A_STOP0 = {"916": (0.4525, 0.500, 1.00), "169": (0.4525, 0.494, 1.10)}
A_STOP1 = {"916": (0.4525, 0.500, 1.025), "169": (0.4525, 0.494, 1.13)}
A_SEAM = {"916": (0.4525, 0.490, 1.24), "169": (0.4525, 0.494, 1.45)}
T_STOP_END, T_A_END = 3.30, 4.60


def camA_ref(T, a):
    if T <= T_LOCK:
        return A_LOCK[0], A_LOCK[1], zmm(T, a) * K_LOCK, rot_A(T)
    if T <= T_UNW:
        u = smooth((T - T_LOCK) / (T_UNW - T_LOCK))
        X, Y, Z = A_STOP0[a]
        return lerp(A_LOCK[0], X, u), lerp(A_LOCK[1], Y, u), glerp(MMZ[a][1] * K_LOCK, Z, u), rot_A(T)
    if T <= T_STOP_END:
        u = smooth((T - T_UNW) / (T_STOP_END - T_UNW))
        (x0, y0, z0), (x1, y1, z1) = A_STOP0[a], A_STOP1[a]
        return lerp(x0, x1, u), lerp(y0, y1, u), glerp(z0, z1, u), 0.0
    u = smooth((T - T_STOP_END) / (T_A_END - T_STOP_END))
    (x0, y0, z0), (x1, y1, z1) = A_STOP1[a], A_SEAM[a]
    return lerp(x0, x1, u), lerp(y0, y1, u), glerp(z0, z1, u), 0.0


def camA(T, a, st=None):
    st = TS_A(T) if st is None else st
    cx, cy, z, rot = ref_to_src(st, *camA_ref(T, a))
    return fit_rot(a, cx, cy, max(z, 1.0), rot)   # never wider than the picture (track scale may dip < 1)


def fit_rot(a, cx, cy, z, rot, margin=1.002):
    """A rotated window must stay inside the picture: zoom in just enough for its bounding box to fit,
    then slide its centre inside (the unrotated case is clamped by eff_cam as before)."""
    if abs(rot) < 1e-6:
        return cx, cy, z, rot
    r = seq.ASPECTS[a]["ratio"]
    th = np.deg2rad(abs(rot)); c, s_ = np.cos(th), np.sin(th)
    zmin = max((c + r * s_) * margin, (r * c + s_) * HH / W * margin)
    z = max(z, zmin)
    h = HH / z; w = h * r
    ex = (w * c + h * s_) / 2 / W; ey = (w * s_ + h * c) / 2 / HH
    return min(max(cx, ex), 1 - ex), min(max(cy, ey), 1 - ey), z, rot


def ring_screen(T, a):
    """Mandala centre (output px) and pale-disc / rosette radii (output px) at film time T."""
    st = TS_A(T)
    cam = camA(T, a, st)
    M = track_M(st)
    s = np.hypot(M[0, 0], M[1, 0])
    Mi = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
    c = (Mi @ np.array([RING_C[0] * W, RING_C[1] * HH, 1.0]))[:2]
    A, tv, _ = win_geom(a, *eff_cam(a, cam))
    p = A @ c + tv
    k = np.hypot(A[0, 0], A[1, 0])                         # output px per source px
    return p[0], p[1], R_DISC * HH / s * k, R_ROSE * HH / s * k


def sstep(x):
    """Vectorised smoothstep on arrays."""
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _norm(x, plo=3, phi=97):
    lo, hi = np.percentile(x, plo), np.percentile(x, phi)
    return np.clip((x - lo) / max(1e-3, hi - lo), 0, 1)


def matte_lock(keys, soft=0.9, sigma=2.5, w_rose=0.7):
    """Pattern lock: the mandala comes through where the carpet's bright motifs AND the mandala's own
    orange/red rosettes coincide, so rosettes land on medallions first; the mandala's pale disc and grey
    band (unsaturated) come last. Smoothstep ramp, wide softness, blurred after the upsample (no pixel
    steps), plus a time floor so nothing lingers once pr passes 0.7."""
    def m(T, a, base, top):
        pr = seq.kf(keys, T, 1)
        if pr >= 1:
            return None
        H_, W_ = base.shape[:2]
        sm = cv2.resize(base, (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA)
        L = _norm(cv2.GaussianBlur(sm.mean(axis=2), (0, 0), sigma))
        tp = cv2.resize(top, (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA)
        mx, mn = tp.max(axis=2), tp.min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1.0)
        warm = np.clip((tp[..., 0] - tp[..., 2]) / 60.0, 0, 1)
        R = _norm(cv2.GaussianBlur(sat * (0.4 + 0.6 * warm), (0, 0), sigma))
        key = (1 - w_rose) * L + w_rose * R
        mm = sstep((pr * (1 + soft) - (1 - key)) / soft)
        mm = np.maximum(mm, sstep((pr - 0.7) / 0.3))
        mm = cv2.GaussianBlur(mm.astype(np.float32), (0, 0), 1.0)            # ~4 px at output res
        mm = cv2.resize(mm, (W_, H_), interpolation=cv2.INTER_CUBIC)
        return np.clip(mm, 0, 1)
    return m


LA = FSLayer("A#53", (136.83, 138.88), (0.30, T_A_END), TS_A, camA,
             matte=matte_lock([(0.35, 0.0), (1.55, 1.0)]))
# round 2 (HANDOFF_34 v2, carpet graded to mean luma ~45): in 16:9 the mandala window is 13-21 % brighter than
# the carpet during the lock; this gain brings it within +-3 % and eases out during the unwind (before the stop
# window). 9:16 already matches (ratio .99-1.02).
LA.gain = {"169": [(0.30, 0.84), (1.55, 0.87), (2.40, 1.0)]}
# round 2 fix (review): during the fast pull from the lock to the mandala (frames 44-62) the mean luma swung
# 47 > 60 > 53 > 62 > 52 (two +-5 bumps, read as breathing). Per-frame gain keys (measured on the render:
# target = the gaussian-smoothed luma curve, sigma 4 frames, pinned to the raw values at both ends) flatten it
# into one slow rise-and-settle. Keys are multiplied into the 16:9 lock gain above.
_PULL = {"916": [1.0, 1.008, 1.032, 1.049, 1.031, .987, .943, .926, .933, .953, .997, 1.042, 1.068, 1.009, .942,
                 .911, .934, .964, 1.023, 1.035, 1.018, 1.004, 1.0],
         "169": [.888, .904, .931, .935, .909, .882, .873, .898, .968, 1.014, .961, .882, .89, .95, 1.008, 1.023,
                 1.04, 1.037, 1.029, 1.02, 1.008, 1.001, 1.0]}
LA.gain["169"] = LA.gain["169"][:2]
LA.gain["916"] = [(0.30, 1.0)]
for _a, _g in _PULL.items():
    LA.gain[_a] += [(round((42 + i) / 24, 5), g) for i, g in enumerate(_g)]

# ------------------------------------------------------------------------------------------------
# B — #21 close under the black hat, bare forest behind (69.70-71.25)
TS_B = pchip([3.95, 6.40], [69.72, 71.24])
_HAT = np.array(json.load(open(f"{DATA}/hat21.json")), float)   # (t, cx, cy, brim half-width px, ...)


def hat_at(st):
    return tuple(np.interp(st, _HAT[:, 0], _HAT[:, k]) for k in (1, 2, 3))


# measured face centres (midpoint of the eye-line centre and the mouth), act fractions
FACE_B = np.array([(69.72, .3475, .4625), (69.86, .358, .4985), (70.00, .375, .525), (70.12, .397, .55),
                   (70.26, .43, .51)])
FACE_A = np.array([(138.62, .43, .43), (138.74, .455, .465), (138.86, .47, .468)])
FACE_RATIO = 1.30     # her face is ~0.70x as large in #21 as in #53; 1.3 splits the difference so the
                      # faces co-register within ~7% and the brim lands within ~8% of the disc radius


def _interp(tab, st):
    return tuple(np.interp(st, tab[:, 0], tab[:, k]) for k in (1, 2))


def facelock(T, a, st):
    """B camera that puts her face on the screen point of her face in A (and the hat round the halo)."""
    Tc = min(T, T_A_END - 1e-3)
    sta = TS_A(Tc)
    camA_eff = eff_cam(a, camA(Tc, a, sta))
    fa = _interp(FACE_A, sta)
    P = to_screen(a, camA_eff, fa[0] * W, fa[1] * HH)
    z = camA_eff[2] * FACE_RATIO
    fb = _interp(FACE_B, st)
    _, _, (w, h) = win_geom(a, 0.5, 0.5, z)
    k = seq.ASPECTS[a]["out"][0] / w
    cx = (fb[0] * W + w / 2 - P[0] / k) / W
    cy = (fb[1] * HH + h / 2 - P[1] / k) / HH
    return cx, cy, z


B_FREE = {"916": [(4.75, 0.44, 0.50, 1.55), (6.40, 0.49, 0.42, 1.25)],
          "169": [(4.75, 0.44, 0.50, 1.75), (6.40, 0.49, 0.45, 1.35)]}


def camB(T, a, st=None):
    st = TS_B(T) if st is None else st
    lk = facelock(T, a, st)
    fr = seq.kf(B_FREE[a], T)
    u = smooth((T - 4.75) / 0.9)
    return lerp(lk[0], fr[0], u), lerp(lk[1], fr[1], u), glerp(lk[2], fr[2], u), 0.0


FACE_R = (300.0, 380.0)          # half-axes (source px of #53) of an ellipse covering her face + ears


def face_A_screen(T, a):
    """Her face in A at film time T: screen centre and the ellipse half-axes in output px."""
    Tc = min(T, T_A_END - 1e-3)
    sta = TS_A(Tc)
    cam = eff_cam(a, camA(Tc, a, sta))
    fa = _interp(FACE_A, sta)
    A, tv, _ = win_geom(a, *cam)
    k = np.hypot(A[0, 0], A[1, 0])
    p = A @ np.array([fa[0] * W, fa[1] * HH]) + tv
    return p, FACE_R[0] * k, FACE_R[1] * k


def matte_darkfirst(keys, soft=0.5, face_late=0.82):
    """A>B: B arrives through the DARKEST parts of A first (her hair, the turtleneck, the jacket: dark on
    the black hat and coat), the pale disc next; her face (an ellipse round the co-registered faces)
    is held back and crosses only in the last few frames (pr > face_late), under blur on both layers,
    so two sets of features never sit sharp on top of each other."""
    def m(T, a, base, top):
        pr = seq.kf(keys, T, 1)
        if pr >= 1:
            return None
        H_, W_ = base.shape[:2]
        sm = cv2.resize(base, (W_ // 4, H_ // 4), interpolation=cv2.INTER_AREA)
        D = 1 - _norm(cv2.GaussianBlur(sm.mean(axis=2), (0, 0), 3.0), 2, 98)
        mm = sstep((pr * (1 + soft) - (1 - D)) / soft)
        mm = np.maximum(mm, sstep((pr - 0.65) / 0.3))
        (fx, fy), rx, ry = face_A_screen(T, a)
        yy, xx = np.mgrid[0:H_ // 4, 0:W_ // 4].astype(np.float32) * 4
        e = np.sqrt(((xx - fx) / rx) ** 2 + ((yy - fy) / ry) ** 2)
        F = 1 - sstep((e - 0.8) / 0.5)                     # 1 inside the face, feathered
        late = sstep((pr - face_late) / (1 - face_late))
        mm = mm * (1 - F) + late * F
        mm = cv2.GaussianBlur(mm.astype(np.float32), (0, 0), 1.5)
        return np.clip(cv2.resize(mm, (W_, H_), interpolation=cv2.INTER_CUBIC), 0, 1)
    return m


T_AB0, T_AB1 = 3.95, 4.50       # the A>B matte runs over these film seconds
LB = FSLayer("B#21", (69.70, 71.25), (3.95, 6.40), TS_B, camB,
             matte=matte_darkfirst([(T_AB0, 0.0), (T_AB1, 1.0)]))

# ------------------------------------------------------------------------------------------------
def kfz(keys, T, ease=None):
    """Like seq.kf for (t, cx, cy, z) keys, but the zoom moves geometrically (even perceived speed)."""
    if T <= keys[0][0]:
        return tuple(keys[0][1:])
    for k0, k1 in zip(keys, keys[1:]):
        if T <= k1[0]:
            u = (ease or smooth)((T - k0[0]) / (k1[0] - k0[0]))
            return lerp(k0[1], k1[1], u), lerp(k0[2], k1[2], u), glerp(k0[3], k1[3], u)
    return tuple(keys[-1][1:])


def realtime(f0_frame, src_frame):
    """1.0x playback locked to the 24 fps source frame grid: every film frame is a real source frame
    (no optical-flow interpolation at all). Used where the camera or the wind moves too fast for it."""
    return lambda T: src_frame / 24.0 + (T - f0_frame / 24.0)


# C — #13 low angle, she alone among tall bare trees against the white sky (39.85-43.50)
# starts zoomed on her hat where B's hat is on screen (both dark), pulls back to the forest stop, then
# tilts up-left into the white sky above the branches; her coat leaves the window before D appears and
# the lace softens (blur rises) so D is born out of near-plain sky
_TS_C0 = pchip([5.75, 7.00, 7.75, 8.70, 9.25], [39.95, 40.62, 40.83, 41.15, 41.33])   # slow (0.27x) at
                                                       # the stop; never past 41.33 (the source camera rises)
# round 2: the forest stop RESTS on the real frame 975 (40.625 s): eyes closed (deliberate, lids still: < 7 %
# change over +-2 frames), lips closed in a calm pout, head tipped back to the sky (frame 977+ opens the mouth).
C_REST = src_frame_t(39.85, 975)                       # 40.60
TS_C = hold_remap(_TS_C0, 7.4, C_REST, 6.50, 8.40, h=0.4, quintic=True)   # quintic: ~8-frame ease in/out
C_KEYS = {"916": [(5.75, 0.40, 0.55, 1.90), (7.00, 0.43, 0.50, 1.06), (7.80, 0.431, 0.50, 1.063),
                  (8.60, 0.235, 0.285, 1.85), (9.25, 0.225, 0.28, 1.88)],
          "169": [(5.75, 0.40, 0.52, 2.60), (7.00, 0.47, 0.50, 1.09), (7.80, 0.47, 0.50, 1.094),
                  (8.60, 0.195, 0.20, 2.60), (9.25, 0.19, 0.195, 2.65)]}


def camC(T, a, st=None):
    """Keys as written until 6.75; from there (eased in over 0.3 s, during the pull-back) they are read
    in the coordinates of the stabilised forest (track13, ref 40.75): the branch lace stands still at the
    stop while she moves. The lock is released slowly across the whole tilt-up (7.75-8.6), so the
    source camera's drift is absorbed into the move instead of jerking."""
    st = TS_C(T) if st is None else st
    cx, cy, z = kfz(C_KEYS[a], T, smoother)   # round 2 fix: quintic keys, no 3-frame kick at the hold edges
    w = smooth((T - 6.70) / 0.3) * (1 - smoother((T - 7.80) / 0.90))   # released slowly inside the tilt
    # (round 2: tilt + release start 7.80, not 7.75, so the stop's +-0.4 s window is still; same end 8.70)
    if w <= 0:
        return cx, cy, z, 0.0
    sx, sy, sz, sr = ref_to_src(st, cx, cy, z, 0.0, TRACK13)
    return lerp(cx, sx, w), lerp(cy, sy, w), glerp(z, sz, w), sr * w


LC = FSLayer("C#13", (39.85, 41.40), (5.75, 9.25), TS_C, camC)

# ------------------------------------------------------------------------------------------------
# D — #38 low angle: hat, coat and the guitar neck against the pale sky. Source frames 2354..2398
# (98.083-99.917, the whole shot between its cuts), film frames 212..259: born in clean sky low right
# of her (no feathers, no hair in the window) with a gentle slow-in (0.54x -> 1.0x over the first 13
# frames, while the window holds only sky), then exactly 1.0x on the source frame grid (no invented
# frames once the hat, the feathers and the wind are in). 916 pans right-to-left sky -> hat -> guitar
# neck, 169 falls back from the sky onto the whole low-angle composition; both push into the lit
# shoulder ridge of the maroon coat, whose exposure lifts (gain + glow) so the wipe never dips dark.
D_F0, D_SRC0, D_IN, D_IN_SRC = 212, 2354, 13, 10
D_R0 = 2 * D_IN_SRC / D_IN - 1


def TS_D(T):
    u = T * 24 - D_F0
    if u <= 0:
        return D_SRC0 / 24
    if u <= D_IN:
        n = D_R0 * u + (1 - D_R0) * u * u / (2 * D_IN)
    else:
        n = D_IN_SRC + (u - D_IN)
    return (D_SRC0 + n) / 24


D_END = 259 / 24 + 1e-3          # 10.79: source frame 2398, the last frame before the cut
D_KEYS = {"916": [(D_F0 / 24, 0.925, 0.70, 2.00), (9.15, 0.92, 0.69, 1.90), (9.80, 0.64, 0.50, 1.04),
                  (10.25, 0.33, 0.50, 1.00), (10.79, 0.42, 0.50, 2.60)],
          "169": [(D_F0 / 24, 0.90, 0.72, 4.00), (9.15, 0.895, 0.71, 3.80), (10.00, 0.47, 0.47, 1.00),
                  (10.25, 0.46, 0.50, 1.03), (10.79, 0.42, 0.55, 3.00)]}
LD = FSLayer("D#38", (98.06, 99.95), (D_F0 / 24, D_END), TS_D,
             lambda T, a, st=None: kfz(D_KEYS[a], T) + (0.0,))

# ------------------------------------------------------------------------------------------------
# E — #55 the hillside with the fog bank, real time from 143.00 (source frame 3432), film frame 250


def matte_maroon(keys, soft=0.7):
    """D>E: the new picture appears first through the reddest (maroon coat) parts of the picture below,
    then everything else follows within a few frames (time floor). Built at 1/2 res, smoothed before
    and after the upsample, smoothstep ramp: no posterised steps."""
    def m(T, a, base, top):
        pr = seq.kf(keys, T, 1)
        if pr >= 1:
            return None
        H_, W_ = base.shape[:2]
        sm = cv2.resize(base, (W_ // 2, H_ // 2), interpolation=cv2.INTER_AREA)
        red = sm[..., 0] - 0.5 * (sm[..., 1] + sm[..., 2])
        R = np.clip(cv2.GaussianBlur(red, (0, 0), 12) / 30.0, 0, 1)
        mm = sstep((pr * (1 + soft) - (1 - R)) / soft)
        mm = np.maximum(mm, sstep((pr - 0.45) / 0.40))
        mm = cv2.GaussianBlur(mm.astype(np.float32), (0, 0), 4)
        return np.clip(cv2.resize(mm, (W_, H_), interpolation=cv2.INTER_CUBIC), 0, 1)
    return m


E_F0 = 250                       # 10.4167 s
TS_E = realtime(E_F0, 3432)      # 143.000 s
E_KEYS = {"916": [(E_F0 / 24, 0.555, 0.60, 3.20), (10.80, 0.552, 0.60, 3.00), (11.45, 0.53, 0.50, 1.12),
                  (11.85, 0.525, 0.50, 1.10), (12.70, 0.14, 0.26, 2.00)],
          "169": [(E_F0 / 24, 0.515, 0.66, 5.00), (10.80, 0.51, 0.66, 4.70), (11.45, 0.50, 0.50, 1.06),
                  (11.85, 0.495, 0.50, 1.05), (12.70, 0.20, 0.24, 2.60)]}
LE = FSLayer("E#55", (142.98, 145.45), (E_F0 / 24, 12.75), TS_E,
             lambda T, a, st=None: kfz(E_KEYS[a], T) + (0.0,),
             matte=matte_maroon([(E_F0 / 24, 0.0), (D_END - 1e-3, 1.0)]))

# ------------------------------------------------------------------------------------------------
END = 313 / 24                   # 13.042 s, 313 frames; HANDOFF_45 is fully opaque from 12.70 (frames 305-312)
_DT = D_F0 / 24                  # D clip time origin
_ET = E_F0 / 24
S4 = [
    MM_CLIP,
    clip(LA, fx=dict(tint=[(0.0, 1.15, 0.95, 0.85), (0.85, 1.15, 0.95, 0.85), (1.45, 1, 1, 1)],
                     blur=[(T_AB0 + 0.20 - 0.30, 0), (T_AB1 - 0.05 - 0.30, 12)])),
    clip(LB, fx=dict(blur=[(0.0, 10), (0.40, 9), (0.80, 0), (1.80, 0), (2.30, 26)])),
    clip(LC, fx=dict(alpha=[(0.05, 0.0), (0.50, 1.0)],
                     blur=[(0.05, 26), (0.95, 0), (2.00, 0), (2.85, 5), (3.50, 7)])),
    clip(LD, fx=dict(alpha=[(0.0, 0.0), (0.42, 1.0)],
                     gain=[(10.05 - _DT, 1.0), (10.70 - _DT, 1.35)], glow=[(10.05 - _DT, 0.0), (10.70 - _DT, 0.08)],
                     blur=[(10.35 - _DT, 0), (10.79 - _DT, 7)])),
    clip(LE, fx=dict(blur=[(0.0, 7), (0.40, 0), (11.87 - _ET, 0), (12.72 - _ET, 24)],
                     glow=[(0.0, 0.08), (0.40, 0.08), (1.00, 0.0), (11.87 - _ET, 0.0), (12.72 - _ET, 0.12)],
                     gain=[(0.0, 1.35), (0.40, 1.30), (1.00, 1.0), (11.87 - _ET, 1.0), (12.72 - _ET, E_GAIN)],
                     tint=[(11.87 - _ET, 1, 1, 1), (12.72 - _ET,) + E_TINT])),
    H.clip(H.HANDOFF_45, 12.40, END, fx=dict(alpha=[(0.0, 0.0), (0.30, 1.0)])),
]

STOPS = {"mandala": 3.2, "forest": 7.4}   # mandala: the calmest frames (diff ~2 at 1/4 res)

# text rooms (output px x, y, w, h), measured on the rendered stop frames
TEXT_ROOM = {
    # 916: black turtleneck below her chin (floral lapels at the edges: use the 0.35 vignette);
    # 169: lower right of the mandala, right of her shoulder (moved +120 px off her lapel)
    # 916 at z 1: the ring text runs on the pale disc's arc over her head (RINGS); the box is the black
    # turtleneck under her chin, above the necklace chain
    # supervisor: the 430 px box under the chin is too narrow for kicker + lyric + link on a phone (189 css px);
    # the room is the lower band over the black turtleneck and jacket, with the site's contrast vignette
    "mandala": {"916": (60, 1440, 960, 440), "169": (1420, 800, 460, 220)},
    "forest": {"916": (80, 100, 920, 420), "169": (80, 80, 700, 300)},
}


def _cam_for(layer, T, a):
    return eff_cam(a, layer.cam(T, a, layer.ts(T)), layer.clamp)


def _blur_at(c, T):
    return float(seq.kf(c.get("fx", {}).get("blur"), T - c["f"][0], 0) or 0.0)


def build_tracks():
    """TRACKS = {stop: {aspect: [(film_t, x, y, s, blur, rot)]}} every frame, stop +-1.2 s.
    mandala: the anchor is the mandala centre (ring text concentric with it); s = disc radius / radius
    at the stop. RINGS gives the radii themselves. forest: the anchor is a point of the white sky."""
    tracks, rings = {}, {}
    fps = seq.FPS
    for stop, t0 in STOPS.items():
        tracks[stop], rings[stop] = {}, {}
        for a in ("916", "169"):
            rows, rr = [], []
            ks = range(int(round((t0 - 1.2) * fps)), int(round((t0 + 1.2) * fps)) + 1)
            if stop == "mandala":
                r0 = ring_screen(t0, a)[2]
                for k in ks:
                    T = k / fps
                    x, y, rd, rs = ring_screen(T, a)
                    cam = camA(T, a)
                    rows.append((round(T, 4), round(x, 1), round(y, 1), round(rd / r0, 4), 0.0, round(cam[3], 3)))
                    rr.append((round(T, 4), round(x, 1), round(y, 1), round(rd, 1), round(rs, 1)))
            else:
                c = S4[3]
                cam0 = _cam_for(LC, t0, a)
                x, y, w, h = TEXT_ROOM["forest"][a]      # the sky point under the room centre
                A, tv, _ = win_geom(a, *cam0)
                ax, ay = np.linalg.inv(A) @ (np.array([x + w / 2, y + h / 2]) - tv) / np.array([W, HH])
                z0 = cam0[2]
                for k in ks:
                    T = k / fps
                    lay = LC if T < LD.f[0] + 0.25 else LD
                    if lay is LD:
                        break                               # after the C>D seam the anchor is gone
                    cam = _cam_for(lay, T, a)
                    p = to_screen(a, cam, ax * W, ay * HH)
                    rows.append((round(T, 4), round(p[0], 1), round(p[1], 1), round(cam[2] / z0, 4),
                                 round(_blur_at(c, T), 2), 0.0))
            tracks[stop][a] = rows
            if rr:
                rings[stop][a] = rr
    plain = lambda d: json.loads(json.dumps(d, default=float))     # plain floats / lists for timeline.js
    return plain(tracks), plain(rings)


TRACKS, RINGS = build_tracks()


# ------------------------------------------------------------------------------------------------
# Round-2 exports (DIRECTION 10.5.6): LIGHT (measured on the rendered film, cached) and SEAM_MARKS (camera maths)
def room_box(room):
    """(x, y, w, h) of a TEXT_ROOM entry: a box tuple, or a dict holding "box" (or the first 4-tuple)."""
    if isinstance(room, dict):
        if "box" in room:
            return tuple(room["box"])
        return next(tuple(v) for v in room.values() if len(v) == 4)
    return tuple(room)


def measure_light(out_dir, stops, rooms, json_path, span=1.2, fps=24):
    """LIGHT = {stop: {aspect: [[t, x, y, r, g, b, k], ...]}} every frame of stop +-span, from the rendered
    film_<aspect>.mov: inside the text room grown by half its size on every side (1/8 res, blurred luma),
    (x, y) = the brightest point in output px, (r, g, b) = mean colour of the region's top 5 % luma,
    k = that 95th-percentile luma / 255 (how strong the light is)."""
    import subprocess
    res = {}
    for stop, t0 in stops.items():
        res[stop] = {}
        for a in ("916", "169"):
            ow, oh = seq.ASPECTS[a]["out"]; w8, h8 = ow // 8, oh // 8
            path = f"{out_dir}/film_{a}.mov"
            n = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                    "stream=nb_read_frames", "-of", "csv=p=0", path], capture_output=True, text=True).stdout)
            k0 = max(0, int(round((t0 - span) * fps))); k1 = min(n - 1, int(round((t0 + span) * fps)))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                                  f"select=between(n\\,{k0}\\,{k1}),scale={w8}:{h8}:flags=area", "-fps_mode", "passthrough",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            fr = np.frombuffer(raw, np.uint8).reshape(-1, h8, w8, 3).astype(np.float32)
            x, y, w, h = room_box(rooms[stop][a])
            X0, Y0 = int(max(0, x - w / 2) / 8), int(max(0, y - h / 2) / 8)
            X1, Y1 = int(min(ow, x + 1.5 * w) / 8), int(min(oh, y + 1.5 * h) / 8)
            rows = []
            for i, f in enumerate(fr):
                reg = f[Y0:Y1, X0:X1]
                L = cv2.GaussianBlur(reg @ np.float32([.2126, .7152, .0722]), (0, 0), 2.0)
                yy, xx = np.unravel_index(int(np.argmax(L)), L.shape)
                p95 = float(np.percentile(L, 95)); sel = L >= p95
                r, g, b = reg[sel].mean(axis=0)
                rows.append([round((k0 + i) / fps, 4), float((X0 + xx) * 8 + 4), float((Y0 + yy) * 8 + 4),
                             int(round(r)), int(round(g)), int(round(b)), round(p95 / 255, 3)])
            res[stop][a] = rows
    json.dump(res, open(json_path, "w"))
    return res


def load_light(json_path):
    return json.load(open(json_path)) if os.path.exists(json_path) else {}


LIGHT = load_light(f"{DATA}/light.json")


def _clip_of(layer):
    return next(c for c in S4 if c.get("fn") is layer)


def _mark_layer(layer, pt, t0, t1, a, s_ref=None):
    """[[t, x, y, s, rot, blur]] of the source point pt (act px) of an FS layer, every frame of (t0, t1)."""
    c = _clip_of(layer); rows = []
    z0 = s_ref or _cam_for(layer, t0, a)[2]
    for k in range(int(round(t0 * 24)), int(round(t1 * 24)) + 1):
        T = k / 24
        cam = _cam_for(layer, T, a)
        p = to_screen(a, cam, *pt)
        rows.append([round(T, 4), round(float(p[0]), 1), round(float(p[1]), 1), round(cam[2] / z0, 4),
                     round(float(cam[3]), 2), round(_blur_at(c, T), 2)])
    return rows


def _src_under(layer, T, a, ox, oy):
    A_, tv, _ = win_geom(a, *_cam_for(layer, T, a))
    return np.linalg.inv(A_) @ (np.array([ox, oy], float) - tv)


def build_seam_marks():
    """SEAM_MARKS = {seam: {"t": (t0, t1), "mode", "word", aspect: [[t, x, y, s, rot, blur], ...]}}: the motion a
    graffiti mark must ride through each seam (film seconds, output px; s = scale vs the seam start, rot in
    degrees, blur = the layer's blur in px). Words are suggestions (the site owns the copy)."""
    marks = {}
    # in: the carpet turns (MM_CLIP, rotated window). The mark rides a carpet point 30 % up-left of centre.
    mw, mh = H.ACT["MM"][0], H.ACT["MM"][1]
    d = {"t": (0.10, 1.75), "mode": "smear", "word": "TURN"}
    for a in ("916", "169"):
        ow, oh = seq.ASPECTS[a]["out"]
        v0 = seq.kf(MM_CLIP["cam"][a], 0.10)
        A_, tv, _ = win_geom(a, v0[0], v0[1], v0[2], v0[3], wh=(mw, mh))
        pt = np.linalg.inv(A_) @ (np.array([ow * .5, oh * .38]) - tv)
        rows = []
        for k in range(int(round(0.10 * 24)), int(round(1.75 * 24)) + 1):
            T = k / 24; v = seq.kf(MM_CLIP["cam"][a], T)
            A_, tv, _ = win_geom(a, v[0], v[1], v[2], v[3], wh=(mw, mh))
            p = A_ @ pt + tv
            rows.append([round(T, 4), round(float(p[0]), 1), round(float(p[1]), 1), round(v[2] / v0[2], 4),
                         round(float(v[3]), 2), 0.0])
        d[a] = rows
    marks["s4-turn"] = d
    # A>B: halo -> hat brim. The mark burns on the top of the pale disc (the halo), where the brim lands.
    d = {"t": (T_AB0, T_AB1), "mode": "burn", "word": "HALO"}
    for a in ("916", "169"):
        r0 = ring_screen(T_AB0, a)[2]; rows = []
        for k in range(int(round(T_AB0 * 24)), int(round(T_AB1 * 24)) + 1):
            T = k / 24; x, y, rd, _ = ring_screen(T, a)
            rows.append([round(T, 4), round(x, 1), round(y - rd, 1), round(rd / r0, 4), 0.0,
                         round(_blur_at(_clip_of(LA), T), 2)])
        d[a] = rows
    marks["s4-halo"] = d
    # B>C rack focus, C>D sky to sky, D>E maroon, out to fog: points of the incoming/outgoing picture
    for name, layer, (t0, t1), mode, word, where in (
            ("s4-focus", LC, (5.75, 6.70), "smear", "HUSH", (.5, .2)),
            ("s4-sky", LC, (8.55, 9.25), "smear", "SKY", (.5, .3)),
            ("s4-maroon", LD, (10.05, 10.79), "wipe", "RED", (.5, .55)),
            ("s4-fog", LE, (12.25, 12.70), "burn", "FOG", (.5, .4))):
        d = {"t": (t0, t1), "mode": mode, "word": word}
        for a in ("916", "169"):
            ow, oh = seq.ASPECTS[a]["out"]
            pt = _src_under(layer, t0 if name != "s4-fog" else (t0 + t1) / 2, a, ow * where[0], oh * where[1])
            d[a] = _mark_layer(layer, pt, t0, t1, a)
        marks[name] = d
    return json.loads(json.dumps(marks, default=float))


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


SEAM_MARKS = trim_marks(build_seam_marks())


# ------------------------------------------------------------------------------------------------
def check_geometry():
    """Every rotated/zoomed FS window must stay inside the act picture (no rounded corners, no border)."""
    bad = 0
    for L in (LA, LB, LC, LD, LE):
        for k in range(int(L.f[0] * 24), int(L.f[1] * 24) + 1):
            T = k / 24
            if not (L.f[0] <= T < L.f[1]):
                continue
            for a in ("916", "169"):
                raw = L.cam(T, a, L.ts(T))
                cx, cy, z, rot = eff_cam(a, raw, L.clamp)
                if z < 1 - 1e-6:
                    print("z<1", L.name, a, T, z); bad += 1
                A, tv, _ = win_geom(a, cx, cy, z, rot)
                out = seq.ASPECTS[a]["out"]
                Ai = np.linalg.inv(A)
                for ox, oy in ((0, 0), (out[0], 0), (0, out[1]), (out[0], out[1])):
                    p = Ai @ (np.array([ox, oy]) - tv)
                    if not (-0.5 <= p[0] <= W + 0.5 and -0.5 <= p[1] <= HH + 0.5):
                        print("outside", L.name, a, round(T, 3), p.round(1)); bad += 1; break
                if abs(rot) < 1e-6 and L.clamp and (abs(cx - raw[0]) > 1e-4 or abs(cy - raw[1]) > 1e-4) \
                        and L in (LA, LB) and 3.9 < T < 4.7:
                    print("clamp moved a seam camera", L.name, a, round(T, 3), raw[:2], (cx, cy))
    # MM handoff clip: rotated windows inside the carpet picture
    mw, mh = H.ACT["MM"][0], H.ACT["MM"][1]
    for k in range(0, int(MM_CLIP["f"][1] * 24) + 1):
        T = k / 24
        for a in ("916", "169"):
            cx, cy, z, rot = seq.kf(MM_CLIP["cam"][a], T)
            r = seq.ASPECTS[a]["ratio"]; h = mh / z; w = h * r
            th = np.deg2rad(rot)
            ex = abs(w / 2 * np.cos(th)) + abs(h / 2 * np.sin(th))
            ey = abs(w / 2 * np.sin(th)) + abs(h / 2 * np.cos(th))
            if cx * mw - ex < 0 or cx * mw + ex > mw or cy * mh - ey < 0 or cy * mh + ey > mh:
                print("MM outside", a, T); bad += 1
            if cx * mw + ex > 0.32 * mw:
                print("MM window reaches her hat", a, T); bad += 1
    print("geometry problems:", bad)
    return bad


def still(T, aspect):
    """Composite one film frame exactly like seq.render (for window stills before a render)."""
    global STILL
    STILL = True
    spec = seq.ASPECTS[aspect]
    base = np.zeros((spec["out"][1], spec["out"][0], 3), np.float32)
    for c in S4:
        f0, f1 = c["f"]
        if not (f0 - 1e-6 <= T < f1):
            continue
        t = T - f0
        alpha = seq.kf(c.get("fx", {}).get("alpha"), t, 1)
        am = None
        if "fn" in c:
            img, am = c["fn"](t, aspect, spec["out"], base)
        elif "color" in c:
            img = np.empty_like(base); img[:] = c["color"]
        else:
            u = t / (f1 - f0); st = c["s"][0] + (c["s"][1] - c["s"][0]) * u
            src = seq.Source(c["src"], c["act"], st, st)
            v = seq.kf(c["cam"][aspect], t); rot = v[3] if len(v) > 3 else 0.0
            cx, cy, z = v[:3]
            if c.get("clamp"):
                cx, cy = seq.clamp(src.frames[0], aspect, cx, cy, z)
            img = seq.window(src.at(st), aspect, cx, cy, z, rot)
        img = seq.effects(np.asarray(img, np.float32), c, t)
        if am is not None:
            k = alpha * np.asarray(am, np.float32)[..., None]
            base = base * (1 - k) + img * k
        else:
            base = base * (1 - alpha) + img * alpha
    return np.clip(base, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "light":
        measure_light(OUT, STOPS, TEXT_ROOM, f"{DATA}/light.json")
        print("LIGHT written", f"{DATA}/light.json")
    elif len(sys.argv) > 1 and sys.argv[1] == "check":
        check_geometry()
    elif len(sys.argv) > 1 and sys.argv[1] == "stills":
        # python3 s4.py stills OUT_PREFIX t1 t2 ...
        pre = sys.argv[2]
        for tt in sys.argv[3:]:
            for a in ("916", "169"):
                im = still(float(tt), a)
                cv2.imwrite(f"{pre}_{float(tt):05.2f}_{a}.jpg", im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        if check_geometry():
            print("WARNING: geometry problems (see above)")
        d = seq.render(S4, OUT, "film")
        print("S4 duration", d)
