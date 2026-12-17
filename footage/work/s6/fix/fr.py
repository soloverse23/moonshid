"""fr.py TAG aspect t1 t2 ... -> full-res pngs fix/TAG_<aspect>_<t>.png via s6.world (same path as render)"""
import sys, numpy as np, cv2, time
sys.path.insert(0, "/Users/mosiho/Projects/Moonshid/tools")
import s6, seq, handoffs as H
tag, asp = sys.argv[1], sys.argv[2].split(",")
ts = [float(v) for v in sys.argv[3:]]
bg = None
for T in ts:
    for a in asp:
        W, Hh = s6.SIZE[a]
        base = np.zeros((Hh, W, 3), np.float32)
        if T < s6.BG_END:
            if bg is None: bg = seq.Source(H.HANDOFF_56["src"], H.HANDOFF_56["act"], 120.84, 120.84)
            cx, cy, z = H.HANDOFF_56["cam"][a][0][1:]
            base = seq.window(bg.at(120.84), a, cx, cy, z).astype(np.float32)
        t0 = time.time()
        img, _ = s6.world(T, a, (W, Hh), base)
        print(a, T, f"{time.time()-t0:.2f}s", flush=True)
        cv2.imwrite(f"/Users/mosiho/Projects/Moonshid/footage/work/s6/fix/{tag}_{a}_{T:.3f}.png", cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
