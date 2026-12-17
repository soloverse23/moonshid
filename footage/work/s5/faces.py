"""faces.py a b step -> face boxes (active fractions) via Haar frontal+profile"""
import sys, subprocess, numpy as np, cv2
SRC = "/Users/mosiho/Projects/Moonshid/footage/src/BG_full_4k.webm"
a, b, st = map(float, sys.argv[1:4])
W, H = 1280, 548
fc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
pc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', SRC, '-t', f'{b-a:.3f}', '-vf',
                      f'crop=3840:1644:0:258,scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
k = max(1, int(round(st * 25)))
for i in range(0, len(fr), k):
    g = cv2.equalizeHist(cv2.cvtColor(fr[i], cv2.COLOR_RGB2GRAY))
    out = []
    for c, nm in ((fc, "F"), (pc, "P")):
        for (x, y, w, h) in c.detectMultiScale(g, 1.1, 5, minSize=(30, 30)):
            out.append(f"{nm}({(x+w/2)/W:.3f},{(y+h/2)/H:.3f} w{w/W:.3f})")
    gf = cv2.flip(g, 1)
    for (x, y, w, h) in pc.detectMultiScale(gf, 1.1, 5, minSize=(30, 30)):
        out.append(f"p({1-(x+w/2)/W:.3f},{(y+h/2)/H:.3f} w{w/W:.3f})")
    print(f"{a + i/25:.2f}", " ".join(out))
