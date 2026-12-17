"""S0 - Hero + T0, round 2: "ECLIPSE AT SUNSET - the first circle" (DIRECTION.md 10.2).

Her figure is ONE frame (GE #1 @ A, cleaned), completely still, head included. Everything that moves is a
generated layer composited INTO the picture, and every motion is one-directional and exactly periodic:
  sky     the flat peach sky is keyed out (blue-channel difference key: sky b ~159, trees/coat/field b < 16)
          and replaced by a generated sunset (indigo -> rose -> gold at the tree line);
  sun     a low sun behind her head (centre on the head axis under the brim, r = .42 x brim width): the brim,
          crown, head and tree line eclipse it -> the film's first circle; corona + bloom, a gold rim light on
          the silhouette edges that face it, crepuscular rays (static radial blur of the keyed light);
  clouds  thin streaks drifting one way: two copies of one noise field, offset by the loop drift, blended with
          cos/sin weights (exact loop, constant variance);
  wheat   a travelling wind sheen (one wave period per loop) with <= 1.5 px displacement;
  motes   pollen drifting up through the light (each wraps its own band once per loop, constant brightness).

Outputs (footage/work/s0/out):
  hero_916.png 1080x1920 / hero_169.png 2560x1440   = loop frame 0 = film frame 0 (film 169 is 1920x1080)
  loop_916.mov / loop_169.mov    144 frames (6.0 s), ProRes 422 HQ
  film_916.mov / film_169.mov    T0: H.HERO_T0 maths (as core.js heroCam) for 54 frames, the light dies into
                                 black while the red neon bar of H.HANDOFF_01 draws on; last 6 frames = HANDOFF_01
  hero_meta.json                 sun, brim rim point, wordmark dark boxes, loop length (output px)
Usage: python3 tools/s0_render.py [preview|stats|render]
"""
import subprocess, numpy as np, cv2, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from s0_clean import SRC, W, H, Y0, clean
import seq
import handoffs as HO

OUT = "/Users/mosiho/Projects/Moonshid/footage/work/s0/out"
CACHE = "/Users/mosiho/Projects/Moonshid/footage/work/s0/cache"
FPS = 24
A = 10.6                 # source time of the frozen frame
SW = 3500                # nothing right of x=3500 is ever used
LOOP_N = 144             # 6.0 s
FILM_N = 60              # T0 = 2.5 s
HOLD = HO.HOLD_OUT       # last frames of the film = HANDOFF_01
CX = 1965
# The world is built on a canvas padded OY rows ABOVE the source (generated sky + the hat crown completed as a
# pure black silhouette). Index row = source row + OY. 916 is framed at z<1 (0.857): the whole padded canvas,
# so the sun sits at .30 and the brim at ~.28 of the frame; 169 keeps its source window.
OY = 300
V = dict(name="916", out=(1080, 1920), loop=(1080, 1920), w=1179, h=H + OY, x0=1376, y0=0)
D = dict(name="169", out=(1920, 1080), loop=(2560, 1440), w=3193, h=H, x0=0, y0=OY)

# measured on the cleaned frame (dark runs per row): brim tips (1572,385) / (2399,200), head x 1702-2234
BRIM_L, BRIM_R = (1572, 385), (2399, 200)
BRIM_W = float(np.hypot(BRIM_R[0] - BRIM_L[0], BRIM_R[1] - BRIM_L[1]))     # 847
SUN = (1975.0, 330.0, 0.42 * BRIM_W)                                          # cx, cy, r (source px)
TREE_Y = 560             # tree tops behind her


