"""S6 — The moon (finale). Sources: BG handoff (HANDOFF_56), a generated moon, GE #28, PD #116, PD #25.

One generated night world carries the whole sequence. A single `fn` layer draws, per frame and per aspect:
a night sky (H.NIGHT at the top, lighter toward a horizon that moves with the camera), a star field made
of her own footage (the shells glinting on the dark sand in PD #25: every shell becomes one soft star at
its own position, size, brightness and tint), a procedural moon (fbm maria, soft craters, one rayed crater,
relief shading, limb darkening, a 1-2 px edge glow and a thin corona), and the two pictures composited
INTO that world (never pasted over it).

Seams (none of them a dip to black, none a plain dissolve to a new frame):
  in     HANDOFF_56 (BG 120.84, the stage light condensed into a white disc) is held untouched for 3 frames.
  A      "The light becomes the moon". Over ~1.5 s the cyan stage haze collapses inward onto the disc
         (its falloff length shrinks from 600 px to a thin 8 px corona) and the haze desaturates and cools
         to night; the disc cools from cyan-white to warm silver and a moon surface develops inside it,
         registered exactly (same centre, same radius). The camera pulls back: the moon glides and shrinks
         to its resting place while the stars come up. STOP moon (moon alone, ring text around it).
  A>B    "Tilt down from the moon". The moon stays screen-locked while the sky (stars, horizon glow) slides
         up and GE #28 rises from below: her black hat crown first, then the brim, then her face. Its pale
         day sky is not shown at all: a luminance key turns it into the same generated night (so the top
         edge of the scope picture is invisible), and her silhouette, the far poles and the treeline stay
         as night shapes, rim-lit from the moon's side. The moon then settles above/beside her hat.
         STOP hat (night sky as the text room).
  B>C    "Hat to hat". GE's black fedora (3/4 view) and PD's black hat from behind are tracked, matched in
         screen position and brim width, and dissolve through each other while both are held still on the
         hat; the black coat becomes the red cape (red comes back).
  C      The camera pulls back from the hat (x1.9 / x2.4): her raised hands come into frame, the moonlit
         sea floats in the night with every edge feathered, and the moon glides up between her hands to
         H.MOON_END (Noore Mah homage). The last frame is H.ENDING (PD 186.79 = the frozen frame, cam
         916 (.45,.32,z .62) / 169 (.50,.36,z .86)) and it is held >= H.END_HOLD. STOP hands = last frame.

Revision 2 (after the supervisor's review):
  GE matte   a difference key against a clean plate of the day sky (normalised convolution), not a
             threshold: wisps get a soft, continuous alpha (no boiling), un-mixed foreground (no pale
             fringe); poles and their cross-arms are found as thin straight verticals and inpainted out of
             the luminance before keying; the key only counts near her or in the treeline; her face is
             solid inside an ellipse tracked with the hat (geometric, stable); the rim light is half as
             strong, blurred, and only on her solid silhouette.
  dissolve   in 16:9 the moon rises clear of the brim right after the hat stop (monotone cubic, MOON_LIFT),
             and the moon is drawn last over the mix with an occlusion that hands over from GE to PD
             faster than the pictures cross; GE's rim fades in the first third.
  ending     PD's surround is generated from the picture itself (graded sea, her excluded, edge-extended,
             heavily blurred), so the feathered edges vanish (side bands within ~1 level); the sea sits
             darker than the sky glow, so the horizon reads as a line; a moon glitter path (wave-crest
             high-pass + glints anchored in PD's source space, lit by the real waves) widens with
             perspective and backlights her hat and raised hands; a soft cool rim on her moon-facing edges.
  moon       texture continues past the limb (no dark ring), exact texel registration, 1.5 px smoothstep
             coverage; five varied craters (two rimless); maria shores broken up and density varied.
  output     static TPDF dither (ramped in) breaks 8-bit contours; +0.5 turns render truncation into
             rounding, so the first changes after the untouched handoff frames ease in.

Grades: GE B&W day-for-night = luminance curve (gain .45, gamma 1.25) + cool tint + blue lift, sky replaced.
PD = a highlight-compressing luminance curve applied as a ratio to RGB (chroma kept: the cape and the hat
band stay red, saturation >= 1.0), cool tint on non-red pixels, blue lift. No grain (the global grade adds it).
PD #116's burned subtitle: the clip range 186.10-187.08 is decoded once with clean=True, so the persistence
mask of the whole range also cleans the frozen final frame (a single-frame Source would not). seq.BURN untouched.
"""
import os, sys, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import seq
import handoffs as H

ROOT = "/Users/mosiho/Projects/Moonshid"
WORK = f"{ROOT}/footage/work/s6"
FPS = 24
SIZE = {a: seq.ASPECTS[a]["out"] for a in seq.ASPECTS}          # (w, h)

# ------------------------------------------------------------------ timing (sequence seconds)
T_IN = 3 / FPS            # HANDOFF_56 held untouched (>= H.HOLD_IN)
A_P0, A_P1 = T_IN, 1.55   # disc -> moon transformation
BG_END = 1.80             # the BG handoff clip ends (fully replaced before this)
TILT0, TILT1 = 2.60, 4.55 # B rises from below
B_S0, B_S1 = 138.70, 142.35   # GE #28 clean range (cut at 138.625 and 142.458)
B_F0, B_F1 = 2.60, 7.00       # film time over which B plays (0.83x)
X0, X1 = 6.05, 6.95       # B -> C dissolve (hats matched)
C_F0 = 6.05               # PD #116 starts
SETTLE = 9.90             # everything is static from here (final hold)
END = 11.0                # 264 frames; the last 26 are the identical final frame
C_S0 = 186.10
C_FREEZE = C_S0 + 16 / FPS    # index 16 of the decoded range = the real frame 186.79 = H.ENDING's frozen frame

# ------------------------------------------------------------------ palette
NIGHT = np.float32(H.NIGHT)              # (8, 12, 22) top of the sky
HZ_COL = np.float32((30, 40, 63))        # sky just above the horizon
GROUND = np.float32((5, 8, 14))          # generated ground / sea, far below the horizon
SEA_HZ = np.float32((20, 27, 43))         # generated sea just below the horizon (matches the graded PD sea)
GLOW = np.float32((168, 180, 204))       # moonlight (silver-blue)
MOON_COL = np.float32((246, 240, 226))   # warm silver

# ------------------------------------------------------------------ tracks (fractions of the active picture)
_TR = json.load(open(f"{WORK}/data/track.json"))
_ge = np.array(_TR["GE"])                 # t, brimL, brimR, brimY, crownTop, horizon


def _gs(v, s=6):
    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); k /= k.sum()
    p = np.pad(v, 3 * s, mode="edge")
    return np.convolve(p, k, mode="valid")


GE_T = _ge[:, 0]
GE_HX = _gs((_ge[:, 1] + _ge[:, 2]) / 2)      # brim centre x
GE_HY = _gs(_ge[:, 3])                         # brim widest row
GE_HZ = _gs(_ge[:, 5], 4)                      # treeline
GE_BRIM = float(np.median(_ge[:, 2] - _ge[:, 1]))   # ~.322 of 3840
GE_CROWN = 0.297                               # crown top sits this far above the brim row (measured)
# PD #116 hat, measured by hand on zoomed 4K grids (brim centre x, widest row y, brim width, crown top)
PD_T = np.array([186.10, 186.43, 186.76, 187.04])
PD_HX = np.array([.4605, .451, .444, .4405])
PD_HY = np.array([.280, .285, .285, .293])
PD_BRIM = 0.172
GE_W, GE_H = 3840, 1796
PD_W, PD_H = 3840, 2160
RATIO = (GE_BRIM * GE_W) / (PD_BRIM * PD_W)    # PD scale = GE scale * RATIO puts the brims at equal width


def ge_hat(st):
    return np.interp(st, GE_T, GE_HX) * GE_W, np.interp(st, GE_T, GE_HY) * GE_H


def pd_hat(st):
    return np.interp(st, PD_T, PD_HX) * PD_W, np.interp(st, PD_T, PD_HY) * PD_H


