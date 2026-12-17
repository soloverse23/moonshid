"""preview.py OUT.jpg t1 t2 ... -> composited S5 stills (both aspects) at film times, same maths as seq.render,
decoding only a few source frames per clip (never a full render). Tiles are labelled."""
import sys, os, numpy as np, cv2
sys.path.insert(0, "/Users/mosiho/Projects/Moonshid/tools")
import seq, s5
from PIL import Image, ImageDraw, ImageFont

_src = {}
def src_frame(c, st):
    a = max(min(c["s"]), st - 0.09); b = min(max(c["s"]), st + 0.09)
    key = (c["src"], round(a, 3), round(b, 3), c.get("clean", False))
    if key not in _src:
        if len(_src) > 6: _src.clear()
        _src[key] = seq.Source(c["src"], c["act"], a, max(b, a + 0.01), c.get("clean", False))
    return _src[key].at(st)

def frame(SEQ, T):
    frames = {a: np.zeros((s["out"][1], s["out"][0], 3), np.float32) for a, s in seq.ASPECTS.items()}
    for c in SEQ:
        f0, f1 = c["f"]
        if not (f0 - 1e-6 <= T < f1): continue
        t = T - f0; u = t / (f1 - f0)
        src_img = None
        if not ("color" in c or "fn" in c):
            src_img = src_frame(c, c["s"][0] + (c["s"][1] - c["s"][0]) * u)
        alpha = seq.kf(c.get("fx", {}).get("alpha"), t, 1)
        for a, spec in seq.ASPECTS.items():
            am = None
            if "fn" in c:
                img, am = c["fn"](t, a, spec["out"], frames[a]); img = np.asarray(img, np.float32)
            elif src_img is None:
                img = np.empty((spec["out"][1], spec["out"][0], 3), np.float32); img[:] = c["color"]
            else:
                v = seq.kf(c["cam"][a], t); cx, cy, z = v[:3]; rot = v[3] if len(v) > 3 else 0.0
                if c.get("clamp"): cx, cy = seq.clamp(src_img, a, cx, cy, z)
                img = seq.window(src_img, a, cx, cy, z, rot)
            img = seq.effects(img, c, t)
            base = frames[a]
            top = 255 - (255 - base) * (255 - img) / 255 if c.get("blend") == "screen" else img
            if "wipe" in c and alpha > 0:
                wp = c["wipe"]; pr = seq.kf(wp["keys"], t, 1); soft = wp.get("soft", .3)
                L = cv2.resize(cv2.GaussianBlur(cv2.resize(base, (base.shape[1] // 8, base.shape[0] // 8),
                               interpolation=cv2.INTER_AREA), (0, 0), 12), (base.shape[1], base.shape[0]))
                L = L.mean(axis=2, keepdims=True) / 255; L = (L - L.min()) / max(1e-3, L.max() - L.min())
                m = np.clip((pr * (1 + soft) - (1 - L)) / soft, 0, 1)
                frames[a] = base * (1 - alpha * m) + top * (alpha * m)
            elif am is not None:
                k = alpha * np.asarray(am, np.float32)[..., None]; frames[a] = base * (1 - k) + top * k
            else:
                frames[a] = base * (1 - alpha) + top * alpha
    return {a: np.clip(f, 0, 255).astype(np.uint8) for a, f in frames.items()}

if __name__ == "__main__":
    out = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]
    font = ImageFont.load_default(size=16)
    rooms = getattr(s5, "TEXT_ROOM", {})
    tiles = []
    for T in ts:
        only = os.environ.get("ONLY"); SEQ = [s5.S5[int(i)] for i in only.split(",")] if only else s5.S5
        fr = frame(SEQ, T)
        for a in ("916", "169"):
            im = Image.fromarray(fr[a]); d = ImageDraw.Draw(im)
            for stop, st in s5.STOPS.items():
                if abs(st - T) < 0.05 and stop in rooms:
                    x, y, w, h = rooms[stop][a]; d.rectangle([x, y, x + w, y + h], outline=(255, 60, 60), width=3)
            s = 0.25 if a == "916" else 0.25
            im = im.resize((int(im.width * s), int(im.height * s)))
            ImageDraw.Draw(im).text((4, 4), f"{T:.2f} {a}", fill="yellow", font=font)
            tiles.append(im)
    # layout: rows of (916, 169) pairs
    cols = int(sys.argv[0] and os.environ.get("COLS", "2"))
    pw = 270 + 480 + 8; ph = 480
    n = len(ts); per = cols
    S = Image.new("RGB", (pw * per, ph * ((n + per - 1) // per)), (60, 60, 60))
    for i in range(n):
        x = (i % per) * pw; y = (i // per) * ph
        S.paste(tiles[2 * i], (x, y)); S.paste(tiles[2 * i + 1], (x + 274, y))
    S.save(out, quality=88)
