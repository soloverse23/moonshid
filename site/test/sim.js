/* node site/test/sim.js — steps through scroll positions and asserts the type for every stop, both aspects.
   Uses the same core.js as the browser (object-fit: cover maths, rooms, tracks, envelopes, anchors). */
'use strict';
const path = require('path');
global.window = {};
require(process.env.TIMELINE || path.join(__dirname, '../../footage/assembled/web/timeline.js'));
const TL = window.TIMELINE;
const C = require(path.join(__dirname, '../js/core.js'));
let fails = 0, checks = 0;
const ok = (cond, msg) => { checks++; if (!cond) { fails++; console.log('FAIL', msg); } };
const near = (a, b, e) => Math.abs(a - b) <= e;

const VIEWPORTS = [[390, 844], [375, 667], [430, 932], [360, 780], [768, 1024], [1440, 900], [1920, 1080], [1280, 800], [2560, 1080], [1366, 768]];
// font metrics measured from the woff2 files with fontTools (em units): wordmark at opsz 96 / wght 420 incl. +.22em tracking
const WM = { MOON: 3.891 - .22, SHID: 3.246 - .22, ALL: 7.138 - .22 };

const { END, list, pages } = C.anchors(TL);
console.log('anchors:', list.map(a => `${a.id}@${a.v}`).join('  '));
ok(list[0].id === 'hero' && list[0].v === -C.T0, 'hero anchor first');
for (let i = 1; i < list.length; i++) ok(list[i].v > list[i - 1].v, `anchors increase at ${list[i].id}`);
// gestures from every anchor go exactly one step
list.forEach((a, i) => {
  ok(C.nextAnchor(list, a.v, 1) === Math.min(i + 1, list.length - 1), `next from ${a.id}`);
  ok(C.nextAnchor(list, a.v, -1) === Math.max(i - 1, 0), `prev from ${a.id}`);
});
// mid-travel gestures resolve to the neighbours
ok(C.nextAnchor(list, (list[1].v + list[2].v) / 2, 1) === 2, 'mid-travel forward');
ok(C.nextAnchor(list, (list[1].v + list[2].v) / 2, -1) === 1, 'mid-travel back');
for (let i = 1; i < list.length; i++) { const ms = C.travelMs(list[i - 1].v, list[i].v, END); ok(ms >= 650 && ms <= 4200, `travel ms ${list[i].id} ${ms}`); }

// stop windows never overlap, and every text window ends before the next stop's window begins
const fs = TL.stops.filter(s => !(C.STOPS[s.id] || {}).none && !(C.STOPS[s.id] || {}).hold);
TL.stops.filter(s => (C.STOPS[s.id] || {}).hold).forEach(s => console.log(`  HELD (text off until its room is fixed): ${s.id}`));
for (let i = 1; i < fs.length; i++) ok(fs[i].t - fs[i - 1].t > 2 * C.WIN, `windows apart ${fs[i - 1].id} ${fs[i].id}`);
// 9.5: every stop carries text (S2 too)
// 13.2 (not busy): every stop has a definition; a stop marked none has no copy in the page, every other stop has
const HTML0 = require('fs').readFileSync(path.join(__dirname, '../index.html'), 'utf8');
for (const s of TL.stops) {
  const d = C.STOPS[s.id], inHtml = HTML0.includes(`data-stop="${s.id}"`);
  ok(d && (d.none ? !inHtml : inHtml), `${s.id}: ${d && d.none ? 'rests without words' : 'has its copy'}`);
}
// 20: no key stop rests empty: every film stop carries its one bold idea (a tag, a ring or display copy)
const I = require(path.join(__dirname, '../js/ink.js'));
for (const f of require('fs').readdirSync(path.join(__dirname, '../js'))) if (/^pieces-.*\.js$/.test(f)) require(path.join(__dirname, '../js', f));
ok(TL.stops.every(s => I.PIECES[s.id] && I.PIECES[s.id]['169'] && I.PIECES[s.id]['916']), `every stop carries an ink piece on both aspects (${TL.stops.filter(s => !(I.PIECES[s.id] && I.PIECES[s.id]['169'] && I.PIECES[s.id]['916'])).map(s => s.id)})`);

