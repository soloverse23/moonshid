"""Typographic proofs: the real fonts set on the real stop frames, with the site's cover/room/ring maths
(a stand-in for browser screenshots, which are not available here). Usage:
  python3 proof.py TIMELINE.js OUT.jpg W H [stop ids...]"""
import sys, json, re, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
FT = "/Users/mosiho/Projects/Moonshid/footage/work/site/fonts_ttf/"
ROOT = "/Users/mosiho/Projects/Moonshid/footage"
tl = json.loads(re.search(r"=\s*(\{.*\})\s*;", open(sys.argv[1]).read(), re.S).group(1))
out, W, H = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
ids = sys.argv[5:]
A = "916" if W / H <= 1 else "169"
FW, FH = (1080, 1920) if A == "916" else (1920, 1080)
SC = 2  # render at 2x
k = max(W / FW, H / FH); dw, dh = FW * k, FH * k; ox, oy = (W - dw) / 2, (H - dh) / 2
def clamp(x, a, b): return max(a, min(b, x))
m = 22 if A == "916" else 34
safe = dict(x0=m, y0=m + 44, x1=W - m, y1=H - m)
vw = W / 100
DISP = clamp(11.6 * vw, 44, 56) if A == "916" else clamp(4.7 * vw, 64, 88)
LYR = clamp(9.4 * vw, 34, 42) if A == "916" else clamp(3.4 * vw, 48, 60)
LAB = 12 if A == "916" else 13
def font(n, px): return ImageFont.truetype(FT + n + ".ttf", int(round(px * SC)))

# where each sequence's frames live (film t -> file, local t)
SEQ = []
acc = 0.0
for i in range(1, 7):
    f = f"{ROOT}/work/s{i}/out/film_{A}.mov"
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
    except ValueError:
        break
    SEQ.append((acc, acc + d, f)); acc += d
def frame(t):
    for a, b, f in SEQ:
        if a <= t < b + 1e-3:
            lt = min(t - a, b - a - 0.02)
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{lt:.3f}", "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            return Image.frombytes("RGB", (FW, FH), raw)
def covered(img):
    return img.resize((int(round(dw * SC)), int(round(dh * SC))), Image.LANCZOS).crop((int(-ox * SC), int(-oy * SC), int(-ox * SC) + W * SC, int(-oy * SC) + H * SC))

def tracked(d, xy, text, f, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track * f.size
    return x - xy[0] - track * f.size
def tw(d, text, f, track=0): return sum(d.textlength(c, font=f) for c in text) + track * f.size * max(0, len(text) - 1)
def wrap(d, text, f, width):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=f) > width * SC: lines.append(cur); cur = w
        else: cur = t
    lines.append(cur); return lines

COPY = {
 "s1-red": [("kicker", "01 — THE VOICE"), ("display", "Moonshid is an Iranian singer and composer.")],
 "s1-amber": [("lyric", "A voice like a lamp left on all night.")],
 "s1-plates": [],
 "s3-door": [("kicker", "02 — ROOTS"), ("display", "Every song begins at a door."), ("link", "FROM MASTAT MIKONAM · WATCH")],
 "s3-carpet": [("lyric", "Woven in old patterns, sung in a voice of now.")],
}
STY = {"s1-red": ("#f4efe6", "bottom"), "s1-amber": ("#f4efe6", "center"), "s1-plates": ("#b3261e", None),
       "s3-door": ("#4a0f0d", "top"), "s3-carpet": ("#efe6d2", "center")}

def block_h(d, items, width, sc=1.0):
    h = 0; lay = []
    DISP_, LYR_ = DISP * sc, LYR * sc
    for kind, text in items:
        if kind == "kicker": f = font("mono", LAB); lh = LAB * 1.2; lines = [text]; gap = 0
        elif kind == "display": f = font("disp", DISP_); lh = DISP_ * 1.02; lines = wrap(d, text, f, width); gap = 18
        elif kind == "lyric": f = font("lyric", LYR_); lh = LYR_ * 1.02; lines = wrap(d, text, f, width); gap = 18 if h else 0
        else: f = font("mono", LAB); lh = LAB + 20; lines = [text]; gap = 14
        if not h: gap = 0
        lay.append((kind, f, lines, h + gap, lh)); h += gap + lh * len(lines)
    return h, lay

