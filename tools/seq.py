"""Tiny timeline engine for the scroll film.

A sequence is a list of clips laid on film time. Every clip:
  src      path of the source video (4K), act = (w, h, y0) active picture inside the letterbox,
           or (w, h, y0, x0) when the picture also has side borders (FS rounded corners)
           source seconds are true seconds at the file's own frame rate (24 or 25 fps)
  s        (src_in, src_out) seconds; src_out < src_in plays reversed
  f        (film_in, film_out) seconds, relative to the sequence start
  cam      {"916": [(t, cx, cy, z), ...], "169": [...]}   t relative to film_in (seconds),
           cx, cy as fractions of the active source picture, z = zoom (1 = the aspect's base window)
           optional 5th value per key: rot in degrees, (t, cx, cy, z, rot) — all keys of a clip alike
  fx       optional keyframed effects, each a list of (t, value):
             alpha, gain (exposure multiplier), blur (gaussian, px at output), mblur (horizontal px),
             glow (0..1 bloom), sat (saturation multiplier), tint ((t, r, g, b) channel multipliers)
  wipe     optional luma matte {keys: [(t, 0..1)], soft}: appears through the brightest parts first
  fn       instead of src: a custom layer fn(t, aspect, (w, h), base) -> (rgb, alpha map or None)
  clamp    True: keep the crop inside the picture
  clean    True: inpaint the burned-in subtitles/logo (Poshte Daryaha)
  dedust   True: repair single-frame specks (pixels unlike BOTH neighbour frames while the neighbours agree;
           Mastat Mikonam has white/blue sparkle specks on many frames). Off by default.
  blend    "normal" | "screen"
  color    instead of src: a flat RGB colour (e.g. a white hold)

Clips are composited in list order over black. Both aspects come out of the same pass.
Crops may run past the picture edge: the outside is black (fine for night scenes, never used on day ones).
"""
import subprocess, numpy as np, cv2, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import interp

FPS = 24
ASPECTS = {"916": dict(out=(1080, 1920), ratio=9 / 16), "169": dict(out=(1920, 1080), ratio=16 / 9)}


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def kf(keys, t, default=None):
    """Keyframes [(t, v...)] -> value at t, smoothstep between keys."""
    if not keys:
        return default
    if t <= keys[0][0]:
        return keys[0][1:] if len(keys[0]) > 2 else keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = smooth((t - a[0]) / max(1e-6, b[0] - a[0]))
            va, vb = np.array(a[1:], float), np.array(b[1:], float)
            v = va + (vb - va) * u
            return tuple(v) if len(v) > 1 else float(v[0])
    return keys[-1][1:] if len(keys[-1]) > 2 else keys[-1][1]


class Source:
    """Decoded frames of one clip's source range, at full resolution, kept in memory."""

    def __init__(self, path, act, t0, t1, clean=False, dedust=False):
        w, h, y0 = act[:3]
        x0 = act[3] if len(act) > 3 else 0      # optional 4th value: left edge (pillarbox / rounded corners)
        a, b = min(t0, t1), max(t0, t1)
        self.start = a
        self.fps = native_fps(path)              # MM and BG are 25 fps; GE and PD are 24
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", path, "-t", f"{b - a + 0.1:.3f}",
               "-vf", f"crop={w}:{h}:{x0}:{y0}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        n = w * h * 3
        self.frames = []
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            self.frames.append(np.frombuffer(buf, np.uint8).reshape(h, w, 3))
        p.wait()
        self.w, self.h = w, h
        if clean:
            self.frames = clean_burnins(self.frames)
        if dedust:
            self.frames = dedust_frames(self.frames)

    def at(self, t):
        return interp.at(self.frames, (t - self.start) * self.fps)


_FPS_CACHE = {}


def native_fps(path):
    """Frame rate of a source file (so source seconds stay true on 25 fps sources)."""
    if path not in _FPS_CACHE:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
        try:
            n, d = r.strip().split("/")
            _FPS_CACHE[path] = float(n) / float(d)
        except ValueError:
            _FPS_CACHE[path] = FPS
    return _FPS_CACHE[path]


