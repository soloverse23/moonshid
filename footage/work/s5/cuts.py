"""cuts.py a b -> per-frame time, mean luma, diff vs previous (BG, 25 fps, active area)"""
import sys, subprocess, numpy as np
SRC = "/Users/mosiho/Projects/Moonshid/footage/src/BG_full_4k.webm"
a, b = float(sys.argv[1]), float(sys.argv[2])
w, h = 192, 82
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', SRC, '-t', f'{b-a:.3f}', '-vf',
                      f'crop=3840:1644:0:258,scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(float)
for i, f in enumerate(fr):
    d = np.abs(f - fr[i-1]).mean() if i else 0
    print(f"{a + i/25:.2f}  L={f.mean():6.1f}  d={d:6.1f}" + ("  <== CUT" if d > 25 else ""))
