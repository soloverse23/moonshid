/* Geometric layout model of every stop (both aspects, any viewport), from core.js + timeline.js + index.html + font
   metrics (metrics.json: advance widths from the real font files). Used by overlap.js (DIRECTION 21: visible text boxes
   must not intersect) and by the proof renderer. No browser needed. */
'use strict';
const fs = require('fs'), path = require('path');
const SITE = path.join(__dirname, '..');
global.window = global.window || {};
require(process.env.TIMELINE || path.join(SITE, '../footage/assembled/web/timeline.js'));
const TL = window.TIMELINE, C = require(path.join(SITE, 'js/core.js'));
const I = require(path.join(SITE, 'js/ink.js'));
for (const f of fs.readdirSync(path.join(SITE, 'js'))) if (/^pieces-.*\.js$/.test(f)) require(path.join(SITE, 'js', f));

/* ---- SVG path sampling (absolute + relative M L H V C S Q T A Z): a polyline in path units, ~step px apart ---- */
function samplePath(d, step = 6) {
  const tok = d.match(/[a-zA-Z]|-?(?:\d*\.\d+|\d+\.?)(?:e[-+]?\d+)?/g) || [];
  const pts = []; let i = 0, cmd = '', x = 0, y = 0, sx = 0, sy = 0, cx = 0, cy = 0, qx = 0, qy = 0;
  const num = () => +tok[i++];
  const seg = (f, n) => { for (let k = 1; k <= n; k++) pts.push(f(k / n)); };
  const len = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
  while (i < tok.length) {
    if (/[a-zA-Z]/.test(tok[i])) cmd = tok[i++];
    const rel = cmd === cmd.toLowerCase(), C0 = cmd.toUpperCase(), ox = rel ? x : 0, oy = rel ? y : 0;
    if (C0 === 'Z') { pts.push([sx, sy]); x = sx; y = sy; continue; }
    if (C0 === 'M') { x = num() + ox; y = num() + oy; sx = x; sy = y; pts.push([x, y]); cmd = rel ? 'l' : 'L'; continue; }
    if (C0 === 'L') { const nx = num() + ox, ny = num() + oy; const n = Math.max(1, Math.ceil(len([x, y], [nx, ny]) / step)); const x0 = x, y0 = y; seg(t => [x0 + (nx - x0) * t, y0 + (ny - y0) * t], n); x = nx; y = ny; continue; }
    if (C0 === 'H') { const nx = num() + (rel ? x : 0); const n = Math.max(1, Math.ceil(Math.abs(nx - x) / step)); const x0 = x; seg(t => [x0 + (nx - x0) * t, y], n); x = nx; continue; }
    if (C0 === 'V') { const ny = num() + (rel ? y : 0); const n = Math.max(1, Math.ceil(Math.abs(ny - y) / step)); const y0 = y; seg(t => [x, y0 + (ny - y0) * t], n); y = ny; continue; }
    if (C0 === 'C' || C0 === 'S') {
      let x1, y1; if (C0 === 'C') { x1 = num() + ox; y1 = num() + oy; } else { x1 = 2 * x - cx; y1 = 2 * y - cy; }
      const x2 = num() + ox, y2 = num() + oy, nx = num() + ox, ny = num() + oy, x0 = x, y0 = y;
      const n = Math.max(2, Math.ceil((len([x0, y0], [x1, y1]) + len([x1, y1], [x2, y2]) + len([x2, y2], [nx, ny])) / step));
      seg(t => { const u = 1 - t; return [u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * nx, u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * ny]; }, n);
      cx = x2; cy = y2; x = nx; y = ny; continue;
    }
    if (C0 === 'Q' || C0 === 'T') {
      let x1, y1; if (C0 === 'Q') { x1 = num() + ox; y1 = num() + oy; } else { x1 = 2 * x - qx; y1 = 2 * y - qy; }
      const nx = num() + ox, ny = num() + oy, x0 = x, y0 = y, n = Math.max(2, Math.ceil((len([x0, y0], [x1, y1]) + len([x1, y1], [nx, ny])) / step));
      seg(t => { const u = 1 - t; return [u * u * x0 + 2 * u * t * x1 + t * t * nx, u * u * y0 + 2 * u * t * y1 + t * t * ny]; }, n);
      qx = x1; qy = y1; x = nx; y = ny; continue;
    }
    if (C0 === 'A') {
      let rx = Math.abs(num()), ry = Math.abs(num()); const phi = num() * Math.PI / 180, fa = num(), fs = num(), nx = num() + ox, ny = num() + oy;
      const c = Math.cos(phi), s_ = Math.sin(phi), dx = (x - nx) / 2, dy = (y - ny) / 2, x1 = c * dx + s_ * dy, y1 = -s_ * dx + c * dy;
      const lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry); if (lam > 1) { rx *= Math.sqrt(lam); ry *= Math.sqrt(lam); }
      const sg = fa === fs ? -1 : 1, q = Math.max(0, (rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1) / (rx * rx * y1 * y1 + ry * ry * x1 * x1));
      const k = sg * Math.sqrt(q), cx1 = k * rx * y1 / ry, cy1 = -k * ry * x1 / rx;
      const ccx = c * cx1 - s_ * cy1 + (x + nx) / 2, ccy = s_ * cx1 + c * cy1 + (y + ny) / 2;
      const ang = (ux, uy, vx, vy) => Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy);
      const t1 = ang(1, 0, (x1 - cx1) / rx, (y1 - cy1) / ry); let dt = ang((x1 - cx1) / rx, (y1 - cy1) / ry, (-x1 - cx1) / rx, (-y1 - cy1) / ry);
      if (!fs && dt > 0) dt -= 2 * Math.PI; else if (fs && dt < 0) dt += 2 * Math.PI;
      const n = Math.max(4, Math.ceil(Math.abs(dt) * Math.max(rx, ry) / step));
      seg(t => { const a = t1 + dt * t; return [ccx + c * rx * Math.cos(a) - s_ * ry * Math.sin(a), ccy + s_ * rx * Math.cos(a) + c * ry * Math.sin(a)]; }, n);
      x = nx; y = ny; continue;
    }
    i++;
  }
  return pts;
}
/* the film-px box of an ink text item: its letters' span along the guide, padded by the glyph height */
function inkBox(it) {
  const pts = it.d ? samplePath(it.d) : (() => { const [x, y] = it.at, a = (it.rot || 0) * Math.PI / 180; return [-4000, 4000].map(u => [x + u * Math.cos(a), y + u * Math.sin(a)]); })();
  const cum = [0]; for (let k = 1; k < pts.length; k++) cum.push(cum[k - 1] + Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]));
  const L = cum[cum.length - 1], w = textW(it.t, it.v === 'black' ? 'black' : it.v === 'graf' ? 'graf' : it.v === 'mono' ? 'mono' : 'script', it.size, it.ls || 0);
  const an = it.anchor || (it.d ? 'start' : 'middle'), off = (it.off != null ? it.off : it.d ? 0 : 50) / 100 * L;
  const s0 = an === 'middle' ? off - w / 2 : an === 'end' ? off - w : off, s1 = Math.min(L, s0 + w);
  const at = s => { let k = cum.findIndex(c => c >= s); if (k <= 0) return pts[Math.max(0, k)]; const u = (s - cum[k - 1]) / Math.max(1e-6, cum[k] - cum[k - 1]); return [pts[k - 1][0] + (pts[k][0] - pts[k - 1][0]) * u, pts[k - 1][1] + (pts[k][1] - pts[k - 1][1]) * u]; };
  const on = []; for (let s = Math.max(0, s0); s <= s1; s += 8) on.push(at(s)); on.push(at(s1));
  const pad = it.size * .62;
  const box = [Math.min(...on.map(p => p[0])) - pad, Math.min(...on.map(p => p[1])) - pad, Math.max(...on.map(p => p[0])) + pad, Math.max(...on.map(p => p[1])) + pad];
  // the letters as discs along the guide (a tighter shape than the box): centred .3 em above the baseline, r .5 em
  box.pts = on.map((q, k) => { const a = on[Math.max(0, k - 1)], c = on[Math.min(on.length - 1, k + 1)], tx = c[0] - a[0], ty = c[1] - a[1], n = Math.hypot(tx, ty) || 1;
    return [q[0] + ty / n * it.size * .3, q[1] - tx / n * it.size * .3]; });
  box.r = it.size * .5;
  return box;
}
const M = JSON.parse(fs.readFileSync(path.join(__dirname, 'metrics.json'), 'utf8'));
const HTML = fs.readFileSync(path.join(SITE, 'index.html'), 'utf8');

