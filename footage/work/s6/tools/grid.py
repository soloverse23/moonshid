"""grid.py OUT.jpg SRC act(w,h,y0) t1 t2 ...  -> 4K stills of the active picture, gridded at .05, 1280 wide"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
out, src, act = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(",")]
ts = [float(v) for v in sys.argv[4:]]
w, h, y0 = act[:3]; x0 = act[3] if len(act) > 3 else 0
TW = 1280; TH = int(TW * h / w)
font = ImageFont.load_default(size=13)
S = Image.new("RGB", (TW, TH * len(ts)))
for r, t in enumerate(ts):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf",
                          f"crop={w}:{h}:{x0}:{y0},scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    im = Image.frombytes("RGB", (TW, TH), raw); d = ImageDraw.Draw(im)
    for i in range(1, 20):
        c = (0, 200, 255) if i % 2 == 0 else (0, 90, 140)
        x = TW * i / 20; y = TH * i / 20
        d.line([(x, 0), (x, TH)], fill=c); d.line([(0, y), (TW, y)], fill=c)
        if i % 2 == 0:
            d.text((x + 2, 2), f".{i*5:02d}", fill=(255, 255, 0), font=font); d.text((2, y + 1), f".{i*5:02d}", fill=(255, 255, 0), font=font)
    d.text((TW - 80, TH - 16), f"{t:.2f}", fill=(255, 80, 80), font=font)
    S.paste(im, (0, r * TH))
S.save(out, quality=85)