def draw_stop(img, sid, t):
    d = ImageDraw.Draw(img)
    room = tl["rooms"].get(sid, {}).get(A)
    col, align = STY[sid]
    if room and "box" in room:
        x, y, w, h = room["box"]
        sx, sy, sw, sh = ox + x * k, oy + y * k, min(w * k, safe["x1"] - safe["x0"]), min(h * k, safe["y1"] - safe["y0"])
        if sx + sw > safe["x1"]: sw -= min(sx + sw - safe["x1"], .15 * sw)
        if sx < safe["x0"]: dd = min(safe["x0"] - sx, .15 * sw); sx += dd; sw -= dd
        sx = clamp(sx, safe["x0"], safe["x1"] - sw); sy = clamp(sy, safe["y0"], safe["y1"] - sh)
        d.rectangle([sx * SC, sy * SC, (sx + sw) * SC, (sy + sh) * SC], outline=(0, 255, 120))
        bh, lay = block_h(d, COPY[sid], sw)
        sc = 1.0
        while bh > sh * 1.08 and sc > .83:
            sc -= .04; bh, lay = block_h(d, COPY[sid], sw, sc)
        top = sy + sh - bh if align == "bottom" else sy + (sh - bh) / 2 if align == "center" else sy
        top = clamp(top, safe["y0"], max(safe["y0"], safe["y1"] - bh))
        for kind, f, lines, yy, lh in lay:
            for i, ln in enumerate(lines):
                Y = (top + yy + i * lh) * SC
                if kind in ("kicker", "link"):
                    if kind == "kicker" and ln.startswith("0"):
                        num, rest = ln.split(" — ", 1)
                        wd = tracked(d, (sx * SC, Y), num + " — ", f, col if sid == "s1-red" else "#b3261e", .14)
                        tracked(d, (sx * SC + wd + .14 * f.size, Y), rest, f, col, .14)
                    else:
                        wd = tracked(d, (sx * SC, Y), ln, f, col, .14)
                        if kind == "link": d.line([sx * SC, Y + (LAB + 6) * SC, sx * SC + wd, Y + (LAB + 6) * SC], fill=col, width=SC)
                else:
                    d.text((sx * SC, Y + (lh - f.size / SC) * SC * .3), ln, font=f, fill=col)
    if room and "ring" in room:
        cx, cy, r = room["ring"]; cx, cy, r = ox + cx * k, oy + cy * k, r * k
        # mirrors core.js STOPS['s1-plates'].ring + ringFit (repeat the phrase, then track to close the circle)
        R = r * (.62 if A == "916" else .895); fs = min(26, max(11, R * (.115 if A == "916" else .105)))
        phrase = "GHAME ESHGH · THE SORROW OF LOVE · "; n1 = len(phrase); C = 2 * math.pi * R
        nat = sum(d.textlength(c, font=font("ring", fs)) / SC for c in phrase)
        reps = max(1, round(C / (nat + n1 * .14 * fs))); kk = 1
        if C * .995 / reps - nat < n1 * .03 * fs:
            kk = C * .995 / (reps * (nat + n1 * .03 * fs))
            if kk < .88 and reps > 1: reps -= 1; kk = min(1, C * .995 / (reps * (nat + n1 * .03 * fs)))
        fs *= kk; text = phrase * reps
        f = font("ring", fs); n = len(text)
        ws = [d.textlength(c, font=f) / SC for c in text]; spacing = (C * .995 - sum(ws)) / n
        print(f"ring {A}: R {R:.0f} font {fs:.1f} x{reps} tracking {spacing / fs:.2f}em")
        s = 0.0
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        for ch, wch in zip(text, ws):
            ang = (s + wch / 2) / R          # radians clockwise from the top
            gx, gy = cx + R * math.sin(ang), cy - R * math.cos(ang)
            g = Image.new("RGBA", (int(fs * 2 * SC), int(fs * 2 * SC)), (0, 0, 0, 0))
            ImageDraw.Draw(g).text((g.width / 2, g.height / 2), ch, font=f, fill=col, anchor="mm")
            g = g.rotate(-math.degrees(ang), resample=Image.BICUBIC)
            ov.alpha_composite(g, (int(gx * SC - g.width / 2), int(gy * SC - g.height / 2)))
            s += wch + spacing
        # multiply blend (printed on the porcelain)
        base = np.asarray(img).astype(float) / 255; o = np.asarray(ov).astype(float) / 255
        rgbm = base * (1 - o[..., 3:]) + base * o[..., :3] * o[..., 3:]
        img.paste(Image.fromarray((rgbm * 255).astype(np.uint8)))
        d = ImageDraw.Draw(img)
        fk = font("mono", 10); fl = font("mono", 11)
        for j, (ln, ff) in enumerate([("GHAME ESHGH", fk), ("WATCH GHAME ESHGH ↗"[:-2], fl)]):
            wdt = tw(d, ln, ff, .2 if j == 0 else .14)
            tracked(d, (cx * SC - wdt / 2, (cy - 14 + j * 20) * SC), ln, ff, col, .2 if j == 0 else .14)