def read(start, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", SRC, "-t", str(dur),
           "-vf", f"crop={W}:{H}:0:{Y0}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    b = p.stdout.read(W * H * 3)
    p.kill()
    return np.frombuffer(b, np.uint8).reshape(H, W, 3)


def smoothstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def screen(base, add):
    return 255 - (255 - base) * (1 - np.clip(add, 0, 255) / 255)


def blur_small(img, k, sigma):
    """Gaussian blur at 1/k resolution (big radii are cheap)."""
    h, w = img.shape[:2]
    s = cv2.resize(img, (w // k, h // k), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(s, (0, 0), sigma / k)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)


# ------------------------------------------------------------------------------------------------ static world
def pad_top(F0):
    """OY rows of the old sky above the frame (row 0's sky, interpolated across the crown) + the crown completed:
    each crown edge (rows 0..30) is fitted with a quadratic and continued upward until the two meet; the tip is
    rounded (blur + re-threshold) and anti-aliased (4x supersampled). Fill = the crown's own black."""
    Ww = F0.shape[1]
    band = F0[:40]
    sky = band[..., 2] > 140                                  # pure old sky only (no crown, no red fringe)
    cnt = sky.sum(axis=0)
    xs = np.arange(Ww); ok = cnt > 4
    mean = (band * sky[..., None]).sum(axis=0) / np.maximum(cnt, 1)[:, None]
    top = np.stack([np.interp(xs, xs[ok], mean[ok, c]) for c in range(3)], -1)
    Fp = np.concatenate([np.repeat(top[None].astype(np.float32), OY, 0), F0], 0)
    # crown edges on rows 0..60 (the key's own foreground, b < 80), fitted with one ellipse: its top arc is the
    # completed dome (~27 px). The ellipse misses the row-0 edges by a few px: that offset decays over 12 rows.
    pts, L, Rr = [], [], []
    for r in range(0, 61, 3):
        d = F0[r, 1500:2600, 2] < 80
        n, lab = cv2.connectedComponents(d[None].astype(np.uint8))
        lab = lab[0]
        xr = np.nonzero(lab == lab[2032 - 1500])[0] + 1500
        pts += [(xr.min(), r), (xr.max() + 1, r)]; L.append(xr.min()); Rr.append(xr.max() + 1)
    (ex, ey), (ea, eb), ang = cv2.fitEllipse(np.float32(pts))
    ss = 4
    yy = (np.arange((OY + 40) * ss, dtype=np.float32)[:, None] + 0.5) / ss - OY      # source rows -OY .. 40
    xx = 1750 + (np.arange(600 * ss, dtype=np.float32)[None, :] + 0.5) / ss
    th = np.deg2rad(ang)
    u = (xx - ex) * np.cos(th) + (yy - ey) * np.sin(th)
    v = -(xx - ex) * np.sin(th) + (yy - ey) * np.cos(th)
    inside = (u / (ea / 2)) ** 2 + (v / (eb / 2)) ** 2 <= 1
    # edges of the ellipse per row -> corrected by the row-0 offset, decaying upward
    m = np.zeros_like(yy * xx)
    yr = yy[:, 0]
    for j in np.nonzero(yr < 0)[0]:
        xs = np.nonzero(inside[j])[0]
        if len(xs) == 0:
            continue
        w = np.exp(yr[j] / 12)
        j0 = np.nonzero(np.abs(yr - 0.5 / ss) < 0.5 / ss + 1e-6)[0]
        xs0 = np.nonzero(inside[j0[0]])[0] if len(j0) else xs
        l = xx[0, xs[0]] + (L[0] - xx[0, xs0[0]]) * w
        r = xx[0, xs[-1]] + (Rr[0] - xx[0, xs0[-1]]) * w
        m[j] = (xx[0] >= l) & (xx[0] < r)
    m[yr >= 0] = (xx[0] >= L[0]) & (xx[0] < Rr[0])            # the source crown continues below (blur support)
    m = cv2.GaussianBlur(m, (0, 0), 2.8 * ss)                  # the source's own edge softness (sigma ~3 px)
    m = cv2.resize(m, (600, OY + 40), interpolation=cv2.INTER_AREA)[:OY]
    fill = F0[2:12, int(np.mean([L[5], Rr[5]])) - 20:int(np.mean([L[5], Rr[5]])) + 20].reshape(-1, 3).mean(axis=0)
    reg = Fp[:OY, 1750:2350]
    Fp[:OY, 1750:2350] = reg * (1 - m[..., None]) + fill * m[..., None]
    print("crown completed: ellipse c=(%.0f,%.0f) axes %.0f/%.0f; top at source row %d" %
          (ex, ey, ea, eb, int(np.nonzero(m.max(axis=1) > 0.5)[0][0]) - OY))
    return Fp


def build():
    os.makedirs(CACHE, exist_ok=True)
    path = f"{CACHE}/static.npz"
    if os.path.exists(path):
        z = np.load(path)
        return {k: z[k] for k in z.files}
    F0, _ = clean(read(A, 0.2))
    F0 = pad_top(F0[:, :SW].astype(np.float32))
    Hh, Ww = F0.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
    yy -= OY                                                  # source rows (negative in the padded sky)
    b = F0[..., 2]

    # old sky colour, smooth (normalised convolution of the pure sky pixels)
    pure = ((b > 140) & (yy < 1100)).astype(np.float32)
    k = 8
    ps = cv2.resize(pure, (Ww // k, Hh // k), interpolation=cv2.INTER_AREA)
    S_old = np.zeros_like(F0)
    den = cv2.GaussianBlur(ps, (0, 0), 25) + 1e-4
    for c in range(3):
        num = cv2.GaussianBlur(cv2.resize(F0[..., c] * pure, (Ww // k, Hh // k), interpolation=cv2.INTER_AREA), (0, 0), 25)
        S_old[..., c] = cv2.resize(num / den, (Ww, Hh), interpolation=cv2.INTER_LINEAR)
    # sky key: fraction of sky colour in the pixel (foreground is ~black in blue; the field has b < 16)
    a = np.clip((b - 20) / np.maximum(S_old[..., 2] - 26, 20), 0, 1) * (1 - smoothstep(1050, 1150, yy))
    a[a > 0.985] = 1.0

    # figure (her): dark run around the head axis above the trees, the coat below; soft, for exclusions
    dark = (F0.max(axis=2) < 60).astype(np.uint8)
    n, lab = cv2.connectedComponents(dark)
    fig = (lab == lab[1500 + OY, 1965]).astype(np.float32)
    fig[:TREE_Y + OY] = (lab[:TREE_Y + OY] == lab[200 + OY, 1965])
    fig *= ((xx > 1250) & (xx < 2750))
    # between tree tops and the field her shoulders meet the dark trees: take the coat's outline there
    q = slice(TREE_Y + OY, 1000 + OY)
    fig[q] = np.maximum(fig[q], ((xx[q] > 1300 + (1000 - yy[q]) * 0.2) & (xx[q] < 2700 - (1000 - yy[q]) * 0.6)) * dark[q])
    figs = np.clip(cv2.GaussianBlur(cv2.dilate(fig, np.ones((9, 9), np.uint8)), (0, 0), 6), 0, 1)

    sx, sy, R = SUN
    d = np.hypot(xx - sx, yy - sy)

    # generated sky: vertical sunset ramp + warm glow round the sun + the disc
    stops = [(-OY, (30, 22, 70)), (0, (58, 38, 100)), (170, (120, 58, 112)), (360, (206, 98, 98)), (560, (244, 154, 80)),
             (800, (252, 192, 108)), (1200, (252, 200, 120))]
    G = np.zeros_like(F0)
    ys = np.array([s[0] for s in stops], np.float32)
    for c in range(3):
        col = np.interp(np.arange(Hh) - OY, ys, [s[1][c] for s in stops]).astype(np.float32)
        G[..., c] = col[:, None]
    dd = np.maximum(d - R, 0)
    G = screen(G, (0.30 * np.exp(-dd / (1.3 * R)) + 0.22 * np.exp(-dd / (3.2 * R)))[..., None] * np.float32([255, 150, 84]))
    G = screen(G, (0.62 * np.exp(-dd / (0.07 * R)) + 0.22 * np.exp(-dd / (0.3 * R)))[..., None] * np.float32([255, 214, 150]))
    q = np.clip(d / R, 0, 1) ** 2
    disc = np.clip(R + 0.75 - d, 0, 1.5) / 1.5
    core = np.float32([255, 253, 242]) * (1 - q[..., None]) + np.float32([255, 196, 112]) * q[..., None]
    G = G * (1 - disc[..., None]) + core * disc[..., None]

    # sunlight that actually reaches the lens (keyed), for bloom and rays
    sunlum = np.clip(disc + 0.8 * np.exp(-np.maximum(d - R, 0) / (0.35 * R)), 0, 1.2)
    vis = a * sunlum

    # foreground part of every pixel (black for a clean silhouette). The source edges carry a red-brown
    # fringe of the old glow: within 20 px of the sky clamp it to the coat's own value, so the new sky meets
    # a clean black edge (the gold rim below is the only edge light).
    af = cv2.GaussianBlur(a, (0, 0), 0.9)                     # 1-2 px feather: no sticker edge
    resid = np.clip(F0 - af[..., None] * S_old, 0, 255)
    near = cv2.distanceTransform((a < 0.02).astype(np.uint8), cv2.DIST_L2, 5)
    near = (1 - smoothstep(14, 26, near)) * (yy < 1050)
    resid = resid * (1 - near[..., None]) + np.minimum(resid, 7) * near[..., None]
    world = resid + af[..., None] * G

    # rays: radial blur of the visible light toward the sun (quarter res), shafts through tree gaps
    k = 4
    vs = cv2.resize(vis, (Ww // k, Hh // k), interpolation=cv2.INTER_AREA)
    gy, gx = np.mgrid[0:vs.shape[0], 0:vs.shape[1]].astype(np.float32)
    cxs, cys = sx / k, (sy + OY) / k
    acc = np.zeros_like(vs); wsum = 0
    N = 64
    for i in range(N):
        s = 1 - 0.9 * i / N
        w = 0.985 ** i
        acc += w * cv2.remap(vs, cxs + (gx - cxs) * s, cys + (gy - cys) * s, cv2.INTER_LINEAR)
        wsum += w
    acc /= wsum
    acc = cv2.GaussianBlur(acc, (0, 0), 1.2)
    rays = cv2.resize(acc, (Ww, Hh), interpolation=cv2.INTER_LINEAR)
    rays = np.clip(rays - 0.04, 0, None) * (1 - 0.6 * smoothstep(900, 1300, d))  # far ends fade
    rays *= (1 - figs) * (0.1 + 0.9 * a)                                      # never across her
    world = screen(world, rays[..., None] * np.float32([255, 190, 120]) * 1.25)

    # bloom: the visible sun spills over the edges (light wrap on brim and head), not onto the coat
    bloom = blur_small(vis, 4, 10) * 0.30 + blur_small(vis, 8, 70) * 0.32 * (0.25 + 0.75 * a)
    bloom *= 1 - smoothstep(560, 760, yy) * figs
    world = screen(world, bloom[..., None] * np.float32([255, 200, 140]))

    # rim light: 2-4 px inside the dark silhouette, as bright as the generated sky just behind that edge
    # (the backlight wraps round the brim and head where the sun is behind them, not where the sky is violet)
    wl = np.clip((G.mean(axis=2) - 150) / 90, 0, 1) ** 1.5
    den = cv2.GaussianBlur(a, (0, 0), 5) + 1e-3
    back = cv2.GaussianBlur(a * wl, (0, 0), 5) / den
    # smooth band from the blurred key (no pixel-stepped distance field), faded where the edge is ragged (hair):
    # edge density = blurred |grad a|; a straight edge peaks at 1/(sqrt(2pi) 6) = .066
    band = np.clip(cv2.GaussianBlur(a, (0, 0), 2.0) - af, 0, 1) * 10.0 * (1 - af)   # peak ~1 on a straight edge
    gx_ = cv2.Sobel(af, cv2.CV_32F, 1, 0) / 8; gy_ = cv2.Sobel(af, cv2.CV_32F, 0, 1) / 8
    dens = cv2.GaussianBlur(np.hypot(gx_, gy_), (0, 0), 6)
    tidy = 1 - smoothstep(0.075, 0.12, dens)
    rim = np.clip(band * back * tidy * smoothstep(0.03, 0.15, den), 0, 0.8)
    print("rim: faded on %.0f%% of the edge band" % (100 * (1 - (tidy * band).sum() / max(band.sum(), 1e-6))))
    world = screen(world, rim[..., None] * np.float32([255, 176, 84]))

    # layer weights for the moving parts
    cloud_w = np.clip((a - 0.1) / 0.9, 0, 1) * (1 - smoothstep(TREE_Y - 140, TREE_Y + 40, yy)) \
        * (0.35 + 0.65 * smoothstep(0.95 * R, 1.6 * R, d))
    fieldm = smoothstep(1010, 1080, yy) * smoothstep(40, 90, F0.mean(axis=2)) * (1 - figs)
    fieldm = cv2.GaussianBlur(fieldm, (0, 0), 2) * (1 - fig)
    mote_w = (1 - fig) * (1 - figs) * (0.35 + 0.65 * np.exp(-np.maximum(d - R, 0) / (1.6 * R)) + 0.5 * rays)
    out = dict(F0=F0, world=np.clip(world, 0, 255).astype(np.float32), a=a.astype(np.float32),
               fig=fig.astype(np.float32), figs=figs.astype(np.float32), cloud_w=cloud_w.astype(np.float32),
               fieldm=fieldm.astype(np.float32), mote_w=np.clip(mote_w, 0, 1.2).astype(np.float32),
               G=G.astype(np.float32))
    np.savez(path, **out)
    return out


# ------------------------------------------------------------------------------------------------ moving parts
CLOUD_K = 4
CLOUD_DRIFT = 360        # source px per loop (60 px/s), left -> right
WIND_L = 800             # wind wave length (source px); one period per loop
MOTE_BAND = 320          # each mote rises through its own band once per loop (53 px/s)


class Moving:
    def __init__(self, S):
        self.S = S
        Hh, Ww = S["F0"].shape[:2]
        self.Hh, self.Ww = Hh, Ww
        rng = np.random.default_rng(7)
        k = CLOUD_K
        h, w = Hh // k, (Ww + 2 * CLOUD_DRIFT) // k + 4
        n1 = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=34, sigmaY=2.2)
        n2 = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=90, sigmaY=6)
        n = n1 / n1.std() * 0.75 + n2 / n2.std() * 0.65
        self.noise = n / n.std()
        lag = CLOUD_DRIFT // k
        self.rho = float((self.noise[:, :-lag] * self.noise[:, lag:]).mean())
        self.cw = cv2.resize(S["cloud_w"], (Ww // k, Hh // k), interpolation=cv2.INTER_AREA)
        yy = np.arange(Hh // k, dtype=np.float32)[:, None] * k - OY
        ccol = np.stack([np.interp(yy[:, 0], [0, 300, 560], [210, 250, 255]),
                         np.interp(yy[:, 0], [0, 300, 560], [104, 150, 196]),
                         np.interp(yy[:, 0], [0, 300, 560], [130, 120, 120])], -1).astype(np.float32)
        self.ccol = np.repeat(ccol[:, None, :], Ww // k, axis=1)
        # wind
        yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
        warp = cv2.GaussianBlur(rng.standard_normal((Hh // 16, Ww // 16)).astype(np.float32), (0, 0), sigmaX=9, sigmaY=4)
        warp = cv2.resize(warp / warp.std(), (Ww, Hh))
        self.wphase = (xx / WIND_L + 0.45 * warp - (yy - OY - 1000) / 1500).astype(np.float32)
        self.xx, self.yy = xx, yy
        g = cv2.GaussianBlur(rng.standard_normal((Hh // 32, Ww // 32)).astype(np.float32), (0, 0), 4)
        self.gust = cv2.resize(np.clip(0.55 + 0.6 * g / g.std(), 0, 1), (Ww, Hh)).astype(np.float32)
        fm = S["fieldm"]
        self.f_rows = np.nonzero(fm.max(axis=1) > 0.001)[0]
        # motes
        m = 110
        self.mx = rng.uniform(150, Ww - 150, m)
        self.my0 = rng.uniform(120, 1250, m) + OY      # band bottom (index rows)
        self.mph = rng.uniform(0, 1, m)
        self.msw = rng.uniform(4, 14, m); self.mswp = rng.uniform(0, 2 * np.pi, m)
        self.msz = rng.uniform(1.8, 4.0, m)
        self.mI = rng.uniform(110, 190, m)
        # keep the total cloud and sheen light constant in the desktop window (no global breathing):
        # per-frame masses over the loop, then each frame is scaled to the loop mean (a few % at most)
        q = 4
        wp, gu = self.wphase[::q, :D["w"]:q], self.gust[::q, :D["w"]:q]
        fq = S["fieldm"][::q, :D["w"]:q]
        cwin = slice(0, D["w"] // CLOUD_K)
        self.cm, self.wm = [], []
        for kk in range(LOOP_N):
            u = kk / LOOP_N
            self.cm.append(float(self.clouds(u, raw=True)[:, cwin].sum()))
            self.wm.append(float((fq * (0.5 + 0.5 * np.sin(2 * np.pi * (wp - u))) ** 2 * gu).sum()))
        self.cm = np.array(self.cm) / np.mean(self.cm); self.wm = np.array(self.wm) / np.mean(self.wm)

    def clouds(self, u, raw=False):
        k = CLOUD_K
        s = u * CLOUD_DRIFT / k
        w = self.Ww // k
        def shifted(off):
            M = np.float32([[1, 0, off], [0, 1, 0]])
            return cv2.warpAffine(self.noise, M, (w, self.noise.shape[0]), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_REFLECT)
        c, si = np.cos(np.pi * u / 2), np.sin(np.pi * u / 2)
        D = CLOUD_DRIFT / k     # copy A samples x + D - Du, copy B x + 2D - Du: B(1) == A(0)
        n = (c * shifted(s - D) + si * shifted(s - 2 * D)) / np.sqrt(1 + 2 * c * si * self.rho)
        dens = smoothstep(0.55, 2.2, n)
        # the sky weight is applied at full resolution in frame() (exactly 0 on her)
        return dens * self.cw if raw else dens / self.cm[int(round(u * LOOP_N)) % LOOP_N]

    def frame(self, kk):
        S = self.S
        u = (kk % LOOP_N) / LOOP_N
        img = S["world"].copy()
        # clouds (sky only): lit streaks
        dens = self.clouds(u)
        k = CLOUD_K
        Dn = (cv2.resize(dens, (self.Ww, self.Hh), interpolation=cv2.INTER_LINEAR) * S["cloud_w"])[..., None]
        C = cv2.resize(self.ccol, (self.Ww, self.Hh), interpolation=cv2.INTER_LINEAR)
        img = img * (1 - 0.42 * Dn) + C * (0.42 * Dn)
        # wind over the wheat: travelling sheen + tiny horizontal sway
        r0, r1 = self.f_rows[0], self.f_rows[-1] + 1
        ph = 2 * np.pi * (self.wphase[r0:r1] - u)
        wave = (0.5 + 0.5 * np.sin(ph)) ** 2 * self.gust[r0:r1] / self.wm[kk % LOOP_N]
        fm = S["fieldm"][r0:r1]
        mx = (self.xx[r0:r1] + 1.4 * np.sin(ph) * fm).astype(np.float32)
        sw = cv2.remap(img, mx, self.yy[r0:r1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        sheen = 1 + 0.07 * wave * fm
        sw = sw * sheen[..., None] + (fm * wave * 7)[..., None] * np.float32([1.0, 0.8, 0.45])
        img[r0:r1] = img[r0:r1] * (1 - fm[..., None]) + sw * fm[..., None]
        # motes
        t = u
        y = self.my0 - ((t + self.mph) % 1.0) * MOTE_BAND
        x = self.mx + self.msw * np.sin(2 * np.pi * t + self.mswp)
        life = np.sin(np.pi * ((t + self.mph) % 1.0)) ** 0.7     # fade by position along the band, not time
        for i in range(len(x)):
            r = self.msz[i]; R = int(np.ceil(r * 3))
            xi, yi = int(x[i]), int(y[i])
            if xi - R < 0 or yi - R < 0 or xi + R + 1 >= self.Ww or yi + R + 1 >= self.Hh:
                continue
            gy, gx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
            spr = np.exp(-((gx - (x[i] - xi)) ** 2 + (gy - (y[i] - yi)) ** 2) / (2 * r * r))
            wv = S["mote_w"][yi - R:yi + R + 1, xi - R:xi + R + 1]     # per pixel: 0 on her (behind her)
            amp = self.mI[i] * life[i] * wv
            patch = img[yi - R:yi + R + 1, xi - R:xi + R + 1]
            img[yi - R:yi + R + 1, xi - R:xi + R + 1] = screen(patch, (spr * amp)[..., None] * np.float32([1, .86, .62]))
        return np.clip(img, 0, 255)


# ------------------------------------------------------------------------------------------------ cameras
def view(img, c, out, z=1.0, pp=0.0, target=None):
    """Hero window c at zoom z, centre slid toward target (source px) by pp; float affine (no pixel snap).
    Shrinking uses an area pre-resize to the exact scale, so z=1 equals a plain INTER_AREA resize."""
    cw, ch = c["w"], c["h"]
    cx0, cy0 = c["x0"] + cw / 2, c["y0"] + ch / 2
    tx, ty = target if target else (cx0, cy0)
    cx, cy = cx0 + (tx - cx0) * pp, cy0 + (ty - cy0) * pp
    w, h = cw / z, ch / z
    s = out[0] / w
    x1, y1 = cx - w / 2, cy - h / 2
    if s < 1:
        if abs(z - 1) < 1e-9 and pp == 0:
            xi, yi = int(round(x1)), int(round(y1))
            return cv2.resize(img[yi:yi + ch, xi:xi + cw], out, interpolation=cv2.INTER_AREA)
        sm = cv2.resize(img, (int(round(img.shape[1] * s)), int(round(img.shape[0] * s))), interpolation=cv2.INTER_AREA)
        sx_, sy_ = sm.shape[1] / img.shape[1], sm.shape[0] / img.shape[0]
        M = np.float32([[s / sx_, 0, -x1 * s], [0, s / sy_, -y1 * s]])
        return cv2.warpAffine(sm, M, out, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    M = np.float32([[s, 0, -x1 * s], [0, s, -y1 * s]])
    return cv2.warpAffine(img, M, out, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def t0_params(c, k):
    """H.HERO_T0 maths at film frame k (identical to core.js heroCam: p0 = k / (T * FPS))."""
    P = HO.HERO_T0; A_ = P["aspects"][c["name"]]
    p0 = k / (P["T"] * FPS)
    e = p0 ** P["EXP"]
    z = 1 + (A_["zmax"] - 1) * e
    pp = min(1.0, e * P["SLIDE"])
    target = (c["x0"] + A_["target"][0] * c["w"], c["y0"] + A_["target"][1] * c["h"])
    return z, pp, target


def handoff_frames():
    """H.HANDOFF_01 rendered exactly as seq.render renders the clip (alpha 1 over black, no fx)."""
    h = HO.clip(HO.HANDOFF_01, 0, 1)
    src = seq.Source(h["src"], h["act"], h["s"][0], h["s"][1])
    img = src.at(h["s"][0])
    out = {}
    for a in ("916", "169"):
        cx, cy, z = seq.kf(h["cam"][a], 0)[:3]
        f = seq.effects(seq.window(img, a, cx, cy, z), h, 0)
        out[a] = np.clip(f, 0, 255).astype(np.uint8)
    return out


def bar_reveal(a, prog):
    """0..1 mask: the neon tube draws on from its top end to its bottom end (prog 0 -> 1)."""
    b = HO.STREAK_01[a]; (x0, y0), (x1, y1) = b["top"], b["bottom"]
    w, h = seq.ASPECTS[a]["out"]
    yy = np.arange(h, dtype=np.float32)[:, None]
    front = y0 - 40 + (h + 120 - y0) * prog       # the whole frame is revealed by the last draw frame
    return np.repeat(smoothstep(front + 40, front - 40, yy), w, axis=1)


def writer(path, size):
    """ProRes 422 HQ with a FIXED quantiser: prores_ks' per-slice rate control otherwise re-quantises static
    pixels (+-3 levels in 16-px slice rows) whenever a mote or cloud moves elsewhere in the slice."""
    w, h = size
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                             "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int",
                             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                             "-color_range", "tv", "-c:v", "prores_ks",
                             "-profile:v", "3", "-qscale:v", "3", "-pix_fmt", "yuv422p10le", path], stdin=subprocess.PIPE)


BURN = (34, 52)          # film frames over which the light dies (darks first, the sun's rim last)
DRAW = (44, 54)          # the red bar draws on


def film_base(img, c, k):
    """T0 camera (H.HERO_T0 = heroCam) + the darks-first dying of the light, before the bar."""
    z, pp, target = t0_params(c, k)
    f = view(img, c, c["out"], z, pp, target).astype(np.float32)
    b = smoothstep(BURN[0], BURN[1], k)
    if b > 0:
        L = f.mean(axis=2, keepdims=True) / 255
        th = -0.3 + 1.35 * b
        f = f * np.clip((L - th) / 0.3, 0, 1) * (1 - smoothstep(0.85, 1.0, b))
    return np.clip(f, 0, 255).astype(np.uint8)


def film_finish(bases, a, hand):
    """One monotonic ease for the fall: each burning frame is gained so its mean luma lies on a smoothstep from
    the last unburnt frame to the first black one (the threshold sweep alone judders against the zoom)."""
    m = np.array([f.mean() for f in bases])
    k0, k1 = BURN[0] - 1, BURN[1]
    out = []
    for k in range(FILM_N):
        if k >= FILM_N - HOLD:
            out.append(hand[a]); continue
        f = bases[k].astype(np.float32)
        if k0 < k < k1 and m[k] > 0.05:
            t = m[k0] + (m[k1] - m[k0]) * smoothstep(k0, k1, k)
            f = f * np.clip(t / m[k], 0.6, 1.6)
        d = np.clip((k - DRAW[0]) / (DRAW[1] - DRAW[0] - 1), 0, 1)
        if d > 0:
            msk = bar_reveal(a, smoothstep(0, 1, d))[..., None]
            f = np.maximum(f, hand[a].astype(np.float32) * msk)
        out.append(np.clip(f, 0, 255).astype(np.uint8))
    return out


def wordmark_boxes():
    """Site wordmark boxes in hero output px (core.js HERO + site.css: 916 two lines at 15vw, 169 one at 9vw)."""
    return {"916": (int(1080 * .5 - 0.36 * 1080), int(1920 * .505 - 0.135 * 1080), int(0.72 * 1080), int(0.27 * 1080)),
            "169": (int(2560 * .5 - 0.28 * 2560), int(1440 * .468 - 0.045 * 2560), int(0.56 * 2560), int(0.09 * 2560))}


def to_out(c, sx, sy, size):
    s = size[0] / c["w"]
    return (sx - c["x0"]) * s, (sy + OY - c["y0"]) * size[1] / c["h"], s


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    S = build()
    M = Moving(S)
    scr = "/private/tmp/claude-501/s/761148847551/scratchpad/hero"
    if mode == "preview":
        f = M.frame(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
        for c in (V, D):
            o = view(f, c, c["loop"]).astype(np.uint8)
            tw = (200, 356) if c is V else (640, 360)
            cv2.imwrite(f"{scr}/pv_{c['name']}.jpg", cv2.cvtColor(cv2.resize(o, tw, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR))
            np.save(f"{scr}/pv_{c['name']}.npy", o)
        sys.exit()
    if mode == "stats":
        # quarter-res loop statistics: global luma std, wrap step
        st = {c["name"]: ([], [], None, None) for c in (V, D)}
        for kk in range(0, LOOP_N, int(sys.argv[2]) if len(sys.argv) > 2 else 1):
            f = M.frame(kk)
            for c in (V, D):
                L, steps, prev, o0 = st[c["name"]]
                o = view(f, c, (c["loop"][0] // 4, c["loop"][1] // 4)).mean(axis=2)
                L.append(o.mean())
                if prev is not None: steps.append(np.abs(o - prev).mean())
                st[c["name"]] = (L, steps, o, o if o0 is None else o0)
        for n_, (L, steps, prev, o0) in st.items():
            print(n_, "mean luma std %.4f median step %.4f wrap %.4f" % (np.std(L), np.median(steps), np.abs(prev - o0).mean()))
        sys.exit()

    # ---- full render ("loops": the loops only, e.g. after an encoder change; "films": T0 only, e.g. after
    # the supervisor moves HANDOFF_01)
    only_loops = mode == "loops"
    only_films = mode == "films"
    os.makedirs(OUT, exist_ok=True)
    lock = seq.render_slot()
    hand = handoff_frames()
    ws = {}
    for c in (V, D):
        if not only_films:
            ws["loop" + c["name"]] = writer(f"{OUT}/loop_{c['name']}.mov", c["loop"])
    bases = {"916": [], "169": []}
    for kk in range(FILM_N - HOLD if only_films else LOOP_N):
        f = M.frame(kk)
        for c in (V, D):
            if not only_films:
                o = view(f, c, c["loop"]).astype(np.uint8)
                ws["loop" + c["name"]].stdin.write(o.tobytes())
                if kk == 0:
                    cv2.imwrite(f"{OUT}/hero_{c['name']}.png", cv2.cvtColor(o, cv2.COLOR_RGB2BGR))
            if kk < FILM_N - HOLD and not only_loops:
                bases[c["name"]].append(film_base(f, c, kk))
        print(f"\rhero {kk + 1}/{LOOP_N}", end="", flush=True)
    print()
    if not only_loops:
        for c in (V, D):
            w = writer(f"{OUT}/film_{c['name']}.mov", c["out"])
            fr = film_finish(bases[c["name"]], c["name"], hand)
            print(c["name"], "film mean luma k30..54:", " ".join("%.1f" % x.mean() for x in fr[30:55]))
            for x in fr:
                w.stdin.write(x.tobytes())
            w.stdin.close(); w.wait()
    for w in ws.values():
        w.stdin.close(); w.wait()
    # meta
    meta = {"loop_frames": LOOP_N, "loop_seconds": LOOP_N / FPS, "fps": FPS, "aspects": {}}
    boxes = wordmark_boxes()
    for c in (V, D):
        size = c["loop"]
        sx, sy, s = to_out(c, SUN[0], SUN[1], size)
        bx, by, _ = to_out(c, *BRIM_L, size)
        x, y, w, h = boxes[c["name"]]
        hero = cv2.imread(f"{OUT}/hero_{c['name']}.png")[..., ::-1].astype(np.float32).mean(axis=2)
        meta["aspects"][c["name"]] = {
            "size": list(size), "film_size": list(c["out"]),
            "sun": [round(sx, 1), round(sy, 1), round(SUN[2] * s, 1)],
            "brim_rim_point": [round(bx, 1), round(by, 1)],
            "wordmark_box": [x, y, w, h],
            "wordmark_box_p90_luma": round(float(np.percentile(hero[y:y + h, x:x + w], 90)), 2),
            "t0": HO.HERO_T0["aspects"][c["name"]]}
    json.dump(meta, open(f"{OUT}/hero_meta.json", "w"), indent=1)
    print(json.dumps(meta))
