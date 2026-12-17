"""S4 — Poetry / music. Source: Fele Sharab (FS) 4K, 24 fps, act (3700, 2030, 65, 70) inside the
22 px border and the ~120 px rounded corners; clamp=True and z >= 1 everywhere (rotation phases are
checked corner by corner by check_geometry()). Winter: one gentle S-curve contrast lift and a cool
tint over the whole sequence (GRADE), her maroon coat and black hat kept rich.

Seams (none of them a dip to black):
  in    HANDOFF_34: S3's frozen sunlit carpet field (MM #64 @104.40). 3 identical frames, then the
        carpet starts to TURN (cam rot 0 -> 20 deg) while the camera pushes in (916 z 1.9 -> 2.65,
        169 z 4.0 -> 5.3; every rotated window corner stays inside the carpet, nothing of her).
  A     PATTERN LOCK into FS #53 (she sings in front of a painted mandala). The mandala's orange
        rosette ring (right side, x ~.75) arrives THROUGH THE CARPET'S OWN BRIGHT MOTIFS: a sharp luma
        matte of the carpet (motif-scale, ~6 px soft) opens brightest-first, so the carpet's peach
        medallions turn into the mandala's rosettes. The FS window turns with the carpet (same rot
        track) and pushes with it (same zoom curve, rosettes ~ the carpet motifs' size).
        Then the rotation UNWINDS to 0 while the camera pulls back from the ring to her face inside
        the circle: the mandala becomes a halo. The FS camera is locked to the mandala through an
        ECC registration of #53 (person masked out; footage/work/s4/data/track53.json), so the ring
        stays put on screen while she moves. STOP mandala 2.9 (her face in the pale disc; ring text
        locks to the disc: RINGS / TRACKS).
  A>B   HALO -> HAT BRIM, circle to circle: the pale disc (light) around her face becomes the black
        hat (dark) around her face in #21. B's camera is solved per frame so her measured face
        (FACE_B, eyes+mouth) sits on the screen point of her face in A at nearly the same size; the
        hat brim then lands on the halo (brim half-width within ~8% of the disc radius) and the two
        dissolve while they overlap, so the light circle darkens into the hat around one face.
  B>C   RACK FOCUS: B's soft forest (and she) blur away while C's bare trees come out of the same
        blur into sharp lace; her hat stays near the same screen point (C starts zoomed on her hat
        and keeps pulling back). STOP forest 7.4 (she centred, white sky and branch lace above); around
        the stop the camera is locked to the forest (data/track13.json), so only she moves.
  C>D   SKY TO SKY: C tilts up-left into the white sky and branch lace; D (#38, low angle) is born in
        its own clean pale sky right of her and the camera travels across her hat to the guitar neck
        (916: a right-to-left pan sky -> hat -> guitar; 169: the full low-angle composition).
  D>E   MAROON WIPE: push into D's maroon coat; E (#55, the foggy hillside) appears THROUGH the
        maroon first (a matte keyed on the coat's redness, reddest first), then floods the frame.
  out   E drifts LEFT off her into the fog bank (x ~.14-.20, y ~.25); exposure, glow and blur rise
        until the frame is the flat fog: HANDOFF_45 (222,226,231), held for the last 7 frames.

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


def win_geom(aspect, cx, cy, z, rot=0.0):
    """(A, tvec): output px = A @ source px + tvec — exactly seq.window's mapping."""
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
        out = motion_blur(out, aspect, (cx, cy, z, rot), eff_cam(aspect, self.cam(T + 1 / 24, aspect, st), self.clamp))
        am = self.matte(T, aspect, base) if self.matte else None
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
TS_A = pchip([0.30, 1.80, 2.50, 3.30, 4.60], [136.85, 137.50, 138.70, 138.84, 138.875])
A_LOCK = (0.75, 0.45)            # rosette ring, right of her (clear of her hair at every used frame)
A_STOP0 = {"916": (0.4525, 0.500, 1.06), "169": (0.4525, 0.494, 1.10)}
A_STOP1 = {"916": (0.4525, 0.497, 1.09), "169": (0.4525, 0.494, 1.13)}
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
    return ref_to_src(st, *camA_ref(T, a))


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


