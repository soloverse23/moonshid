export const meta = {
  name: 'moonshid-round-2-resume',
  description: 'Resume round 2: finish S2 and site, finish the interrupted fixes, integrate',
  phases: [
    { title: 'Build', detail: 'finish S2 and the site' },
    { title: 'Review', detail: 'supervisor critique of S2 and site' },
    { title: 'Fix', detail: 'S1, S3, hero, S4-S6 stops, then S2 and site' },
    { title: 'Integrate', detail: 'assemble, seams, site sync, report' },
  ],
}

const ROOT = '/Users/mosiho/Projects/Moonshid'
const M = 'opus'

const CTX = `
PROJECT: a scroll-scrubbed film website (style of madebysarv.com) for the Iranian singer/composer MOONSHID, cut from HER OWN
music videos. Project root ${ROOT}. ROUND 2. Round 1 built everything; the user watched it. READ FIRST: ${ROOT}/DIRECTION.md
(the bible; sections 7, 8, 9 are the user's newest binding feedback and override older sections), ${ROOT}/FILM-PLAN.md,
tools/seq.py (timeline engine: clips src/act/s/f/cam/fx/wipe/clean/clamp/color/fn; read its docstring), tools/handoffs.py,
the sequence files tools/s1.py ... s6.py, tools/s0_render.py (hero), tools/assemble.py, site/ (index.html, css/site.css,
js/core.js, js/site.js, js/luma.js, test/sim.js, test/smoke.js - run smoke with NODE_PATH=/Users/mosiho/NestinoRo/frontend/node_modules).
THE BENCHMARK: the user LOVES S4, S5, S6 ("محشر") - study tools/s4.py, s5.py, s6.py closely: pattern lock through the carpet's
own motifs, halo->hat-brim circle match with per-frame solved cameras, crash-push through red lips with registration,
beam luma wipes, the stage light condensing into a disc, the generated night world (stars from her own shells, a procedural
moon) with footage composited INTO it. Everything must reach that level.
SOURCES (4K VP9 in footage/src/): GE Ghame Eshgh (scope, act 3840x1796 y=182), PD Poshte Daryaha (burned subs/logo -> clean=True),
MM Mastat Mikonam, FS Fele Sharab (4:3 rounded corners), BG Bogzarad (stage). Shot lists: footage/shots/<youtube-id>.shots.json
+ contact sheets (GE 1xfG2GRXIGg, PD ycc59HBzZnA, MM NZCmnA4lMxM, FS 32D7BfLB2R4, BG GqgAIDkqCG8).
NON-NEGOTIABLE: only she (Moonshid) on screen, never any man (not a hand, not a blurred figure); creative artistic seams, never
fade-to-black or repeated dimming; zero glitches (no black crop edges, pops, flicker, breathing, sharpness jumps, visible
subtitles/logos/credits, upscaled mush); 9:16 (1080x1920) mobile-first and 16:9 (1920x1080) equally striking; every STOP shows
her at her most CHARISMATIC (eyes, gaze, mouth, light - pick the exact best 4K frame, freeze/slow on it if needed) with room
for typography; red, the black hat, circles/moon as through-lines; website English only.
TOOLS: python3 (WITHOUT -I; cv2/numpy/PIL), ffmpeg/ffprobe (no drawtext), node. tools/checksheet.py OUT.jpg tw th cols
FILE.mov:frame,frame (frame numbers @24fps); tools/strips.py OUT.jpg SRC name:start:end ... (gridded 4K frames). Read images to
LOOK at your work, every time. Renders go through seq.render's 2 global slots (it blocks; be patient; never bypass).
Headless Chrome screenshots are NOT permitted. Keep scratch files in /private/tmp/claude-501/s/761148847551/scratchpad/<your-name>/.
Do not edit files owned by another agent (ownership is in your brief). seq.py changes must be backward compatible.
TOKEN BUDGET (the user asked: high quality, but spend tokens wisely):
- Images are the biggest cost. Contact sheets: small tiles (9:16 <= 200x356, 16:9 <= 320x180), <= 24 tiles per sheet, one sheet per
  question. Read a full-resolution crop only to settle a specific doubt (a face at a stop, an edge, a seam frame).
- Do measurable checks in code (frame differences, edge/black-border detection, luminance, contrast ratios, face position) and
  print numbers instead of looking at pictures whenever a number answers the question.
- Read big files in ranges (grep -n, sed -n a,bp) instead of whole; do not re-read what you already read.
- At most 3 render passes per builder and 2 per fixer: think and measure before rendering.
- Final reports: concise (<= 350 words), facts and numbers, no repetition.
USER INSTRUCTIONS ON RESTART (binding, newest - DIRECTION.md §13; they override the director's brief and §7-§12):
 1. Typography must be synced to the video (film time / object / motion it belongs to).
 2. Not busy: meaningful, useful text only. No forced words on every stop, section or transition; cut what adds nothing.
 3. The site stays light and scrolling smooth and pleasant - scrolling must never annoy.
 4. The hero can be more attractive through more professional type and effects - not more clutter, not more fonts (max two families).
 5. Keep working the same way that was working so far; same standard, same method.
THIS IS A RESUME: the run was paused mid-work. Earlier agents' reports are in notes/round2/*.json (director_supervisor.json holds
the briefs: keys hero, s1, s2, s3, stops456, site, contracts). The files on disk may hold partial edits and partial or stale
renders: inspect the current state and continue from it (do not start over, do not redo finished work), then make sure every
output you own is complete and matches its source.
`
const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    summary: { type: 'string' }, files: { type: 'array', items: { type: 'string' } },
    stops: { type: 'string' }, self_check: { type: 'string' },
  },
  required: ['summary', 'files', 'stops', 'self_check'],
}
const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    pass: { type: 'boolean' },
    problems: { type: 'array', items: { type: 'object', properties: { where: { type: 'string' }, what: { type: 'string' }, fix: { type: 'string' }, severity: { type: 'string' } }, required: ['where', 'what', 'fix', 'severity'] } },
    praise: { type: 'string' },
  },
  required: ['pass', 'problems', 'praise'],
}