// envelopes: 0 outside +-WIN, 1 at the stop, continuous (no pops between 24 fps frames)
for (const s of fs) {
  const def = C.STOPS[s.id];
  for (const reduced of [false, true]) {
    let prev = null, maxJump = 0;
    for (let t = s.t - 1; t <= Math.min(s.t + 1, END); t += 1 / 240) {
      const fx = C.stopFx(def, C.envelope(t, s.t, TL.textFx && TL.textFx[s.id]), reduced);
      if (Math.abs(t - s.t) >= C.WIN) ok(fx.opacity === 0, `${s.id} invisible at ${(t - s.t).toFixed(3)}`);
      if (prev) { const vis = Math.max(fx.opacity, prev.opacity); maxJump = Math.max(maxJump, Math.abs(fx.opacity - prev.opacity), vis * Math.abs(fx.blur - prev.blur) / 14, vis * Math.abs(fx.hblur - prev.hblur) / 30, vis * Math.abs(fx.wx - prev.wx) / 220); }
      prev = fx;
    }
    const at = C.stopFx(def, C.envelope(s.t, s.t, TL.textFx && TL.textFx[s.id]), reduced);
    ok(at.opacity === 1 && at.blur === 0 && at.hblur === 0 && at.wx === 0 && at.sweep === 1, `${s.id} fully set at the stop (reduced ${reduced})`);
    ok(maxJump < .06, `${s.id} continuous (max step ${maxJump.toFixed(3)} per 1/240 s, reduced ${reduced})`);
  }
}

