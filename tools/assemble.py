"""Join every finished sequence into footage/assembled/.

assembled/
  master/film_{916,169}.mov    the whole film so far, T0 included (ProRes, for watching/editing)
  master/hero_*.png, loop_*.mov
  watch_{916,169}.mp4          easy-to-play copy of the master
  web/                         the scroll test page with anchors
    media/loop_*.mp4, hero_*.jpg   hero (the site zooms the loop itself for T0)
    media/film_*.mp4               the site film: starts at S1 (black), all-intra for instant seeking
    timeline.js                    stops, lengths, text rooms and text tracks, generated from the sequence files

  python3 tools/assemble.py              full assemble (masters, watch copies, web media, timeline.js)
  python3 tools/assemble.py --timeline   only rewrite web/timeline.js (fast; sequences not yet in web/media are left out)
  python3 tools/assemble.py --preview OUT.js   timeline of every rendered sequence, written elsewhere (site testing)

timeline.js (window.TIMELINE) carries, per site-film stop id ("sN-name", film seconds from S1's start):
  stops    [{id, t}]
  rooms    {id: {"916": room, "169": room}}  room = {"box": [x, y, w, h]} and/or {"ring": [cx, cy, r]},
           plus any extra named shapes a sequence exports (e.g. "button": [cx, cy, r], "right": [x, y, w, h]).
           Sequences export TEXT_ROOM = {stop: {aspect: (x,y,w,h) | (cx,cy,r) | {name: tuple}}} in output px.
  tracks   {id: {aspect: [[t, x, y, s, blur, rot], ...]}}  film seconds, output px. From a sequence's TRACKS
           (times may be sequence-relative; they are shifted to film time), or derived here from the clip
           cameras for stops that have a room but no track (S1): the room centre is pinned to the scenery.
  ringTracks {id: {aspect: [[t, cx, cy, r_disc, r_rosette], ...]}}  from a sequence's RINGS (S4 mandala); the
           stop's room gets "ring": [cx, cy, r_disc] at the stop when it has none
  textFx   {id: {"mode": str, "reveal": [t0, t1], "exit": [t0, t1]}}  from a sequence's TEXT_FX, in film seconds
  endColor mean RGB of the site film's last frame (the epilogue builds on it)
  moonEnd  handoffs.MOON_END (the Contact moon button, output px)
  heroT0   handoffs.HERO_T0 {T, EXP, SLIDE, aspects: {a: {target, zmax}}} (core.js heroCam reads it)
  streak01 handoffs.STREAK_01 {a: {top, bottom, w}} output px: the hero neon's last stroke lands on it
  neonRed  handoffs.NEON_RED
  heroMeta footage/work/s0/out/hero_meta.json (when the hero exports it)
  light    {id: {aspect: [[t, x, y, r, g, b, k], ...]}}  from a sequence's LIGHT, film seconds, output px
  seamMarks {key: {"t": [t0, t1], "mode": str, "word"?: str, aspect: [[t, x, y, s, rot, blur], ...]}} from SEAM_MARKS
           (exported for reference; the site does not draw seam words since the user's restart notes, DIRECTION 13.2)
  textColor {id: "dark" | "light" | "#rrggbb"}  a sequence's TEXT_COLOR (the ink its rooms were measured for)
  segments [{name, t0}]  where each sequence starts on the site film (tools/contrast.py --work reads the renders)
All sequence exports are optional: a missing one is simply left out (the site has fallbacks).
"""
import subprocess, os, sys, json, shutil
sys.path.insert(0, os.path.dirname(__file__))

ROOT = "/Users/mosiho/Projects/Moonshid/footage"
A = f"{ROOT}/assembled"
S0 = f"{ROOT}/work/s0/out"
# sequences that live on the site film, in order: (name, folder, stops relative to the sequence)
# auto-discovery: tools/s1.py ... s6.py with a STOPS dict, and a rendered work/sN/out/film_916.mov + film_169.mov
import importlib
TIMELINE_ONLY = "--timeline" in sys.argv
ASSUME = "--assume" in sys.argv     # with --preview: unrendered sequences count with their clip-list length
ASSUMED = {}
FILM_SEQS = []
for i in range(1, 7):
    folder = f"{ROOT}/work/s{i}/out"
    if os.path.exists(f"{os.path.dirname(__file__)}/s{i}.py") and all(
            os.path.exists(f"{folder}/film_{a}.mov") for a in ("916", "169")):
        FILM_SEQS.append((f"s{i}", folder, importlib.import_module(f"s{i}").STOPS))
    elif ASSUME and "--preview" in sys.argv and os.path.exists(f"{os.path.dirname(__file__)}/s{i}.py"):
        m = importlib.import_module(f"s{i}")
        ASSUMED[folder] = max(c["f"][1] for c in getattr(m, f"S{i}") if c["f"][1] is not None)
        FILM_SEQS.append((f"s{i}", folder, m.STOPS))
    else:
        break   # sequences must be contiguous
