"""track.py a b step y0 y1 [thr] -> x centroid & extent of dark pixels (her) in rows y0..y1, and top row of dark mass"""
import sys, subprocess, numpy as np, cv2
SRC = "/Users/mosiho/Projects/Moonshid/footage/src/BG_full_4k.webm"
a, b, st, y0, y1 = map(float, sys.argv[1:6]); thr = float(sys.argv[6]) if len(sys.argv) > 6 else 0.55
W, H = 640, 274
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', SRC, '-t', f'{b-a:.3f}', '-vf',
                      f'crop=3840:1644:0:258,scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)
k = max(1, int(round(st * 25)))
for i in range(0, len(fr), k):
    f = cv2.GaussianBlur(fr[i], (0, 0), 3)
    band = f[int(y0*H):int(y1*H)]
    m = band < thr * np.median(band)
    col = m.mean(axis=0)
    col[:int(.15*W)] = 0; col[int(.85*W):] = 0
    xs = np.where(col > 0.3)[0]
    if len(xs) == 0:
        print(f"{a+i/25:.2f} -"); continue
    # largest contiguous run of columns
    runs = np.split(xs, np.where(np.diff(xs) > 3)[0] + 1); r = max(runs, key=len)
    x0, x1 = r[0]/W, r[-1]/W
    cx = (col[r] * r).sum() / col[r].sum() / W
    rows = (f[:, r[0]:r[-1]+1] < thr*np.median(band)).mean(axis=1)
    top = np.where(rows > 0.4)[0]
    print(f"{a+i/25:.2f} cx={cx:.3f} x=[{x0:.3f},{x1:.3f}] top={top[0]/H if len(top) else -1:.3f}")
