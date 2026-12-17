"""Optical-flow frame interpolation (DIS flow, computed at reduced size, applied at full size).

at(frames, t) -> frame at fractional index t, warping both neighbours toward t and blending.
Much cleaner than a straight cross-blend on moving edges (hat brims, hair, lights).
"""
import numpy as np, cv2

_dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
_cache = {}
SCALE = 0.25  # flow is computed at quarter size, plenty for slow camera/subject motion


def _flow(a, b, key):
    if key in _cache:
        return _cache[key]
    sa = cv2.resize(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    sb = cv2.resize(cv2.cvtColor(b, cv2.COLOR_RGB2GRAY), None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    f = _dis.calc(sa, sb, None)
    f = cv2.resize(f, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR) / SCALE
    if len(_cache) > 8:
        _cache.pop(next(iter(_cache)))
    _cache[key] = f
    return f


def _warp(img, flow, s):
    h, w = flow.shape[:2]
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    s = np.float32(s)
    mx = (gx + flow[..., 0] * s).astype(np.float32)
    my = (gy + flow[..., 1] * s).astype(np.float32)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def at(frames, t):
    n = len(frames)
    t = min(max(t, 0), n - 1)
    i = int(np.floor(t)); a = t - i
    if a < 1e-3 or i + 1 >= n:
        return frames[i]
    if a > 1 - 1e-3:
        return frames[i + 1]
    fa, fb = frames[i], frames[i + 1]
    f_ab = _flow(fa, fb, (id(frames), i, "ab"))
    f_ba = _flow(fb, fa, (id(frames), i, "ba"))
    wa = _warp(fa, f_ba, a)        # pull pixels of A toward time t
    wb = _warp(fb, f_ab, 1 - a)    # pull pixels of B back toward time t
    return (wa.astype(np.float32) * (1 - a) + wb.astype(np.float32) * a).astype(np.uint8)