for (const [W, H] of VIEWPORTS) {
  const A = W / H <= 1 ? '916' : '169';
  const c = C.cover(W, H, A);
  ok(c.dw >= W - 1e-6 && c.dh >= H - 1e-6 && c.ox <= 0 && c.oy <= 0, `cover fills ${W}x${H}`);
  const safe = C.safeRect(c, { t: 0, r: 0, b: 0, l: 0 }, A === '916' ? 22 : 34);
  safe.y0 += 44;
  // hero neon tag fits (88vw on 9:16, 46vw on 16:9; viewBox 1340 x 380 incl. the glow margin)
  const wmW = (A === '916' ? .88 : .46) * W;
  ok(wmW <= W - 2 * 16, `wordmark fits ${W}x${H}: ${wmW.toFixed(0)}px`);
  const wm = C.HERO[A].wordmark, [wx, wy] = C.fracToScreen(c, wm[0], wm[1]);
  ok(wx - wmW / 2 >= 0 && wx + wmW / 2 <= W, `wordmark inside ${W}x${H}`);
  // the T0 push-in arrives at the screen centre, and the wordmark plane opens around the target
  const hEnd = C.heroCam(c, A, 0);
  ok(near(hEnd.tx + hEnd.dx, W / 2, .5) && near(hEnd.ty + hEnd.dy, H / 2, .5), `T0 ends centred ${W}x${H}`);
  for (const k of ['kicker', 'sub', 'cta', 'cue']) {
    const [x, y] = C.heroRest(c, A, k, C.safeRect(c, { t: 0, r: 0, b: 0, l: 0 }, 18), 200, 40);
    ok(x >= 0 && x <= W && y - 20 >= 0 && y + 20 <= H, `hero ${k} on screen ${W}x${H}`);
  }

  for (const s of fs) {
    const room = TL.rooms && TL.rooms[s.id] && TL.rooms[s.id][A];
    if (!room) { ok(!s.id.startsWith('s1-'), `S1 room exists ${s.id} ${A}`); continue; }
    if (room.box) {
      const b = C.placeBox(c, room.box, safe);
      ok(b.x >= safe.x0 - .5 && b.y >= safe.y0 - .5 && b.x + b.w <= safe.x1 + .5 && b.y + b.h <= safe.y1 + .5, `${s.id} box inside safe ${W}x${H}`);
      ok(b.w >= Math.min(/amber|carpet|door|s2-|plates/.test(s.id) ? 76 : 260, safe.x1 - safe.x0), `${s.id} box wide enough ${W}x${H}: ${b.w.toFixed(0)}px`);
      // the box stays mostly on its scenery (shift caused by the viewport crop)
      const [rx, ry] = C.toScreen(c, room.box[0], room.box[1]);
      const shift = Math.hypot(b.x - rx, b.y - ry);
      if (shift > 60) console.log(`  note: ${s.id} ${W}x${H} shifted ${shift.toFixed(0)}px into the safe area`);
    }
    if (room.ring && (C.STOPS[s.id] || {}).ring) {
      const r = C.placeRing(c, room.ring), def = C.STOPS[s.id];
      const g = C.ringGeo(def, r, A, W, H), ext = g.R + g.fs * .6;
      let off = 0, n = 0;
      for (let a = -g.arc / 2; a <= g.arc / 2; a += 2) { n++;
        const x = r.cx + ext * Math.sin(a * Math.PI / 180), y = r.cy - ext * Math.cos(a * Math.PI / 180);
        if (x < 4 || x > W - 4 || y < 4 || y > H - 4) off++; }
      ok(off / n <= .04, `${s.id} ring on screen ${W}x${H} (${(100 * off / n).toFixed(0)}% of the letters off; cx ${r.cx.toFixed(0)} R ${g.R.toFixed(0)} font ${g.fs.toFixed(1)})`);
      ok(g.fs >= 11 && g.fs <= 26, `${s.id} ring type size ${g.fs.toFixed(1)}px ${W}x${H}`);
    }
    // tracks: the anchor sits on the room at the stop, and the type never runs off the screen while visible
    const tr = TL.tracks && TL.tracks[s.id] && TL.tracks[s.id][A];
    if (tr) {
      const a = C.trackAt(tr, s.t);
      const onScreen = C.toScreen(c, a[1], a[2]);
      const inRoom = (onScreen[0] >= 0 && onScreen[0] <= W && onScreen[1] >= 0 && onScreen[1] <= H) || (room.ring ? Math.hypot(a[1] - room.ring[0], a[2] - room.ring[1]) <= room.ring[2] + 1
        : a[1] >= room.box[0] - 1 && a[1] <= room.box[0] + room.box[2] + 1 && a[2] >= room.box[1] - 1 && a[2] <= room.box[1] + room.box[3] + 1);
      ok(inRoom, `${s.id} track anchor inside its room ${A} (${a[1]}, ${a[2]})`);
      let maxD = 0;
      for (let t = s.t - C.WIN; t <= s.t + C.WIN; t += 1 / 24) {
        const r = C.ride(c, tr, t, s.t, C.STOPS[s.id].ride);
        const op = C.stopFx(C.STOPS[s.id], C.envelope(t, s.t), false).opacity;
        if (op > .25) maxD = Math.max(maxD, Math.hypot(r.dx, r.dy));
      }
      ok(maxD < .25 * Math.min(W, H), `${s.id} ride travel while readable ${maxD.toFixed(0)}px ${W}x${H}`);
    }
  }
  // final moon button maps with the same cover maths
  if (TL.moonEnd) {
    const m = TL.moonEnd[A], [x, y] = C.toScreen(c, m[0], m[1]);
    ok(x - m[2] * c.k >= -1 && x + m[2] * c.k <= W + 1, `moon button on screen ${W}x${H}`);
  }
}

// rough copy fit: estimated display/lyric height must fit the room on a small phone and a laptop
const est = (text, px, avg, width, lead) => { const perLine = Math.max(1, Math.floor(width / (px * avg))); let lines = 1, cur = 0;
  for (const w of text.split(' ')) { if (cur && cur + 1 + w.length > perLine) { lines++; cur = w.length; } else cur += (cur ? 1 : 0) + w.length; }
  return lines * px * lead; };