const OWN = {
  hero: `the HERO (S0 + T0). You own tools/s0_render.py, tools/s0_clean.py and footage/work/s0/. Render the outputs listed in your brief, then also copy them into footage/assembled/master/ (hero_*.png, loop_*.mov) and re-encode the web media exactly as tools/assemble.py does for loop/hero (do NOT run assemble.py).`,
  s1: `S1. You own tools/s1.py and footage/work/s1/. Render via seq.render; write footage/work/s1/watch_s1_916.mp4/_169.mp4 (x264 crf18 yuv420p faststart). Do NOT run assemble.py.`,
  s2: `S2. You own tools/s2.py and footage/work/s2/. Render via seq.render; write watch files. Do NOT run assemble.py.`,
  s3: `S3. You own tools/s3.py and footage/work/s3/. Render via seq.render; write watch files. Do NOT run assemble.py.`,
  stops456: `the STOPS of S4, S5, S6 (charisma audit and fixes) and any S4 opening change the director requires. You own tools/s4.py, tools/s5.py, tools/s6.py and footage/work/s4..s6/. Keep everything the user loved; change only what the brief requires; re-render what you change; regenerate watch files. Do NOT run assemble.py.`,
  site: `the SITE TYPOGRAPHY v2 and the hero typography. You own site/. Keep the working mechanics (blob loading, anchors, rail with arrows, loop->film handoff, data-driven stops from footage/assembled/web/timeline.js) and all tests passing; extend tests for the new type system. No headless browser screenshots: proof the typography by rendering SVG/text with PIL or node into images and Read them, and simulate the scroll choreography.`,
}


const briefRef = (key) => `Director's brief: the "${key}" and "contracts" fields of notes/round2/director_supervisor.json (binding).`

const build = (key) => agent(`${CTX}
YOU FINISH BUILDING ${OWN[key]}
${briefRef(key)}
Be obsessive but economical: measure, render, contact sheets of both aspects at seams and stops, look, iterate. Report precisely.`,
  { label: `build:${key}`, phase: 'Build', schema: BUILD_SCHEMA, model: M })

const review = (key, built) => agent(`${CTX}
YOU ARE THE SUPERVISOR reviewing ${OWN[key]}
${briefRef(key)}
Builder's report: ${JSON.stringify(built)}
Check it yourself. ${key === 'site'
    ? 'Read the code; node --check, test/sim.js, test/smoke.js; proof type renders as images; judge sync with the film, restraint (is it too busy?), contrast, clickability, weight and scroll smoothness, the hero.'
    : 'Contact sheets of both aspects at seams and stops; contracts pixel difference; pops/flicker; no man, no black edges, no subtitles; her expression at stops.'}
pass=true only if excellent. Every problem with a concrete fix; high/major only for what a viewer would notice.`,
  { label: `review:${key}`, phase: 'Review', schema: REVIEW_SCHEMA, model: M })

const fix = (key, revRef) => agent(`${CTX}
YOU FIX ${OWN[key]}
${briefRef(key)}
Builder's report and supervisor review: ${revRef}
An earlier fixer may have been interrupted: check which problems are already fixed. Fix the rest (every high/major and the
cheap minor ones), complete the renders, look at what changed only. Return what changed and what you verified.`,
  { label: `fix:${key}`, phase: 'Fix', schema: BUILD_SCHEMA, model: M })

const clean = (r) => r && r.pass && !r.problems.some((p) => /high|critical|major/i.test(p.severity))

const results = await parallel([
  ...['s1', 's3', 'hero', 'stops456'].map((key) => () =>
    fix(key, `read notes/round2/build_${key}.json and notes/round2/review_${key}.json`).then((f) => ({ key, fix: f }))),
  ...['s2', 'site'].map((key) => async () => {
    const built = await build(key)
    if (!built) return { key, error: 'build failed' }
    const rev = await review(key, built)
    if (!rev || clean(rev)) return { key, built, rev }
    return { key, built, rev, fix: await fix(key, JSON.stringify({ built, rev })) }
  }),
])

phase('Integrate')
const final = await agent(`${CTX}
YOU ARE THE SUPERVISOR doing the final round-2 integration. Results: ${JSON.stringify(results)}
0. Check that every footage/work/sN/out render is complete and newer than its source changes; re-render any that is stale.
1. cd ${ROOT}/tools && python3 assemble.py ; fix and re-run if anything is missing or broken.
2. Check every seam (hero loop frame 0 == hero still == T0 film frame 0; T0|S1; S1|S2; S2|S3; S3|S4; S4|S5; S5|S6) in both
   aspects: contact sheets and frame differences. Check the hero loop for pulse/flicker. Check every stop's expression.
3. Make sure the site matches the final timeline.js (text synced to the film, not busy, at most two hero font families,
   light and smooth scrolling); node --check, sim.js and smoke.js pass.
4. Update FILM-PLAN.md (Persian) for round 2.
5. Return a concise PERSIAN report: what changed, how to view (http://localhost:8765/site/, watch files), honest weaknesses.`,
  { label: 'Supervisor: integrate', phase: 'Integrate', model: M })

return { final, results }