def hero(img):
    d = ImageDraw.Draw(img)
    HE = {"916": dict(kicker=(.5, .405, "c"), wordmark=(.5, .505, "c"), sub=(.5, .638, "c"), cta=(.5, .705, "c"), cue=(.5, .865, "c")),
          "169": dict(kicker=(.06, .105, "l"), wordmark=(.5, .468, "c"), sub=(.06, .655, "l"), cta=(.06, .76, "l"), cue=(.615, .86, "c"))}[A]
    warm, ink = "#f4efe6", "#14110f"
    def pos(key): fx, fy, al = HE[key]; return ox + fx * dw, oy + fy * dh, al
    wmf = font("wm", (15 if A == "916" else 9) * vw)
    x, y, _ = pos("wordmark")
    if A == "916":
        lh = .86 * 15 * vw
        for j, word in enumerate(["MOON", "SHID"]):
            wdt = tw(d, word, wmf, .22); off = (.5 * 15 * vw * SC) if j else 0
            tracked(d, (x * SC - wdt / 2 + off / 2 * 1, (y - lh + j * lh) * SC + (lh * SC - wmf.size) / 2), word, wmf, warm, .22)
    else:
        wdt = tw(d, "MOONSHID", wmf, .22)
        tracked(d, (x * SC - wdt / 2, y * SC - wmf.size * .55), "MOONSHID", wmf, warm, .22)
    for key, text, f, col, tr in [("kicker", "FROM SUNSET TO THE MOON", font("mono", LAB), warm if A == "916" else ink, .14),
                                  ("sub", "Singer & composer.", font("lyric", clamp(8.6 * vw, 30, 38) if A == "916" else LYR), warm if A == "916" else ink, 0),
                                  ("cta", "LISTEN — POSHTE DARYAHA", font("mono", LAB), warm if A == "916" else ink, .14),
                                  ("cue", "SCROLL", font("mono", 11), warm, .3)]:
        x, y, al = pos(key); wdt = tw(d, text, f, tr)
        X = x * SC - wdt / 2 if al == "c" else x * SC
        tracked(d, (X, y * SC - f.size / 2), text, f, col, tr)
        if key == "cta": d.line([X, y * SC + f.size * .8, X + wdt, y * SC + f.size * .8], fill="#b3261e", width=SC)

tiles = []
for sid in ids:
    if sid == "hero":
        img = covered(Image.open(f"{ROOT}/assembled/web/media/hero_{A}.jpg").convert("RGB")); hero(img)
    else:
        t = next(s["t"] for s in tl["stops"] if s["id"] == sid)
        img = covered(frame(t)); draw_stop(img, sid, t)
    tiles.append(img.resize((W, H), Image.LANCZOS))
S = Image.new("RGB", (len(tiles) * (W + 10), H), "gray")
for i, im in enumerate(tiles): S.paste(im, (i * (W + 10), 0))
S.save(out, quality=90)