# burned-in subtitles / logo of the 4K Poshte Daryaha master (fractions of the full frame)
BURN = [  # (x0, x1, y0, y1, threshold on min(r,g,b))
    (.15, .85, .862, .918, 175),   # subtitle line
    (.008, .085, .925, .985, 140),  # JINGOOL logo, bottom left (+ its orange dot)
]


def clean_burnins(frames):
    """Remove static burned-in white text: pixels bright in this frame AND bright in many frames
    of the clip (moving foam is not static), dilated, then inpainted from the surroundings."""
    if not frames:
        return frames
    H, W = frames[0].shape[:2]
    out = [f.copy() for f in frames]
    for x0, x1, y0, y1, thr in BURN:
        X0, X1, Y0, Y1 = int(x0 * W), int(x1 * W), int(y0 * H), int(y1 * H)
        def lit(r):
            m = r.min(axis=2) > thr
            if x1 < .2:   # the logo's orange dot
                rr, gg = r[..., 0].astype(int), r[..., 1].astype(int)
                m |= (rr > 150) & (rr - gg > 60)
            return m
        bright = np.stack([lit(f[Y0:Y1, X0:X1]) for f in frames])
        persist = bright.mean(axis=0) > 0.2
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        for i, f in enumerate(out):
            # the static text footprint is cleaned in EVERY frame of the clip, so subtitles that
            # fade in/out (dim, anti-aliased) go too and the patch never pops on or off
            if persist.sum() < 20:
                continue
            m = persist.astype(np.uint8)
            m = cv2.dilate(m, ker, iterations=2)
            pad = 24
            a0, a1, b0, b1 = max(0, Y0 - pad), min(H, Y1 + pad), max(0, X0 - pad), min(W, X1 + pad)
            M = np.zeros((a1 - a0, b1 - b0), np.uint8)
            M[Y0 - a0:Y1 - a0, X0 - b0:X1 - b0] = m * 255
            reg = np.ascontiguousarray(f[a0:a1, b0:b1])
            # inpaint at half size (smoother, faster), then paste only the masked pixels back
            sm = cv2.resize(reg, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
            Ms = cv2.resize(M, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST)
            fill = cv2.resize(cv2.inpaint(sm, Ms, 5, cv2.INPAINT_TELEA), (reg.shape[1], reg.shape[0]),
                              interpolation=cv2.INTER_CUBIC)
            soft = cv2.GaussianBlur(M.astype(np.float32) / 255, (0, 0), 2)[..., None]
            f[a0:a1, b0:b1] = (reg * (1 - soft) + fill * soft).astype(np.uint8)
    return out


def dedust_frames(frames, thr=60, agree=30):
    """Single-frame specks: a pixel that differs by > thr from BOTH neighbours while the neighbours agree
    (< agree) is replaced by the neighbours' mean (mask dilated by 2 px, feathered). First/last frame untouched."""
    out = list(frames)
    for i in range(1, len(frames) - 1):
        p, f, n = (x.astype(np.int16) for x in (frames[i - 1], frames[i], frames[i + 1]))
        d = np.minimum(np.abs(f - p), np.abs(f - n)).max(axis=2)
        seed = ((d > thr) & (np.abs(p - n).max(axis=2) < agree)).astype(np.uint8)
        if seed.sum() < 2:
            continue
        # hysteresis: grow into the speck's faint fringe (d > 12) near a seed
        m = (cv2.dilate(seed, np.ones((15, 15), np.uint8)) & (d > 12)) | cv2.dilate(seed, np.ones((5, 5), np.uint8))
        m = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8))
        k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[..., None]
        out[i] = (f * (1 - k) + (p + n) * .5 * k).astype(np.uint8)
    return out


def clamp(img, aspect, cx, cy, z):
    """Move the window centre so the crop stays inside the picture (no black edges)."""
    H, W = img.shape[:2]
    r = ASPECTS[aspect]["ratio"]
    h = H / z; w = h * r
    if w > W:
        w = W / z; h = w / r
    hx, hy = min(.5, w / W / 2), min(.5, h / H / 2)
    return min(max(cx, hx), 1 - hx), min(max(cy, hy), 1 - hy)


