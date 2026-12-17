/* Runtime smoke test of the real site.js in jsdom (no layout engine: sizes are 0, but every code path runs).
   NODE_PATH must point at a jsdom install. node site/test/smoke.js [timeline.js]  */
'use strict';
const fs = require('fs'), path = require('path');
const { JSDOM } = require('jsdom');
const SITE = path.join(__dirname, '..');
const TLFILE = process.argv[2] || path.join(SITE, '../footage/assembled/web/timeline.js');
const read = f => fs.readFileSync(f, 'utf8');
let failures = 0;
const ok = (c, m) => { if (!c) { failures++; console.log('FAIL', m); } else console.log('ok  ', m); };

async function run(W, H, reduced) {
  const html = read(path.join(SITE, 'index.html')).replace(/<script[\s\S]*?<\/script>/g, '')
    .replace('</head>', `<style>${read(path.join(SITE, 'css/site.css')).replace(/@font-face[^}]*}/g, '')}</style></head>`);
  const dom = new JSDOM(html, { url: 'http://localhost/site/?debug', pretendToBeVisual: true, runScripts: 'outside-only' });
  const w = dom.window, errors = [];
  w.addEventListener('error', e => errors.push(e.message));
  Object.defineProperty(w, 'innerWidth', { value: W }); Object.defineProperty(w, 'innerHeight', { value: H });
  w.matchMedia = q => ({ matches: q.includes('max-aspect-ratio') ? W / H <= 1 : q.includes('reduced-motion') ? reduced : false, addEventListener() {} });
  w.fetch = async () => ({ ok: true, headers: { get: () => '4' }, body: { getReader: () => { let d = false; return { read: async () => d ? { done: true } : (d = true, { done: false, value: new Uint8Array(4) }) }; } } });
  w.URL.createObjectURL = () => 'blob:x';
  w.HTMLMediaElement.prototype.play = function () { return Promise.resolve(); };
  w.HTMLMediaElement.prototype.pause = function () {};
  w.HTMLMediaElement.prototype.load = function () { setTimeout(() => this.dispatchEvent(new w.Event('loadeddata')), 5); };
  for (const p of ['readyState', 'seeking', 'videoWidth', 'videoHeight']) Object.defineProperty(w.HTMLMediaElement.prototype, p, { get() { return p === 'seeking' ? false : p === 'readyState' ? 4 : 100; } });
  let ct = 0; Object.defineProperty(w.HTMLMediaElement.prototype, 'currentTime', { get: () => ct, set: v => { ct = v; } });
  w.HTMLCanvasElement.prototype.getContext = () => null;
  w.document.fonts = { ready: Promise.resolve() };
  w.history.replaceState = () => {};
  w.eval(read(TLFILE)); w.eval(read(path.join(SITE, 'js/core.js'))); w.eval(read(path.join(SITE, 'js/luma.js')));
  try { w.eval(read(path.join(SITE, 'js/site.js'))); } catch (e) { errors.push(e.stack); }
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  // input during the loader is ignored: the page must still open on the hero (push-in intact)
  w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowDown' }));
  w.dispatchEvent(new w.WheelEvent('wheel', { deltaY: 120, cancelable: true }));
  await sleep(300);
  ok(/· hero$/.test(w.document.querySelector('.where').textContent), `${W}x${H} input during the loader ignored: "${w.document.querySelector('.where').textContent}"`);
  const where = () => w.document.querySelector('.where').textContent;
  const tag = `${W}x${H}${reduced ? ' reduced' : ''}`;
  ok(w.document.querySelector('.loader').classList.contains('done'), `${tag} loader done`);
  const TL = w.TIMELINE, C = w.MoonCore, AN = C.anchors(TL).list;
  const seen = [];
  for (let i = 1; i < AN.length; i++) {
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowDown' }));
    await sleep(reduced ? 80 : C.travelMs(AN[i - 1].v, AN[i].v, C.anchors(TL).END) + 250);
    seen.push(where());
    ok(where().endsWith(AN[i].id), `${tag} arrives at ${AN[i].id}: "${where()}"`);
    const el = w.document.querySelector(`[data-stop="${AN[i].id}"]`);
    if (el && !(C.STOPS[AN[i].id] || {}).none && !(C.STOPS[AN[i].id] || {}).hold) ok(el.classList.contains('on') && +el.style.opacity > .99, `${tag} ${AN[i].id} text set (opacity ${el.style.opacity})`);
    // every other stop's text is off
    const others = [...w.document.querySelectorAll('.stop[data-stop]')].filter(s => s.dataset.stop !== AN[i].id && s.dataset.stop !== 'hero' && s.classList.contains('on') && +s.style.opacity > .01);
    ok(!others.length, `${tag} only ${AN[i].id} visible ${others.map(o => o.dataset.stop)}`);
  }
  // and back up to the hero in one key
  w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Home' }));
  await sleep(reduced ? 80 : 4500);
  // Firefox mouse wheel: one notch = deltaMode 1 (lines), deltaY 3 -> one step
  w.dispatchEvent(new w.WheelEvent('wheel', { deltaY: 3, deltaMode: 1, cancelable: true }));
  await sleep(reduced ? 80 : C.travelMs(AN[0].v, AN[1].v, C.anchors(TL).END) + 250);
  ok(where().endsWith(AN[1].id), `${tag} one line-mode wheel notch moves one stop: "${where()}"`);
  // a travel can be turned back: down then (mid-travel) up returns to the stop just left
  if (!reduced) {
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowDown' }));
    await sleep(400);
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowUp' }));
    await sleep(4500);
    ok(where().endsWith(AN[1].id), `${tag} reversed mid-travel back to ${AN[1].id}: "${where()}"`);
    // 13.3: a second gesture in the same direction during a travel is queued, never lost: two notches = two stops
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowDown' }));
    await sleep(300);
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowDown' }));
    await sleep(C.travelMs(AN[1].v, AN[2].v, C.anchors(TL).END) + C.travelMs(AN[2].v, AN[3].v, C.anchors(TL).END) + 400);
    ok(where().endsWith(AN[3].id), `${tag} two quick gestures travel two stops: "${where()}"`);
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Home' }));
    await sleep(4000);
    w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowDown' }));
    await sleep(C.travelMs(AN[0].v, AN[1].v, C.anchors(TL).END) + 250);
  }
  // keyboard: every stop link is focusable (no visibility:hidden) and focusing one travels to its stop
  const linkStop = [...w.document.querySelectorAll('.stop[data-stop]:not([hidden]) a[href]')].map(a => [a, a.closest('[data-stop]').dataset.stop])
    .filter(([, id]) => id !== 'hero' && AN.some(x => x.id === id)).pop();
  if (linkStop) {
    const [a, id] = linkStop;
    let hidden = false; for (let n = a; n && n.nodeType === 1; n = n.parentNode) if (w.getComputedStyle(n).visibility === 'hidden') hidden = true;
    ok(!hidden, `${tag} link in ${id} is not visibility:hidden (focusable, read by screen readers)`);
    a.focus();
    await sleep(reduced ? 80 : 4600);
    ok(where().endsWith(id), `${tag} focusing a link in ${id} travels there: "${where()}"`);
  }
  // film-stop parts are positioned absolutely (a second part must not stack under the first)
  const part = w.document.querySelector('.stop:not(.page) > .part');
  if (part) ok(w.getComputedStyle(part).position === 'absolute', `${tag} film-stop parts are absolute (${w.getComputedStyle(part).position})`);
  w.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Home' }));
  await sleep(reduced ? 80 : 4500);
  ok(/hero/.test(where()), `${tag} Home returns to the hero: ${where()}`);
  const wm = w.document.querySelector('.wordmark');
  ok(+wm.style.opacity === 1, `${tag} wordmark visible at rest`);
  ok(!errors.length, `${tag} no runtime errors ${errors.join(' | ')}`);
  w.close();
}
(async () => {
  for (const [W, H, r] of [[390, 844, false], [1440, 900, false], [390, 844, true]]) await run(W, H, r);
  console.log(failures ? `${failures} FAILED` : 'smoke ok');
  process.exit(failures ? 1 : 0);
})();
