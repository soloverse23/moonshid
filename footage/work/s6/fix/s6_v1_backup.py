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


def b_time(t):
    return B_S0 + (B_S1 - B_S0) * min(1, max(0, (t - B_F0) / (B_F1 - B_F0)))


def c_time(t):
    u = min(1, max(0, (t - C_F0) / (SETTLE - C_F0)))
    return C_S0 + (C_FREEZE - C_S0) * (1 - (1 - u) ** 2)


def moon_at(t, a):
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
    # maria: big dark seas, heavier on the upper left / left (like the real near side), crisp-ish shores
    bias = (0.9 * np.exp(-((u + .30) ** 2 + (v + .22) ** 2) / .16) + .55 * np.exp(-((u - .28) ** 2 + (v + .30) ** 2) / .07)
            + .45 * np.exp(-((u + .45) ** 2 + (v - .30) ** 2) / .06) + .35 * np.exp(-((u - .05) ** 2 + (v - .05) ** 2) / .03))
    m2 = fbm(4, 7, .55); m2 = (m2 - m2.mean()) / m2.std()
    maria = np.clip((m * .40 + m2 * .22 + bias * .85 - .30) / .42, 0, 1) ** 1.3
    maria = cv2.GaussianBlur(maria, (0, 0), 5)
    tone = 0.75 + 0.25 * np.clip(fbm(3, 5, .5) * 1.5 + .5, 0, 1)
    alb = 0.95 - 0.33 * maria * tone + 0.035 * fbm(5, 10, .6) * (1 - .5 * maria) + 0.012 * fbm(2, 90, .5)
    height = 0.15 * fbm(4, 10, .5)
    for k in range(7):
        cx, cy = rng.uniform(-.75, .75, 2)
        if cx * cx + cy * cy > .6:
            continue
        R = rng.uniform(.015, .045)
        q = np.sqrt((u - cx) ** 2 + (v - cy) ** 2) / R
        alb += 0.045 * np.exp(-((q - 1) / .45) ** 2) + 0.03 * np.exp(-((q - 1.6) / .6) ** 2)
        height += -0.15 * np.exp(-(q / .8) ** 4) + 0.12 * np.exp(-((q - 1) / .25) ** 2)
    # bright rayed craters (Tycho-like low centre, Copernicus-like left of centre)
    for (cx, cy, nrays, amp) in ((.10, .62, 9, .10), (-.22, .02, 7, .06)):
        d = np.sqrt((u - cx) ** 2 + (v - cy) ** 2); ang = np.arctan2(v - cy, u - cx)
        rays = cv2.GaussianBlur(np.clip(np.cos(ang * nrays + 1.3) * np.cos(ang * (nrays - 4) - .4), 0, 1) ** 2, (0, 0), 5)
        alb += amp * np.exp(-(d / .028) ** 2) + amp * .35 * rays * np.exp(-d / .35) * (d > .025)
    # gentle relief, light slightly from the upper right (matches the light on her face in GE #28)
    hb = cv2.GaussianBlur(height, (0, 0), 1.5)
    gx = cv2.Sobel(hb, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hb, cv2.CV_32F, 0, 1, ksize=3)
    shade = 1 + 0.9 * (gx * .55 - gy * .35)
    mu = np.sqrt(np.clip(1 - rho * rho, 0, 1))
    limb = 0.78 + 0.22 * mu ** 0.5
    lum = np.clip(alb * shade * limb, 0, 1.1)
    tex = (lum[..., None] * (MOON_COL / 255)[None, None, :]).astype(np.float32)
    tex[rho > 1] = 0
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
    M = np.float32([[sc, 0, mx - mr - x0], [0, sc, my - mr - y0]])
    k = max(1, int(1 / sc)) if sc < 1 else 1
    t2 = tex
    if k > 1:
        t2 = cv2.resize(tex, (tex.shape[1] // k, tex.shape[0] // k), interpolation=cv2.INTER_AREA)
        M[:, :2] *= k
    patch = cv2.warpAffine(t2, M, (2 * R + 1, 2 * R + 1), flags=cv2.INTER_LINEAR, borderValue=0) * 255
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    a = np.clip((mr - d) / 1.3 + .5, 0, 1)                      # anti-aliased limb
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


def picture_B(t, a, skyimg, moon):
    """GE #28 day-for-night inside the night world. Returns the composite and her opacity map."""
    W, Hh = SIZE[a]
    st = b_time(t)
    X, Y, s = b_pose(t, a)
    hx, hy = ge_hat(st)
    tx, ty = X - s * hx, Y - s * hy
    f = place(source("GE").at(st), s, tx, ty, (W, Hh), cv2.BORDER_REPLICATE).astype(np.float32)
    L = f.mean(axis=2)
    y = np.arange(Hh, dtype=np.float32)[:, None]
    # crown cap: the scope picture's top edge may clip the crown by a few px; let the replicated top
    # row continue just as far as the true crown top, then stop (2 px soft)
    crown_top = Y - s * GE_CROWN * GE_H
    lim = min(ty, crown_top) - 1.0
    cov = np.clip((y - lim) / 2 + .5, 0, 1)
    L = L * cov + 255 * (1 - cov)
    hz = ty + s * np.interp(st, GE_T, GE_HZ) * GE_H
    below = np.clip((y - (hz - 6)) / 12, 0, 1)
    S = np.clip((L - 160) / (184 - 160), 0, 1)
    S = S * S * (3 - 2 * S)
    # her lit face: bright pixels enclosed by her dark silhouette only count as sky if truly sky-bright
    sm = cv2.resize((L < 100).astype(np.uint8), (W // 2, Hh // 2), interpolation=cv2.INTER_NEAREST)
    sm = cv2.morphologyEx(sm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    inv = (1 - sm).astype(np.uint8)
    ff = inv.copy(); msk = np.zeros((Hh // 2 + 2, W // 2 + 2), np.uint8)
    for sx, sy in ((0, 0), (W // 2 - 1, 0)):
        if ff[sy, sx]:
            cv2.floodFill(ff, msk, (sx, sy), 2)
    holes = cv2.resize(((ff == 1)).astype(np.uint8), (W, Hh), interpolation=cv2.INTER_NEAREST).astype(bool)
    holes = cv2.dilate(holes.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    S = np.where(holes, 0.0, S)
    S = S * (1 - below)
    # grade: B&W -> moonlit night
    g = .45 * 255 * (L / 255) ** 1.25
    g = g * (1 - .55 * below)
    pic = g[..., None] * np.float32((.80, .90, 1.15)) + np.float32((2, 4, 9))
    # rim light from the moon on the silhouette edges that face it
    sil = cv2.morphologyEx(((1 - S) > .5).astype(np.uint8), cv2.MORPH_OPEN,
                           cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(np.float32)
    So = 1 - sil
    Sb = cv2.GaussianBlur(So, (0, 0), 1.6)
    rim = np.clip(Sb - So, 0, 1) * (1 - below) * (1 - holes)
    gy, gx = np.gradient(cv2.GaussianBlur(So, (0, 0), 4))
    mx, my, mr = moon
    xx = np.arange(W, dtype=np.float32)[None, :]
    vx, vy = mx - xx, my - y
    n = np.sqrt(vx * vx + vy * vy) + 1e-3
    gn = np.sqrt(gx * gx + gy * gy) + 1e-6
    face = np.clip((gx * vx + gy * vy) / (gn * n), 0, 1)
    pic += (rim * face * .7)[..., None] * np.float32((150, 160, 182))
    S3 = S[..., None]
    return skyimg * S3 + pic * (1 - S3)


def picture_C(t, a, skyimg, moon):
    """PD #116 day-for-night, floating in the night world with every edge feathered."""
    W, Hh = SIZE[a]
    st = c_time(t)
    X, Y, s = c_pose(t, a)
    hx, hy = pd_hat(st)
    tx, ty = X - s * hx, Y - s * hy
    f = place(source("PD").at(st), s, tx, ty, (W, Hh)).astype(np.float32)
    Y_ = (f[..., 0] * .2126 + f[..., 1] * .7152 + f[..., 2] * .0722) / 255
    Yp = .40 * Y_ / (1 + 2 * Y_)
    pic = f * (Yp / np.maximum(Y_, .004))[..., None]
    red = np.clip((f[..., 0] - np.maximum(f[..., 1], f[..., 2])) / (f[..., 0] + 8) * 3, 0, 1)[..., None]
    pic = pic * (np.float32((.72, .88, 1.18)) * (1 - red) + np.float32((1.32, .98, .96)) * red)
    pic += np.float32((2, 4, 10)) * (1 - red)
    warm = np.clip((f[..., 0] - f[..., 2]) / (f[..., 0] + 8) * 3.5, 0, 1)[..., None] * (1 - red)
    pic = pic * (1 + .75 * warm)                                  # her hands keep their skin
    # feathered coverage: sides and bottom >= 130 px, top = a soft horizon band (source y .03 -> .13)
    xx = np.arange(W, dtype=np.float32)[None, :]
    y = np.arange(Hh, dtype=np.float32)[:, None]
    x0, x1 = tx, tx + s * PD_W
    y1 = ty + s * PD_H
    F = 230.0
    sm = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    cov = sm((xx - x0) / F) * sm((x1 - xx) / F) * sm((y1 - y) / 170.0)
    # moonlight on the sea: a soft path under the moon, sparkling on the real wave crests
    mx, my, mr = moon
    hzc = ty + s * .20 * PD_H
    hp = np.clip((Y_ - cv2.GaussianBlur(Y_, (0, 0), 5)) * 9, 0, 1)
    open_sea = cv2.erode((Y_ > .45).astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32)
    hp = hp * cv2.GaussianBlur(open_sea, (0, 0), 4)            # crests only, never the edges of her
    path = np.exp(-((xx - mx) / (1.1 * mr + 40)) ** 2) * np.exp(-np.clip(y - hzc, 0, None) / (.45 * Hh))
    sea = (1 - red) * (1 - warm) * np.clip((Y_[..., None] - .30) / .15, 0, 1)
    pic += (GLOW * .16 * (path * (.35 + 1.4 * hp))[..., None]) * sea
    # she catches more of the moonlight than the far sea: lift her (cape, hands, hat) a little
    subj = cv2.erode(np.ascontiguousarray(1 - sea[..., 0]), np.ones((7, 7), np.uint8))
    subj = cv2.GaussianBlur(subj, (0, 0), 1.5)[..., None]
    pic = pic * (1 + .40 * subj)
    # the sea dissolves into the sky above her shoulders (source y .06 -> .20); she (hat, hair, the
    # red band, her hands) is keyed out of the band and stays solid against the sky
    ha, hb = ty + s * .06 * PD_H, ty + s * .20 * PD_H
    her = np.clip((.28 - Y_) / .08, 0, 1)
    her = np.maximum(her, red[..., 0]) * np.clip((y - ty) / 3, 0, 1)
    her = cv2.erode(np.ascontiguousarray(her), np.ones((5, 5), np.uint8))   # no lit-sea fringe around the hat
    her = cv2.GaussianBlur(her, (0, 0), 1.0)
    band = sm((y - ha) / max(1, hb - ha))
    cov = cov * np.maximum(band, her)
    c3 = cov[..., None]
    return skyimg * (1 - c3) + pic * c3, 1 - np.clip(her * cov * 1.5, 0, 1)


# ------------------------------------------------------------------ the world layer
HZ_REF = {a: None for a in SIZE}


def world(t, a, size, base):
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
    sky_nomoon = img
    img = img.copy()
    draw_moon(img, mx, my, mr, 1.0)
    if t < TILT0 - 1e-6:
        return img, None
    # ---- B (GE #28) and C (PD #116); each in its own sky (its own horizon), crossed while the hats match
    if t <= X1:
        sb = img
        if t > X0:
            sb, _ = sky(t, a, moon, horizon_b(t, a), star_a)
            draw_moon(sb, mx, my, mr, 1.0)
        comp_b = picture_B(t, a, sb, moon)
    if t >= X0:
        sc = sky_nomoon
        if t <= X1:
            sc, _ = sky(t, a, moon, horizon_c(t, a), star_a)
        comp_c, vis = picture_C(t, a, sc, moon)
        draw_moon(comp_c, mx, my, mr, 1.0, vis)        # the moon over the sea haze, behind her only
    if t < X0:
        out = comp_b
    elif t > X1:
        out = comp_c
    else:
        u = seq.smooth((t - X0) / (X1 - X0))
        out = comp_b * (1 - u) + comp_c * u
    if t > X1 + .1 and "GE" in _SRC and a == "169":
        del _SRC["GE"]                                   # free 1.9 GB once B is gone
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
    if len(sys.argv) > 2 and sys.argv[1] == "still":
        still([float(v) for v in sys.argv[3:]], sys.argv[2])
    else:
        d = seq.render(S6, f"{WORK}/out", "film")
        print("S6 duration", d)
