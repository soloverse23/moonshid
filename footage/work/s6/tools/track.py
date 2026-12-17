"""Per-frame hat / horizon measurements for S6 (GE #28 and PD #116), at quarter resolution.
Writes footage/work/s6/data/track.json: {GE: [[t, brimL, brimR, brimY, crownTop, horizon], ...], PD: [...]}
All values are fractions of the ACTIVE picture."""
import subprocess, json, numpy as np, cv2
SRC = "/Users/mosiho/Projects/Moonshid/footage/src"
def frames(path, crop, t0, dur, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", path, "-t", f"{dur:.3f}", "-vf",
                          f"crop={crop},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)
out = {}
# GE: brim = widest dark row in y .15-.45 (x .2-.85); crown = first dark row (x .3-.7); horizon = treeline top in side columns
w, h = 960, 449
F = frames(f"{SRC}/GE_full_4k.webm", "3840:1796:0:182", 138.70, 3.70, w, h)
rows = []
for i, f in enumerate(F):
    dark = f < 60
    best = (0, 0, 0, 0)
    for y in range(int(.12 * h), int(.45 * h)):
        xs = np.where(dark[y, int(.2 * w):int(.85 * w)])[0]
        if len(xs) and xs[-1] - xs[0] > best[0]:
            best = (xs[-1] - xs[0], xs[0] + int(.2 * w), xs[-1] + int(.2 * w), y)
    sub = dark[:, int(.30 * w):int(.70 * w)]
    r = np.where(sub.mean(axis=1) > .03)[0]
    crown = r[0] / h if len(r) else 0
    side = np.concatenate([f[:, :int(.22 * w)], f[:, int(.80 * w):]], axis=1).astype(float)
    prof = (side < 110).mean(axis=1)            # fraction of dark pixels per row (treeline)
    hz = np.where(prof[int(.45 * h):] > .35)[0]
    hz = (hz[0] + int(.45 * h)) / h if len(hz) else .75
    rows.append([138.70 + i / 24, best[1] / w, best[2] / w, best[3] / h, crown, hz])
out["GE"] = rows
# PD: brim = widest dark row in y .08-.40 around the hat (x .3-.62); crown top
w, h = 960, 540
F = frames(f"{SRC}/PD_full_4k.webm", "3840:2160:0:0", 186.10, 1.00, w, h)
rows = []
for i, f in enumerate(F):
    dark = f < 75
    best = (0, 0, 0, 0)
    for y in range(int(.10 * h), int(.36 * h)):
        xs = np.where(dark[y, int(.30 * w):int(.62 * w)])[0]
        if len(xs) and xs[-1] - xs[0] > best[0]:
            best = (xs[-1] - xs[0], xs[0] + int(.30 * w), xs[-1] + int(.30 * w), y)
    sub = dark[:, int(.38 * w):int(.54 * w)]
    r = np.where(sub.mean(axis=1) > .1)[0]
    crown = r[0] / h if len(r) else 0
    rows.append([186.10 + i / 24, best[1] / w, best[2] / w, best[3] / h, crown, 0])
out["PD"] = rows
json.dump(out, open("/Users/mosiho/Projects/Moonshid/footage/work/s6/data/track.json", "w"))
for k in out:
    for r in out[k][::4]:
        print(k, " ".join(f"{v:.3f}" for v in r))
