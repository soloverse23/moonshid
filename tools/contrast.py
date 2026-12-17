"""Contrast proof for every piece of site type (DIRECTION 9.3, 10.5.5).

For every text element, every film frame of its readable life (stop envelope opacity >= .6), both aspects, from the
web masters (footage/assembled/web/media/film_*.mp4; the hero uses hero_*.jpg): the element is laid out like the site
does (cover maths, rooms, safe rect, the CSS sizes below), drawn as a glyph mask at a reference viewport, its halo
(core.js STOPS.halo -> the CSS --halo-* text-shadows) and vignette are composited over the frame, and the background
luminance is sampled under the glyph mask dilated by 2 px. Ratio = WCAG contrast between the text colour and the
90th (light text) / 10th (dark text) percentile of that background. Pass: >= 4.5 small (<= 24 px), >= 3 display.

  python3 tools/contrast.py                  table for all stops + hero
  python3 tools/contrast.py --stops s1-red   only these (comma list)
  python3 tools/contrast.py --proof DIR      also write one proof image per stop/aspect (the rest frame, type drawn,
                                             rings set as real letters on their circle)
  --timeline FILE   use this timeline.js (e.g. an assemble.py --preview) instead of web/timeline.js
  --work            read the frames from the sequence renders (footage/work/sN/out/film_*.mov, via timeline
                    segments) instead of the web media: proofs against renders that are not assembled yet
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = "/Users/mosiho/Projects/Moonshid"
WEB = f"{ROOT}/footage/assembled/web"
SITE = f"{ROOT}/site"
TTF = os.environ.get("TTF_DIR", "/private/tmp/claude-501/s/761148847551/scratchpad/site/ttf")
VIEW = {"916": (390, 844), "169": (1440, 900)}
FILM = {"916": (1080, 1920), "169": (1920, 1080)}
args = sys.argv[1:]
ONLY = set(args[args.index("--stops") + 1].split(",")) if "--stops" in args else None
PROOF = args[args.index("--proof") + 1] if "--proof" in args else None
TLFILE = args[args.index("--timeline") + 1] if "--timeline" in args else f"{WEB}/timeline.js"
WORK = "--work" in args


def ensure_ttf():
    """woff2 -> ttf once (PIL cannot read woff2)."""
    os.makedirs(TTF, exist_ok=True)
    from fontTools.ttLib import TTFont
    for f in os.listdir(f"{SITE}/fonts"):
        if f.endswith(".woff2") and not os.path.exists(f"{TTF}/{f[:-6]}.ttf"):
            t = TTFont(f"{SITE}/fonts/{f}"); t.flavor = None; t.save(f"{TTF}/{f[:-6]}.ttf")


_fc = {}


def font(fam, px, wght=None):
    key = (fam, round(px, 2), wght)
    if key not in _fc:
        path = {"bodoni": "BodoniModa-latin", "lyric": "InstrumentSerif-Italic-latin", "mono": "IBMPlexMono-500-latin"}[fam]
        f = ImageFont.truetype(f"{TTF}/{path}.ttf", max(1, int(round(px))))
        if fam == "bodoni":
            try:
                f.set_variation_by_axes([wght or 560, min(96, max(6, px))])
            except Exception:
                pass
        _fc[key] = f
    return _fc[key]


def lum(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return c[..., 0] * .2126 + c[..., 1] * .7152 + c[..., 2] * .0722


def ratio(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + .05) / (lo + .05)


def hexrgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


# ---- the site's data -----------------------------------------------------------------------------
ensure_ttf()
TL = json.loads(re.sub(r"^window.TIMELINE = |;\s*$", "", open(TLFILE).read()))
CORE = json.loads(subprocess.run(["node", "-e", f"""
global.window={{}};require('{TLFILE}');const C=require('{SITE}/js/core.js');const TL=window.TIMELINE;C.configure(TL);
const VIEW={json.dumps(VIEW)};
const env={{}},rings={{}};for(const s of TL.stops){{const a=[];for(let i=-15;i<=15;i++){{const t=s.t+i/24;
const e=C.envelope(t,s.t,(TL.textFx||{{}})[s.id]);const fx=C.stopFx(C.STOPS[s.id]||{{}},e,false);a.push([+(t.toFixed(4)),fx.opacity,fx.blur]);}}env[s.id]=a;
const d=C.STOPS[s.id]||{{}};rings[s.id]={{}};for(const A of ['916','169']){{const room=TL.rooms&&TL.rooms[s.id]&&TL.rooms[s.id][A];
if(!d.ring||!room||!room.ring)continue;const [W,H]=VIEW[A],c=C.cover(W,H,A),rp=C.placeRing(c,room.ring);
const g=C.ringGeo(d,rp,A,W,H);rings[s.id][A]={{ok:C.ringViable(d,rp,A,W,H),R:g.R,fs:g.fs,arc:g.arc,cx:rp.cx,cy:rp.cy}};}}}}
console.log(JSON.stringify({{STOPS:C.STOPS,HERO:C.HERO,env,rings}}));"""],
                                 capture_output=True, text=True, check=True).stdout)
STOPS = CORE["STOPS"]
# a sequence's TEXT_COLOR wins (as in site.js)
for _sid, _tc in (TL.get("textColor") or {}).items():
    if _sid in STOPS and not STOPS[_sid].get("none"):
        STOPS[_sid]["color"] = "#14110f" if _tc == "dark" else "#f4efe6" if _tc == "light" else _tc
        STOPS[_sid]["halo"] = "light" if _tc == "dark" else "dark" if _tc == "light" else STOPS[_sid].get("halo")
HTML = open(f"{SITE}/index.html").read()


def strip(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).replace("&amp;", "&").strip()


_ASPECT = ["916"]


def parts_of(stop):
    m = re.search(r'<(section|header) class="stop[^"]*" data-stop="%s"[^>]*>(.*?)</\1>' % re.escape(stop), HTML, re.S)
    body = m.group(2) if m else ""
    parts = []
    for pm in re.finditer(r'<div class="part[^"]*" data-room="(\w+)">(.*?)</div>', body, re.S):
        key, h = pm.group(1), pm.group(2)
        els = []
        for em in re.finditer(r'<(p|h2|blockquote|ol)( class="([^"]*)")?([^>]*)>(.*?)</\1>', h, re.S):
            cls, inner = em.group(3) or "", em.group(5)
            only = re.search(r'data-only="(\d+)"', em.group(4) or "")
            if only and only.group(1) != _ASPECT[0]:
                continue
            if "sr" in cls.split():
                continue
            if "noring" in cls.split() and (CORE["rings"].get(stop, {}).get(_ASPECT[0]) or {}).get("ok"):
                continue
            if em.group(1) == "blockquote":
                pm2 = re.search(r"<p[^>]*>(.*?)</p>", inner, re.S); cm = re.search(r"<cite>(.*?)</cite>", inner, re.S)
                els.append(("lyric", strip(pm2.group(1)), ""))
                if cm:
                    els.append(("cite", strip(cm.group(1)), ""))
            elif em.group(1) == "ol":
                els.append(("tiles", [strip(t) for t in re.findall(r'<span class="t">(.*?)</span>', inner)], ""))
            else:
                kind = next((k for k in ("kicker", "display", "lyric", "note", "links", "cite") if k in cls.split()), None)
                if kind:
                    els.append((kind, strip(inner), cls))
        parts.append((key, els))
    tag = re.search(r'<p class="tag"[^>]*>(.*?)</p>', body)
    ring = re.search(r'<svg class="ring[^"]*"[^>]*data-text="([^"]*)"', body)
    return parts, (strip(tag.group(1)) if tag else None), (ring.group(1) if ring else None)


# ---- layout (a port of core.js cover / placeBox and the CSS type scale) ----------------------------
def cover(a):
    W, H = VIEW[a]; fw, fh = FILM[a]; k = max(W / fw, H / fh)
    return dict(W=W, H=H, k=k, ox=(W - fw * k) / 2, oy=(H - fh * k) / 2, dw=fw * k, dh=fh * k)


def safe(c, a):
    m = 22 if a == "916" else 34
    return dict(x0=m, y0=max(m, 44), x1=c["W"] - m, y1=c["H"] - m)


def place_box(c, box, sf):
    x, y = c["ox"] + box[0] * c["k"], c["oy"] + box[1] * c["k"]
    w, h = min(box[2] * c["k"], sf["x1"] - sf["x0"]), min(box[3] * c["k"], sf["y1"] - sf["y0"])
    if x + w > sf["x1"]:
        w -= min(x + w - sf["x1"], .15 * w)
    if x < sf["x0"]:
        d = min(sf["x0"] - x, .15 * w); x += d; w -= d
    x = min(max(x, sf["x0"]), sf["x1"] - w); y = min(max(y, sf["y0"]), sf["y1"] - h)
    return x, y, w, h


def scale(a):
    W = VIEW[a][0]
    if a == "916":
        return dict(display=min(56, max(44, .116 * W)), lyric=min(42, max(34, .094 * W)), label=12)
    return dict(display=min(88, max(64, .047 * W)), lyric=min(60, max(48, .034 * W)), label=13)


def style(kind, cls, sc):
    """(family, px, line-height factor, letter-spacing em, upper, role, margin-top px)"""
    if kind == "kicker":
        return ("mono", sc["label"], 1.2, .14, True, "small", 0)
    if kind == "display":
        return ("bodoni", sc["display"], 1.02, -.005, False, "display", 18)
    if kind == "lyric":
        return ("lyric", sc["lyric"], 1.02, 0, False, "display", 18)
    if kind == "cite":
        return ("mono", sc["label"], 1.3, .14, True, "small", sc["lyric"] * .9)
    if kind == "note":
        return ("mono", sc["label"], 1.5, .14, True, "small", 16)
    if kind == "links":
        return ("mono", sc["label"], 44 / sc["label"], .14, True, "small", 10)
    raise KeyError(kind)


def text_w(f, s, ls):
    return sum(f.getlength(ch) for ch in s) + ls * max(0, len(s) - 1)


def wrap(f, text, width, ls):
    lines, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if cur and text_w(f, t, ls) > width:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])


def draw_line(d, x, y, s, f, ls, fill=255):
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill); x += f.getlength(ch) + ls


def layout_part(els, box, align, sc, shrink=1.0):
    """-> list of (role, mask-drawing ops, colour key) and total height. ops: (x, y, line, family, px, ls)"""
    x0, y0, w, h = box
    items, y = [], 0
    for kind, text, cls in els:
        if kind == "tiles":
            phone = sc["label"] == 12
            px = 14 if phone else 22
            f = font("bodoni", px, 500)
            ops, hmax = [], 0
            if phone:        # two columns of 44 px rows, the title on one line
                cw = (w - 16) / 2
                for i, t in enumerate(text):
                    ops.append((t, "bodoni", px, 0, y + (i // 2) * 44 + 22 - px * .6, (i % 2) * (cw + 16)))
                hmax = 132
            else:
                cw = (w - 4 * 8) / 5
                y += 10 if items else 0
                for i, t in enumerate(text):
                    for j, ln in enumerate(wrap(f, t, cw, 0)):
                        ops.append((ln, "bodoni", px, 0, y + 12 + j * px * 1.08, i * (cw + 8)))
                        hmax = max(hmax, 12 + (j + 1) * px * 1.08)
            items.append(dict(kind="tiles", role="small", ops=ops, px=px))
            y += hmax + 8
            continue
        fam, px, lh, lsem, up, role, mt = style(kind, cls, sc)
        if kind in ("display", "lyric"):
            px = max(24, px * shrink)
        f = font(fam, px); ls = lsem * px
        s = text.upper() if up else text
        y += mt if items else 0
        lines = wrap(f, s, w, ls)
        ops = []
        for ln in lines:
            top = y + (px * lh - px) / 2 - (px * .1 if fam == "mono" else 0)
            ops.append((ln, fam, px, ls, top, 0))
            y += px * lh
        items.append(dict(kind=kind, role="small" if px <= 24 else role, ops=ops, px=px))
    return items, y


def element_masks(stop, a):
    """-> [(name, role, mask (H, W) float, colour rgb)] at the stop's rest layout, screen px of VIEW[a]"""
    c, sc = cover(a), scale(a)
    sf = safe(c, a)
    d = STOPS.get(stop, {})
    room = dict((TL.get("rooms", {}).get(stop) or {}).get(a) or {})
    for k_, v_ in ((d.get("rooms") or {}).get(a) or {}).items():
        room.setdefault(k_, v_)
    room.update((d.get("roomsOver") or {}).get(a) or {})   # site.js: the site's own label room where a tag took the room
    _ASPECT[0] = a
    parts, tag, ring = parts_of(stop)
    W, H = VIEW[a]
    col = hexrgb(d.get("color", "#f4efe6"))
    out = []
    merged = []
    for key, els in parts:
        if key != "box" and not room.get(key) and any(k == "box" for k, _ in merged):
            next(e for k, e in merged if k == "box").extend(els)
        else:
            merged.append((key, list(els)))
    for key, els in merged:
        shape = room.get(key) or room.get("box")
        if not shape or len(shape) != 4:
            continue
        box = place_box(c, shape, sf)
        shrink = 1.0
        items, hh = layout_part(els, box, d.get("align"), sc)
        while hh > box[3] * 1.08 and shrink > .62:
            shrink -= .04; items, hh = layout_part(els, box, d.get("align"), sc, shrink)
        al = d.get("align")
        y0 = box[1] + (box[3] - hh if al == "bottom" else (box[3] - hh) / 2 if al == "center" else 0)
        y0 = min(max(y0, sf["y0"]), max(sf["y0"], sf["y1"] - hh))
        for it in items:
            m = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(m)
            for ln, fam, px, ls, top, dx in it["ops"]:
                draw_line(dr, box[0] + dx, y0 + top, ln, font(fam, px, 500 if it["kind"] == "tiles" else None), ls)
            ecol = col
            out.append((f"{key}:{it['kind']}", it["role"], np.asarray(m, np.float32) / 255, ecol))
    td = d.get("tag") or {}
    if tag and td and not td.get("svg") and a in (td.get("aspects") or [a]):
        px = (td["size"][a] if isinstance(td["size"], dict) else td["size"]) / 100 * c["dw"]
        f = font("bodoni", px, td.get("wght", 400)); s = tag.upper()
        tw = text_w(f, s, 0); th = px * 1.1
        im = Image.new("L", (int(tw + 20), int(th + 20)), 0); ImageDraw.Draw(im).text((10, 10 - px * .12), s, font=f, fill=255)
        im = im.rotate(-td.get("rot", 0), expand=True, resample=Image.BILINEAR)
        cx, cy = c["ox"] + td["at"][a][0] * c["dw"], c["oy"] + td["at"][a][1] * c["dh"]
        m = Image.new("L", (W, H), 0); m.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
        tcol = hexrgb(td["ink"]) if td.get("ink", "").startswith("#") else col
        out.append(("tag", "display", np.asarray(m, np.float32) / 255, tcol))
    rg = CORE["rings"].get(stop, {}).get(a)
    if ring and rg and rg["ok"]:
        out.append(("ring", "small" if rg["fs"] <= 24 else "display", ring_mask(ring, rg, d, W, H),
                    hexrgb(d["ring"].get("color") or d.get("color", "#f4efe6"))))
    return out


