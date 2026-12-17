"""preview.py OUT.jpg T1 T2 ... : composite single S3 frames (same maths as seq.render) for both aspects."""
import sys, os, numpy as np, cv2
sys.path.insert(0, "/Users/mosiho/Projects/Moonshid/tools")
import seq, s3
from PIL import Image, ImageDraw, ImageFont
from seq import kf, ASPECTS

def frame(T):
    frames = {a: np.zeros((s["out"][1], s["out"][0], 3), np.float32) for a, s in ASPECTS.items()}
    for c in [s3.S3[i] for i in map(int, os.environ.get("ONLY", ",".join(map(str, range(len(s3.S3))))).split(","))]:
        f0, f1 = c["f"]
        if not (f0 - 1e-6 <= T < f1): continue
        t = T - f0; u = t / (f1 - f0)
        src_img = None
        if not ("color" in c or "fn" in c):
            st = c["s"][0] + (c["s"][1] - c["s"][0]) * u
            src = seq.Source(c["src"], c["act"], st - 0.001, st - 0.001 + 0.05)
            src_img = src.frames[0]
        alpha = kf(c.get("fx", {}).get("alpha"), t, 1)
        for a, spec in ASPECTS.items():
            am = None
            if "fn" in c:
                img, am = c["fn"](t, a, spec["out"], frames[a]); img = np.asarray(img, np.float32)
            elif src_img is None:
                img = np.empty((spec["out"][1], spec["out"][0], 3), np.float32); img[:] = c["color"]
            else:
                v = kf(c["cam"][a], t); cx, cy, z = v[:3]; rot = v[3] if len(v) > 3 else 0.0
                if c.get("clamp"): cx, cy = seq.clamp(src_img, a, cx, cy, z)
                img = seq.window(src_img, a, cx, cy, z, rot)
            img = seq.effects(img, c, t)
            base = frames[a]
            top = 255 - (255 - base) * (255 - img) / 255 if c.get("blend") == "screen" else img
            if am is not None:
                k = alpha * np.asarray(am, np.float32)[..., None]; frames[a] = base * (1 - k) + top * k
            else:
                frames[a] = base * (1 - alpha) + top * alpha
    return {a: np.clip(f, 0, 255).astype(np.uint8) for a, f in frames.items()}

out = sys.argv[1]; Ts = [float(x) for x in sys.argv[2:]]
rooms = os.environ.get("ROOMS")
font = ImageFont.load_default(size=14)
K = float(os.environ.get("K", "1")); tw = int(216*K); th9 = int(384*K); tw16 = int(384*K); th16 = int(216*K)
S = Image.new("RGB", (len(Ts) * (tw + tw16 + 8), th9 + 18), "gray")
for i, T in enumerate(Ts):
    fr = frame(T)
    x = i * (tw + tw16 + 8)
    for a, (ww, hh), dx in (("916", (tw, th9), 0), ("169", (tw16, th16), tw + 4)):
        im = Image.fromarray(fr[a])
        if rooms:
            d = ImageDraw.Draw(im)
            for stop, r in s3.TEXT_ROOM.items():
                if abs(T - s3.STOPS[stop]) < .05:
                    X, Y, Wd, Hd = r[a]; d.rectangle([X, Y, X + Wd, Y + Hd], outline=(255, 255, 0), width=4)
        if len(Ts) <= 2: im.save(out.replace(".jpg", f"_{T}_{a}.jpg"), quality=90)
        S.paste(im.resize((ww, hh), Image.LANCZOS), (x + dx, 18))
    ImageDraw.Draw(S).text((x + 3, 2), f"T {T:.3f}", fill="yellow", font=font)
S.save(out, quality=88)
