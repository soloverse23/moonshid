/* MOONSHID — pure logic: cover maths, rooms, tracks, envelopes, anchors and the per-stop art direction.
   No DOM here: the browser (site.js) and the node simulation (test/sim.js) both use it. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MoonCore = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  let T0 = 2.5;            // virtual seconds of the hero push-in before the film starts (timeline.heroT0.T)
  let EXP = 1.9, SLIDE = 1.3;   // HERO_T0 (tools/handoffs.py) via timeline.js
  const WIN = 0.6;         // text lives only within +-WIN film seconds of its stop
  const HOLD = 0.12;       // fully set within +-HOLD
  const FILM = { '916': { w: 1080, h: 1920 }, '169': { w: 1920, h: 1080 } };

  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const lerp = (a, b, u) => a + (b - a) * u;
  const mix = (c1, c2, u) => c1.map((v, i) => Math.round(lerp(v, c2[i], u)));
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

  /* ---- object-fit: cover — identical for the video and for every piece of type ------------- */
  function cover(W, H, aspect) {
    const f = FILM[aspect], k = Math.max(W / f.w, H / f.h);
    const dw = f.w * k, dh = f.h * k;
    return { W, H, k, dw, dh, ox: (W - dw) / 2, oy: (H - dh) / 2 };
  }
  const toScreen = (c, x, y) => [c.ox + x * c.k, c.oy + y * c.k];
  const fracToScreen = (c, fx, fy) => [c.ox + fx * c.dw, c.oy + fy * c.dh];

  /* the part of the screen type may use: the viewport minus a margin and the safe-area insets */
  function safeRect(c, inset, margin) {
    const m = margin;
    return { x0: inset.l + m, y0: inset.t + m, x1: c.W - inset.r - m, y1: c.H - inset.b - m };
  }

  /* a room box (film px) on screen, kept inside the safe rect (shifted first, then shrunk) */
  function placeBox(c, box, safe) {
    let [x, y] = toScreen(c, box[0], box[1]);
    let w = box[2] * c.k, h = box[3] * c.k;
    const sw = safe.x1 - safe.x0, sh = safe.y1 - safe.y0;
    w = Math.min(w, sw); h = Math.min(h, sh);
    // a crop that cuts the room's side first narrows it (up to 35%), so the type keeps its place on the
    // scenery (s1-red must not slide onto her face on a 16:10 screen); only then is it shifted
    if (x + w > safe.x1) w -= Math.min(x + w - safe.x1, .35 * w);
    if (x < safe.x0) { const d = Math.min(safe.x0 - x, .35 * w); x += d; w -= d; }
    x = clamp(x, safe.x0, safe.x1 - w); y = clamp(y, safe.y0, safe.y1 - h);
    return { x, y, w, h };
  }
  function placeRing(c, ring) {
    const [x, y] = toScreen(c, ring[0], ring[1]);
    return { cx: x, cy: y, r: ring[2] * c.k };
  }

  /* where a big word may stand: the safe rect, clear of the top bar (wordmark, counter) and of the rail at the right */
  const tagRect = (safe, W) => ({ x0: safe.x0, y0: Math.max(safe.y0, 64), x1: Math.min(safe.x1, W - 52), y1: safe.y1 });
  /* a box of w x h centred on (x, y) and rotated by rot (deg): shift the centre so its bounds stay inside rect */
  function keepIn(x, y, w, h, rot, r) {
    const a = rot * Math.PI / 180, ex = Math.abs(w / 2 * Math.cos(a)) + Math.abs(h / 2 * Math.sin(a)), ey = Math.abs(w / 2 * Math.sin(a)) + Math.abs(h / 2 * Math.cos(a));
    const fit = (v, lo, hi, e) => (hi - lo < 2 * e ? (lo + hi) / 2 : clamp(v, lo + e, hi - e));
    return [fit(x, r.x0, r.x1, ex), fit(y, r.y0, r.y1, ey)];
  }
  /* ---- tracks: [[t, x, y, s, blur, rot], ...] (film s, film px) ------------------------------ */
  function trackAt(tr, t) {
    if (!tr || !tr.length) return null;
    if (t <= tr[0][0]) return tr[0];
    if (t >= tr[tr.length - 1][0]) return tr[tr.length - 1];
    let lo = 0, hi = tr.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (tr[m][0] <= t) lo = m; else hi = m; }
    const a = tr[lo], b = tr[hi], u = (t - a[0]) / Math.max(1e-6, b[0] - a[0]);
    return a.map((v, i) => lerp(v, b[i], u));
  }
  /* screen-space motion of the scenery anchor relative to the stop: dx, dy (css px), s, rot (deg), blur (css px) */
  function ride(c, tr, t, T, amt) {
    const a = trackAt(tr, t), b = trackAt(tr, T);
    if (!a || !b) return { ax: 0, ay: 0, dx: 0, dy: 0, s: 1, rot: 0, blur: 0 };
    const [ax, ay] = toScreen(c, b[1], b[2]);
    return {
      ax, ay,
      dx: (a[1] - b[1]) * c.k * amt, dy: (a[2] - b[2]) * c.k * amt,
      s: Math.pow(a[3] / b[3], amt), rot: (a[5] - b[5]) * amt, blur: Math.max(0, a[4]) * c.k
    };
  }

  /* ---- the envelope of a stop: q in [-1, 1] (0 at the stop), din / dout the enter / exit amounts --- */
  function envelope(t, T, w) {
    if (w && w.reveal && w.exit) {
      // the sequence's own reveal / exit windows (film s), clipped to +-WIN around the stop
      const a = Math.max(w.reveal[0], T - WIN), b = Math.min(Math.max(w.reveal[1], a + .05), T - HOLD / 2);
      const c = Math.max(w.exit[0], T + HOLD / 2), d = Math.min(Math.max(w.exit[1], c + .05), T + WIN);
      const q = clamp(t < T ? (t - T) / (T - a) : (t - T) / (d - T), -1, 1);
      if (t <= a || t >= d) return { q, on: false, din: t < T ? 1 : 0, dout: t > T ? 1 : 0 };
      return { q, on: true, a, b, c, d, din: 1 - smooth((t - a) / (b - a)), dout: smooth((t - c) / (d - c)) };
    }
    const q = (t - T) / WIN;
    if (q <= -1 || q >= 1) return { q: clamp(q, -1, 1), on: false, din: q < 0 ? 1 : 0, dout: q > 0 ? 1 : 0 };
    const h = HOLD / WIN;
    return { q, on: true, a: T - WIN, b: T - HOLD, c: T + HOLD, d: T + WIN, din: smooth((-q - h) / (1 - h)), dout: smooth((q - h) / (1 - h)) };
  }

  /* ---- art direction per stop (copy lives in index.html; this is how each one moves) ------------
     room:   which TIMELINE.rooms shape the type uses; color: rest colour; enter / exit: seam behaviour;
     from / to: the colour of the seam it develops out of / burns into; ride: how much the type rides
     the camera track (0..1); page: may be shown in the epilogue while its film stop is not rendered. */
  /* ev: the stop's typographic EVENT (site.js): neon | spray | sweep | smear | arc | luma | ring | tag
     tag: a display word (Bodoni) {text, at: [fx, fy] frame fractions of its centre, size: vw, rot, crop: edge,
     ink: colour, glow: neon colour or null, mode}; halo: glyph-shaped soft halo (dark|light) for contrast (9.3);
     words: Bodoni / lyric words land one beat at a time (beat system below). */
  /* type v3 (DIRECTION 18, 20): every tag is composed FROM its frame (frame fractions measured on the stop frames,
     both aspects): font graf (Sedgwick Ave Display, the hand) | script (Instrument Serif italic, her lyrics) | neon (SVG);
     glow = the frame's own light behind the letters (rgb); rot per aspect (deg); align of the lines */
  const STOPS = {
    // the voice: in the black beside her red profile, lit by the same red light (9:16: running up the dark strip she
    // faces away from, parallel to her profile; 16:9: in the black left third, at her eye line)
    's1-red':     { sec: 'The Voice', n: '01', color: '#f4efe6', enter: 'whip', exit: 'rack', ride: 1, halo: 'dark', light: [229, 0, 1],
                    tag: { font: 'graf', ink: '#ffe9e2', glow: [229, 0, 1], size: { '916': 24, '169': 8 }, rot: { '916': -90, '169': -7 },
                           at: { '916': [.17, .5], '169': [.16, .42] } } },
    // her song's name written UP the amber light strip, along the rim light of her profile, in the shadow ink of the frame
    's1-amber':   { sec: 'The Voice', n: '01', color: '#f4efe6', enter: 'develop', from: '#ffb54a', exit: 'burn', to: '#ffb54a', ride: 1, light: [255, 160, 40],
                    tag: { font: 'script', ink: '#2a0c02', glow: [255, 190, 90], size: { '916': 21, '169': 7.6 }, rot: { '916': -90, '169': -90 },
                           at: { '916': [.15, .5], '169': [.13, .5] } } },
    // 16:9: the translation printed on the saucer's rim (ring); 9:16 (no saucer): sprayed into the dark of her hair, over her eye
    's1-plates':  { sec: 'Ghame Eshgh', n: '01', color: '#efe6d2', align: 'bottom', enter: 'draw', exit: 'burn', to: '#eef2f7', ride: 1, halo: 'dark',
                    tag: { font: 'graf', ink: '#fff1e0', glow: [255, 120, 40], size: { '916': 17, '169': 6 }, rot: { '916': -8, '169': -6 },
                           at: { '916': [.27, .12], '169': [.5, .6] } },
                    roomsOver: { '916': { box: [60, 1720, 620, 150] }, '169': { box: [60, 940, 700, 110] } } },
    // her lyric stands on the sea beside her, as tall as she is (9:16: the sea left of her; 16:9: the open sea she faces)
    's2-shore':   { sec: 'Beyond the Seas', n: '', color: '#14110f', enter: 'luma', exit: 'ride', ride: 1, light: [210, 225, 235],
                    tag: { font: 'script', ink: '#fbf7ef', glow: [10, 30, 50], size: { '916': 9.5, '169': 5.6 }, rot: 0, align: 'left',
                           at: { '916': [.25, .46], '169': [.73, .5] } } },
    // in her gaze, out of the frame toward the sea: graffiti in the deep blue of her hat
    's2-profile': { sec: 'Beyond the Seas', n: '', color: '#14110f', enter: 'smear', exit: 'ride', ride: 1, smearDir: { '916': -1, '169': -1 }, light: [215, 222, 230],
                    tag: { font: 'graf', ink: '#14202e', glow: [235, 240, 245], size: { '916': 14, '169': 6.4 }, rot: { '916': -6, '169': -6 }, align: 'left',
                           at: { '916': [.22, .66], '169': [.13, .74] } } },
    // between her raised hands, under the sun
    's2-arms':    { sec: 'Beyond the Seas', n: '', color: '#14110f', enter: 'develop', from: '#eef2f5', exit: 'ride', ride: 1, light: [215, 222, 230],
                    tag: { font: 'script', ink: '#121a24', glow: [238, 242, 246], size: { '916': 12, '169': 7.4 }, rot: 0,
                           at: { '916': [.5, .335], '169': [.5, .225] } } },
    // ROOTS sprayed in oxblood on the ochre wall (16:9 left wall; 9:16 up the teal door beside her hair, ivory with oxblood)
    's3-door':    { sec: 'Roots', n: '02', color: '#f4efe6', align: 'bottom', enter: 'ride', exit: 'ride', ride: 1, halo: 'dark', light: [255, 214, 150],
                    tag: { font: 'graf', ink: { '916': '#fff3df', '169': '#4a0f0d' }, glow: { '916': [74, 15, 13], '169': [255, 220, 160] },
                           size: { '916': 19, '169': 9 }, rot: { '916': -90, '169': -5 },
                           at: { '916': [.9, .3], '169': [.115, .27] } },
                    roomsOver: { '916': { box: [60, 1730, 700, 140] }, '169': { box: [1440, 940, 440, 110] } } },
    // her lyric laid on the carpet along her body's diagonal, gold from the window light
    's3-carpet':  { sec: 'Roots', n: '02', color: '#efe6d2', enter: 'turn', exit: 'ride', ride: 1, light: [255, 200, 120],
                    tag: { font: 'script', ink: '#fff4dc', glow: [40, 8, 4], size: { '916': 10.5, '169': 4.6 }, rot: { '916': -28, '169': -14 }, align: 'left',
                           at: { '916': [.36, .68], '169': [.26, .5] } } },
    // 16:9: the five titles ride the pale disc's rim around her head and turn with the pattern lock.
    // 9:16 (the rim is off the frame): MUSIC sprayed across her black coat, gold like the mandala
    's4-mandala': { sec: 'Music', n: '03', color: '#efe6d2', align: 'bottom', enter: 'luma', exit: 'rack', ride: 1, halo: 'dark', light: [240, 225, 200],
                    ring: { r: 1, size: .075, spin: 0, arc: 230, fit: true, aspects: ['169'] },
                    tag: { font: 'graf', ink: '#ffe7b0', glow: [150, 70, 10], size: { '916': 14 }, rot: { '916': -5 }, aspects: ['916'],
                           at: { '916': [.5, .77] } },
                    roomsOver: { '916': { box: [60, 1760, 960, 120] }, '169': { box: [1420, 940, 460, 110] } } },
    // LISTEN in ink on the white sky, among the branches above her hat
    's4-forest':  { sec: 'Listen', n: '03', color: '#14110f', align: 'bottom', enter: 'rack', exit: 'ride', ride: 1, trackBlur: true, halo: 'light', light: [235, 235, 238],
                    tag: { font: 'graf', ink: '#120f10', glow: [245, 245, 248], size: { '916': 27, '169': 12 }, rot: { '916': -7, '169': -6 },
                           at: { '916': [.5, .105], '169': [.2, .2] } },
                    roomsOver: { '916': { box: [60, 1760, 960, 120] }, '169': { box: [1380, 940, 500, 110] } } },
    's5-walk':    { sec: 'Videos', n: '04', color: '#f4efe6', align: 'top', enter: 'luma', exit: 'fade', ride: .5, page: true, wide: true, words: true, halo: 'dark', vig: { '169': 1 }, light: [200, 220, 255],
                    rooms: { '169': { tiles: [80, 900, 700, 150], scrim: [0, 660, 1060, 420] } },
                    // the title sprayed in the dark above the beams (9:16: over her hat; 16:9: the dark top-left between beams)
                    tag: { font: 'graf', ink: '#f4f8ff', glow: [40, 90, 200], size: { '916': 14, '169': 6.2 }, rot: { '916': -4, '169': -5 },
                           at: { '916': [.5, .09], '169': [.21, .2] } } },
    // LIVE: the hero's neon hand (single stroke, five layers) in the beam's cyan, ignited by the light band
    's5-rays':    { sec: 'Live', n: '05', color: '#f4fbff', align: 'bottom', enter: 'develop', from: '#f6fbff', exit: 'bloom', to: '#f6fbff', ride: .5, page: true,
                    neon: [120, 220, 255], halo: 'dark', light: [190, 225, 255],
                    tag: { mode: 'neon', ink: '#f4fbff', glow: [120, 220, 255], svg: true, size: { '916': 18, '169': 11.5 }, rot: 0,
                           at: { '916': [.50, .068], '169': [.185, .42] } },
                    roomsOver: { '916': { box: [60, 1760, 960, 120] } } },
    's6-moon':    { sec: 'The Moon Circle', n: '06', color: '#e9e6dc', align: 'center', enter: 'develop', from: '#e9e6dc', exit: 'ride', ride: 1, page: true, halo: 'dark', light: [233, 230, 220],
                    ring: { r: 1.08, size: .12, spin: 6, fit: true, repeat: true } },
    // between the moon and her hat brim (9:16); in the night sky left of the hat (16:9), moon-silver
    's6-hat':     { sec: 'Support', n: '06', color: '#e9e6dc', enter: 'ride', exit: 'ride', ride: 1, light: [215, 225, 245],
                    tag: { font: 'graf', ink: '#eef2fa', glow: [120, 150, 220], size: { '916': 19, '169': 8.4 }, rot: { '916': -5, '169': -5 },
                           at: { '916': [.5, .56], '169': [.19, .32] } } },
    's6-hands':   { sec: 'Contact', n: '06', color: '#e9e6dc', align: 'top', enter: 'develop', from: '#e9e6dc', exit: 'none', ride: 1, page: true, moon: true, halo: 'dark', light: [233, 230, 220],
                    roomsOver: { '916': { box: [60, 1560, 620, 200] } },
                    // her lyric on the sea under the moon (9:16: between the moon and the horizon; 16:9: the dark sea left of her)
                    tag: { font: 'script', ink: '#eef1f8', glow: [110, 140, 210], size: { '916': 9.5, '169': 4.8 }, rot: 0,
                           at: { '916': [.5, .375], '169': [.2, .5] } } }
  };
  /* type v3 (18): the loved transitional graffiti comes back, balanced: ONE word per chosen seam, riding the seam's own
     motion (SEAM_MARKS), never inside +-WIN of a stop, never two at once */
  const MARKS = { 's1-in': 'dusk', 's1-cd': 'glow', 's1-out': 'sail on', 's3-s3-gold': 'gold', 's3-s3-turn': 'turn',
    's4-s4-focus': 'hush', 's5-s5-beams': 'spells', 's6-s6-moon': 'moon', 's6-s6-hats': 'city' };
  /* 13.2: no words are forced into the transitions (the seam-mark system of 9.6 is retired) */
  const PAGE_ORDER = ['s5-walk', 's5-rays', 's6-moon', 's6-hat', 's6-hands'];

  /* ring geometry for a stop: text radius (css px), font size, arc span (deg, centred on the top) */
  function ringGeo(def, ringPx, aspect, W, H) {
    const rf = typeof def.ring.r === 'object' ? def.ring.r[aspect] : def.ring.r;
    let R = ringPx.r * rf;
    const arc = def.ring.arc || 360;
    const size = typeof def.ring.size === 'object' ? def.ring.size[aspect] : def.ring.size;
    let fs = clamp(R * size, 11, 26);
    if (def.ring.fit && W) {
      // stay concentric with the circle in the frame, but shrink to stay on screen (crops of odd viewports)
      // an arc centred on the top only needs its own extent on screen (half-width R sin(arc/2) below 180 deg)
      const m = fs * 1.4, half = Math.min(arc, 360) / 2 * Math.PI / 180, low = Math.max(0, -Math.cos(half));
      const sx = half < Math.PI / 2 ? Math.sin(half) : 1;
      R = Math.min(R, (ringPx.cx - m) / sx, (W - ringPx.cx - m) / sx, ringPx.cy - m, low > 0 ? (H - ringPx.cy - m) / low : Infinity);
      fs = clamp(R * size, 11, 26);
    }
    return { R, fs, arc };
  }

  /* a ring is only set when its circle is (nearly) whole on screen: a ring squeezed by the frame edge below 80 %
     of its radius would no longer sit on the object (the copy then stands in the room as plain text, .noring) */
  function ringViable(def, ringPx, aspect, W, H) {
    if (!ringPx || (def.ring.aspects && !def.ring.aspects.includes(aspect))) return false;
    const rf = typeof def.ring.r === 'object' ? def.ring.r[aspect] : def.ring.r;
    const g = ringGeo(def, ringPx, aspect, W, H);
    return g.R >= .8 * ringPx.r * rf && g.fs >= 10.5;
  }

  /* ---- hero art direction (fractions of the frame; 'c' = centred on the point, 'l' = left edge) ---- */
  const HERO = {
    '916': { target: [.5, .501], zmax: 2.6,
      kicker: [.5, .405, 'c'], wordmark: [.5, .505, 'c'], sub: [.5, .604, 'c'], cta: [.5, .672, 'c'], cue: [.5, .87, 'c'] },
    '169': { target: [.615, .501], zmax: 4.2,
      // one axis, hers (= the T0 push target): the lockup is centred on her coat like the 9:16 one. The wordmark keeps
      // the hero's measured dark band height (hero_meta.json) and moves onto the axis (p90 luma 7 there too)
      axis: .615, kicker: [.615, .36, 'c'], wordmark: [.615, .468, 'c'], sub: [.615, .6, 'c'], cta: [.615, .68, 'c'], cue: [.615, .87, 'c'] }
  };
  /* T0 on the living loop: p0 in 0..1 -> camera zoom and slide; the wordmark is a nearer plane (z^1.8) */
  function heroCam(c, aspect, v) {
    const H = HERO[aspect];
    const p0 = clamp((v + T0) / T0);
    const e = Math.pow(p0, EXP), z = 1 + (H.zmax - 1) * e, pp = Math.min(1, e * SLIDE);
    const [tx, ty] = fracToScreen(c, H.target[0], H.target[1]);
    return { p0, z, tx, ty, dx: (c.W / 2 - tx) * pp, dy: (c.H / 2 - ty) * pp };
  }
  /* where a hero point (frame fractions) lands on screen during T0, for a plane of depth exponent d */
  /* the resting screen point of a hero element: its frame point, kept inside the safe rect
     (ultra-wide or very tall screens crop the frame; size = the element's box) */
  function heroRest(c, aspect, key, safe, w, h) {
    const [fx, fy, al] = HERO[aspect][key];
    let [x, y] = fracToScreen(c, fx, fy);
    const x0 = al === 'c' ? x - w / 2 : x;
    const nx0 = clamp(x0, safe.x0, Math.max(safe.x0, safe.x1 - w));
    x += nx0 - x0;
    y = clamp(y, safe.y0 + h / 2, Math.max(safe.y0 + h / 2, safe.y1 - h / 2));
    return [x, y];
  }
  function heroPoint(c, aspect, v, px, py, depth) {
    const h = heroCam(c, aspect, v), zz = Math.pow(h.z, depth);
    return { x: h.tx + h.dx + (px - h.tx) * zz, y: h.ty + h.dy + (py - h.ty) * zz, s: zz, p0: h.p0 };
  }

  /* ---- anchors: hero, every film stop, then epilogue pages for sections not yet in the film ------- */
  function anchors(TL) {
    const END = +(TL.filmDuration - 0.05).toFixed(3);
    const ids = new Set(TL.stops.map(s => s.id));
    const list = [{ id: 'hero', v: -T0, kind: 'hero' }];
    for (const s of TL.stops) list.push({ id: s.id, v: Math.min(s.t, END), kind: 'film' });
    const pages = PAGE_ORDER.filter(id => !ids.has(id));
    if (!pages.length) {
      if (END - list[list.length - 1].v > 0.1) list.push({ id: 'end', v: END, kind: 'end' });
    }
    pages.forEach((id, i) => list.push({ id, v: +(END + 1 + i).toFixed(3), kind: 'page' }));
    return { END, list, pages };
  }
  /* travel time between two virtual positions: film seconds are paced, pages are a fixed beat */
  function travelMs0(from, to, END) {
    const f = Math.abs(clamp(to, -T0, END) - clamp(from, -T0, END));
    const p = Math.abs(Math.max(to, END) - Math.max(from, END));
    // 13.3: long sequences are not forced on the reader at their own length: past 3 film s the pace quickens
    return Math.min(3000, 650 + Math.min(f, 3) * 360 + Math.max(0, f - 3) * 170 + p * 700);
  }
  const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  /* beat arrival (10.5.3): a travel that ends on a film stop runs its last ARRIVE.span film seconds at a constant
     speed (ARRIVE.ms real time), so the type's 0.15 s steps fall on a regular pulse (~110 bpm in eighths).
     Before it, a Hermite ease-in that meets that speed exactly (no velocity jump). */
  const ARRIVE = { span: .6, ms: 960, ease: .1 };   // ease: the last film s settle with a quadratic ease-out (no dead stop)
  function travelPlan(from, to, END) {
    const D = to - from, dist = Math.abs(D), sg = D < 0 ? -1 : 1;
    const beat = to > 0 && to <= END + 1e-6 && from <= END + 1e-6 && dist > ARRIVE.span + .05;
    if (!beat) return { ms: travelMs0(from, to, END), beat: false, at: p => from + D * ease(clamp(p)) };
    const D1 = dist - ARRIVE.span, sp = ARRIVE.span / ARRIVE.ms;
    let msA = Math.min(1940, travelMs0(from, to - sg * ARRIVE.span, END) * .85);
    if (sp * msA > 2.5 * D1) msA = 2.5 * D1 / sp;
    // constant pace through the beats, then the last ARRIVE.ease film s decelerate from that pace to rest
    // (quadratic ease-out entered at the same speed: velocity is continuous and reaches 0 exactly at the stop)
    const E = ARRIVE.ease, msC = (ARRIVE.span - E) / sp, msE = 2 * E / sp;
    const m = sp * msA, ms = msA + msC + msE;
    return { ms, beat: true, msA, msC, msE, at: p => {
      const tm = clamp(p) * ms;
      if (tm < msA) { const u = tm / msA; return from + sg * (D1 * (3 * u * u - 2 * u * u * u) + m * (u * u * u - u * u)); }
      if (tm < msA + msC) return from + sg * (D1 + (tm - msA) * sp);
      const u = clamp((tm - msA - msC) / msE);
      return from + sg * Math.min(dist, dist - E + E * (1 - (1 - u) * (1 - u)));
    } };
  }
  const travelMs = (from, to, END) => travelPlan(from, to, END).ms;

  /* ---- the beat (10.5.3): entries are quantised steps; each lands in LAND film s (~90 ms at the arrival pace)
     with an 8 % overshoot, then is still. Pure functions of film time: reversible, jitter-free. ---------- */
  const STEP = .15, LAND = .05, STEPS = 4;
  function punch(u) {           // 0..1 -> landing amount: 0 -> 1.08 (overshoot) -> exactly 1
    u = clamp(u);
    if (u < .55) { const k = u / .55; return 1.08 * (1 - Math.pow(1 - k, 3)); }
    return 1.08 - .08 * smooth((u - .55) / .45);
  }
  /* word i of n: its landing amount x (0 = not yet, 1 = set) at film time t, inside the envelope env */
  function wordBeat(t, T, env, i, n) {
    if (!env || !env.on) return t < T ? 0 : 0;
    const k = Math.min(STEPS - 1, Math.floor(i * STEPS / Math.max(1, n)));
    if (t <= T) {
      const a = env.a, span = Math.max(.2, (env.b != null ? env.b : T - HOLD) - a), st = Math.min(STEP, span / STEPS);
      const t0 = a + k * st + .01;
      return t < t0 ? 0 : punch((t - t0) / LAND);
    }
    const c = env.c != null ? env.c : T + HOLD, st = Math.min(STEP, Math.max(.2, (env.d || T + WIN) - c) / STEPS);
    const t0 = c + k * st;
    return t < t0 ? 1 : 1 - clamp((t - t0) / (LAND * 1.4));
  }
  /* what a landing amount looks like: scale punch, skew, lift and fringe (fringe only while moving) */
  function landLook(x, entering) {
    if (x >= 1 && x <= 1.0001) return { s: 1, sk: 0, y: 0, o: 1, fr: 0 };
    if (!entering) return { s: 1 + .28 * (1 - x), sk: -5 * (1 - x), y: 0, o: clamp(x * 1.6), fr: 2 * (1 - x) };
    return { s: 1 + .42 * (1 - x), sk: 7 * (1 - x), y: .14 * (1 - x), o: clamp(x * 2.6), fr: Math.min(2, 2.4 * Math.abs(1 - x)) };
  }
  /* neon ignition: 2-3 flicker steps on the beat, then steady (never idle flicker) */
  function ignite(t, t0, step) {
    const p = (t - t0) / (step || STEP);
    if (p < 0) return 0; if (p < .3) return .8; if (p < .55) return .12; if (p < 1) return 1; if (p < 1.25) return .3; return 1;
  }
  /* light at the stop (LIGHT track: [t, x, y, r, g, b, k]) or the stop's fallback colour */
  function lightAt(TL, id, aspect, t, def) {
    const tr = TL.light && TL.light[id] && TL.light[id][aspect];
    const a = trackAt(tr, t);
    if (a) return { x: a[1], y: a[2], rgb: [a[3], a[4], a[5]].map(Math.round), k: a[6], band: a.length > 7 ? a[7] : null };
    return { x: null, y: null, rgb: (def && def.light) || [255, 255, 255], k: 1 };
  }
  /* the circle a ring is locked to at film time t: ringTracks rows [t, cx, cy, r, r_outer] (output px), or null
     when the track does not cover t (the circle is not in the frame) */
  function ringAt(TL, id, aspect, t) {
    const tr = TL.ringTracks && TL.ringTracks[id] && TL.ringTracks[id][aspect];
    if (!tr || !tr.length || t < tr[0][0] - 1 / 48 || t > tr[tr.length - 1][0] + 1 / 48) return null;
    const a = trackAt(tr, t);
    return a ? { cx: a[1], cy: a[2], r: a[3] } : null;
  }
  function configure(TL) {
    const h = TL && TL.heroT0;
    if (!h) return;
    if (h.T) T0 = +h.T; if (h.EXP) EXP = +h.EXP; if (h.SLIDE) SLIDE = +h.SLIDE;
    for (const a of ['916', '169']) if (h.aspects && h.aspects[a]) {
      if (h.aspects[a].target) HERO[a].target = h.aspects[a].target.slice(0, 2);
      if (h.aspects[a].zmax) HERO[a].zmax = +h.aspects[a].zmax;
    }
  }

  /* which anchor a gesture goes to */
  function nextAnchor(list, v, dir) {
    const cur = list.findIndex(a => Math.abs(a.v - v) < .05);
    if (cur >= 0) return clamp(cur + dir, 0, list.length - 1);
    if (dir > 0) { const i = list.findIndex(a => a.v > v); return i < 0 ? list.length - 1 : i; }
    let j = 0; list.forEach((a, i) => { if (a.v < v) j = i; }); return j;
  }

  /* ---- effect values for one stop at virtual time v (pure; site.js turns them into CSS) ------------ */
  function stopFx(def, env, reduced) {
    const fx = { opacity: 0, blur: 0, hblur: 0, wx: 0, color: hex(def.color || '#f4efe6'), wght: 560, sx: 1, sweep: 1, luma: 0 };
    if (!env.on) return fx;
    const enter = reduced ? 'fade' : def.enter, exit = reduced ? 'fade' : def.exit;
    const d = env.din > 0 ? env.din : env.dout, mode = env.din > 0 ? enter : exit;
    const base = hex(def.color || '#f4efe6');
    fx.opacity = 1;
    switch (mode) {
      case 'whip':      // carried in by the whip-pan: horizontal-only blur, sliding with the picture
        fx.wx = -Math.pow(d, 1.4) * 220; fx.hblur = d * 30; fx.opacity = Math.pow(1 - d, .7); break;
      case 'smear': {   // smeared in by the wind from the side she faces: horizontal blur + slide (9.6 / 10.5.4)
        const dir = def._dir || 1;
        fx.wx = -dir * Math.pow(d, 1.4) * 170; fx.hblur = d * 22; fx.opacity = Math.pow(1 - d, .7); break;
      }
      case 'rack':      // rack focus: blur and weight follow the focus
        fx.blur = d * 12; fx.wght = 560 - 140 * d; fx.opacity = 1 - d * d; break;
      case 'develop':   // exposure: the letters develop out of the seam's colour
      case 'burn':      // ... or burn into it
      case 'bloom': {
        const c = hex((env.din > 0 ? def.from : def.to) || def.color);
        fx.color = mix(base, c, Math.min(1, d * 1.25)); fx.blur = d * (mode === 'bloom' ? 14 : 11);
        fx.sx = 1 - .05 * d; fx.opacity = 1 - Math.pow(d, 2.2); break;
      }
      case 'draw':      // ring is drawn around the circle as the plates come into focus
        fx.sweep = 1 - d; fx.opacity = 1 - Math.pow(d, 3); fx.blur = d * 4; break;
      case 'luma':      // revealed through the brightest parts of the picture (WebGL); DOM fallback = develop
        fx.luma = 1 - d; fx.opacity = 1 - Math.pow(d, 2); fx.blur = d * 8; break;
      case 'turn':      // the world turns over: rotation comes from the track, the type rotates in with it
        fx.blur = d * 8; fx.opacity = 1 - Math.pow(d, 2); break;
      case 'ride':      // attached to the scenery: it leaves with the camera
        fx.opacity = 1 - Math.pow(d, 1.6); break;
      case 'none': break;
      default:          // fade (reduced motion)
        fx.opacity = 1 - d;
    }
    fx.opacity = clamp(fx.opacity);
    return fx;
  }

  /* epilogue page envelope: e = v - END (page i rests at e = i). Half-width .5: a page has burnt out
     completely before the next one develops (never two blurred pages stacked mid-travel) */
  const PAGE_HALF = .5;
  function pageEnv(e, i) {
    const d = e - i;
    if (d <= -PAGE_HALF || d >= PAGE_HALF) return { on: false, din: d < 0 ? 1 : 0, dout: d > 0 ? 1 : 0, q: clamp(d / PAGE_HALF, -1, 1) };
    return { on: true, q: d / PAGE_HALF, din: smooth(-d / PAGE_HALF), dout: smooth(d / PAGE_HALF) };
  }
  /* ring copy: how many times to repeat the phrase so its natural length is close to the circumference,
     then the letter-spacing (px) that closes the circle exactly. natural = phrase length at zero tracking */
  function ringFit(circ, natural, n, fs, repeat) {
    const C = circ * .995, MIN = .03;              // tracking never below .03 em
    let reps = repeat ? Math.max(1, Math.round(circ / (natural + n * .14 * fs))) : 1, k = 1;
    if (C / reps - natural < n * MIN * fs) {       // a little too long: set the type up to 12% smaller
      k = C / (reps * (natural + n * MIN * fs));
      if (k < .88 && reps > 1) { reps--; k = Math.min(1, C / (reps * (natural + n * MIN * fs))); }
    }
    const ls = (C - natural * k * reps) / (n * reps);
    return { reps, ls, k };                        // k: font-size factor, ls in px at the scaled size
  }

  return { get T0() { return T0; }, MARKS, WIN, HOLD, FILM, STOPS, HERO, PAGE_ORDER, clamp, smooth, lerp, mix, hex, ease,
    cover, keepIn, tagRect, ringGeo, toScreen, fracToScreen, safeRect, placeBox, placeRing, trackAt, ride, envelope,
    heroCam, heroPoint, heroRest, anchors, travelMs, travelPlan, ARRIVE, nextAnchor, stopFx, pageEnv, ringFit, ringViable, PAGE_HALF,
    STEP, LAND, punch, wordBeat, landLook, ignite, lightAt, configure, ringAt };
});