def ring_mask(text, rg, d, W, H):
    """the ring copy set letter by letter on its circle (top-centred arc or full circle), like the SVG textPath"""
    lyric = d["ring"].get("lyric"); fs = rg["fs"]; R = rg["R"]; arc = rg["arc"]
    full = arc >= 359
    t = text if full else re.sub(r"\s*·\s*$", "", text)
    t = t if lyric else t.upper()
    f = font("lyric" if lyric else "bodoni", fs, 520)
    nat = sum(f.getlength(ch) for ch in t)
    L = 2 * np.pi * R * min(arc, 360) / 360
    reps = max(1, round(L / (nat + len(t) * .14 * fs))) if full and d["ring"].get("repeat") else 1
    t = t * reps; nat *= reps
    ls = max(.02 * fs, (L - nat) / max(1, len(t) - (0 if full else 1)))
    m = Image.new("L", (W, H), 0)
    a0 = -np.radians(min(arc, 360) / 2)
    s_ = 0.0
    for ch in t:
        w = f.getlength(ch)
        th = a0 + (s_ + w / 2) / R
        g = Image.new("L", (int(fs * 2), int(fs * 2)), 0)
        ImageDraw.Draw(g).text((fs - w / 2, fs * .45), ch, font=f, fill=255)
        g = g.rotate(-np.degrees(th), resample=Image.BILINEAR)
        x = rg["cx"] + R * np.sin(th); y = rg["cy"] - R * np.cos(th)
        m.paste(g, (int(x - fs), int(y - fs)), g)
        s_ += w + ls
    return np.asarray(m, np.float32) / 255


