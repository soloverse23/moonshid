"""Shot detection + labeled contact sheets.
usage: python3 shotlog.py <video> <out_dir> [threshold]
Writes <id>.shots.json and <id>.shots-N.jpg (labeled thumbnails, one per shot).
"""
import sys, json, os, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 0.45
vid = os.path.splitext(os.path.basename(src))[0]
cap = cv2.VideoCapture(src)
fps = cap.get(cv2.CAP_PROP_FPS)
prev, cuts, i, frames_mid = None, [0], 0, {}
while True:
    ok, f = cap.read()
    if not ok:
        break
    small = cv2.resize(f, (160, 90))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, [16, 8, 8], [0, 180, 0, 256, 0, 256])
    cv2.normalize(h, h)
    if prev is not None:
        d = cv2.compareHist(prev, h, cv2.HISTCMP_BHATTACHARYYA)
        if d > thr and i - cuts[-1] > fps * 0.4:
            cuts.append(i)
    prev = h
    i += 1
total = i
cuts.append(total)
shots = []
for k in range(len(cuts) - 1):
    a, b = cuts[k], cuts[k + 1]
    shots.append({"n": k, "start": round(a / fps, 2), "end": round(b / fps, 2), "len": round((b - a) / fps, 2)})
# grab thumbnails: 3 per shot (start+10%, mid, end-10%) so camera motion is visible
cap = cv2.VideoCapture(src)
thumbs = []
for s in shots:
    row = []
    for p in (0.12, 0.5, 0.88):
        t = s["start"] + (s["end"] - s["start"]) * p
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            f = np.zeros((90, 160, 3), np.uint8)
        f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
        row.append(Image.fromarray(f).resize((200, int(200 * f.shape[0] / f.shape[1]))))
    thumbs.append((s, row))
font = ImageFont.load_default(size=15)
W, H = 200, thumbs[0][1][0].height
cols, per = 4, 40  # 4 shots (x3 frames) per row
for page in range(0, len(thumbs), per):
    chunk = thumbs[page:page + per]
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (3 * W + 10), rows * (H + 22)), "black")
    d = ImageDraw.Draw(sheet)
    for j, (s, row) in enumerate(chunk):
        x, y = (j % cols) * (3 * W + 10), (j // cols) * (H + 22)
        for q, im in enumerate(row):
            sheet.paste(im, (x + q * W, y + 20))
        m = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
        d.text((x + 2, y + 2), f"#{s['n']}  {m(s['start'])}-{m(s['end'])}  ({s['len']}s)", fill="yellow", font=font)
    sheet.save(f"{out}/{vid}.shots-{page // per}.jpg", quality=82)
json.dump({"id": vid, "fps": fps, "shots": shots}, open(f"{out}/{vid}.shots.json", "w"), indent=1)
print(vid, "fps", round(fps, 3), "shots", len(shots), "pages", (len(thumbs) + per - 1) // per)
