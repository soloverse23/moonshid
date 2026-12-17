import subprocess, numpy as np, sys
sys.path.insert(0, "/Users/mosiho/Projects/Moonshid/tools")
import seq, handoffs as H
D = "/Users/mosiho/Projects/Moonshid/footage/work/s6/out"
for a, (w, h) in (("916", (1080, 1920)), ("169", (1920, 1080))):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{D}/film_{a}.mov", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    S = seq.Source(H.HANDOFF_56["src"], H.HANDOFF_56["act"], 120.84, 120.84)
    cx, cy, z = H.HANDOFF_56["cam"][a][0][1:]
    ho = seq.window(S.at(120.84), a, cx, cy, z).astype(float)
    print(a, "frames", len(F), "first 4 vs handoff:", [round(np.abs(F[k].astype(float) - ho).mean(), 3) for k in range(4)])
    d = [np.abs(F[k + 1].astype(float) - F[k].astype(float)).mean() for k in range(len(F) - 1)]
    print(a, "diffs:", " ".join(f"{k+1}:{v:.1f}" for k, v in enumerate(d)))
    last = F[-1].astype(float); same = 0
    for k in range(len(F) - 1, -1, -1):
        if np.abs(F[k].astype(float) - last).max() <= 1: same += 1
        else: break
    print(a, "identical final frames:", same)