# --preview OUT.js : timeline of every rendered sequence (media or not) written to OUT.js, for testing the site
PREVIEW = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
if PREVIEW:
    TIMELINE_ONLY = True
# web/media/manifest.json: each sequence's duration at the moment the media was encoded. The timeline is built
# from it, so a builder re-rendering a sequence (unreadable or a different length) never desyncs the site.
MANIFEST_P = f"{A}/web/media/manifest.json"
try:
    MANIFEST = json.load(open(MANIFEST_P))
except (OSError, ValueError):
    MANIFEST = {}
if TIMELINE_ONLY and not PREVIEW and MANIFEST:
    FILM_SEQS = [item for item in FILM_SEQS if item[0] in MANIFEST]
elif TIMELINE_ONLY and not PREVIEW:
    # the timeline must describe the media that is actually encoded: drop sequences not in web/media yet
    def _d(p):
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True).stdout or 0)
    have, acc, keep = _d(f"{A}/web/media/film_916.mp4"), 0.0, []
    for item in FILM_SEQS:
        d = _d(f"{item[1]}/film_916.mov")
        if d <= 0:
            print(f"--timeline: {item[0]} is being rendered (unreadable); left out")
            break
        acc += d
        if acc > have + 0.1:
            print(f"--timeline: {item[0]} is rendered but not in web/media yet (run a full assemble); left out")
            break
        keep.append(item)
    FILM_SEQS = keep
print("sequences:", [n for n, _, _ in FILM_SEQS])


def run(*a):
    subprocess.run(a, check=True)


def dur(p):
    for folder, d in ASSUMED.items():
        if p.startswith(folder):
            return d
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                         capture_output=True, text=True).stdout
    try:
        return float(out)
    except ValueError:
        if ASSUME:      # preview only: a file still being rendered counts with its clip-list length
            name = os.path.basename(os.path.dirname(os.path.dirname(p)))
            m = importlib.import_module(name)
            return max(c["f"][1] for c in getattr(m, name.upper()) if c["f"][1] is not None)
        raise


def concat(parts, out):
    lst = out + ".txt"
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out)
    os.remove(lst)


for d in ("master", "web/media"):
    os.makedirs(f"{A}/{d}", exist_ok=True)

stops, t = [], 0.0
if not TIMELINE_ONLY:
    MANIFEST, keep = {}, []
    for item in FILM_SEQS:
        try:
            d916, d169 = dur(f"{item[1]}/film_916.mov"), dur(f"{item[1]}/film_169.mov")
        except ValueError:
            print(f"{item[0]} is being rendered (unreadable): it and the sequences after it are left out")
            break
        if abs(d916 - d169) > 1 / 48:
            print(f"{item[0]}: 9:16 and 16:9 lengths differ ({d916} / {d169}): left out with the sequences after it")
            break
        MANIFEST[item[0]] = d916
        keep.append(item)
    FILM_SEQS = keep
for a in (() if TIMELINE_ONLY else ("916", "169")):
    film_parts = [f"{folder}/film_{a}.mov" for _, folder, _ in FILM_SEQS]
    concat([f"{S0}/film_{a}.mov"] + film_parts, f"{A}/master/film_{a}.mov")
    concat(film_parts, f"{A}/master/sitefilm_{a}.mov")
    shutil.copy(f"{S0}/hero_{a}.png", f"{A}/master/hero_{a}.png")
    shutil.copy(f"{S0}/loop_{a}.mov", f"{A}/master/loop_{a}.mov")
    # watchable
    run("ffmpeg", "-v", "error", "-y", "-i", f"{A}/master/film_{a}.mov", "-c:v", "libx264", "-crf", "18",
        "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{A}/watch_{a}.mp4")
    # web: film all-intra so every scroll position is one decode away
    run("ffmpeg", "-v", "error", "-y", "-i", f"{A}/master/sitefilm_{a}.mov", "-c:v", "libx264", "-crf", "23",
        "-preset", "slow", "-g", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
        f"{A}/web/media/film_{a}.mp4")
    run("ffmpeg", "-v", "error", "-y", "-i", f"{S0}/loop_{a}.mov", "-c:v", "libx264", "-crf", "14",
        "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", f"{A}/web/media/loop_{a}.mp4")
    run("ffmpeg", "-v", "error", "-y", "-i", f"{S0}/hero_{a}.png", "-q:v", "1", f"{A}/web/media/hero_{a}.jpg")
