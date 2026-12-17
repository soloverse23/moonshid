/* DIRECTION 21: at every stop, at phone (360x640 .. 430x932) and desktop sizes, the visible text boxes must not
   intersect each other, the chrome (wordmark, chapter counter, rail, credits) or the ring of letters, and must stay on
   screen. Geometry from layout.js (core.js placement + real font advance widths). node site/test/overlap.js */
'use strict';
const { layout, inter } = require('./layout.js');
let fails = 0, checks = 0;
const ok = (c, m) => { checks++; if (!c) { fails++; console.log('FAIL', m); } };
const SIZES = [[360, 640], [375, 667], [390, 844], [412, 915], [430, 932], [768, 1024], [1280, 720], [1440, 810], [1440, 900], [1920, 1080]];
for (const [W, H] of SIZES) {
  const L = layout(W, H), last = L.stops[L.stops.length - 1].id;
  for (const st of L.stops) {
    const boxes = st.items.filter(i => i.box && i.kind !== 'ring' && i.kind !== 'ink').map(i => ({ n: i.kind === 'moon' ? 'moon' : `"${(i.text || '').slice(0, 24)}"`, b: i.box }));
    // the ink piece is lettering on the picture: it may bleed off the frame and its lines may interlock, but it never
    // lies under a readable line, a link or the wordmark
    const brand = L.chrome.filter(c => /moonshid/i.test(c.text || ''));
    for (const k of st.items.filter(i => i.kind === 'ink')) for (const x of [...boxes.filter(b => b.n !== 'moon'), ...brand.map(c => ({ n: 'wordmark', b: c.box }))])
      ok(!k.pts.some(([px, py]) => Math.hypot(px - Math.max(x.b[0], Math.min(px, x.b[2])), py - Math.max(x.b[1], Math.min(py, x.b[3]))) < k.r), `${W}x${H} ${st.id} ink "${k.text.slice(0, 24)}" clear of ${x.n}`);
    const chrome = [...L.chrome, ...(st.id === last ? [L.credits] : [])].map(c => ({ n: c.text || c.kind, b: c.box }));
    for (const x of boxes) {
      ok(x.b[0] >= -1 && x.b[1] >= -1 && x.b[2] <= W + 1 && x.b[3] <= H + 1, `${W}x${H} ${st.id} ${x.n} on screen [${x.b.map(v => v.toFixed(0))}]`);
      for (const c of chrome) ok(inter(x.b, c.b) < 1, `${W}x${H} ${st.id} ${x.n} clear of ${c.n}`);
    }
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++)
      ok(inter(boxes[i].b, boxes[j].b) < 1, `${W}x${H} ${st.id} ${boxes[i].n} x ${boxes[j].n} do not overlap`);
    for (const r of st.items.filter(i => i.kind === 'ring')) for (const x of boxes) {
      if (x.n === 'moon') continue;
      // nearest and farthest point of the box from the ring centre vs the band of letters [R - fs, R + fs]
      const [x0, y0, x1, y1] = x.b, cx = Math.max(x0, Math.min(r.cx, x1)), cy = Math.max(y0, Math.min(r.cy, y1));
      const near = Math.hypot(cx - r.cx, cy - r.cy), far = Math.max(...[[x0, y0], [x1, y0], [x0, y1], [x1, y1]].map(([a, b]) => Math.hypot(a - r.cx, b - r.cy)));
      ok(far < r.R - r.fs || near > r.R + r.fs, `${W}x${H} ${st.id} ${x.n} clear of the ring`);
    }
  }
}
console.log(fails ? `${fails}/${checks} overlap checks FAILED` : `${checks} overlap checks passed`);
process.exit(fails ? 1 : 0);
