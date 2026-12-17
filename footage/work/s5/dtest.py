import sys; sys.path.insert(0, "/Users/mosiho/Projects/Moonshid/tools")
import seq, numpy as np, cv2
from PIL import Image
S = seq.Source(seq.__dict__.get("X", "/Users/mosiho/Projects/Moonshid/footage/src/BG_full_4k.webm"), (3840,1644,258), 120.68, 120.84)
print(len(S.frames))
rows = []
for st in (120.70, 120.73, 120.76, 120.79, 120.82):
    fl = S.at(st)
    i = (st - 120.68) * 25; k = int(i); a = i - k
    bl = (S.frames[k].astype(float) * (1 - a) + S.frames[min(k + 1, len(S.frames) - 1)] * a).astype(np.uint8)
    rows.append(np.hstack([cv2.resize(fl, (960, 411), interpolation=cv2.INTER_AREA), cv2.resize(bl, (960, 411), interpolation=cv2.INTER_AREA)]))
Image.fromarray(np.vstack(rows)).save("sheets/dinterp.jpg", quality=85)