if not TIMELINE_ONLY:
    with open(MANIFEST_P, "w") as f:
        json.dump(MANIFEST, f)

# ---- text rooms and tracks -------------------------------------------------------------------
# S1 has no TEXT_ROOM of its own: the rooms from DIRECTION.md 4.3, refined on the rendered frames by the
# site builder (s1-red 916 sits below the chin, 169 right of the lips, >= 110 px of black clear of the
# nose tip at x ~1250; on a 16:10 crop the site narrows it rather than sliding it onto her face; amber in the dark cheek/hair).
S1_ROOMS = {
    "red": {"916": (60, 1440, 800, 440), "169": (1320, 300, 520, 480)},
    "amber": {"916": (560, 1160, 440, 620), "169": (1290, 280, 580, 520)},
    "plates": {"916": (420, 1175, 375), "169": (445, 635, 210)},   # 916 cy -15: clip F now stays inside the picture
}
# S2 fallbacks (9.5: S2 stops carry lyric lines) until tools/s2.py exports its own TEXT_ROOM: measured on the
# round-1 frames. shore: the sea left of her (luma reveal through the foam); profile: the pale sky on the side she
# faces (ink); arms: an arc through the sky above her hat, between her raised hands (ink), cite at its right end.
S2_ROOMS = {
    "shore": {"916": (40, 1180, 480, 640), "169": (80, 640, 760, 340)},
    "profile": {"916": (60, 110, 560, 420), "169": (80, 60, 640, 300)},
    "arms": {"916": {"ring": (540, 640, 500), "cite": (700, 560, 340, 60)},
             "169": {"ring": (950, 640, 500), "cite": (1330, 520, 420, 50)}},
}
TRACK_SPAN = 1.2      # seconds either side of a stop
TRACK_STEP = 1 / 24


def norm_room(v):
    """TEXT_ROOM value -> {"box": [...], "ring": [...], ...} (lists of numbers)."""
    if isinstance(v, dict):
        return {k: [round(float(x), 1) for x in val] for k, val in v.items()}
    v = [round(float(x), 1) for x in v]
    return {"box": v} if len(v) == 4 else {"ring": v}


def room_centre(r):
    if "ring" in r:
        return r["ring"][0], r["ring"][1]
    b = r.get("box") or next(iter(r.values()))
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def derive_track(clips, stop_t, aspect, anchor):
    """Pin an output point at the stop to the scenery of the top clip there and follow it in time.
    Returns [[t, x, y, s, blur, rot], ...] in sequence time (seq.window maths, including clamp and rot)."""
    import numpy as np, seq

    def active(c, t):
        if "src" not in c or "cam" not in c:
            return False
        f0, f1 = c["f"]
        return f0 - 1e-6 <= t < f1 and seq.kf(c.get("fx", {}).get("alpha"), t - f0, 1) > .5

    top = [c for c in clips if active(c, stop_t)]
    if not top:
        return []
    c = top[-1]
    W, H = c["act"][0], c["act"][1]
    out = seq.ASPECTS[aspect]["out"]
    ratio = seq.ASPECTS[aspect]["ratio"]

    class Img:          # seq.clamp only needs the picture's shape
        shape = (H, W, 3)

    def mat(t):
        v = seq.kf(c["cam"][aspect], t - c["f"][0])
        cx, cy, z = v[:3]
        rot = v[3] if len(v) > 3 else 0.0
        if c.get("clamp"):
            cx, cy = seq.clamp(Img, aspect, cx, cy, z)
        h = H / z; w = h * ratio
        if w > W:
            w = W / z; h = w / ratio
        k = out[0] / w
        a = np.deg2rad(rot); ca, sa = np.cos(a), np.sin(a)
        Am = np.array([[k * ca, k * sa], [-k * sa, k * ca]])
        return Am, np.array([cx * W, cy * H]), z, rot

    o = np.array(out, float) / 2
    A0, C0, z0, r0 = mat(stop_t)
    P = np.linalg.solve(A0, np.array(anchor, float) - o) + C0      # the anchor in source px
    tr = []
    n = int(round(TRACK_SPAN / TRACK_STEP))
    for i in range(-n, n + 1):
        t = stop_t + i * TRACK_STEP
        if not active(c, t) and not (c["f"][0] - 1e-6 <= t < c["f"][1]):
            continue
        Am, C, z, rot = mat(t)
        x, y = Am @ (P - C) + o
        blur = seq.kf(c.get("fx", {}).get("blur"), t - c["f"][0], 0)
        tr.append([round(t, 4), round(float(x), 1), round(float(y), 1), round(z / z0, 4),
                   round(float(blur), 2), round(rot, 3)])
    return tr