const textW = (s, font, px, track = 0) => [...s].reduce((a, ch) => a + ((M[font] || {})[ch] || .55) * px + track * px, 0);
const strip = s => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
function section(id) {
  const i = HTML.indexOf(`data-stop="${id}"`); if (i < 0) return '';
  return HTML.slice(i, HTML.indexOf('</section>', i));
}
const pa = (x, A) => (x && !Array.isArray(x) && typeof x === 'object' ? x[A] : x);

function layout(W, H) {
  const A = W / H <= 1 ? '916' : '169', CV = C.cover(W, H, A);
  const SAFE = C.safeRect(CV, { t: 0, r: 0, b: 0, l: 0 }, A === '916' ? 22 : 34); SAFE.y0 = Math.max(SAFE.y0, 44);
  const label = A === '916' ? 12 : 13;
  const stops = [];
  for (const s of TL.stops) {
    const def = C.STOPS[s.id] || {}, items = [];
    if (def.none) { stops.push({ id: s.id, t: s.t, items }); continue; }
    let room = (TL.rooms && TL.rooms[s.id] && TL.rooms[s.id][A]) || null;
    room = room && (room.box || room.ring) ? room : { ...(room || {}), box: A === '916' ? [80, 1280, 920, 520] : [120, 300, 700, 480] };
    if (def.rooms && def.rooms[A]) room = { ...def.rooms[A], ...room };
    if (def.roomsOver && def.roomsOver[A]) room = { ...room, ...def.roomsOver[A] };
    const piece = I.PIECES[s.id] && I.PIECES[s.id][A];
    if (piece && piece.room) room = { ...room, ...piece.room };
    const sec = section(s.id);
    // the ink piece: one box per text item (screen px), for the overlap checks against links and chrome
    if (piece) for (const L of piece.layers) for (const it of L.items) if (it.k === 'text') {
      const b = inkBox(it), [x0, y0] = C.toScreen(CV, b[0], b[1]), [x1, y1] = C.toScreen(CV, b[2], b[3]);
      items.push({ kind: 'ink', text: it.t, v: it.v, size: it.size * CV.k, box: [x0, y0, x1, y1], r: b.r * CV.k, pts: b.pts.map(q => C.toScreen(CV, q[0], q[1])) });
    }
    // parts (rooms that exist in this aspect; the others join the box, as site.js does)
    const parts = [...sec.matchAll(/<div class="part" data-room="(\w+)">([\s\S]*?)\n    <\/div>/g)];
    const content = {};
    for (const [, key, inner] of parts) {
      const k = room[key] ? key : 'box';
      if (!room[k]) continue;
      // copy that only one aspect holds
      const html = inner.replace(/<(\w+)[^>]*data-only="(\d+)"[^>]*>[\s\S]*?<\/\1>/g, (m0, t, a) => a === A ? m0 : '');
      (content[k] = content[k] || []).push(html);
    }
    for (const [key, htmls] of Object.entries(content)) {
      const html = htmls.join('\n'), b = C.placeBox(CV, room[key], SAFE), rows = [];
      const disp = /916/.test(A) ? Math.min(56, Math.max(44, .116 * W)) : Math.min(88, Math.max(64, .047 * W));
      const lyr = /916/.test(A) ? Math.min(42, Math.max(34, .094 * W)) : Math.min(60, Math.max(48, .034 * W));
      const wrap = (txt, font, px, lh, track) => { const words = txt.split(' '); let line = '', n = 0; const out = [];
        for (const wd of words) { const t = line ? line + ' ' + wd : wd; if (textW(t, font, px, track) > b.w && line) { out.push(line); line = wd; } else line = t; }
        if (line) out.push(line); return out.map(t => ({ text: t, font, px, lh: px * lh, track })); };
      for (const m of html.matchAll(/<(h2|p|blockquote|ol|button)([^>]*)>([\s\S]*?)<\/\1>/g)) {
        const [, tag, attrs, inner] = m;
        if (/class="sr"/.test(attrs)) continue;
        if (tag === 'h2' && /display/.test(attrs)) rows.push(...wrap(strip(inner), 'black', disp, 1.02, 0));
        else if (tag === 'blockquote' || /lyric/.test(attrs)) { rows.push(...wrap(strip(inner.replace(/<cite>[\s\S]*<\/cite>/, '')), 'script', lyr, 1.02, 0));
          const c = inner.match(/<cite>([\s\S]*?)<\/cite>/); if (c) rows.push({ text: strip(c[1]).toUpperCase(), font: 'mono', px: label, lh: label * 1.3 + label * .9, track: .14 }); }
        else if (/links/.test(attrs)) { for (const a of inner.matchAll(/<a[^>]*>([\s\S]*?)<\/a>/g)) rows.push({ text: strip(a[1]).toUpperCase() + ' ↗', font: 'mono', px: label, lh: 44, track: .14, link: true }); }
        else if (tag === 'button') rows.push({ text: strip(inner).toUpperCase(), font: 'mono', px: label, lh: 62, track: .14, btn: true });
        else if (tag === 'ol') { const n = (inner.match(/<li>/g) || []).length; rows.push({ text: '[tiles]', font: 'black', px: 18, lh: A === '916' ? Math.ceil(n / 2) * 44 : n * 40, tiles: true }); }
      }
      const h = rows.reduce((a, r) => a + r.lh, 0);
      let y = def.align === 'bottom' ? b.y + b.h - h : def.align === 'center' ? b.y + (b.h - h) / 2 : b.y;
      y = C.clamp(y, SAFE.y0, Math.max(SAFE.y0, SAFE.y1 - h));
      let yy = y;
      for (const r of rows) { const w = r.tiles ? b.w : Math.min(b.w, textW(r.text, r.font, r.px, r.track)); items.push({ kind: 'text', ...r, x: b.x, y: yy, w, box: [b.x, yy, b.x + w, yy + r.lh] }); yy += r.lh; }
    }
    // ring
    if (def.ring && room.ring && (!def.ring.aspects || def.ring.aspects.includes(A))) {
      const rt = C.ringAt(TL, s.id, A, s.t), rg = rt ? [rt.cx, rt.cy, rt.r] : room.ring;
      const ring = C.placeRing(CV, rg);
      if (C.ringViable(def, ring, A, W, H)) {
        const g = C.ringGeo(def, ring, A, W, H), m = sec.match(/data-text="([^"]*)"/);
        items.push({ kind: 'ring', cx: ring.cx, cy: ring.cy, R: g.R, fs: g.fs, arc: g.arc, text: m ? m[1] : '', color: def.ring.color || def.color, repeat: !!def.ring.repeat });
      }
    }
    if (def.moon) { const m = (TL.moonEnd && TL.moonEnd[A]) || room.button; if (m) { const [x, y] = C.toScreen(CV, m[0], m[1]), r = m[2] * CV.k; items.push({ kind: 'moon', cx: x, cy: y, r, box: [x - r, y - r, x + r, y + r] }); } }
    stops.push({ id: s.id, t: s.t, items });
  }
  // chrome: wordmark, chapter counter, rail, credits (only at the last stop)
  const chrome = [{ kind: 'chrome', text: 'Moonshid', box: [18, 14, 18 + textW('Moonshid', 'black', 22, .01), 58] },
    { kind: 'chrome', text: '01 / 06', box: [W - 18 - textW('01 / 06', 'mono', 11, .14), 14, W - 18, 58] },
    { kind: 'rail', box: A === '916' ? [W - 48, H / 2 - 140, W - 4, H / 2 + 140] : [W - 48, H / 2 - 188, W - 4, H / 2 + 188] }];
  const credits = { kind: 'chrome', text: 'CREDITS', box: [W - 14 - 12 - textW('CREDITS', 'mono', 10, .12), H - 10 - 44, W - 14, H - 10] };
  return { A, CV, SAFE, stops, chrome, credits };
}
const inter = (a, b) => Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
module.exports = { layout, inter, TL, C, samplePath, inkBox };