def window(img, aspect, cx, cy, z, rot=0.0):
    """Crop the aspect's window (full picture height at z=1) centred at (cx, cy), zoom z.
    rot (degrees, optional 5th cam value): the picture turns counter-clockwise on screen about the
    window centre. With rot the window's corners sweep a circle: keep the half-diagonal inside the picture."""
    H, W = img.shape[:2]
    r = ASPECTS[aspect]["ratio"]
    h = H / z
    w = h * r
    if w > W:                      # very wide aspect on a narrow source: fit width instead
        w = W / z; h = w / r
    x1 = cx * W - w / 2; y1 = cy * H - h / 2
    out = ASPECTS[aspect]["out"]
    # affine crop+scale with black outside, so camera moves may leave the picture
    sx, sy = out[0] / w, out[1] / h
    if rot:
        a = np.deg2rad(rot); ca, sa = np.cos(a), np.sin(a)
        A = np.array([[sx * ca, sx * sa], [-sy * sa, sy * ca]])
        tvec = np.array([out[0] / 2, out[1] / 2]) - A @ np.array([cx * W, cy * H])
        M = np.float32([[A[0, 0], A[0, 1], tvec[0]], [A[1, 0], A[1, 1], tvec[1]]])
    else:
        M = np.float32([[sx, 0, -x1 * sx], [0, sy, -y1 * sy]])
    flag = cv2.INTER_AREA if sx < 1 else cv2.INTER_CUBIC
    if sx < 1:  # shrinking: pre-reduce with area filter for clean detail, then exact affine
        k = max(1, int(1 / sx))
        if k > 1:
            img = cv2.resize(img, (W // k, H // k), interpolation=cv2.INTER_AREA)
            M[:, :2] *= k
        flag = cv2.INTER_LINEAR
    return cv2.warpAffine(img, M, out, flags=flag, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def effects(img, clip, t):
    fx = clip.get("fx", {})
    f = img.astype(np.float32)
    blur = kf(fx.get("blur"), t, 0)
    if blur and blur > 0.5:
        k = max(1, int(blur / 6))
        small = cv2.resize(f, (f.shape[1] // k, f.shape[0] // k), interpolation=cv2.INTER_AREA) if k > 1 else f
        small = cv2.GaussianBlur(small, (0, 0), blur / k)
        f = cv2.resize(small, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    mb = kf(fx.get("mblur"), t, 0)
    if mb and mb > 1:
        k = max(1, int(mb / 40))
        small = cv2.resize(f, (f.shape[1] // k, f.shape[0] // k), interpolation=cv2.INTER_AREA) if k > 1 else f
        L = max(3, int(mb / k) | 1)
        ker = np.ones((1, L), np.float32) / L
        small = cv2.filter2D(small, -1, ker, borderType=cv2.BORDER_CONSTANT)
        f = cv2.resize(small, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    sat = kf(fx.get("sat"), t, 1)
    if sat != 1:
        g = f.mean(axis=2, keepdims=True)
        f = g + (f - g) * sat
    gain = kf(fx.get("gain"), t, 1)
    if gain != 1:
        f = f * gain
    tint = kf(fx.get("tint"), t, None)
    if tint is not None and tuple(tint) != (1, 1, 1):
        f = f * np.float32(tint)
    glow = kf(fx.get("glow"), t, 0)
    if glow and glow > 0.01:
        small = cv2.resize(f, (f.shape[1] // 8, f.shape[0] // 8), interpolation=cv2.INTER_AREA)
        bloom = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (f.shape[1], f.shape[0]))
        f = 255 - (255 - f) * (255 - np.clip(bloom * glow, 0, 255)) / 255   # screen the bloom on
    return np.clip(f, 0, 255)


LOCK_DIR = "/Users/mosiho/Projects/Moonshid/footage/work/.locks"


def render_slot(slots=2):
    """Block until one of `slots` render slots is free; the slot is held until this process exits."""
    import fcntl, time
    os.makedirs(LOCK_DIR, exist_ok=True)
    while True:
        for i in range(slots):
            f = open(f"{LOCK_DIR}/slot{i}.lock", "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except OSError:
                f.close()
        print("waiting for a render slot...", flush=True)
        time.sleep(10)


def render(seq, out_dir, name, src_cache=None):
    """Render a sequence to ProRes masters, one per aspect. Returns the duration in seconds."""
    os.makedirs(out_dir, exist_ok=True)
    lock = render_slot()          # at most 2 renders at once on this 16 GB machine
    dur = max(c["f"][1] for c in seq)
    n = int(round(dur * FPS))
    writers = {}
    for a, spec in ASPECTS.items():
        w, h = spec["out"]
        writers[a] = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
             "-r", str(FPS), "-i", "-", "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
             f"{out_dir}/{name}_{a}.mov"], stdin=subprocess.PIPE)
    live = {}
    for k in range(n):
        T = k / FPS
        frames = {a: np.zeros((s["out"][1], s["out"][0], 3), np.float32) for a, s in ASPECTS.items()}
        for i, c in enumerate(seq):
            f0, f1 = c["f"]
            if not (f0 - 1e-6 <= T < f1):
                if i in live and T >= f1:
                    del live[i]          # free the decoded frames as soon as a clip is done
                continue
            t = T - f0
            u = t / (f1 - f0)
            if "color" in c or "fn" in c:
                src_img = None
            else:
                if i not in live:
                    live[i] = Source(c["src"], c["act"], c["s"][0], c["s"][1], c.get("clean", False),
                                     c.get("dedust", False))
                st = c["s"][0] + (c["s"][1] - c["s"][0]) * u
                src_img = live[i].at(st)
            alpha = kf(c.get("fx", {}).get("alpha"), t, 1)
            for a, spec in ASPECTS.items():
                am = None
                if "fn" in c:
                    # custom layer: fn(t, aspect, (w, h), base) -> (rgb float32 HxWx3, alpha HxW in 0..1 or None)
                    img, am = c["fn"](t, a, spec["out"], frames[a])
                    img = np.asarray(img, np.float32)
                elif src_img is None:
                    img = np.empty((spec["out"][1], spec["out"][0], 3), np.float32); img[:] = c["color"]
                else:
                    v = kf(c["cam"][a], t)
                    cx, cy, z = v[:3]
                    rot = v[3] if len(v) > 3 else 0.0     # optional rotation key (degrees)
                    if c.get("clamp"):
                        cx, cy = clamp(src_img, a, cx, cy, z)
                    img = window(src_img, a, cx, cy, z, rot)
                img = effects(img, c, t)
                base = frames[a]
                if c.get("blend") == "screen":
                    top = 255 - (255 - base) * (255 - img) / 255
                else:
                    top = img
                if "wipe" in c and alpha > 0:
                    # luma matte: the new shot appears first where the picture underneath is brightest
                    # (foam, sky), then floods the rest — the sea carries her in.
                    wp = c["wipe"]; pr = kf(wp["keys"], t, 1); soft = wp.get("soft", .3)
                    L = cv2.resize(cv2.GaussianBlur(cv2.resize(base, (base.shape[1] // 8, base.shape[0] // 8),
                                   interpolation=cv2.INTER_AREA), (0, 0), 12), (base.shape[1], base.shape[0]))
                    L = L.mean(axis=2, keepdims=True) / 255
                    L = (L - L.min()) / max(1e-3, L.max() - L.min())
                    m = np.clip((pr * (1 + soft) - (1 - L)) / soft, 0, 1)
                    frames[a] = base * (1 - alpha * m) + top * (alpha * m)
                elif am is not None:
                    k = alpha * np.asarray(am, np.float32)[..., None]
                    frames[a] = base * (1 - k) + top * k
                else:
                    frames[a] = base * (1 - alpha) + top * alpha
        for a in ASPECTS:
            writers[a].stdin.write(np.clip(frames[a], 0, 255).astype(np.uint8).tobytes())
        print(f"\r{name}: {k + 1}/{n}", end="", flush=True)
    print()
    for w in writers.values():
        w.stdin.close(); w.wait()
    return dur
