"""astrip.py OUT.jpg cols t1 t2 ...  -> BG active-picture frames (grid in fractions of the ACTIVE picture)"""
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont
SRC = "/Users/mosiho/Projects/Moonshid/footage/src/BG_full_4k.webm"
out, cols = sys.argv[1], int(sys.argv[2]); ts = [float(x) for x in sys.argv[3:]]
W, H = 768, 329
font = ImageFont.load_default(size=12)
rows = (len(ts) + cols - 1) // cols
S = Image.new('RGB', (W * cols, H * rows))
for j, t in enumerate(ts):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', SRC, '-frames:v', '1',
                          '-vf', f'crop=3840:1644:0:258,scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True).stdout
    im = Image.frombytes('RGB', (W, H), raw); d = ImageDraw.Draw(im)
    for i in range(1, 20):
        c = (0, 160, 220) if i % 2 == 0 else (0, 70, 100)
        x = W * i / 20; d.line([(x, 0), (x, H)], fill=c); y = H * i / 20; d.line([(0, y), (W, y)], fill=c)
        if i % 2 == 0:
            d.text((x + 1, 1), f'{i*5}', fill=(0, 255, 255), font=font); d.text((1, y), f'{i*5}', fill=(0, 255, 255), font=font)
    d.text((W - 70, H - 15), f'{t:.2f}', fill='yellow', font=font)
    S.paste(im, ((j % cols) * W, (j // cols) * H))
S.save(out, quality=85)