def seq_clips(name):
    m = importlib.import_module(name)
    return getattr(m, name.upper(), None) or []


rooms, tracks, ring_tracks, text_fx, light, seam_marks, text_color, segments = {}, {}, {}, {}, {}, {}, {}, []


def shift_rows(rows, v, t):
    ts = sorted(float(q[0]) for q in rows)
    rel = bool(ts) and abs(ts[len(ts) // 2] - v) <= abs(ts[len(ts) // 2] - (t + v))
    return [[round(float(q[0]) + (t if rel else 0), 4)] + [round(float(x), 4) for x in q[1:]] for q in rows]
for name, folder, st in FILM_SEQS:
    m = importlib.import_module(name)
    troom = dict(getattr(m, "TEXT_ROOM", {}) or {})
    if name == "s1":
        for k, v in S1_ROOMS.items():
            troom.setdefault(k, v)
    if name == "s2":
        for k, v in S2_ROOMS.items():
            troom.setdefault(k, v)
    ttrack = getattr(m, "TRACKS", {}) or {}
    trings = getattr(m, "RINGS", {}) or {}
    tfx = getattr(m, "TEXT_FX", {}) or {}
    tlight = getattr(m, "LIGHT", {}) or {}
    ttiles = getattr(m, "TILE_ROOM", {}) or {}
    tscrim = getattr(m, "TILE_SCRIM", {}) or {}
    for k, val in (getattr(m, "TEXT_COLOR", {}) or {}).items():
        text_color[f"{name}-{k}"] = val
    segments.append({"name": name, "t0": round(t, 4)})
    for key, sm in (getattr(m, "SEAM_MARKS", {}) or {}).items():
        try:
            d = {"t": [round(t + float(x), 4) for x in sm["t"]], "mode": str(sm.get("mode", "spray"))}
            if sm.get("word"):
                d["word"] = str(sm["word"])
            for a in ("916", "169"):
                if sm.get(a):
                    d[a] = shift_rows(sm[a], (float(sm["t"][0]) + float(sm["t"][1])) / 2, t)
            seam_marks[f"{name}-{key}"] = d
        except (KeyError, TypeError, ValueError) as e:
            print(f"SEAM_MARKS {name}-{key} ignored: {e}")
    for k, v in st.items():
        sid = f"{name}-{k}"
        stops.append(dict(id=sid, t=round(t + v, 3)))
        if k in troom and troom[k]:
            rooms[sid] = {a: norm_room(troom[k][a]) for a in troom[k] if troom[k][a]}
        # a sequence's own room for the video tiles (when it differs from the text box) and its contrast scrim
        for a, tv in (ttiles.get(k) or {}).items():
            if tv and sid in rooms and a in rooms[sid] and [float(x) for x in tv] != rooms[sid][a].get("box"):
                rooms[sid][a]["tiles"] = [round(float(x), 1) for x in tv]
        for a, sv in (tscrim.get(k) or {}).items():
            if sv and sv.get("box") and sid in rooms and a in rooms[sid]:
                rooms[sid][a]["scrim"] = [round(float(x), 1) for x in sv["box"]]
        if k in trings and trings[k]:
            # a static ring (cx, cy, r) goes straight into the room; a list of rows is a track
            for a, rows in trings[k].items():
                if rows and all(isinstance(x, (int, float)) for x in rows):
                    rooms.setdefault(sid, {}).setdefault(a, {})["ring"] = [round(float(x), 1) for x in rows[:3]]
            rt = {a: shift_rows(rows, v, t) for a, rows in trings[k].items()
                                if rows and not all(isinstance(x, (int, float)) for x in rows)}
            if rt:
                ring_tracks[sid] = rt
            for a, rows in rt.items():
                at = min(rows, key=lambda q: abs(q[0] - (t + v)))
                if abs(at[0] - (t + v)) > 1.5 / 24:
                    continue   # the circle is not in the frame at the stop (e.g. a ring that only lives in a seam)
                rooms.setdefault(sid, {}).setdefault(a, {}).setdefault("ring", [round(at[1], 1), round(at[2], 1), round(at[3], 1)])
        if k in tlight and tlight[k]:
            light[sid] = {a: shift_rows(rows, v, t) for a, rows in tlight[k].items() if rows}
        if k in tfx:
            d = dict(tfx[k])
            for key in ("reveal", "exit"):
                if key in d:
                    d[key] = [round(t + float(x), 4) for x in d[key]]
            text_fx[sid] = d
        if k in ttrack:
            tracks[sid] = {}
            for a, keys in ttrack[k].items():
                ts = [float(q[0]) for q in keys]
                rel = bool(ts) and abs(sorted(ts)[len(ts) // 2] - v) <= abs(sorted(ts)[len(ts) // 2] - (t + v))
                tracks[sid][a] = [[round(float(q[0]) + (t if rel else 0), 4)] + [round(float(x), 4) for x in q[1:6]]
                                  for q in keys]
        elif sid in rooms:
            clips = seq_clips(name)
            der = {a: derive_track(clips, v, a, room_centre(rooms[sid][a])) for a in rooms[sid]}
            der = {a: [[round(q[0] + t, 4)] + q[1:] for q in tr] for a, tr in der.items() if tr}
            if der:
                tracks[sid] = der
    t += MANIFEST[name] if (name in MANIFEST and not PREVIEW) else dur(f"{folder}/film_916.mov")


def last_colour():
    import numpy as np
    if PREVIEW and FILM_SEQS[-1][1] in ASSUMED:
        return None
    src = f"{FILM_SEQS[-1][1]}/film_916.mov" if PREVIEW else f"{A}/web/media/film_916.mp4"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.2", "-i", src,
                          "-vf", "scale=64:64", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    if len(raw) < 64 * 64 * 3:
        return None
    return [int(x) for x in np.frombuffer(raw, np.uint8).reshape(-1, 3).mean(axis=0).round()]


import handoffs
def hero_meta():
    """hero_meta.json -> {aspect: {key: values in FILM px}} (the hero measures in its own image size; the site
    works in film px: 1080x1920 / 1920x1080). Boxes [x, y, w, h], points [x, y], circles [cx, cy, r] scale alike."""
    p = f"{S0}/hero_meta.json"
    try:
        with open(p) as f:
            m = json.load(f)
    except (OSError, ValueError):
        return None
    out = {}
    for a, d in (m.get("aspects") or {}).items():
        sw, sh = d.get("size", [1, 1])
        fw, fh = d.get("film_size", [sw, sh])
        k = fw / sw
        o = {}
        for key, val in d.items():
            if key in ("size", "film_size", "t0") or not isinstance(val, list) or not all(isinstance(x, (int, float)) for x in val):
                continue
            o[key.replace("_box", "") if key == "wordmark_box" else key] = [round(x * k, 1) for x in val]
        for key in ("wordmark_box_p90_luma",):
            if key in d:
                o[key] = d[key]
        out[a] = o
    return out or None


H0 = getattr(handoffs, "HERO_T0", None)
data = dict(filmDuration=round(t, 3), stops=stops, rooms=rooms, tracks=tracks, ringTracks=ring_tracks, textFx=text_fx,
            light=light, seamMarks=seam_marks, textColor=text_color, segments=segments,
            endColor=last_colour(), moonEnd={a: list(v) for a, v in handoffs.MOON_END.items()},
            heroT0=H0 and {"T": H0["T"], "EXP": H0["EXP"], "SLIDE": H0["SLIDE"],
                           "aspects": {a: {"target": list(v["target"]), "zmax": v["zmax"]} for a, v in H0["aspects"].items()}},
            streak01={a: {"top": list(v["top"]), "bottom": list(v["bottom"]), "w": v["w"]}
                      for a, v in getattr(handoffs, "STREAK_01", {}).items()},
            neonRed=list(getattr(handoffs, "NEON_RED", (229, 0, 1))), heroMeta=hero_meta())
with open(PREVIEW or f"{A}/web/timeline.js", "w") as f:
    f.write("window.TIMELINE = " + json.dumps(data, separators=(",", ":")) + ";\n")
print("film (site) duration", t, "stops", stops)
print("light", list(light), "seamMarks", list(seam_marks), "heroMeta", bool(data["heroMeta"]))
print("rooms", list(rooms), "tracks", {k: {a: len(v) for a, v in tr.items()} for k, tr in tracks.items()})
