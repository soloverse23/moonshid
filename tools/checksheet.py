"""usage: python3 checksheet.py out.jpg tile_w tile_h cols  file.mov:0,10,20  [file2.mov:...]"""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

out, w, h, cols = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
tiles = []
for spec in sys.argv[5:]:
    path, idx = spec.rsplit(":", 1)
    for i in map(int, idx.split(",")):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{i}),scale={w}:{h}",
                              "-vframes", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(raw) == w * h * 3:
            tiles.append((f"{path.split('/')[-1]} #{i}", Image.frombytes("RGB", (w, h), raw)))
rows = (len(tiles) + cols - 1) // cols
s = Image.new("RGB", (cols * (w + 4), rows * (h + 20)), "gray")
d = ImageDraw.Draw(s)
font = ImageFont.load_default(size=13)
for j, (label, im) in enumerate(tiles):
    x, y = (j % cols) * (w + 4), (j // cols) * (h + 20)
    s.paste(im, (x, y + 20)); d.text((x + 3, y + 3), label, fill="yellow", font=font)
s.save(out, quality=85)