# ---- halos, vignette ------------------------------------------------------------------------------
HALO = {"dark": ((10, 7, 6), (.62, .5, .34)), "light": ((252, 248, 240), (.66, .52, .36))}


def apply_halo(bg, mask, kind, px):
    """bg float RGB (H, W, 3); CSS text-shadow layers (.06em, .22em, .6em blur) of the glyph shape."""
    if not kind:
        return bg
    colr, alphas = HALO[kind]
    m = Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8))
    out = bg.copy()
    for em, al in zip((.06, .22, .6), alphas):
        sig = max(.5, em * px / 2)
        a = np.asarray(m.filter(ImageFilter.GaussianBlur(sig)), np.float32) / 255 * al
        out = out * (1 - a[..., None]) + np.array(colr, np.float32) * a[..., None]
    return out


def apply_vig(bg, box_center, w, h, light=False):
    H, W = bg.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    dn = np.hypot((xx - box_center[0]) / (w / 2), (yy - box_center[1]) / (h / 2))
    a = np.interp(dn, [0, .55, 1], [.45, .28, 0])
    colr = np.array((250, 246, 238) if light else (20, 17, 15), np.float32)
    return bg * (1 - a[..., None]) + colr * a[..., None]


# ---- frames ---------------------------------------------------------------------------------------
def frames(a, t0, n):
    """n frames from t0 at 24 fps, mapped to the VIEW (object-fit: cover)."""
    c = cover(a); W, H = VIEW[a]
    sw, sh = int(round(c["dw"])), int(round(c["dh"]))
    src, ss = f"{WEB}/media/film_{a}.mp4", t0
    if WORK:
        seg = [g for g in TL["segments"] if g["t0"] <= t0 + 1e-6][-1]
        src, ss = f"{ROOT}/footage/work/{seg['name']}/out/film_{a}.mov", t0 - seg["t0"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, ss):.4f}", "-i", src,
                          "-frames:v", str(n), "-vf", f"scale={sw}:{sh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    k = sw * sh * 3
    out = []
    for i in range(len(raw) // k):
        im = np.frombuffer(raw[i * k:(i + 1) * k], np.uint8).reshape(sh, sw, 3)
        x0, y0 = int(round(-c["ox"])), int(round(-c["oy"]))
        out.append(im[y0:y0 + H, x0:x0 + W].astype(np.float32))
    return out


def measure(bgs, masks, halo, vig=None, shifts=None):
    rows = []
    for name, role, m, colr in masks:
        if m.max() <= 0:
            continue
        core = m > .35
        zone = np.asarray(Image.fromarray(core.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
        Lt = float(lum(np.array(colr)))
        light = Lt > .4
        px = 40 if role == "display" else 13
        worst, wi = 99, -1
        for i, bg in enumerate(bgs):
            b = bg
            if vig:
                b = apply_vig(b, *vig)
            b = apply_halo(b, m if name != "ring" else m * 2, halo, px)
            L = lum(b[zone])
            ref = np.percentile(L, 90) if light else np.percentile(L, 10)
            r = ratio(Lt, ref)
            if r < worst:
                worst, wi = r, i
        rows.append((name, role, worst, wi))
    return rows


def main():
    table, fails = [], 0
    stops = [s for s in TL["stops"] if (ONLY is None or s["id"] in ONLY)]
    for s in stops:
        sid, T = s["id"], s["t"]
        d = STOPS.get(sid, {})
        if d.get("none"):
            table.append((sid, "-", "(rests without words)", "-", 0, -1)); continue
        env = [e for e in CORE["env"][sid] if e[1] >= .6]
        if not env:
            continue
        t0 = env[0][0]; n = len(env)
        for a in ("916", "169"):
            masks = element_masks(sid, a)
            if not masks:
                table.append((sid, a, "(no room)", "-", 0, -1)); continue
            bgs = frames(a, t0, n)
            if not bgs:
                table.append((sid, a, "(no frames: render missing)", "-", 0, -1)); continue
            vig = None
            if d.get("vig", {}).get(a):
                # the site centres the vignette on the first text part (site.js tick: vigOn.S.parts[0]), not on a tag/ring
                pm = [q for q in masks if q[0].startswith("box:")] or masks
                big = np.clip(sum(q[2] for q in pm), 0, 1)
                ys, xs = np.nonzero(big > .3)
                if len(xs):
                    vig = ((xs.mean(), ys.mean()), (xs.max() - xs.min()) * 1.5, (ys.max() - ys.min()) * 1.9, d.get("halo") == "light")
            sc_box = (TL.get("rooms", {}).get(sid) or {}).get(a, {}).get("scrim") or ((d.get("rooms") or {}).get(a) or {}).get("scrim")
            if sc_box:      # the site's scrim (s5 TILE_SCRIM): ink .78 at the frame edge -> 0, bottom up (or out of the corner)
                c_ = cover(a); x0, y0 = c_["ox"] + sc_box[0] * c_["k"], c_["oy"] + sc_box[1] * c_["k"]; hh = sc_box[3] * c_["k"]; ww = sc_box[2] * c_["k"]
                yy, xx = np.mgrid[0:VIEW[a][1], 0:VIEW[a][0]].astype(np.float32)
                inside = (yy >= y0) & (yy <= y0 + hh) & (xx >= x0) & (xx <= x0 + ww)
                if sc_box[0] > 1 or sc_box[0] + sc_box[2] < FILM[a][0] - 1:
                    dn = np.hypot((xx - x0) / ww, (y0 + hh - yy) / hh)
                    al = np.interp(dn, [0, .45, 1], [.78, .5, 0]) * inside
                else:
                    al = np.interp(np.clip((yy - y0) / hh, 0, 1), [0, .36, 1], [0, .86, .9]) * inside   # css .scrim: .9 -> .86 at 64 % -> 0
                bgs = [b * (1 - al[..., None]) + np.array([20, 17, 15], np.float32) * al[..., None] for b in bgs]
            for name, role, r, wi in measure(bgs, masks, d.get("halo"), vig):
                table.append((sid, a, name, role, r, wi))
            if PROOF:
                proof(sid, a, bgs[min(len(bgs) - 1, int(round((T - t0) * 24)))], masks, d.get("halo"), vig)
    # hero: small type over the hero still
    if ONLY is None or "hero" in ONLY:
        for a in ("916", "169"):
            table += hero_rows(a)
    print(f"{'stop':12} {'asp':4} {'element':16} {'role':8} {'min':>6}  pass")
    for sid, a, name, role, r, wi in table:
        need = 4.5 if role == "small" else 3.0
        ok = r >= need if role != "-" else True
        fails += 0 if ok else 1
        print(f"{sid:12} {a:4} {name:16} {role:8} {r:6.2f}  {'ok' if ok else 'FAIL'}" + (f"  (frame {wi})" if not ok else ""))
    print(f"\n{len(table)} elements, {fails} below the threshold")
    return fails


def hero_rows(a):
    c, sc = cover(a), scale(a)
    W, H = VIEW[a]
    im = Image.open(f"{ROOT}/footage/work/s0/out/hero_{a}.png" if WORK else f"{WEB}/media/hero_{a}.jpg").convert("RGB").resize((int(round(c["dw"])), int(round(c["dh"]))))
    x0, y0 = int(round(-c["ox"])), int(round(-c["oy"]))
    bg = np.asarray(im, np.float32)[y0:y0 + H, x0:x0 + W]
    HR = CORE["HERO"][a]
    items = [("kicker", "FROM SUNSET TO THE MOON", "mono", sc["label"], .32, "small"),
             ("sub", "SINGER & COMPOSER.", "mono", sc["label"], .32, "small"),
             ("cta", "LISTEN — POSHTE DARYAHA", "mono", sc["label"], .14, "small"),
             ("cue", "SCROLL", "mono", 11, .3, "small")]
    colours = {k: "#f4efe6" for k in ("kicker", "sub", "cta", "cue")}
    rows = []
    for key, text, fam, px, lsem, role in items:
        fx, fy, al = HR[key]
        f = font(fam, px); tw = text_w(f, text, lsem * px)
        x = c["ox"] + fx * c["dw"] - (tw / 2 if al == "c" else 0); y = c["oy"] + fy * c["dh"] - px / 2
        if key == "cta":
            x += 18 if al != "c" else 0
        m = Image.new("L", (W, H), 0); draw_line(ImageDraw.Draw(m), x, y, text, f, lsem * px)
        col = hexrgb(colours[key])
        halo = "light" if colours[key] == "#14110f" else "dark"
        for name, role2, r, wi in measure([bg], [(key, role, np.asarray(m, np.float32) / 255, col)], halo):
            rows.append(("hero", a, name, role2, r, wi))
    return rows


def proof(sid, a, bg, masks, halo, vig):
    os.makedirs(PROOF, exist_ok=True)
    b = apply_vig(bg, *vig) if vig else bg
    allm = np.clip(sum((m[2] for m in masks), np.zeros(bg.shape[:2], np.float32)), 0, 1)
    b = apply_halo(b, allm, halo, 40)
    for name, role, m, colr in masks:
        al = np.clip(m * (1 if name != "ring" else 1.6), 0, 1)[..., None]
        b = b * (1 - al) + np.array(colr, np.float32) * al
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save(f"{PROOF}/{sid}_{a}.jpg", quality=82)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
