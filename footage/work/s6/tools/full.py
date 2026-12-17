"""full.py TAG t1 t2 ... -> full-res pngs of s6 frames (both aspects), downscaled 50% into one sheet per aspect"""
import sys, numpy as np, cv2
sys.path.insert(0, "/Users/mosiho/Projects/Moonshid/tools")
import s6, seq, handoffs as H
tag = sys.argv[1]; ts = [float(v) for v in sys.argv[2:]]
bg = seq.Source(H.HANDOFF_56["src"], H.HANDOFF_56["act"], 120.84, 120.84)
for a in ("916", "169"):
    W, Hh = s6.SIZE[a]; ims = []
    for T in ts:
        base = np.zeros((Hh, W, 3), np.float32)
        if T < s6.BG_END:
            cx, cy, z = H.HANDOFF_56["cam"][a][0][1:]
            base = seq.window(bg.at(120.84), a, cx, cy, z).astype(np.float32)
        img, _ = s6.world(T, a, (W, Hh), base)
        im = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        cv2.putText(im, f"{a} {T:.2f}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 2)
        ims.append(cv2.resize(im, (W // 2, Hh // 2), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"/Users/mosiho/Projects/Moonshid/footage/work/s6/full_{tag}_{a}.jpg", np.hstack(ims) if a == "916" else np.vstack([np.hstack(ims[i:i+2]) if len(ims[i:i+2])==2 else np.hstack([ims[i], np.zeros_like(ims[i])]) for i in range(0, len(ims), 2)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