def matte_luma(keys, soft=0.45, sigma=1.5):
    """Brightest parts of the picture underneath first, at motif scale (the carpet's bright medallions)."""
    def m(T, a, base):
        pr = seq.kf(keys, T, 1)
        if pr >= 1:
            return None
        sm = cv2.resize(base, (base.shape[1] // 4, base.shape[0] // 4), interpolation=cv2.INTER_AREA)
        L = cv2.GaussianBlur(sm.mean(axis=2), (0, 0), sigma)
        lo, hi = np.percentile(L, 3), np.percentile(L, 97)
        L = np.clip((L - lo) / max(1.0, hi - lo), 0, 1)
        mm = np.clip((pr * (1 + soft) - (1 - L)) / soft, 0, 1)
        return cv2.resize(mm.astype(np.float32), (base.shape[1], base.shape[0]), interpolation=cv2.INTER_LINEAR)
    return m


LA = FSLayer("A#53", (136.80, 138.88), (0.30, T_A_END), TS_A, camA,
             matte=matte_luma([(0.35, 0.0), (1.55, 1.0)], soft=0.55, sigma=2.5))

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


LB = FSLayer("B#21", (69.70, 71.25), (3.95, 6.40), TS_B, camB)

# ------------------------------------------------------------------------------------------------
def kfz(keys, T):
    """Like seq.kf for (t, cx, cy, z) keys, but the zoom moves geometrically (even perceived speed)."""
    if T <= keys[0][0]:
        return tuple(keys[0][1:])
    for k0, k1 in zip(keys, keys[1:]):
        if T <= k1[0]:
            u = smooth((T - k0[0]) / (k1[0] - k0[0]))
            return lerp(k0[1], k1[1], u), lerp(k0[2], k1[2], u), glerp(k0[3], k1[3], u)
    return tuple(keys[-1][1:])


def realtime(f0_frame, src_frame):
    """1.0x playback locked to the 24 fps source frame grid: every film frame is a real source frame
    (no optical-flow interpolation at all). Used where the camera or the wind moves too fast for it."""
    return lambda T: src_frame / 24.0 + (T - f0_frame / 24.0)


# C — #13 low angle, she alone among tall bare trees against the white sky (39.85-43.50)
# starts zoomed on her hat where B's hat is on screen (both dark), pulls back to the forest stop, then
# tilts up into the white sky above the branches (reached by 8.75, before D appears)
TS_C = pchip([5.75, 7.00, 7.75, 8.90, 9.15], [39.95, 40.62, 40.83, 41.20, 41.30])   # slow (0.27x) at
                                                       # the stop; never past 41.3 (the source camera rises)
C_KEYS = {"916": [(5.75, 0.40, 0.55, 1.90), (7.00, 0.43, 0.50, 1.06), (7.75, 0.435, 0.50, 1.07),
                  (8.90, 0.30, 0.29, 1.75), (9.15, 0.298, 0.285, 1.78)],
          "169": [(5.75, 0.40, 0.52, 2.60), (7.00, 0.47, 0.50, 1.09), (7.75, 0.47, 0.50, 1.10),
                  (8.90, 0.225, 0.20, 2.60), (9.15, 0.222, 0.195, 2.63)]}


def camC(T, a, st=None):
    """Keys as written until 6.75; from there (eased in over 0.3 s, during the pull-back) they are read
    in the coordinates of the stabilised forest (track13, ref 40.75): the branch lace stands still at the
    stop while she moves. The lock is released slowly across the whole tilt-up (7.8-8.85), so the
    source camera's drift is absorbed into the move instead of jerking."""
    st = TS_C(T) if st is None else st
    cx, cy, z = kfz(C_KEYS[a], T)
    w = smooth((T - 6.75) / 0.3) * (1 - smooth((T - 7.75) / 1.15))   # released slowly inside the tilt
    if w <= 0:
        return cx, cy, z, 0.0
    sx, sy, sz, sr = ref_to_src(st, cx, cy, z, 0.0, TRACK13)
    return lerp(cx, sx, w), lerp(cy, sy, w), glerp(z, sz, w), sr * w


LC = FSLayer("C#13", (39.85, 41.40), (5.75, 9.15), TS_C, camC)

# ------------------------------------------------------------------------------------------------
# D — #38 low angle: hat, coat and the guitar neck against the pale sky. Real time, source frames
# 2355..2398 (98.125-99.917), film frames 209..252: born in clean sky low right of her (no feathers,
# no hair in the window), then 916 pans right-to-left sky -> hat -> guitar neck, 169 falls back from
# the sky onto the whole low-angle composition; both push into the maroon coat.
D_F0 = 209
TS_D = realtime(D_F0, 2355)
D_KEYS = {"916": [(D_F0 / 24, 0.90, 0.68, 1.60), (9.00, 0.895, 0.66, 1.55), (9.55, 0.64, 0.50, 1.04),
                  (10.05, 0.32, 0.50, 1.00), (10.50, 0.36, 0.70, 3.00)],
          "169": [(D_F0 / 24, 0.875, 0.72, 4.00), (9.00, 0.87, 0.70, 3.80), (9.60, 0.47, 0.47, 1.00),
                  (10.00, 0.46, 0.50, 1.03), (10.50, 0.42, 0.66, 3.20)]}
LD = FSLayer("D#38", (98.10, 99.95), (D_F0 / 24, 10.50), TS_D,
             lambda T, a, st=None: kfz(D_KEYS[a], T) + (0.0,))

# ------------------------------------------------------------------------------------------------
# E — #55 the hillside with the fog bank, real time from 143.00 (source frame 3432), film frame 243


def matte_maroon(keys, soft=0.6):
    """The new picture appears first through the reddest (maroon coat) parts of the picture below."""
    def m(T, a, base):
        pr = seq.kf(keys, T, 1)
        if pr >= 1:
            return None
        sm = cv2.resize(base, (base.shape[1] // 4, base.shape[0] // 4), interpolation=cv2.INTER_AREA)
        red = sm[..., 0] - 0.5 * (sm[..., 1] + sm[..., 2])
        R = np.clip(cv2.GaussianBlur(red, (0, 0), 3) / 45.0, 0, 1)
        mm = np.clip((pr * (1 + soft) - (1 - R)) / soft, 0, 1)
        return cv2.resize(mm.astype(np.float32), (base.shape[1], base.shape[0]), interpolation=cv2.INTER_LINEAR)
    return m


E_F0 = 243                       # 10.125 s
TS_E = realtime(E_F0, 3432)      # 143.000 s
E_KEYS = {"916": [(E_F0 / 24, 0.54, 0.64, 2.20), (11.05, 0.53, 0.50, 1.12), (11.95, 0.14, 0.26, 2.00)],
          "169": [(E_F0 / 24, 0.53, 0.56, 1.60), (11.05, 0.50, 0.50, 1.06), (11.95, 0.20, 0.24, 2.60)]}
LE = FSLayer("E#55", (142.98, 145.10), (E_F0 / 24, 12.125), TS_E,
             lambda T, a, st=None: kfz(E_KEYS[a], T) + (0.0,),
             matte=matte_maroon([(E_F0 / 24, 0.0), (10.55, 1.0)]))

# ------------------------------------------------------------------------------------------------
END = 12.375                     # 297 frames; HANDOFF_45 is fully opaque from 12.05 (frames 290-296)
S4 = [
    MM_CLIP,
    clip(LA),
    clip(LB, fx=dict(alpha=[(0.0, 0.0), (0.55, 1.0)], blur=[(1.80, 0), (2.30, 26)])),
    clip(LC, fx=dict(alpha=[(0.05, 0.0), (0.50, 1.0)], blur=[(0.05, 26), (0.95, 0), (2.00, 0), (2.60, 4), (3.15, 3)])),
    clip(LD, fx=dict(alpha=[(0.0, 0.0), (0.40, 1.0)])),
    clip(LE, fx=dict(blur=[(1.00, 0), (1.85, 24)], glow=[(1.00, 0.0), (1.85, 0.12)],
                     gain=[(1.00, 1.0), (1.85, E_GAIN)], tint=[(1.00, 1, 1, 1), (1.85,) + E_TINT])),
    H.clip(H.HANDOFF_45, 11.75, END, fx=dict(alpha=[(0.0, 0.0), (0.30, 1.0)])),
]

STOPS = {"mandala": 2.9, "forest": 7.4}

# text rooms (output px x, y, w, h), measured on the rendered stop frames
TEXT_ROOM = {
    # 916: black turtleneck below her chin (floral lapels at the edges: use the 0.35 vignette);
    # 169: lower right of the mandala, right of her shoulder (moved +120 px off her lapel)
    "mandala": {"916": (90, 1500, 900, 340), "169": (1420, 800, 460, 220)},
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
    if len(sys.argv) > 1 and sys.argv[1] == "check":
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
