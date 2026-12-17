"""strips.py OUT.jpg SRC shot:start:end ...  -> 4 gridded frames per shot, one row per shot"""
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont
out, src, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
W, H, N = 384, 216, 4
font = ImageFont.load_default(size=11)
S = Image.new('RGB', (W * N, H * len(specs)))
for r, sp in enumerate(specs):
    name, a, b = sp.split(':'); a, b = float(a), float(b)
    for j in range(N):
        t = a + 0.05 + (b - a - 0.1) * j / (N - 1)
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={W}:{H}',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        im = Image.frombytes('RGB', (W, H), raw); d = ImageDraw.Draw(im)
        for i in range(1, 10):
            x = W * i / 10; d.line([(x, 0), (x, H)], fill=(0, 160, 220)); y = H * i / 10; d.line([(0, y), (W, y)], fill=(0, 160, 220))
            d.text((x + 1, 1), f'{i}', fill=(0, 255, 255), font=font); d.text((1, y), f'{i}', fill=(0, 255, 255), font=font)
        d.text((W - 90, H - 13), f'#{name} {t:.2f}', fill='yellow', font=font)
        S.paste(im, (j * W, r * H))
S.save(out, quality=82)