# ------------------------------------------------------------------ the ending (from the contract)
def cam_to_sim(act, aspect, cam):
    """seq.window's (cx, cy, z) -> similarity (s, tx, ty): screen = s * src_px + t."""
    W, Hh = act[0], act[1]
    r = seq.ASPECTS[aspect]["ratio"]; out = SIZE[aspect]
    cx, cy, z = cam
    h = Hh / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    s = out[0] / w
    return s, -(cx * W - w / 2) * s, -(cy * Hh - h / 2) * s


END_SIM = {a: cam_to_sim(H.ACT["PD"], a, H.ENDING["cam"][a][0][1:]) for a in SIZE}
_hx, _hy = pd_hat(C_FREEZE)
END_HAT = {a: (END_SIM[a][0] * _hx + END_SIM[a][1], END_SIM[a][0] * _hy + END_SIM[a][2], END_SIM[a][0]) for a in SIZE}

# ------------------------------------------------------------------ keyframes per aspect
# disc of HANDOFF_56 measured on the rendered handoff (pixels > 240): 916 (542,961) r 272, 169 (962,541) r 218
DISC = {"916": (542.0, 961.0, 272.0), "169": (962.0, 541.0, 218.0)}
# B: brim centre on screen and scale (out px per source px) at the hat stop
B_STOP = {"916": (540.0, 1372.0, 0.55), "169": (880.0, 628.0, 0.56)}
B_RISE = {"916": 900.0, "169": 800.0}        # how far below its stop B starts the tilt
MOON = {
    "916": [(0.0, *DISC["916"]), (T_IN, *DISC["916"]), (1.95, 540, 820, 260), (TILT0 + .9, 540, 820, 260),
            (TILT1 + .3, 540, 800, 205), (X0 + .3, 540, 800, 205), (SETTLE, *H.MOON_END["916"])],
    "169": [(0.0, *DISC["169"]), (T_IN, *DISC["169"]), (1.95, 1260, 480, 230), (TILT0 + .9, 1260, 480, 230),
            (TILT1 + .3, 1300, 395, 190), (X0 + .3, 1300, 395, 190), (SETTLE, *H.MOON_END["169"])],
}


def b_pose(t, a):
    """GE hat (brim centre) screen position and scale."""
    X, Y, s = B_STOP[a]
    up = seq.smooth((t - TILT0) / (TILT1 - TILT0))
    Y = Y + B_RISE[a] * (1 - up)
    if t > X0:   # during the dissolve B follows C's pull-back, hats locked together
        cx, cy, cs = c_pose(t, a)
        return cx, cy, cs / RATIO
    return X, Y, s


def c_pose(t, a):
    """PD hat (brim centre) screen position and scale: matched to B at X0, pulls back to the ending."""
    X, Y, s = B_STOP[a]
    s0 = s * RATIO
    Xe, Ye, se = END_HAT[a]
    u = seq.smooth((t - (X0 + .35)) / (SETTLE - (X0 + .35)))
    ls = np.log(s0) + (np.log(se) - np.log(s0)) * u
    return X + (Xe - X) * u, Y + (Ye - Y) * u, float(np.exp(ls))


# round 2: the hat stop RESTS on the real frame 3391 (141.2917 s; Source index 62): clean 3/4 profile, the
# eye open under the brim, lips closed, the calmest stretch of the shot. Held exactly over STOP +-0.4 s
# (<= 1 px/frame). B's time is a C1 cubic: from B_S0 at the 0.83x of round 1 into the rest, and slowly on
# (0.43x) through the hat-to-hat dissolve (hats stay registered: the poses read ge_hat(b_time(t))).
B_REST = B_S0 + 62 / FPS                 # 141.2833
B_HOLD = (5.20, 6.00)
FACE_KEY = 1.0                           # strength of the moon key on her face at the hat stop
B_OUT = (7.00, B_REST + 0.50)            # (film t, source t) where B ends (it is gone after X1 = 6.95)


def _herm(t, t0, t1, y0, m0, y1, m1):
    L = t1 - t0; u = (t - t0) / L
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * y0 + (u ** 3 - 2 * u ** 2 + u) * L * m0
            + (-2 * u ** 3 + 3 * u ** 2) * y1 + (u ** 3 - u ** 2) * L * m1)


def b_time(t):
    m0 = (B_S1 - B_S0) / (B_F1 - B_F0)                 # round 1's constant rate, kept at B's first frame
    if t <= B_F0:
        return B_S0
    if t < B_HOLD[0]:
        return _herm(t, B_F0, B_HOLD[0], B_S0, m0, B_REST, 0.0)
    if t <= B_HOLD[1]:
        return B_REST
    if t < B_OUT[0]:
        m1 = (B_OUT[1] - B_REST) / (B_OUT[0] - B_HOLD[1])
        return _herm(t, B_HOLD[1], B_OUT[0], B_REST, 0.0, B_OUT[1], m1)
    return B_OUT[1]


def c_time(t):
    u = min(1, max(0, (t - C_F0) / (SETTLE - C_F0)))
    return C_S0 + (C_FREEZE - C_S0) * (1 - (1 - u) ** 2)


# 16:9: right after the hat stop the moon rises clear of the brim, so during the hat-to-hat dissolve no
# (half-faded) brim crosses it; then it glides on to MOON_END. Monotone cubic through the keys (no hitch).
MOON_LIFT = {"169": [(4.85, 1300, 395, 190), (5.60, 1300, 395, 190), (6.35, 1338, 298, 181),
                     (SETTLE, *H.MOON_END["169"])]}


def _pchip(keys, t):
    """Fritsch-Carlson monotone cubic Hermite through keys [(t, v...)], per component."""
    k = np.array(keys, float); T = k[:, 0]; V = k[:, 1:]
    i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2))
    h = np.diff(T)[:, None]; dl = np.diff(V, axis=0) / h
    m = np.zeros_like(V)
    for j in range(1, len(T) - 1):
        a, b = dl[j - 1], dl[j]
        w1, w2 = 2 * h[j] + h[j - 1], h[j] + 2 * h[j - 1]
        m[j] = np.where(a * b > 0, (w1 + w2) / (w1 / np.where(a == 0, 1, a) + w2 / np.where(b == 0, 1, b)), 0)
    u = (t - T[i]) / h[i]
    h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
    return tuple(float(x) for x in h00 * V[i] + h10 * h[i] * m[i] + h01 * V[i + 1] + h11 * h[i] * m[i + 1])


def moon_at(t, a):
    if a in MOON_LIFT and MOON_LIFT[a][1][0] <= t <= SETTLE:
        return _pchip(MOON_LIFT[a], t)
    return seq.kf(MOON[a], t)


def horizon_b(t, a):
    bX, bY, bs = b_pose(t, a)
    st = b_time(t)
    return bY + bs * (np.interp(st, GE_T, GE_HZ) * GE_H - ge_hat(st)[1])


def horizon_c(t, a):
    cX, cY, cs = c_pose(t, a)
    return cY + cs * (0.20 * PD_H - pd_hat(c_time(t))[1])


def horizon_y(t, a):
    """Screen y of the horizon (drives the sky gradient and the star slide)."""
    bX, bY, bs = b_pose(t, a)
    st = b_time(t)
    hb = bY + bs * (np.interp(st, GE_T, GE_HZ) * GE_H - ge_hat(st)[1])
    if t <= X0:
        return hb
    cX, cY, cs = c_pose(t, a)
    hc = cY + cs * (0.20 * PD_H - pd_hat(c_time(t))[1])
    return hb + (hc - hb) * seq.smooth((t - X0) / (X1 - X0))


# ------------------------------------------------------------------ the moon (procedural)
_MOON = {}


