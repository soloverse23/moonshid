"""frames.py OUT.jpg t0 t1 [step_frames] [tile_w] [cols]: every Nth MM frame in [t0,t1] at 25fps, gridded, labelled."""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
MM = "/Users/mosiho/Projects/Moonshid/footage/src/MM_full_4k.webm"
out, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
W = int(sys.argv[5]) if len(sys.argv) > 5 else 320
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 6
H = int(W * 2160 / 3456)
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", MM, "-t", f"{t1 - t0:.3f}",
                      "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
n = len(raw) // (W * H * 3)
fr = [np.frombuffer(raw[i * W * H * 3:(i + 1) * W * H * 3], np.uint8).reshape(H, W, 3) for i in range(n)]
sel = list(range(0, n, step))
font = ImageFont.load_default(size=11)
rows = (len(sel) + cols - 1) // cols
S = Image.new("RGB", (cols * W, rows * H))
for j, i in enumerate(sel):
    im = Image.fromarray(fr[i]); d = ImageDraw.Draw(im)
    for k in range(1, 10):
        x = W * k / 10; y = H * k / 10
        d.line([(x, 0), (x, H)], fill=(0, 140, 200)); d.line([(0, y), (W, y)], fill=(0, 140, 200))
        d.text((x + 1, 1), str(k), fill=(0, 255, 255), font=font); d.text((1, y), str(k), fill=(0, 255, 255), font=font)
    m = fr[i].mean()
    d.text((3, H - 13), f"{t0 + i / 25:.2f} L{m:.0f}", fill="yellow", font=font)
    S.paste(im, ((j % cols) * W, (j // cols) * H))
S.save(out, quality=85)
print(n, "frames")
