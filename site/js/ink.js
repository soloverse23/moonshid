/* MOONSHID: the INK layer (round 3, site/CONCEPTS.md). Tattoo lettering on her and her objects, graffiti on walls and
   in light. Every piece is authored in FILM pixels (1920x1080 | 1080x1920) and drawn as one SVG per blend layer, laid
   over the film with the video's own cover transform, riding the stop's camera track (site.js).
   Pure markup builder + a tiny runtime: the same build() feeds the browser and the node proof renderer, so proofs
   match the site's geometry exactly. Per frame only stroke-dashoffset and opacity change (precomputed paths). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MoonInk = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const FILM = { '916': [1080, 1920], '169': [1920, 1080] };
  const FACE = {
    script: { fam: "'Pinyon Script', cursive", w: 400 },
    black: { fam: "'Abril Fatface', serif", w: 400, k: .83 },   // legible fat-face (k keeps the old blackletter's width)
    graf: { fam: "'Sedgwick Ave Display', cursive", w: 400 },
    mono: { fam: "'IBM Plex Mono', monospace", w: 500 }
  };
  const INK = { ink: '#140e0c', bone: '#f3eadb', ox: '#5a0f0e', moon: '#e6ebf4', gold: '#e8c27a' };
  const PIECES = {};
  const add = (id, def) => { PIECES[id] = def; return def; };
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const smooth = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const f1 = x => (Math.round(x * 10) / 10).toString();

  /* ---- ornaments: single-needle line drawings in a 100-unit box centred on 0,0 ------------------------------- */
  function star(n, R, r) {
    let d = '';
    for (let i = 0; i < 2 * n; i++) {
      const a = Math.PI * i / n - Math.PI / 2, q = i % 2 ? r : R;
      d += (i ? 'L' : 'M') + f1(q * Math.cos(a)) + ',' + f1(q * Math.sin(a));
    }
    return d + 'Z';
  }
  const ORN = {
    crescent: 'M14,-40A42,42 0 1,0 14,40A33,33 0 1,1 14,-40Z',
    khatam: star(8, 46, 35.2) + 'M0,-14L4,-4L14,0L4,4L0,14L-4,4L-14,0L-4,-4Z',
    spark: 'M0,-44Q3,-3 44,0Q3,3 0,44Q-3,3 -44,0Q-3,-3 0,-44Z',
    star5: star(5, 44, 18),
    boteh: 'M2,46C-30,46 -44,14 -30,-12C-18,-34 8,-46 26,-40C38,-36 36,-20 24,-20C14,-20 12,-30 20,-32C34,-6 40,22 22,40C16,45 8,46 2,46Z' +
      'M0,32C-18,30 -26,10 -16,-6C-8,-20 6,-26 14,-22',
    swallow: 'M-48,-6C-30,-14 -14,-14 -4,-2C4,-16 26,-30 50,-28C30,-18 16,-6 8,6L24,32L6,20L-2,36L-6,14C-20,12 -36,6 -48,-6Z',
    bird: 'M-34,2C-24,-12 -10,-12 0,2C10,-12 24,-12 34,2',
    boat: 'M-46,8Q0,26 46,8L36,20Q0,30 -36,20Z M0,12V-44 M3,-40Q30,-14 32,6H3Z',
    arch: 'M-30,44V-4C-30,-24 -14,-36 0,-48C14,-36 30,-24 30,-4V44 M-20,44V0C-20,-14 -10,-24 0,-34C10,-24 20,-14 20,0V44',
    rose: 'M0,-6C-8,-6 -10,4 -2,6C8,8 12,-6 4,-12C-8,-20 -22,-4 -14,10C-6,22 18,18 20,2C22,-14 8,-26 -6,-24' +
      'C-22,-22 -32,-6 -26,12C-20,28 2,32 16,22 M-6,24C-10,36 -14,44 -20,50 M-12,36C-22,32 -30,36 -34,42C-26,44 -18,42 -12,36',
    dagger: 'M0,-50V34 M-14,-26H14 M-4,-26L-4,26L0,40L4,26L4,-26',
    pomegranate: 'M0,-30C26,-30 40,-10 38,10C36,32 18,44 0,44C-18,44 -36,32 -38,10C-40,-10 -26,-30 0,-30Z' +
      'M-10,-30L-14,-44L-5,-38L0,-48L5,-38L14,-44L10,-30',
    cypress: 'M0,-50C14,-26 20,4 14,30C10,42 -10,42 -14,30C-20,4 -14,-26 0,-50Z M0,30V50'
  };
  /* a ribbon banner around a horizontal centreline of length L (centred), height h, sag c (px): body + folded tails */
  function banner(L, h, c) {
    const x0 = -L / 2, x1 = L / 2, t = h * .9;
    return `M${f1(x0)},${f1(-h / 2)}Q0,${f1(-h / 2 + c)} ${f1(x1)},${f1(-h / 2)}V${f1(h / 2)}Q0,${f1(h / 2 + c)} ${f1(x0)},${f1(h / 2)}Z` +
      `M${f1(x0)},${f1(-h / 2 + h * .25)}L${f1(x0 - t)},${f1(-h / 2 + h * .45)}L${f1(x0 - t * .55)},${f1(h * .1)}L${f1(x0 - t)},${f1(h / 2 + h * .35)}L${f1(x0)},${f1(h / 2 + h * .2)}` +
      `M${f1(x1)},${f1(-h / 2 + h * .25)}L${f1(x1 + t)},${f1(-h / 2 + h * .45)}L${f1(x1 + t * .55)},${f1(h * .1)}L${f1(x1 + t)},${f1(h / 2 + h * .35)}L${f1(x1)},${f1(h / 2 + h * .2)}`;
  }

  /* ---- markup --------------------------------------------------------------------------------------------- */
  /* the path a text item sits on: its own d, or a long straight line through `at` (rotated by rot) */
  function guide(it) {
    if (it.d) return { d: it.d, tf: '' };
    const [x, y] = it.at;
    return { d: `M${f1(x - 4000)},${f1(y)}H${f1(x + 4000)}`, tf: it.rot ? ` transform="rotate(${it.rot} ${f1(x)} ${f1(y)})"` : '' };
  }
  const F_k = it => (FACE[it.v || 'script'].k || 1);
  function textEl(it, pid, extra) {
    const F = FACE[it.v || 'script'], size = it.size * (F_k(it));
    const ls = it.ls ? ` letter-spacing="${f1(it.ls * size)}"` : '';
    const anchor = it.anchor || (it.d ? 'start' : 'middle');
    const off = it.off != null ? it.off : (it.d ? 0 : 50);
    const ws = it.ws ? ` word-spacing="${f1(it.ws * size)}"` : '';
    return `<text font-family="${F.fam}" font-weight="${F.w}" font-size="${f1(size)}"${ls}${ws} text-anchor="${anchor}" ${extra}>` +
      `<textPath href="#${pid}" startOffset="${off}%">${esc(it.t)}</textPath></text>`;
  }
  /* reveal kind per item: needle (mask along the guide), spray (wide mask + overspray + drips), stencil (outline, then
     fill), draw (stroke-dashoffset), fade (opacity) */
  const kindOf = it => (it.rv && it.rv.m) || (it.k === 'text' ? (it.v === 'graf' ? 'spray' : it.v === 'black' ? 'stencil' : 'needle') : it.k === 'dots' ? 'fade' : 'draw');

  function build(def, aspect, id, opts) {
    opts = opts || {};
    const A = def[aspect]; if (!A) return { layers: [], items: [] };
    const [W, H] = FILM[aspect], P = `ik-${id}-${aspect}`, full = !!opts.full;
    const masks = A.masks || {}, meta = [];
    const layers = (A.layers || []).map((L, li) => {
      let defs = '', body = '';
      const used = new Set();
      L.items.forEach((it, j) => {
        const i = `${li}-${j}`, kind = kindOf(it), m = { i, k: it.k, kind, rv: it.rv || {}, size: it.size || 0 };
        meta.push(m);
        let g = '';
        const fill = it.fill || INK.ink, o = it.o != null ? it.o : 1;
        if (it.k === 'text') {
          const gd = guide(it), pid = `${P}-p${i}`;
          defs += `<path id="${pid}" d="${gd.d}"${gd.tf}/>`;
          const sh = it.sh ? textEl(it, pid, `fill="none" stroke="${it.sh.c || '#000'}" stroke-opacity="${it.sh.o != null ? it.sh.o : .35}" stroke-width="${f1(it.size * (it.sh.w || .08))}" stroke-linejoin="round"`) : '';
          if (kind === 'stencil') {
            g = sh + textEl(it, pid, `class="st" fill="none" stroke="${it.st || fill}" stroke-width="${f1(Math.max(1.2, it.size * .016))}" stroke-dasharray="${f1(it.size * 7)} ${f1(it.size * 7)}" stroke-dashoffset="${full ? 0 : f1(it.size * 7)}" opacity="${full ? 0 : 1}"`) +
              textEl(it, pid, `class="fi" fill="${fill}"${it.stroke ? ` stroke="${it.stroke}" stroke-width="${f1(it.sw || 1)}"` : ''} opacity="${full ? o : 0}"`);
            m.o = o;
          } else {
            const od = it.v === 'graf' && it.od !== false
              ? textEl(it, pid, `fill="none" stroke="${it.odc || fill}" stroke-opacity=".13" stroke-width="${f1(it.size * .2)}" stroke-linejoin="round"`) +
                textEl(it, pid, `fill="none" stroke="${it.odc || fill}" stroke-opacity=".22" stroke-width="${f1(it.size * .085)}" stroke-linejoin="round"`)
              : '';
            const core = textEl(it, pid, `fill="${fill}"${it.stroke ? ` stroke="${it.stroke}" stroke-width="${f1(it.sw || 1)}" paint-order="stroke"` : ''}`);
            if (kind === 'needle' || kind === 'spray') {
              const mid = `${P}-m${i}`; m.rm = mid; const wdt = it.size * (kind === 'spray' ? 2.4 : 2.2);
              if (!full) defs += `<mask id="${mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}"><path class="rv" d="${gd.d}"${gd.tf} fill="none" stroke="#fff" stroke-width="${f1(wdt)}" stroke-linecap="round" pathLength="1000" stroke-dasharray="1000 1000" stroke-dashoffset="1000"/></mask>`;
              g = `<g${full ? '' : ` mask="url(#${mid})"`} opacity="${o}">${sh}${od}${core}</g>`;
            } else g = `<g class="fd" opacity="${full ? o : 0}">${sh}${od}${core}</g>`;
            m.o = o;
          }
          (it.drips || []).forEach(([x, y, len]) => {
            g += `<path class="dr" d="M${f1(x)},${f1(y)}v${f1(len)}" stroke="${fill}" stroke-width="${f1(it.size * .03)}" stroke-linecap="round" fill="none"${full ? '' : ' pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"'}/>`;
          });
        } else if (it.k === 'line' || it.k === 'orn') {
          let d = it.d, tf = '', sw = it.sw || 2;
          if (it.k === 'orn') {
            const s = it.s || 1;
            d = it.n === 'banner' ? banner(it.L, it.h, it.c || 0) : ORN[it.n];
            tf = ` transform="translate(${f1(it.at[0])} ${f1(it.at[1])})${it.rot ? ` rotate(${it.rot})` : ''}${s !== 1 ? ` scale(${s})` : ''}"`;
            sw = sw / s;
          }
          const st = it.stroke === undefined ? fill : it.stroke;
          g = `<path class="ln" d="${d}"${tf} fill="${it.fillc || 'none'}" stroke="${st}" stroke-width="${f1(sw * 100) / 100}" stroke-linecap="round" stroke-linejoin="round" opacity="${o}"` +
            (kind === 'draw' && !full ? ' pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"' : '') + '/>';
          if (kind === 'fade') g = `<g class="fd" opacity="${full ? o : 0}">${g.replace(` opacity="${o}"`, '')}</g>`;
          m.o = o;
        } else if (it.k === 'dots') {
          g = it.pts.map(([x, y, r], n) => `<circle class="dt" cx="${f1(x)}" cy="${f1(y)}" r="${f1(r || it.r || 3)}" fill="${fill}" opacity="${full ? o : 0}"/>`).join('');
          m.o = o; m.n = it.pts.length;
        }
        if (it.behind) {
          used.add(it.behind);
          g = `<g mask="url(#${P}-o-${it.behind})">${g}</g>`;
        }
        body += `<g data-i="${i}">${g}</g>`;
      });
      for (const n of used) defs += `<mask id="${P}-o-${n}" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}"><rect width="${W}" height="${H}" fill="#fff"/><path d="${masks[n]}" fill="#000"/></mask>`;
      return { blend: L.blend || 'normal', o: L.o != null ? L.o : 1, defs, body };
    });
    return { W, H, layers, items: meta };
  }
  /* one standalone SVG document per layer (browser) */
  function layerSVG(L, W, H) {
    return `<svg class="ink-l" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" style="mix-blend-mode:${L.blend};opacity:${L.o}"><defs>${L.defs}</defs>${L.body}</svg>`;
  }

  /* ---- runtime (browser): mount once per layout, then frame(p) with p = entry progress 0..1 -------------------- */
  function mount(host, id, aspect) {
    const def = PIECES[id]; if (!def || !def[aspect]) return null;
    const B = build(def, aspect, id);
    host.innerHTML = B.layers.map(L => layerSVG(L, B.W, B.H)).join('');
    const items = B.items.map(m => {
      const g = host.querySelector(`[data-i="${m.i}"]`), it = { ...m, g, last: -1 };
      if (m.kind === 'needle' || m.kind === 'spray') {
        it.rp = m.rm ? host.querySelector(`#${CSS.escape(m.rm)} .rv`) : null;
        // the text's own span along its guide (fractions): the needle only travels where there are letters
        const tp = g.querySelector('textPath'), te = tp && tp.parentNode;
        const path = tp && host.querySelector(tp.getAttribute('href'));
        it.s0 = 0; it.s1 = 1;
        try {
          const L = path.getTotalLength(), w = te.getComputedTextLength();
          const off = parseFloat(tp.getAttribute('startOffset')) / 100 * L, an = te.getAttribute('text-anchor');
          const x0 = an === 'middle' ? off - w / 2 : an === 'end' ? off - w : off;
          it.s0 = clamp((x0 - m.size * .4) / L); it.s1 = clamp((x0 + w + m.size * .4) / L);
        } catch (e) { /* layout not ready: the whole guide */ }
      }
      it.st = g.querySelector('.st'); it.fi = g.querySelector('.fi'); it.fd = g.querySelector('.fd');
      it.ln = [...g.querySelectorAll('.ln')]; it.dr = [...g.querySelectorAll('.dr')]; it.dt = [...g.querySelectorAll('.dt')];
      it.D = m.size * 7;
      return it;
    });
    return { host, items, frame: p => frame(items, p) };
  }
  const setA = (el, k, v) => { if (el['_' + k] !== v) { el['_' + k] = v; el.setAttribute(k, v); } };
  function frame(items, p) {
    for (const it of items) {
      const a = it.rv.a != null ? it.rv.a : 0, b = it.rv.b != null ? it.rv.b : 1;
      const r = Math.round(clamp((p - a) / Math.max(1e-3, b - a)) * 1000) / 1000;
      if (r === it.last) continue;
      it.last = r;
      if (it.kind === 'needle' || it.kind === 'spray') {
        if (it.rp) setA(it.rp, 'stroke-dashoffset', (1000 * (1 - (r <= 0 ? 0 : it.s0 + (it.s1 - it.s0) * r))).toFixed(1));
        it.dr.forEach((d, n) => setA(d, 'stroke-dashoffset', (1 - smooth((r - .7 - n * .05) / .3)).toFixed(3)));
      } else if (it.kind === 'stencil') {
        if (it.st) { setA(it.st, 'stroke-dashoffset', (it.D * (1 - smooth(r / .55))).toFixed(1)); setA(it.st, 'opacity', (r <= 0 ? 0 : 1 - smooth((r - .6) / .4)).toFixed(3)); }
        if (it.fi) setA(it.fi, 'opacity', (it.o * smooth((r - .42) / .5)).toFixed(3));
      } else if (it.kind === 'draw') {
        it.ln.forEach(l => setA(l, 'stroke-dashoffset', (1 - r).toFixed(3)));
      } else if (it.kind === 'fade') {
        if (it.fd) setA(it.fd, 'opacity', (it.o * r).toFixed(3));
        it.dt.forEach((d, n) => setA(d, 'opacity', (it.o * smooth(r * it.dt.length - n)).toFixed(3)));
      }
    }
  }
  return { FILM, FACE, INK, ORN, PIECES, add, build, layerSVG, mount, banner };
});