def moon_texture(N=1024, seed=11):
    if "tex" in _MOON:
        return _MOON["tex"]
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    u = (xx + .5) / N * 2 - 1; v = (yy + .5) / N * 2 - 1
    rho = np.sqrt(u * u + v * v)

    def fbm(octs, base, pers):
        acc = np.zeros((N, N), np.float32); amp = 1.0; tot = 0.0
        for o in range(octs):
            n = int(base * 2 ** o)
            g = rng.standard_normal((n, n)).astype(np.float32)
            acc += amp * cv2.resize(g, (N, N), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= pers
        return acc / tot

    m = fbm(4, 2, .5)
    m = (m - m.mean()) / m.std()
    # maria: big dark seas, heavier on the upper left / left (like the real near side). Their shores are
    # broken up by a finer fbm and their density varies (a second, independent fbm), so no flat blobs.
    bias = (0.9 * np.exp(-((u + .30) ** 2 + (v + .22) ** 2) / .16) + .55 * np.exp(-((u - .28) ** 2 + (v + .30) ** 2) / .07)
            + .45 * np.exp(-((u + .45) ** 2 + (v - .30) ** 2) / .06) + .35 * np.exp(-((u - .05) ** 2 + (v - .05) ** 2) / .03))
    m2 = fbm(4, 7, .55); m2 = (m2 - m2.mean()) / m2.std()
    m3 = fbm(3, 16, .6); m3 = (m3 - m3.mean()) / m3.std()
    maria = np.clip((m * .40 + m2 * .28 + m3 * .16 + bias * .85 - .30) / .55, 0, 1) ** 1.15
    maria = cv2.GaussianBlur(maria, (0, 0), 3.5)
    dens = fbm(3, 4, .5); dens = np.clip((dens - dens.mean()) / dens.std() * .35 + .72, .35, 1.0)
    maria = maria * dens
    tone = 0.75 + 0.25 * np.clip(fbm(3, 5, .5) * 1.5 + .5, 0, 1)
    alb = 0.95 - 0.42 * maria * tone + 0.035 * fbm(5, 10, .6) * (1 - .5 * maria) + 0.012 * fbm(2, 90, .5)
    height = 0.15 * fbm(4, 10, .5)
    # five craters, each its own size, rim softness and brightness (two of them rimless, just a soft floor)
    for (cx, cy, R, rimb, soft, floor) in ((.32, -.18, .040, .030, .55, .10), (-.12, .30, .022, .020, .40, .08),
                                           (.48, .30, .016, .0, .5, .12), (-.40, -.42, .030, .012, .75, .07),
                                           (.05, -.50, .012, .0, .5, .10)):
        q = np.sqrt((u - cx) ** 2 + (v - cy) ** 2) / R
        alb += rimb * np.exp(-((q - 1) / soft) ** 2) + rimb * .5 * np.exp(-((q - 1.7) / (soft * 1.4)) ** 2)
        height += -floor * np.exp(-(q / .85) ** 4) + floor * .6 * np.exp(-((q - 1) / (soft * .6)) ** 2)
    # bright rayed craters (Tycho-like low centre, Copernicus-like left of centre)
    for (cx, cy, nrays, amp) in ((.10, .62, 9, .10), (-.22, .02, 7, .05)):
        d = np.sqrt((u - cx) ** 2 + (v - cy) ** 2); ang = np.arctan2(v - cy, u - cx)
        rays = cv2.GaussianBlur(np.clip(np.cos(ang * nrays + 1.3) * np.cos(ang * (nrays - 4) - .4), 0, 1) ** 2, (0, 0), 5)
        alb += amp * np.exp(-(d / .028) ** 2) + amp * .35 * rays * np.exp(-d / .35) * (d > .025)
    # gentle relief, light slightly from the upper right (matches the light on her face in GE #28)
    hb = cv2.GaussianBlur(height, (0, 0), 1.5)
    gx = cv2.Sobel(hb, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hb, cv2.CV_32F, 0, 1, ksize=3)
    shade = 1 + 0.7 * (gx * .55 - gy * .35)
    mu = np.sqrt(np.clip(1 - rho * rho, 0, 1))
    limb = 0.76 + 0.24 * mu ** 0.5
    lum = np.clip(alb * shade * limb, 0, 1.1)
    # outside the disc the texture continues the limb value (never black), so the bilinear lookup at the
    # limb cannot pull in a dark ring; the disc edge itself is drawn by the analytic coverage in draw_moon
    lum = np.where(rho > .985, np.float32(np.median(lum[(rho > .95) & (rho < .985)])), lum)
    tex = (lum[..., None] * (MOON_COL / 255)[None, None, :]).astype(np.float32)
    _MOON["tex"] = tex
    return tex


def draw_moon(img, mx, my, mr, alpha=1.0, mask=None):
    """Composite the moon disc (matte surface, 1-2 px soft edge glow) onto img in place."""
    if alpha <= 0:
        return
    tex = moon_texture()
    Hh, W = img.shape[:2]
    R = int(np.ceil(mr)) + 3
    x0, y0 = int(np.floor(mx)) - R, int(np.floor(my)) - R
    x1, y1 = x0 + 2 * R + 1, y0 + 2 * R + 1
    if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= Hh:
        return
    # map the texture (unit disc) to the exact sub-pixel moon
    sc = 2 * mr / tex.shape[0]
    k = max(1, int(1 / sc)) if sc < 1 else 1
    t2 = tex
    if k > 1:
        t2 = cv2.resize(tex, (tex.shape[1] // k, tex.shape[0] // k), interpolation=cv2.INTER_AREA)
    se = sc * k                                                   # screen px per texel (texel centres exact)
    M = np.float32([[se, 0, mx - mr + se / 2 - x0], [0, se, my - mr + se / 2 - y0]])
    patch = cv2.warpAffine(t2, M, (2 * R + 1, 2 * R + 1), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * 255
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    a = np.clip((mr - d) / 1.5 + .5, 0, 1)
    a = a * a * (3 - 2 * a)                                       # 1.5 px smoothstep coverage at the limb
    edge = np.clip(1 - np.abs(d - mr) / 2.2, 0, 1) ** 2 * .35   # 1-2 px soft edge glow
    cx0, cy0 = max(0, -x0), max(0, -y0)
    cx1, cy1 = (2 * R + 1) - max(0, x1 - W), (2 * R + 1) - max(0, y1 - Hh)
    sl = (slice(y0 + cy0, y0 + cy1), slice(x0 + cx0, x0 + cx1))
    a = a[cy0:cy1, cx0:cx1, None] * alpha
    if mask is not None:
        a = a * mask[sl][..., None]
    p = patch[cy0:cy1, cx0:cx1]
    base = img[sl]
    out = base * (1 - a) + p * a
    e = edge[cy0:cy1, cx0:cx1, None] * alpha
    if mask is not None:
        e = e * mask[sl][..., None]
    out = 255 - (255 - out) * (255 - GLOW * e) / 255
    img[sl] = out


# ------------------------------------------------------------------ the star field (PD #25 shells)
_STARS = {}


def star_points():
    """Every shell of PD #25 (41.90 and 42.30, above the subtitle band) -> (x, y, size, bright, r, g, b)."""
    path = f"{WORK}/data/stars.npy"
    if os.path.exists(path):
        return np.load(path)
    pts = []
    for k, t in enumerate((41.90, 42.30)):
        S = seq.Source(H.PD, H.ACT["PD"], t, t, clean=False)
        f = S.frames[0][:int(.80 * PD_H)]
        L = f.max(axis=2)
        n, lab, st, cen = cv2.connectedComponentsWithStats((L > 165).astype(np.uint8), 8)
        for i in range(1, n):
            area = st[i, cv2.CC_STAT_AREA]
            if area < 25:
                continue
            m = lab[st[i, 1]:st[i, 1] + st[i, 3], st[i, 0]:st[i, 0] + st[i, 2]] == i
            c = f[st[i, 1]:st[i, 1] + st[i, 3], st[i, 0]:st[i, 0] + st[i, 2]][m].astype(np.float32)
            top = c[c.sum(axis=1) >= np.percentile(c.sum(axis=1), 70)].mean(axis=0)
            pts.append((cen[i][0] / PD_W, cen[i][1] / (.80 * PD_H), area, top.max() / 255, *(top / max(1, top.max())), k))
    pts = np.array(pts, np.float32)
    np.save(path, pts)
    return pts


def star_canvas(a):
    """Two star layers (for a slow alternating twinkle), tall enough for the tilt slide."""
    if a in _STARS:
        return _STARS[a]
    pts = star_points()
    W, Hh = SIZE[a]
    CW, CH = W + 240, Hh + 2400
    tw = CW; th = int(tw * (.80 * PD_H) / PD_W)                   # one shell field per tile
    layers = [np.zeros((CH, CW, 3), np.float32) for _ in range(2)]
    rng = np.random.default_rng(5)
    ty = 0; j = 0
    while ty < CH:
        src = pts[pts[:, 7] == (j % 2)]
        fx, fy = (j // 2) % 2 == 1, (j % 3) == 1          # flips so tiles never repeat visibly
        for p in src:
            x = (1 - p[0]) if fx else p[0]; y = (1 - p[1]) if fy else p[1]
            x = (x * tw + j * 173) % CW; y = ty + y * th
            if y >= CH:
                continue
            sz = float(np.clip(.45 + 1.1 * np.sqrt(p[2] / 3000), .45, 1.6))
            br = float(np.clip(p[3], 0, 1)) ** 1.6
            col = np.float32(p[4:7]) * .5 + np.float32((.86, .9, 1.0)) * .5
            lay = layers[int(rng.integers(0, 2))]
            R = int(np.ceil(sz * 3)) + 1
            xi, yi = int(x), int(y)
            ys, xs = np.mgrid[yi - R:yi + R + 1, xi - R:xi + R + 1]
            g = np.exp(-((xs - x) ** 2 + (ys - y) ** 2) / (2 * sz * sz)).astype(np.float32)
            ok = (ys >= 0) & (ys < CH) & (xs >= 0) & (xs < CW)
            lay[ys[ok], xs[ok]] += (g[ok][:, None] * col[None, :]) * 255 * br
        ty += th; j += 1
    _STARS[a] = [np.clip(l, 0, 255) for l in layers]
    return _STARS[a]


def drift(t):
    """Slow star drift that comes to rest exactly at SETTLE (no pop in the final hold)."""
    u = min(t, SETTLE) / SETTLE
    return SETTLE * np.sin(np.pi / 2 * u) * 2 / np.pi


# ------------------------------------------------------------------ sky
def sky(t, a, moon, hz, star_a):
    W, Hh = SIZE[a]
    y = np.arange(Hh, dtype=np.float32)[:, None]
    D = .42 * Hh
    up = np.exp(-np.clip(hz - y, 0, None) / D)                 # 1 at the horizon, -> 0 high up
    below = np.clip((y - hz) / 90 + .5, 0, 1)
    below = below * below * (3 - 2 * below)
    col = NIGHT + (HZ_COL - NIGHT) * up[..., None]
    deep = 1 - np.exp(-np.clip(y - hz, 0, None) / (.30 * Hh))
    gcol = SEA_HZ + (GROUND - SEA_HZ) * deep[..., None]
    col = col * (1 - below[..., None]) + gcol * below[..., None]
    img = np.repeat(col, W, axis=1).astype(np.float32)          # (H, W, 3)
    mx, my, mr = moon
    xx = np.arange(W, dtype=np.float32)[None, :]
    d = np.sqrt((xx - mx) ** 2 + (y - my) ** 2)
    dd = np.clip(d - mr, 0, None)
    glow = .16 * np.exp(-dd / (.75 * mr)) + .30 * np.exp(-dd / (.035 * mr + 3))
    # stars: her shells, screened on, hidden near the moon and below the horizon
    if star_a > 0:
        L0, L1 = star_canvas(a)
        dx = 6.0 * drift(t); dy = -(hz - HZ_REF[a]) + 3.0 * drift(t)
        tw = .5 + .5 * np.sin(t * 2.1) * (1 - seq.smooth((t - SETTLE + 1.2) / 1.2))
        st = L0 * (.75 + .25 * tw) + L1 * (1 - .25 * tw)
        M = np.float32([[1, 0, -120 - dx], [0, 1, -1200 - dy]])
        st = cv2.warpAffine(st, M, (W, Hh), flags=cv2.INTER_LINEAR)
        vis = star_a * (1 - np.clip(glow * 3.2, 0, 1)) * (1 - below) * np.clip((hz - y) / 160, 0, 1)
        stv = st * vis[..., None]
        img = 255 - (255 - img) * (255 - stv) / 255
    img += GLOW * (glow * (1 - (d < mr)))[..., None] * 255 / 255 * 1.0
    return img, glow


# ------------------------------------------------------------------ pictures
def place(img, s, tx, ty, size, border=cv2.BORDER_CONSTANT):
    """Similarity warp, source px -> output px (screen = s * src + t), area-filtered when shrinking."""
    M = np.float32([[s, 0, tx], [0, s, ty]])
    flag = cv2.INTER_CUBIC
    if s < 1:
        k = max(1, int(1 / s))
        if k > 1:
            img = cv2.resize(img, (img.shape[1] // k, img.shape[0] // k), interpolation=cv2.INTER_AREA)
            M[:, :2] *= k
        flag = cv2.INTER_LINEAR
    return cv2.warpAffine(img, M, size, flags=flag, borderMode=border, borderValue=0)


_SRC = {}


def source(name):
    if name not in _SRC:
        if name == "GE":
            _SRC[name] = seq.Source(H.GE, H.ACT["GE"], B_S0, B_S1)
        else:
            _SRC[name] = seq.Source(H.PD, H.ACT["PD"], C_S0, 187.08, clean=True)
    return _SRC[name]


# ------------------------------------------------------------------ GE #28: a soft, temporally stable matte
_GEM = {}
_EL = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


def _normconv(v, w, sig):
    return cv2.GaussianBlur(v * w, (0, 0), sig), cv2.GaussianBlur(w, (0, 0), sig)


def ge_matte(st):
    """Matte of GE #28 at source half resolution (898 x 1920), computed once per source time (both aspects).

    The day sky is a smooth bright plate, so her coverage comes from her difference to a clean plate of that
    sky (a difference key, not a threshold): hair wisps get a partial, continuous alpha that does not boil.
      plate   sky estimated by normalised convolution of the pale-sky pixels (clouds included), two scales
      poles   thin straight vertical dark structures above the treeline (+ their cross-arms) are inpainted out
              of the luminance before keying, so no pole or wire survives, not even behind her hair
      gate    the key only counts near her (her solid core, dilated) or in the treeline band; wires and
              far poles cannot come back
      face    holes of her closed silhouette that are clearly darker than the sky (her lit face) are solid
      F       the foreground luminance is un-mixed from the plate, so wisps carry no pale sky fringe
    Returns alpha_h, plate_h, solid_h (half res), sil_q (her closed silhouette, quarter res, for the rim
    light) and the full-resolution luminance (her face keeps its full detail)."""
    key = round(float(st), 5)
    if key in _GEM:
        return _GEM[key]
    if len(_GEM) > 3:
        _GEM.clear()
    f = source("GE").at(st)
    Lh = cv2.resize(f, (1920, 898), interpolation=cv2.INTER_AREA).astype(np.float32).mean(axis=2)
    Lq = cv2.resize(Lh, (960, 449), interpolation=cv2.INTER_AREA)
    hq = float(np.interp(st, GE_T, GE_HZ)) * 449                  # treeline row (quarter res)
    yq = np.arange(449, dtype=np.float32)[:, None]
    skyc = ((Lq > 165) & (yq < hq - 16)).astype(np.float32)
    n1, w1 = _normconv(Lq, skyc, 14)
    n2, w2 = _normconv(Lq, skyc, 70)
    p2 = n2 / np.maximum(w2, 1e-4)
    p2 = np.where(w2 > 1e-3, p2, float(np.median(Lq[skyc > 0])) if skyc.sum() else 225.0)
    k1 = np.clip(w1 / .2, 0, 1)
    plate = n1 / np.maximum(w1, 1e-4) * k1 + p2 * (1 - k1)
    D = Lq < plate - 22
    zone = yq < hq - 14
    core = cv2.morphologyEx((D & zone).astype(np.uint8), cv2.MORPH_OPEN, _EL(9))
    n, lab, stt, _ = cv2.connectedComponentsWithStats(core, 8)
    her = np.zeros_like(core)
    for i in range(1, n):
        if stt[i, cv2.CC_STAT_AREA] > 3000:
            her[lab == i] = 1
    herd = cv2.dilate(her, _EL(5))
    # ---- poles: narrow, straight, vertical dark runs above the treeline, plus their cross-arms
    Dz = (D & (yq < hq + 2)).astype(np.uint8)
    V = cv2.morphologyEx(Dz, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 21)))
    narrow = V & (1 - cv2.morphologyEx(V, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (7, 1)))) & (1 - herd)
    n, lab, stt, _ = cv2.connectedComponentsWithStats(narrow, 8)
    pole = np.zeros_like(Dz)
    far = 1 - cv2.dilate(her, _EL(31))
    for i in range(1, n):
        x, y, w, h = stt[i, :4]
        tall = h >= 20 and w <= 7 and y < hq - 10
        short = 9 <= h < 20 and w <= 4 and y + h > hq - 16 and far[y + h // 2, x + w // 2]   # far pole tops
        if tall or short:
            pole[lab == i] = 1
            a0, a1 = max(0, y - 3), int(min(hq + 2, y + .35 * h + 3))
            b0, b1 = max(0, x - 11), min(960, x + w + 11)
            pole[a0:a1, b0:b1] |= (Dz[a0:a1, b0:b1] & (1 - herd[a0:a1, b0:b1]))
            c0, c1 = max(0, x - 1), min(960, x + w + 1)              # and its foot, down into the trees
            r1 = int(min(449, hq + 8))
            pole[y:r1, c0:c1] |= (1 - herd[y:r1, c0:c1])
    if pole.any():
        ph = cv2.dilate(cv2.resize(pole, (1920, 898), interpolation=cv2.INTER_NEAREST), _EL(5))
        L8 = np.clip(Lh, 0, 255).astype(np.uint8)
        fill = cv2.inpaint(L8, ph, 4, cv2.INPAINT_TELEA).astype(np.float32)
        Lh = np.where(ph > 0, fill, Lh)
    # ---- her closed silhouette and its face holes
    raw = (D & zone).astype(np.uint8) & cv2.dilate(her, _EL(11))
    sil = cv2.morphologyEx(raw | her, cv2.MORPH_CLOSE, _EL(15))
    ff = (1 - sil).astype(np.uint8); msk = np.zeros((451, 962), np.uint8)
    cv2.floodFill(ff, msk, (0, 0), 2)
    holes = (ff == 1).astype(np.uint8)
    n, lab, stt, _ = cv2.connectedComponentsWithStats(holes, 8)
    face = np.zeros_like(holes)
    for i in range(1, n):
        m = lab == i
        if float((plate - Lq)[m].mean()) > 30:
            face[m] = 1
    sil_q = cv2.GaussianBlur((sil | face).astype(np.float32), (0, 0), 1.5)
    # ---- alpha (half res)
    up = lambda v: cv2.resize(v, (1920, 898), interpolation=cv2.INTER_LINEAR)
    plate_h = up(plate)
    yh = np.arange(898, dtype=np.float32)[:, None]
    a_raw = (plate_h - Lh) / np.maximum(plate_h - 26, 40)
    a_l = np.clip((a_raw - .13) / .78, 0, 1)
    near = up(cv2.GaussianBlur(cv2.dilate(her, _EL(31)).astype(np.float32), (0, 0), 5))
    tree = np.clip((yh - (2 * hq - 30)) / 16, 0, 1)
    alpha = a_l * np.maximum(np.clip(near * 1.3, 0, 1), tree)
    force = np.clip((yh - (2 * hq + 8)) / 8, 0, 1) * np.clip((plate_h - Lh - 10) / 25, 0, 1)
    face_h = cv2.GaussianBlur(up(face.astype(np.float32)), (0, 0), 1.5)
    # her lit face is solid (its highlights are nearly as bright as the sky, so no luma key can hold them):
    # an ellipse tracked with the hat (measured on 6 frames over the whole range), inside her closed
    # silhouette only, so the open sky past her profile stays keyed. Geometric, hence perfectly stable.
    sil_h = cv2.GaussianBlur(up(sil.astype(np.float32)), (0, 0), 1.5)
    hx, hy = ge_hat(st); bw = GE_BRIM * GE_W
    ell = np.zeros((898, 1920), np.uint8)
    cv2.ellipse(ell, (int(round((hx + .12 * bw) / 2)), int(round((hy + .285 * bw) / 2))),
                (int(.145 * bw / 2), int(.255 * bw / 2)), -8, 0, 360, 1, -1)
    ell = cv2.GaussianBlur(ell.astype(np.float32), (0, 0), 4)
    solid = np.maximum(face_h, ell * sil_h)          # only her face keeps its real luminance
    alpha = np.maximum(np.maximum(alpha, solid), force)
    _GEM[key] = (alpha.astype(np.float32), plate_h.astype(np.float32), solid.astype(np.float32), sil_q,
                 f.astype(np.float32).mean(axis=2))
    return _GEM[key]


def picture_B(t, a, moon, rim_k=1.0):
    """GE #28 day-for-night. Returns (graded picture, her coverage) in screen space; the sky is composited by
    the caller, so the moon can be drawn last with the right occlusion."""
    W, Hh = SIZE[a]
    st = b_time(t)
    X, Y, s = b_pose(t, a)
    hx, hy = ge_hat(st)
    tx, ty = X - s * hx, Y - s * hy
    alpha_h, plate_h, solid_h, sil_q, Lf = ge_matte(st)
    hp = lambda v: place(v, 2 * s, tx + .5 * s, ty + .5 * s, (W, Hh), cv2.BORDER_REPLICATE)
    A = np.clip(hp(alpha_h), 0, 1)
    P = hp(plate_h)
    sol = np.clip(hp(solid_h), 0, 1)
    L = place(Lf, s, tx, ty, (W, Hh), cv2.BORDER_REPLICATE)
    # foreground luminance: her face keeps the real pixels; elsewhere (hair, hat, coat, trees) it is
    # un-mixed from the plate and kept dark (wisps, hat and hair edges carry no pale sky)
    Fu = np.clip((L - (1 - A) * P) / np.maximum(A, .03), 0, 70)
    F = sol * L + (1 - sol) * np.minimum(Fu, L)
    y = np.arange(Hh, dtype=np.float32)[:, None]
    # crown cap: the scope picture's top edge may clip the crown by a few px; the replicated top row
    # continues just as far as the true crown top, then stops (2 px soft)
    crown_top = Y - s * GE_CROWN * GE_H
    lim = min(ty, crown_top) - 1.0
    A = A * np.clip((y - lim) / 2 + .5, 0, 1)
    hz = ty + s * np.interp(st, GE_T, GE_HZ) * GE_H
    below = np.clip((y - (hz - 6)) / 12, 0, 1)
    g = .45 * 255 * (F / 255) ** 1.25
    g = g * (1 - .55 * below)
    pic = g[..., None] * np.float32((.80, .90, 1.15)) + np.float32((2, 4, 9))
    # round 2 fix: a soft cool moon key on her face around the hat stop, so the stop shows her eye and gaze,
    # not only a hat. Geometric (the face ellipse tracked with the hat, as in ge_matte), feathered wide,
    # inside her coverage only; a gentle shoulder curve on the real face luminance (nothing clips). It
    # rises over 4.90-5.20 and lets go over 6.00-6.35, i.e. inside STOP +-0.75 s, all of it before / during
    # the hat-to-hat dissolve.
    kt = FACE_KEY * seq.smooth((t - 4.90) / .30) * (1 - seq.smooth((t - 6.00) / .35))
    if kt > 0:
        bw = GE_BRIM * GE_W
        fe = np.zeros((Hh, W), np.float32)
        cv2.ellipse(fe, (int(round(X + s * .10 * bw)), int(round(Y + s * .27 * bw))),
                    (int(s * .17 * bw), int(s * .27 * bw)), -8, 0, 360, 1.0, -1)
        fe = cv2.GaussianBlur(fe, (0, 0), s * .09 * bw) * np.clip(A, 0, 1)
        gf = 195 * (1 - np.exp(-F / 60))
        gf = gf * (1 - .55 * below)
        lit = gf[..., None] * np.float32((.90, .97, 1.10)) + np.float32((2, 4, 9))
        k = (kt * fe)[..., None]
        pic = pic * (1 - k) + lit * k
    # a soft rim of moonlight on her (closed silhouette, never on wisps, poles or trees), on the edges facing
    # the moon only, low and blurred so it never draws an outline
    if rim_k > 0:
        sil = place(sil_q, 4 * s, tx + 1.5 * s, ty + 1.5 * s, (W, Hh), cv2.BORDER_REPLICATE)
        sil = sil * np.clip((y - lim) / 2 + .5, 0, 1) * (1 - below)
        band = sil * (1 - cv2.GaussianBlur(sil, (0, 0), 3.0))
        gy, gx = np.gradient(cv2.GaussianBlur(sil, (0, 0), 5))
        mx, my, mr = moon
        xx = np.arange(W, dtype=np.float32)[None, :]
        vx, vy = mx - xx, my - y
        nrm = np.sqrt(vx * vx + vy * vy) + 1e-3
        gn = np.sqrt(gx * gx + gy * gy) + 1e-6
        face = np.clip(-(gx * vx + gy * vy) / (gn * nrm), 0, 1)
        solid = np.clip((cv2.erode(A, np.ones((5, 5), np.uint8)) - .75) / .2, 0, 1)   # never on thin hair
        rim = cv2.GaussianBlur(band * face * solid, (0, 0), 2.0) * .75 * rim_k
        pic += rim[..., None] * np.float32((150, 160, 182))
    return pic, A


# ------------------------------------------------------------------ PD #116
def grade_pd(f):
    """Night grade of PD (float RGB): highlight-compressing luminance curve applied as a ratio (chroma kept),
    cool tint off the red, skin kept warm. (The caller pushes the sea darker than the sky glow.)"""
    Y_ = (f[..., 0] * .2126 + f[..., 1] * .7152 + f[..., 2] * .0722) / 255
    Yp = .40 * Y_ / (1 + 2 * Y_)
    pic = f * (Yp / np.maximum(Y_, .004))[..., None]
    red = np.clip((f[..., 0] - np.maximum(f[..., 1], f[..., 2])) / (f[..., 0] + 8) * 3, 0, 1)[..., None]
    pic = pic * (np.float32((.72, .88, 1.18)) * (1 - red) + np.float32((1.32, .98, .96)) * red)
    pic += np.float32((2, 4, 10)) * (1 - red)
    warm = np.clip((f[..., 0] - f[..., 2]) / (f[..., 0] + 8) * 3.5, 0, 1)[..., None] * (1 - red)
    pic = pic * (1 + .75 * warm)                                  # her hands keep their skin
    sea = (1 - red) * (1 - warm) * np.clip((Y_[..., None] - .30) / .15, 0, 1)
    return pic, Y_, red[..., 0], warm[..., 0], sea[..., 0]


SEA_DARK = .32
_SPARK = {}


def spark_tex():
    """Short horizontal glints in PD's source space (quarter res): placed with the picture, so they ride the
    real sea through the pull-back; lit only where the real waves are bright."""
    if "t" not in _SPARK:
        rng = np.random.default_rng(31)
        n = rng.random((540, 960)).astype(np.float32)
        d = (n > .9955).astype(np.float32) * rng.uniform(.35, 1.0, (540, 960)).astype(np.float32)
        d = cv2.filter2D(d, -1, np.ones((1, 7), np.float32) / 3.0)
        _SPARK["t"] = np.clip(cv2.GaussianBlur(d, (0, 0), sigmaX=1.2, sigmaY=.45), 0, 1.0)
    return _SPARK["t"]
GLIT = .60


def pd_her(Y_, red, warm, inside):
    """Her (hat, hair, cape, sleeves, hands) as one soft mask: the largest connected dark/red/skin region
    inside the placed picture."""
    Hh, W = Y_.shape
    b = (((Y_ < .30) | (red > .5) | (warm > .5)) & inside).astype(np.uint8)
    sb = cv2.resize(b, (W // 2, Hh // 2), interpolation=cv2.INTER_AREA)
    sb = cv2.morphologyEx(sb, cv2.MORPH_CLOSE, _EL(5))
    n, lab, stt, _ = cv2.connectedComponentsWithStats(sb, 8)
    if n <= 1:
        return np.zeros((Hh, W), np.float32)
    i = 1 + int(np.argmax(stt[1:, cv2.CC_STAT_AREA]))
    keep = lab == i
    # her hands may be cut off from the sleeves at the wrists: keep sizeable skin components too
    ws = cv2.resize((warm > .5).astype(np.uint8), (W // 2, Hh // 2), interpolation=cv2.INTER_AREA)
    for j in range(1, n):
        if j != i and stt[j, cv2.CC_STAT_AREA] > 120 and ws[lab == j].mean() > .25:
            keep |= lab == j
    big = cv2.resize(keep.astype(np.float32), (W, Hh), interpolation=cv2.INTER_LINEAR)
    return np.clip(cv2.GaussianBlur(big, (0, 0), 1.2) * 1.0, 0, 1) * np.maximum(b, cv2.GaussianBlur(b.astype(np.float32), (0, 0), 1.0))


def picture_C(t, a, skyimg, moon):
    """PD #116 day-for-night, floating in the night world. Its surround is generated FROM the picture (the
    graded sea, her masked out, edge-extended and heavily blurred), so the feathered edges are invisible; a
    moon glitter path lies on the sea, she gets a cool rim on the edges facing the moon."""
    W, Hh = SIZE[a]
    st = c_time(t)
    X, Y, s = c_pose(t, a)
    hx, hy = pd_hat(st)
    tx, ty = X - s * hx, Y - s * hy
    fr = source("PD").at(st)
    f = place(fr, s, tx, ty, (W, Hh)).astype(np.float32)
    pic, Y_, red, warm, sea = grade_pd(f)
    xx = np.arange(W, dtype=np.float32)[None, :]
    y = np.arange(Hh, dtype=np.float32)[:, None]
    inside = (xx >= tx + 2) & (xx < tx + s * PD_W - 2) & (y >= ty + 2) & (y < ty + s * PD_H - 2)
    her_m = pd_her(Y_, red, warm, inside)
    # everything but her (one robust connected mask, so her soft out-of-focus edges get no halo) is pushed
    # darker than the sky glow, so the horizon reads; she catches more of the moonlight: lift her a little
    hm3 = her_m[..., None]
    pic = pic * (1 - SEA_DARK * (1 - hm3)) * (1 + .40 * hm3) * (1 + .45 * (warm * her_m)[..., None])
    xx = np.arange(W, dtype=np.float32)[None, :]
    y = np.arange(Hh, dtype=np.float32)[:, None]
    hzc = ty + s * .20 * PD_H
    # ---- the surround: the picture's own sea, extended and blurred (1/8 res), her excluded
    k = 8
    fs = place(fr, s / k, tx / k, ty / k, (W // k, Hh // k), cv2.BORDER_REPLICATE).astype(np.float32)
    ps, Ys, rs, ws, ss = grade_pd(fs)
    ps = ps * (1 - SEA_DARK)
    wt = np.ascontiguousarray(ss * (Ys > .30))
    num = cv2.GaussianBlur(ps * wt[..., None], (0, 0), 14); den = cv2.GaussianBlur(wt, (0, 0), 14)[..., None]
    sur = num / np.maximum(den, 1e-4)
    if (den < 1e-3).any():
        mcol = (ps * wt[..., None]).sum(axis=(0, 1)) / max(1e-3, wt.sum())
        sur = np.where(den < 1e-3, mcol[None, None, :], sur)
    sur = cv2.resize(cv2.GaussianBlur(sur, (0, 0), 2), (W, Hh), interpolation=cv2.INTER_CUBIC)
    bc = np.clip((y - hzc) / 30 + .5, 0, 1); bc = (bc * bc * (3 - 2 * bc))[..., None]
    ground = skyimg * (1 - bc) + sur * bc
    # feathered coverage: sides and bottom; top = a narrow horizon band (source y .155 -> .20)
    x0, x1 = tx, tx + s * PD_W
    y1 = ty + s * PD_H
    F = 230.0
    sm = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    cov = sm((xx - x0) / F) * sm((x1 - xx) / F) * sm((y1 - y) / 170.0)
    ha, hb = ty + s * .155 * PD_H, hzc
    her = np.clip((.28 - Y_) / .08, 0, 1)
    her = np.maximum(her, red) * np.clip((y - ty) / 3, 0, 1)
    her = cv2.erode(np.ascontiguousarray(her), np.ones((5, 5), np.uint8))   # no lit-sea fringe around the hat
    her = np.maximum(her, cv2.erode(np.ascontiguousarray(her_m), np.ones((3, 3), np.uint8)))   # the hat stays solid
    her = cv2.GaussianBlur(her, (0, 0), 1.0)
    band = sm((y - ha) / max(1, hb - ha))
    cov = cov * np.maximum(band, her)
    c3 = cov[..., None]
    out = ground * (1 - c3) + pic * c3
    # ---- moon glitter path on the sea: narrow at the horizon, widening toward us, sparkling on the crests
    mx, my, mr = moon
    # it widens with perspective, so with the moon straight above her it frames her hat and raised hands
    # (backlight), and it falls off fast toward us, keeping the text boxes low on the frame dark and quiet
    depth = np.clip((y - hzc) / max(1.0, Hh - hzc), 0, 1)
    wid = mr * 1.35 + .85 * np.clip(y - hzc, 0, None) + 12
    below = np.clip((y - hzc) / 8, 0, 1)
    path = np.exp(-((xx - mx) / wid) ** 2) * below * (1 - depth) ** 2.2
    # crest lines of the real waves: horizontal high-pass of the sea's luminance
    # (the local mean excludes her, so her dark edges do not make the sea next to them "sparkle")
    herish = np.maximum(her_m, ((Y_ < .40) | (warm > .3) | (red > .3)).astype(np.float32))
    sw = np.ascontiguousarray(cv2.erode(np.ascontiguousarray(1 - herish), np.ones((11, 11), np.uint8)) * inside)
    nY = cv2.GaussianBlur(Y_ * sw, (0, 0), sigmaX=10, sigmaY=3); dY = cv2.GaussianBlur(sw, (0, 0), sigmaX=10, sigmaY=3)
    hpw = np.clip((Y_ - nY / np.maximum(dY, 1e-3)) * 16, 0, 1) ** 1.3 * sw
    crest = np.clip((Y_ - .55) / .30, 0, 1) ** 2
    seaw = (1 - her_m) * cov * np.clip((Y_ - .2) / .2, 0, 1)
    spk = place(spark_tex(), 4 * s, tx + 1.5 * s, ty + 1.5 * s, (W, Hh)) * np.clip((Y_ - .45) / .25, 0, 1)
    path_s = np.exp(-((xx - mx) / (.75 * wid)) ** 2) * below * (1 - depth) ** 2.8      # glints: tighter
    glit = (path * (.30 + (1.0 * crest + 2.6 * hpw) * seaw) + path_s * 5.0 * spk * seaw) * (1 - np.clip(her_m * 1.5, 0, 1)) * (1 - herish * inside)
    gl = (GLOW * GLIT * glit[..., None])
    out = 255 - (255 - out) * (255 - np.clip(gl, 0, 255)) / 255
    # ---- a cool rim of moonlight on her edges that face the moon (hat crown, brim, shoulders, hands)
    hm = her_m * cov
    band_r = hm * (1 - cv2.GaussianBlur(hm, (0, 0), 3.0))
    gy, gx = np.gradient(cv2.GaussianBlur(hm, (0, 0), 5))
    vx, vy = mx - xx, my - y
    nrm = np.sqrt(vx * vx + vy * vy) + 1e-3
    gn = np.sqrt(gx * gx + gy * gy) + 1e-6
    facing = np.clip(-(gx * vx + gy * vy) / (gn * nrm), 0, 1) * np.clip(gn * 40, 0, 1)
    rim = cv2.GaussianBlur(band_r * facing, (0, 0), 1.2) * .45
    out = out + rim[..., None] * np.float32((120, 138, 172))
    # ---- a gentle radial vignette (never rectangular)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 * .6 + ((y - Hh * .55) / (Hh / 2)) ** 2 * .6)
    out = out * (1 - .16 * sm((r - .55) / .7))[..., None]
    return out, 1 - np.clip(her * cov * 1.5, 0, 1)


# ------------------------------------------------------------------ the world layer
HZ_REF = {a: None for a in SIZE}
_DITHER = {}


def dither(a):
    """Static triangular (TPDF) dither, +-1 LSB peak: breaks the 8-bit contours of the wide glow gradients.
    Static, so the held final frame stays identical."""
    if a not in _DITHER:
        W, Hh = SIZE[a]
        rng = np.random.default_rng(23)
        _DITHER[a] = (rng.random((Hh, W, 1), np.float32) + rng.random((Hh, W, 1), np.float32) - 1.0)
    return _DITHER[a]


def world(t, a, size, base):
    out, am = _world(t, a, size, base)
    if t >= T_IN - 1e-6:
        # seq.render truncates to 8 bit: +0.5 makes it a rounding, so the first sub-LSB changes after the
        # untouched handoff frames (all exact integers) do not drop half the pixels by one level
        out = out + .5 + dither(a) * seq.smooth((t - T_IN) / .6)
    return out, am


def _world(t, a, size, base):
    if HZ_REF[a] is None:
        HZ_REF[a] = horizon_y(0.0, a)
    if t < T_IN - 1e-6:
        return base.copy(), None                     # the handoff, untouched
    moon = moon_at(t, a)
    hz = horizon_y(t, a)
    star_a = seq.smooth((t - .5) / 1.6)
    img, glow = sky(t, a, moon, hz, star_a)
    mx, my, mr = moon
    if t < BG_END:
        # ---- A: the stage disc becomes the moon (registered: base warped with the moon's motion)
        p = seq.smooth((t - A_P0) / (A_P1 - A_P0))
        dx, dy, dr = DISC[a]
        k = mr / dr
        M = np.float32([[k, 0, mx - k * dx], [0, k, my - k * dy]])
        b = cv2.warpAffine(base, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        g = b.mean(axis=2, keepdims=True)
        b = (g + (b - g) * (1 - .75 * p)) * (np.float32((1, 1, 1)) * (1 - p) + np.float32((.97, .95, .89)) * p)
        W, Hh = size
        yy = np.arange(Hh, dtype=np.float32)[:, None]; xx = np.arange(W, dtype=np.float32)[None, :]
        d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
        lam = 700.0 ** (1 - p ** .8) * 8.0 ** (p ** .8)
        keep = 1 - seq.smooth(p / .9) * (1 - np.exp(-np.clip(d - mr, 0, None) / lam))
        keep = keep * (1 - seq.smooth((t - 1.45) / (BG_END - .05 - 1.45)))
        moon_img = img.copy()
        draw_moon(moon_img, mx, my, mr, 1.0)
        pm = seq.smooth((t - .35) / 1.15)
        inside = np.clip((mr - d) / 1.3 + .5, 0, 1)
        target = img * (1 - inside[..., None]) + moon_img * inside[..., None]
        out = b * keep[..., None] + target * (1 - keep[..., None])
        # inside the disc the surface develops: white light -> textured warm silver
        surf = b * (1 - pm) + moon_img * pm
        ins = (inside * np.maximum(keep, 1 - seq.smooth((t - 1.45) / .3)))[..., None]
        out = out * (1 - ins) + surf * ins
        return out, None
    if t < TILT0 - 1e-6:
        img = img.copy()
        draw_moon(img, mx, my, mr, 1.0)
        return img, None
    # ---- B (GE #28) and C (PD #116); each in its own sky (its own horizon), crossed while the hats match.
    # The moon is drawn LAST, over the mix, with an occlusion that hands over from GE's hat to PD's hat
    # faster than the pictures cross (GE's occlusion fades as (1-u)^3), so no ghost brim ever crosses it.
    u = 0.0 if t < X0 else (1.0 if t > X1 else seq.smooth((t - X0) / (X1 - X0)))
    if t <= X1:
        sb = img if t <= X0 else sky(t, a, moon, horizon_b(t, a), star_a)[0]
        pic_b, A_b = picture_B(t, a, moon, 1 - seq.smooth(u / .33) if t > X0 else 1.0)
        A3 = A_b[..., None]
        comp_b = sb * (1 - A3) + pic_b * A3
    if t >= X0:
        sc = img if t > X1 else sky(t, a, moon, horizon_c(t, a), star_a)[0]
        comp_c, vis = picture_C(t, a, sc, moon)
    if t < X0:
        out, m = comp_b, 1 - A_b
    elif t > X1:
        out, m = comp_c, vis
    else:
        out = comp_b * (1 - u) + comp_c * u
        m = (1 - A_b * (1 - u) ** 3) * (1 - (1 - vis) * (1 - (1 - u) ** 3))
    draw_moon(out, mx, my, mr, 1.0, np.ascontiguousarray(m, dtype=np.float32))
    if t > X1 + .1 and "GE" in _SRC and a == "169":
        del _SRC["GE"]                                   # free 1.9 GB once B is gone
        _GEM.clear()
    return out, None


S6 = [
    H.clip(H.HANDOFF_56, 0.0, BG_END),          # the frozen stage disc, untouched for its first frames
    dict(fn=world, f=(0.0, END)),
]

LAST = (int(round(END * FPS)) - 1) / FPS
STOPS = {"moon": 2.2, "hat": 5.6, "hands": LAST}

# text rooms (output px x, y, w, h), measured on the rendered frames; the moon ring is (cx, cy, r)
TEXT_ROOM = {
    "moon": {"916": {"ring": (540, 820, 330), "box": (90, 1260, 900, 420)},
             "169": {"ring": (1260, 480, 295), "box": (120, 300, 640, 480)}},
    "hat": {"916": (80, 120, 920, 440), "169": (100, 110, 580, 320)},
    "hands": {"916": {"button": H.MOON_END["916"], "box": (80, 1660, 920, 230)},
              "169": {"button": H.MOON_END["169"], "box": (80, 640, 520, 380), "right": (1400, 640, 440, 380)}},
}


def _tracks():
    """TRACKS = {stop: {aspect: [(film_t, x, y, s, blur, rot), ...]}}, every frame +-1.2 s around each stop."""
    out = {}
    for name, ts in STOPS.items():
        out[name] = {}
        for a in SIZE:
            rows = []
            f0 = max(0, int(round((ts - 1.2) * FPS))); f1 = min(int(round(END * FPS)) - 1, int(round((ts + 1.2) * FPS)))
            if name == "moon":
                r0 = moon_at(ts, a)[2]
                for k in range(f0, f1 + 1):
                    x, y, r = moon_at(k / FPS, a)
                    rows.append((round(k / FPS, 4), round(x, 1), round(y, 1), round(r / r0, 4), 0.0, 0.0))
            elif name == "hat":
                X, Y, s0 = b_pose(ts, a)
                rx, ry, rw, rh = TEXT_ROOM["hat"][a]
                st = b_time(ts); hx, hy = ge_hat(st)
                # the anchor is a fixed point of B's world (the sky above her) at the room's centre
                ax = hx + (rx + rw / 2 - X) / s0; ay = hy + (ry + rh / 2 - Y) / s0
                for k in range(f0, f1 + 1):
                    t = k / FPS
                    X1_, Y1_, s1 = b_pose(t, a)
                    hx1, hy1 = ge_hat(b_time(t))
                    rows.append((round(t, 4), round(X1_ + s1 * (ax - hx1), 1), round(Y1_ + s1 * (ay - hy1), 1),
                                 round(s1 / s0, 4), 0.0, 0.0))
            else:
                X, Y, s0 = c_pose(ts, a)
                box = TEXT_ROOM["hands"][a]["box"]
                st = c_time(ts); hx, hy = pd_hat(st)
                ax = hx + (box[0] + box[2] / 2 - X) / s0; ay = hy + (box[1] + box[3] / 2 - Y) / s0
                for k in range(f0, f1 + 1):
                    t = k / FPS
                    X1_, Y1_, s1 = c_pose(t, a)
                    hx1, hy1 = pd_hat(c_time(t))
                    rows.append((round(t, 4), round(X1_ + s1 * (ax - hx1), 1), round(Y1_ + s1 * (ay - hy1), 1),
                                 round(s1 / s0, 4), 0.0, 0.0))
            out[name][a] = rows
    return out


TRACKS = _tracks()


# ------------------------------------------------------------------ round-2 exports (DIRECTION 10.5.6)
LIGHT = json.load(open(f"{WORK}/data/light.json")) if os.path.exists(f"{WORK}/data/light.json") else {}


def _seam_marks():
    """SEAM_MARKS = {seam: {"t", "mode", "word", aspect: [[t, x, y, s, rot, blur], ...]}} (output px)."""
    out = {}

    def rows(t0, t1, fn):
        r = []; s0 = None
        for k in range(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1):
            t = k / FPS; x, y, s = fn(t)
            s0 = s0 or s
            r.append([round(t, 4), round(float(x), 1), round(float(y), 1), round(float(s / s0), 4), 0.0, 0.0])
        return r
    # A: the stage light becomes the moon -> the mark burns on the disc's upper limb as it cools
    d = {"t": (T_IN, A_P1), "mode": "burn", "word": "MOON"}
    for a in SIZE:
        d[a] = rows(T_IN, A_P1, lambda t, a=a: (moon_at(t, a)[0], moon_at(t, a)[1] - moon_at(t, a)[2] * 1.15, moon_at(t, a)[2]))
    out["s6-moon"] = d
    # A>B: tilt down from the moon; the mark rides the night sky of B's world (a point above her hat)
    d = {"t": (TILT0, TILT1), "mode": "smear", "word": "NIGHT"}
    for a in SIZE:
        X, Y, s = b_pose(TILT1, a); W_, H_ = SIZE[a]
        d[a] = rows(TILT0, TILT1, lambda t, a=a, X=X: (X, b_pose(t, a)[1] - (b_pose(TILT1, a)[1] - .30 * H_), b_pose(t, a)[2]))
    out["s6-tilt"] = d
    # B>C: hat to hat (hats registered); the mark is wiped across the brim
    d = {"t": (X0, X1), "mode": "wipe", "word": "SEA"}
    for a in SIZE:
        d[a] = rows(X0, X1, lambda t, a=a: (c_pose(t, a)[0], c_pose(t, a)[1] - 0.15 * PD_BRIM * PD_W * c_pose(t, a)[2], c_pose(t, a)[2]))
    out["s6-hats"] = d
    return json.loads(json.dumps(out, default=float))


SEAM_MARKS = _seam_marks()


# ------------------------------------------------------------------ stills (framing checks, no render slot)
def still(times, out_jpg, tile=360):
    """Composite single frames at film times for both aspects (same code path as the render) and save a sheet."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=14)
    bg_src = seq.Source(H.HANDOFF_56["src"], H.HANDOFF_56["act"], 120.84, 120.84)
    rows = []
    for a in ("916", "169"):
        W, Hh = SIZE[a]
        tw = int(tile * W / max(W, Hh) * (1.0 if a == "916" else 1.6)); th = int(tw * Hh / W)
        ims = []
        for T in times:
            base = np.zeros((Hh, W, 3), np.float32)
            if T < BG_END:
                cx, cy, z = H.HANDOFF_56["cam"][a][0][1:]
                base = seq.window(bg_src.at(120.84), a, cx, cy, z).astype(np.float32)
            img, _ = world(T, a, (W, Hh), base)
            im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS)
            ImageDraw.Draw(im).text((4, 4), f"{a} t={T:.2f}", fill=(255, 255, 0), font=font)
            ims.append(im)
        rows.append(ims)
    Wt = sum(i.size[0] for i in rows[1]); Wt = max(Wt, sum(i.size[0] for i in rows[0]))
    sheet = Image.new("RGB", (Wt + 10, rows[0][0].size[1] + rows[1][0].size[1] + 10), (60, 60, 60))
    x = 0
    for im in rows[0]:
        sheet.paste(im, (x, 0)); x += im.size[0] + 2
    x = 0
    for im in rows[1]:
        sheet.paste(im, (x, rows[0][0].size[1] + 6)); x += im.size[0] + 2
    sheet.save(out_jpg, quality=88)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "light":
        from s4 import measure_light
        measure_light(f"{WORK}/out", STOPS, TEXT_ROOM, f"{WORK}/data/light.json")
        print("LIGHT written")
    elif len(sys.argv) > 2 and sys.argv[1] == "still":
        still([float(v) for v in sys.argv[3:]], sys.argv[2])
    else:
        d = seq.render(S6, f"{WORK}/out", "film")
        print("S6 duration", d)
