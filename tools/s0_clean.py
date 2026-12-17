"""S0 helpers: read GE frames, remove the red neon name from the coat silhouette."""
import subprocess, numpy as np, cv2

SRC = "/Users/mosiho/Projects/Moonshid/footage/src/GE_full_4k.webm"
W, H, Y0 = 3840, 1796, 182  # active picture inside the letterbox


def read_frames(start, dur, fps=24):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", SRC, "-t", str(dur),
           "-vf", f"crop={W}:{H}:0:{Y0}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return np.frombuffer(raw, np.uint8)[: n * W * H * 3].reshape(n, H, W, 3)


def text_mask(f):
    """The neon name: the one big red blob on the coat (thin red fringes on edges are ignored)."""
    r, g, b = [f[..., i].astype(np.int16) for i in range(3)]
    m = ((r > 25) & (g < 0.5 * r) & (b < 0.55 * r)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        # letters live on the coat: middle of frame, below the hat, compact and solid
        if 1300 < x + w / 2 < 2600 and 600 < y + h / 2 < 1200 and a > 2000 and a / (w * h) > 0.3:
            keep[lab == i] = 1
    return keep


def clean(f):
    hit = text_mask(f)
    if not hit.any():
        return f, hit
    # The coat is perfectly flat (value ~6). Replace only the letters and their glow halo, which lives
    # within ~60 px of the letters. No rectangle: a box would also flatten the dark trees above the
    # shoulders and show as a hard-edged block once the camera zooms in.
    ys, xs = np.nonzero(hit)
    pad = 110
    y1, y2 = max(0, ys.min() - pad), min(f.shape[0], ys.max() + pad)
    x1, x2 = max(0, xs.min() - pad), min(f.shape[1], xs.max() + pad)
    box = f[y1:y2, x1:x2].astype(np.float32)
    dist = cv2.distanceTransform((1 - hit[y1:y2, x1:x2]).astype(np.uint8), cv2.DIST_L2, 5)
    red = box[..., 0] - np.maximum(box[..., 1], box[..., 2])
    near = dist < 70
    m = (near & ((box.max(axis=2) < 45) | (red > 2))).astype(np.float32)
    # feather, but never past the halo radius
    alpha = cv2.GaussianBlur(m, (0, 0), 4) * (dist < 85)
    coat = box[(dist > 20) & (dist < 70) & (box.max(axis=2) < 12)]
    base = np.median(coat, axis=0) if len(coat) else np.array([6, 6, 6], np.float32)
    out = f.copy()
    out[y1:y2, x1:x2] = (box * (1 - alpha[..., None]) + base * alpha[..., None]).round().astype(np.uint8)
    grow = np.zeros(f.shape[:2], np.uint8); grow[y1:y2, x1:x2] = (alpha > 0.01)
    return out, grow


if __name__ == "__main__":
    f = read_frames(11.5, 1 / 24)[0]
    out, grow = clean(f)
    d = "/Users/mosiho/Projects/Moonshid/footage/work/s0/"
    cv2.imwrite(d + "clean_full.jpg", cv2.cvtColor(cv2.resize(out, (1280, 599)), cv2.COLOR_RGB2BGR))
    cx = 1980
    v = out[:, cx - 505: cx + 505]
    cv2.imwrite(d + "crop_916.jpg", cv2.cvtColor(cv2.resize(v, (540, 960)), cv2.COLOR_RGB2BGR))
    dsk = out[:, 0:3193]
    cv2.imwrite(d + "crop_169.jpg", cv2.cvtColor(cv2.resize(dsk, (1280, 720)), cv2.COLOR_RGB2BGR))