for (const [W, H, disp, lyr] of [[390, 844, 45.2, 36.7], [1440, 900, 67.7, 49]]) {
  const A = W / H <= 1 ? '916' : '169', c = C.cover(W, H, A);
  const safe = C.safeRect(c, { t: 0, r: 0, b: 0, l: 0 }, A === '916' ? 22 : 34); safe.y0 += 44;
  const red = C.placeBox(c, TL.rooms['s1-red'][A].box, safe);
  const hRed = 30 + est('Moonshid is an Iranian singer and composer.', disp, .47, red.w, 1.02);
  ok(hRed <= red.h + 40, `s1-red copy fits ${W}x${H}: ~${hRed.toFixed(0)} of ${red.h.toFixed(0)}px`);
  const amb = C.placeBox(c, TL.rooms['s1-amber'][A].box, safe);
  const hAmb = est('A voice like a lamp left on all night.', lyr, .38, amb.w, 1.02);
  ok(hAmb <= amb.h, `s1-amber copy fits ${W}x${H}: ~${hAmb.toFixed(0)} of ${amb.h.toFixed(0)}px`);
}
// epilogue: one page at a time (a page has burnt out before the next develops)
if (pages.length > 1) {
  let worst = 0;
  for (let e = 0; e <= pages.length + 1; e += 1 / 200) {
    const vis = pages.map((id, i) => C.stopFx({ color: '#14110f', enter: 'develop', exit: 'burn', from: '#c08040', to: '#c08040' }, C.pageEnv(e, i + 1), false).opacity);
    worst = Math.max(worst, vis.filter(o => o > .001).length);
  }
  ok(worst <= 1, `epilogue pages never overlap (max ${worst} visible at once)`);
}
// rings: the copy closes the circle with sane tracking (natural advance estimated at .66 em per glyph)
for (const id of Object.keys(C.STOPS)) {
  const def = C.STOPS[id]; if (!def.ring || (def.ring.arc || 360) < 359) continue;
  const text = id === 's1-plates' ? 'GHAME ESHGH · THE SORROW OF LOVE · ' : 'THE MOON CIRCLE · ';
  for (const [W, H] of VIEWPORTS) {
    const A = W / H <= 1 ? '916' : '169', c = C.cover(W, H, A), room = TL.rooms && TL.rooms[id] && TL.rooms[id][A];
    if (!room || !room.ring) continue;
    if (!C.ringViable(def, C.placeRing(c, room.ring), A, W, H)) { console.log(`  ring ${id} ${W}x${H}: circle cropped by the frame, no ring (the copy stands in the room)`); continue; }
    const g = C.ringGeo(def, C.placeRing(c, room.ring), A, W, H), circ = 2 * Math.PI * g.R;
    const f = C.ringFit(circ, text.length * g.fs * .66, text.length, g.fs, def.ring.repeat);
    const fs2 = g.fs * f.k;
    ok(f.ls >= .029 * fs2 && f.ls <= .4 * fs2 && f.k >= .88 && fs2 >= 10, `${id} ring tracking ${(f.ls / fs2).toFixed(2)}em x${f.reps} font ${fs2.toFixed(1)} ${W}x${H}`);
    if (W === 390 || W === 1440) console.log(`  ring ${id} ${W}x${H}: R ${g.R.toFixed(0)} font ${fs2.toFixed(1)} tracking ${(f.ls / fs2).toFixed(2)}em x${f.reps}`);
  }
}
// every placed box stays on its room (the sequences measured the rooms on the frame): at most 40 film px off
for (const s of fs) for (const [W, H] of VIEWPORTS) {
  const A = W / H <= 1 ? '916' : '169', room = TL.rooms && TL.rooms[s.id] && TL.rooms[s.id][A];
  if (!room || !room.box) continue;
  const c = C.cover(W, H, A), safe = C.safeRect(c, { t: 0, r: 0, b: 0, l: 0 }, A === '916' ? 22 : 34); safe.y0 += 44;
  const b = C.placeBox(c, room.box, safe), fx = (b.x - c.ox) / c.k, fw = b.w / c.k;
  if (fx > -1 && fx + fw < C.FILM[A].w + 1) ok(fx >= room.box[0] - 40 && fx + fw <= room.box[0] + room.box[2] + 40, `${s.id} ${W}x${H} box on its room (film x ${fx.toFixed(0)}..${(fx + fw).toFixed(0)})`);
}
// ---- type v2 (10.5) -----------------------------------------------------------------------------
const fsx = require('fs');
const HTML = fsx.readFileSync(path.join(__dirname, '../index.html'), 'utf8'), CSS = fsx.readFileSync(path.join(__dirname, '../css/site.css'), 'utf8');
const SITE = fsx.readFileSync(path.join(__dirname, '../js/site.js'), 'utf8');
// beat arrival: a travel onto a film stop is monotone, ends exactly on the stop, and runs its last .6 film s at constant speed
for (let i = 1; i < list.length; i++) {
  for (const [a, b] of [[list[i - 1], list[i]], [list[i], list[i - 1]]]) {
    const P = C.travelPlan(a.v, b.v, END); let last = a.v, mono = true, vEnd = [];
    for (let k = 1; k <= 600; k++) { const x = P.at(k / 600); if ((x - last) * Math.sign(b.v - a.v) < -1e-9) mono = false; last = x;
      if (P.beat && k / 600 * P.ms > P.msA + 20 && k / 600 * P.ms < P.msA + P.msC - 20) vEnd.push(x); }
    ok(mono && Math.abs(P.at(1) - b.v) < 1e-6 && P.ms <= 3200, `travel ${a.id}->${b.id} monotone, lands exactly (${P.ms.toFixed(0)} ms)`);
    if (P.beat) {
      const sp = vEnd.slice(1).map((x, k) => Math.abs(x - vEnd[k]));
      ok(Math.max(...sp) - Math.min(...sp) < 1e-6, `travel ${a.id}->${b.id} arrives at constant speed`);
      const beatMs = C.STEP / (C.ARRIVE.span / C.ARRIVE.ms);
      ok(beatMs >= 220 && beatMs <= 300, `arrival step ${beatMs.toFixed(0)} ms = ${(60000 / beatMs / 2).toFixed(0)} bpm in eighths`);
      // the junction has no velocity jump
      const e = 1e-4, pj = P.msA / P.ms, v1 = (P.at(pj) - P.at(pj - e)) / (e * P.ms), v2 = (P.at(pj + e) - P.at(pj)) / (e * P.ms);
      ok(Math.abs(v1 - v2) < .02 * Math.abs(v2) + 1e-6, `travel ${a.id}->${b.id} no speed jump at the arrival (${(v1 * 1000).toFixed(3)} vs ${(v2 * 1000).toFixed(3)})`);
      // the settle: entered at the beat pace (no jump), decelerates monotonically, ~0 speed on the stop (no dead stop)
      const pe = (P.msA + P.msC) / P.ms, w1 = (P.at(pe) - P.at(pe - e)) / (e * P.ms), w2 = (P.at(pe + e) - P.at(pe)) / (e * P.ms);
      let dec = true, pv = Infinity;
      for (let k = 0; k <= 50; k++) { const q = pe + (1 - pe) * k / 50 - 1e-5, sv = Math.abs(P.at(Math.min(1, q + 1e-5)) - P.at(q)); if (sv > pv + 1e-12) dec = false; pv = sv; }
      const vz = Math.abs(P.at(1) - P.at(1 - e)) / (e * P.ms);
      ok(Math.abs(w1 - w2) < .02 * Math.abs(w1) + 1e-6 && dec && vz < .03 * Math.abs(w1), `travel ${a.id}->${b.id} settles with an ease-out (${(w1 * 1000).toFixed(3)} -> ${(vz * 1000).toFixed(4)} film s/s)`);
    }
  }
}
// punch: 6-10 % overshoot, ends exactly at 1; words land in steps, reversible (pure function of time), all set at the stop
let pk = 0; for (let u = 0; u <= 1; u += .001) pk = Math.max(pk, C.punch(u));
ok(pk >= 1.06 && pk <= 1.10 && C.punch(1) === 1 && C.punch(0) === 0, `punch overshoot ${(100 * (pk - 1)).toFixed(1)}%`);
for (const s of fs) {
  const env0 = C.envelope(s.t, s.t, TL.textFx && TL.textFx[s.id]);
  for (let i = 0; i < 7; i++) ok(C.wordBeat(s.t, s.t, env0, i, 7) === 1, `${s.id} word ${i} set at the stop`);
  // a word's landing starts at a quantised step and lands within LAND
  let steps = new Set();
  for (let t = s.t - C.WIN; t < s.t; t += 1 / 480) { const env = C.envelope(t, s.t, TL.textFx && TL.textFx[s.id]); for (let i = 0; i < 8; i++) { const x = C.wordBeat(t, s.t, env, i, 8); if (x > 0 && x < 1) steps.add(i >> 1); } }
  ok(steps.size === 4, `${s.id} words land on 4 beats`);
}
// ignition: steady after 3 steps, never flickers again
ok([...Array(200)].every((_, k) => C.ignite(1.25 * .15 + k * .05, 0, .15) === 1), 'neon steady after ignition');
ok(!Object.values(C.STOPS).some(d => d.ring && d.ring.breathe), 'no ring breathes (no idle pulsing)');
ok(!/animation:\s*(grain|cue)/.test(CSS) && !/@keyframes (grain|cue)/.test(CSS), 'no idle grain flicker / cue pulse in CSS');
// 13.2: no words are forced into the transitions (the seam-mark layer is gone)
// 18: the seam graffiti is back, balanced: one word per chosen seam, never two at once, never inside a stop's window
{
  const W = Object.keys(C.MARKS).filter(id => TL.seamMarks && TL.seamMarks[id]).map(id => TL.seamMarks[id].t).sort((a, b) => a[0] - b[0]);
  ok(W.length >= 6 && W.length <= 10 && /marksFrame/.test(SITE), `seam graffiti: ${W.length} words`);
  ok(W.every((w, i) => i === 0 || w[0] >= W[i - 1][1]), 'seam words never overlap each other');
}
// rings are locked to the measured circle: ringTracks cover the stop where a ring is shown, and hide it where not
for (const [id, byA] of Object.entries(TL.ringTracks || {})) for (const [a, rows] of Object.entries(byA)) {
  const s = TL.stops.find(q => q.id === id), room = TL.rooms[id] && TL.rooms[id][a];
  const at = C.ringAt(TL, id, a, s.t);
  if (room && room.ring) {
    ok(at && near(at.cx, room.ring[0], 1) && near(at.cy, room.ring[1], 1), `${id} ${a}: the ring room is the tracked circle at the stop`);
    // every frame of the text window has a circle (the ring never jumps to a stale place)
    let gaps = 0; for (let t = s.t - C.WIN; t <= s.t + C.WIN; t += 1 / 24) if (!C.ringAt(TL, id, a, t)) gaps++;
    ok(gaps === 0 || C.ringAt(TL, id, a, s.t - C.WIN) === null, `${id} ${a}: ring track continuous through the window (${gaps} gaps)`);
  } else ok(!at, `${id} ${a}: no circle at the stop, so no ring`);
}
// the hero: HERO_T0 read from the timeline; the surviving I in the tag is where site.js expects it
if (TL.heroT0) ok(C.HERO['916'].zmax === TL.heroT0.aspects['916'].zmax && C.T0 === TL.heroT0.T, 'heroCam reads HERO_T0');
const ipath = HTML.match(/<path d="M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)" data-l="I" class="i"/);
const sk = x => [x[0] - .21 * x[1] + 70.9, x[1]];
const want = SITE.match(/I_SVG = \[\[([\d.]+), ([\d.]+)\], \[([\d.]+), ([\d.]+)\]\]/);
ok(ipath && want && near(sk([+ipath[1], +ipath[2]])[0], +want[1], .05) && near(sk([+ipath[3], +ipath[4]])[0], +want[3], .05), 'the I survivor matches the tag path');
ok(TL.streak01 && TL.streak01['916'] && TL.streak01['169'], 'STREAK_01 in the timeline');
// fonts + lettering budget, dropped cuts
const fdir = path.join(__dirname, '../fonts'), fonts = fsx.readdirSync(fdir).filter(f => f.endsWith('.woff2'));
const svgM = HTML.match(/<svg class="tagmark"[\s\S]*?<\/svg>/)[0];
const kb = (fonts.reduce((a, f) => a + fsx.statSync(path.join(fdir, f)).size, 0) + svgM.length) / 1024;
ok(kb <= 200 && svgM.length <= 10240, `fonts + SVG lettering ${kb.toFixed(0)} KB (tag ${(svgM.length / 1024).toFixed(1)} KB)`);
ok(fonts.every(f => CSS.includes(f)) && fonts.length === 4, `four families, every file used (${fonts.join(', ')})`);
// 12/13.4: the hero speaks in two voices only (the SVG neon hand + Plex Mono): no graffiti, Bodoni or lyric face there
ok(!/\.hero[^{]*\{[^}]*(--graf|--serif|--lyric)/.test(CSS), 'hero: at most two families');
// 12 / 13.4: the hero speaks in two voices: the SVG neon lettering and Plex Mono for every small line
const heroHtml = HTML.match(/<header class="stop hero"[\s\S]*?<\/header>/)[0];
ok(!/class="[^"]*(display|lyric|tag)\b/.test(heroHtml), 'hero has no serif display / lyric / tag text');
for (const sel of ['.hero .sub', '.cuebtn', '.kicker {', '.btn {']) {
  const rule = CSS.slice(CSS.indexOf(sel)).split('}')[0];
  ok(/var\(--mono\)/.test(rule), `hero small line ${sel} is Plex Mono`);
}
// clickable: every link has an arrow (or is a button / the moon / a tile); 44 px hit areas; focus ring; disabled style
const anchors = [...HTML.matchAll(/<a [^>]*class="([^"]*)"[^>]*>([\s\S]*?)<\/a>/g)];
for (const m of anchors) ok(/brand/.test(m[1]) || /link|btn|moon/.test(m[1]) && (/use href="#arrow/.test(m[2]) || /moon/.test(m[1])), `link "${m[2].replace(/<[^>]+>/g, '').trim().slice(0, 28)}" has an arrow`);
ok(/\.link \{[^}]*min-height: 44px/.test(CSS) && /\.btn \{[^}]*min-height: 44px/.test(CSS) && /\.rail \.arr \{ width: 44px; height: 44px/.test(CSS), '44 px hit areas (links, buttons, rail arrows)');
ok(/:focus-visible \{ outline: 2px solid/.test(CSS) && /\.btn\[disabled\][^{]*\{[^}]*|\.btn\.soon, \.btn\[disabled\] \{[^}]*dashed[^}]*not-allowed/.test(CSS), 'focus ring and disabled style');
ok(!/class="(kicker|display|lyric|tag|mark)[^"]*"[^>]*href/.test(HTML), 'decorative type is not a link');
// 16:9 hero lockup: one axis (hers, the T0 push target) for every hero line
ok(['kicker', 'wordmark', 'sub', 'cta', 'cue'].every(k => C.HERO['169'][k][0] === C.HERO['169'].axis && C.HERO['169'][k][2] === 'c') && C.HERO['169'].axis === C.HERO['169'].target[0], '16:9 hero lockup centred on her axis');
// the videos: their own room where the text room cannot hold them, on a scrim (gradient, never a box)
for (const A of ['916', '169']) {
  const room = { ...((C.STOPS['s5-walk'].rooms || {})[A] || {}), ...((TL.rooms['s5-walk'] || {})[A] || {}) };
  if (TL.rooms['s5-walk']) ok(room.tiles && room.scrim && room.tiles[1] > room.box[1] + room.box[3], `s5-walk ${A}: tiles in their own room below the text, on a scrim`);
}
ok(/\.scrim \{[^}]*linear-gradient/.test(CSS) && /\.scrim\.corner \{[^}]*radial-gradient/.test(CSS), 'scrims are gradients');
ok(!/class="grain"/.test(HTML) && !/\.stop \{[^}]*will-change/.test(CSS), 'light: no grain blend layer, inactive stops are not promoted');
// 16: the timeline is the WHOLE film (a partial assembly hid S4-S6): six sequences, 15 stops, no epilogue pages,
// and every stop is reached on the film at its own time
const segN = (TL.segments || []).map(g => g.name).join(',');
ok(segN === 's1,s2,s3,s4,s5,s6', `timeline holds s1..s6 (${segN})`);
ok(TL.stops.length === 15, `timeline has 15 stops (${TL.stops.length})`);
ok(pages.length === 0, `no stop falls back to an epilogue page (${pages.join(',')})`);
for (const s of TL.stops) { const an = list.find(x => x.id === s.id); ok(an && an.kind === 'film' && near(an.v, Math.min(s.t, END), 1e-6) && s.t - END < .1, `${s.id} anchored on the film at ${an && an.v} (stop ${s.t}, END ${END})`); }
// 14: each stop is one flash piece: a readable hero line, a few lines at most, its own words (no line of 4+ words
// repeated across stops), the four ink faces only
{
  const FACES = ['script', 'black', 'graf', 'mono'], seen = new Map();
  for (const s of TL.stops) for (const A of ['169', '916']) {
    const P = I.PIECES[s.id] && I.PIECES[s.id][A]; if (!P) continue;
    const [FW, FH] = A === '169' ? [1920, 1080] : [1080, 1920];
    const texts = P.layers.flatMap(L => L.items).filter(it => it.k === 'text');
    ok(texts.length >= 1 && texts.length <= 12, `${s.id} ${A}: ${texts.length} lines of ink`);
    ok(texts.every(it => FACES.includes(it.v)), `${s.id} ${A}: ink faces ${[...new Set(texts.map(t => t.v))]}`);
    const hero = Math.max(...texts.map(it => it.size * (it.v === 'script' ? 1 : 1.15)));
    ok(hero >= 46, `${s.id} ${A}: hero line ${hero.toFixed(0)} film px`);
    ok(texts.every(it => it.size >= (it.v === 'mono' ? 14 : 22)), `${s.id} ${A}: no ink line below the readable size (${Math.min(...texts.map(t => t.size))})`);
    ok(P.layers.length <= 4, `${s.id} ${A}: ${P.layers.length} blend layers`);
    for (const it of texts) {
      if (it.at) ok(it.at[0] > 0 && it.at[0] < FW && it.at[1] > 0 && it.at[1] < FH, `${s.id} ${A}: "${it.t}" anchored in the frame`);
      const k = it.t.toLowerCase().replace(/[^a-z ]/g, '').trim();
      if (k.split(/\s+/).length >= 4) { const o = seen.get(k); ok(!o || o === s.id, `"${it.t}" used once (${o}, ${s.id})`); seen.set(k, s.id); }
      ok(!/coming soon|not open yet|no dates|lorem/i.test(it.t), `${s.id}: "${it.t}" is no placeholder`);
    }
  }
}
// the old tag words and rings are retired: no <p class="tag"> / <svg class="ring"> left in the page
ok(!/<p class="tag"|<svg class="ring"/.test(HTML), 'no retired tag / ring markup');
// 13.2: no placeholder negatives ("coming soon", "not open yet", "no dates"): one honest "opening soon" button at most
const soon = (HTML.match(/coming soon|not open yet|no dates/gi) || []).length, opening = (HTML.match(/opening soon/gi) || []).length;
ok(soon === 0 && opening <= 1, `no placeholder notes (${soon} "coming soon/no dates", ${opening} "opening soon")`);
// travels stay short (13.3): the longest one, ease-out included
let maxMs = 0; for (let i = 1; i < list.length; i++) maxMs = Math.max(maxMs, C.travelMs(list[i - 1].v, list[i].v, END), C.travelMs(list[i].v, list[i - 1].v, END));
ok(maxMs <= 3200, `longest travel ${maxMs.toFixed(0)} ms`);
console.log(`longest travel ${maxMs.toFixed(0)} ms`);
// 9:16 tiles: the scrim under them is >= .8 dark where the titles sit
const sg = CSS.match(/\.scrim \{[^}]*linear-gradient\(to top, rgba\(20,17,15,([\d.]+)\), rgba\(20,17,15,([\d.]+)\) (\d+)%/);
ok(sg && +sg[1] >= .8 && +sg[2] >= .8, `tile scrim alpha ${sg && sg[1]} / ${sg && sg[2]} at ${sg && sg[3]}%`);
// the wheel hears a new gesture during a travel (queued in go), it never drops it
ok(/used = false; wheelSum = 0;/.test(SITE), 'a new wheel gesture during a travel is not dropped');
console.log(`\n${checks - fails}/${checks} checks passed`);
process.exit(fails ? 1 : 0);
