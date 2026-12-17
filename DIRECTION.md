# MOONSHID — Direction for S3–S6 and the site

Status: binding. Written 2026-12-16 by the supervisor. It governs S3, S4, S5, S6, the site and the typography.
FILM-PLAN.md still holds the background, S0–S2 and the original ideas. Where the two disagree, this file wins.
Seam contracts live in code in `tools/handoffs.py`. Never change them from a sequence file. If a contract has
to move, ask the supervisor.

Concept: **from sunset to the moon.** S0 is a golden wheat-field sunset. S1 is night and the voice. S2 is the
sea at grey day, ending in sun-gold. S3 is the sun and her roots (pomegranate, blue door, red carpet). S4 is
winter poetry and music (mandala, bare trees, fog). S5 is the stage (beams of light). S6 is the moon.
Through-lines: **red**, **the black hat**, **circles** (pomegranate, bowl, carpet medallion, mandala, hat brim,
stage light, moon).

---

## 0. Non-negotiables (repeat of the user's rules, plus what the footage forces)

0.1 **Only Moonshid is ever on screen.** Never Sina Rasouli, Shaayn or any man, and never any other band
member either. The BG drummer and the long-haired guitarist count too: we do not show any band member.
That means not a hand, a shoulder, a blurred figure or a guitar headstock someone else is holding. Check
EVERY frame of every source range at 4K, at the zoom you use, in both aspects. The 480p shot lists are wrong
in places (see 0.6).
0.2 Every transition is a visual idea built from something in the footage. Never fade to black, never a
repeated dim.
0.3 Zero glitches: no black crop edges on day scenes (use `clamp=True`), no pops, no sharpness jumps, no
burned text, no white-flash frames from the original edits (MM and BG cut on overexposed flash frames, so
trim them), no jitter. Slow motion through the optical-flow interpolation is fine. Keep a minimum of about
1.2 s on screen per shot.
0.4 9:16 (1080×1920) is mobile-first. 16:9 (1920×1080) must be just as composed. Write separate cam keys per
aspect, always.
0.5 Every STOP is a composed, beautiful resting frame with a documented text room (section 4). Motion is slow
around stops (±0.4 s), so the site can land there.
0.6 Corrections to FILM-PLAN.md found by checking the 4K files:
  - BG #22 (0:40.96–0:50.04) is NOT her: Shaayn with a guitar fills 41–44 s, and a long-haired guitarist
    follows. Do not use it. The "Tickets" stop moves to BG #98.
  - BG #35 (1:13.28–1:21.28) contains the bassist and Shaayn. Do not use it.
  - BG #10 is usable only from 27.36 to 28.90. The drummer follows.
  - BG #0: the figure walking through the beams (4.3–10.9) IS her (blue hat, denim). The title card
    "BOGZARAD / MOONSHID × SHAAYN" runs 0:00–~3.7, so start after 4.3.
  - MM #25 (the hat crown from above) is only ~0.15 s long. Dropped.
  - MM #17 (the blue bowl): another person's hand pours the water. Dropped.
  - FS is not pillarboxed 4:3. It is full 3840×2160 with a 22 px border and ~120 px rounded corners. Use
    `act = (3700, 2030, 65, 70)` (4-tuple, x0 = 70).
  - MM and BG are **25 fps**. GE, PD and FS are 24. `seq.Source` now reads each file's real frame rate.
    Source seconds are true seconds.
0.7 `tools/seq.py` gained two backward-compatible capabilities (S1/S2 render bit-identically; tested):
  - `act` may be `(w, h, y0, x0)`.
  - a cam key may be `(t, cx, cy, z, rot)`, with rot in degrees (the picture turns counter-clockwise). Every
    key of a clip must have the same length. With rotation the window's corners sweep a circle: keep the
    half-diagonal inside the picture (clamp does not know about rotation).
0.8 Ownership: sequence builder N owns `tools/sN.py` and `footage/work/sN/`. The site builder owns
`footage/assembled/web/` and is the only one who may edit `tools/assemble.py`. Nobody edits `s1.py`, `s2.py`
or `handoffs.py`. Only generic, backward-compatible additions go into `seq.py`, and you must say so in your
report.
0.9 Render discipline: there are 2 global render slots, and `seq.render` blocks until one is free. Before any
full render, check framing with single-frame stills: `seq.Source(...).at(t)` then `seq.window(...)`, written to
a jpg in your work folder, then LOOK. After a render, make `tools/checksheet.py` sheets that cover every
seam (at least every 3rd frame across each transition) and every stop, in both aspects, and LOOK at them.
Then run `handoffs.verify(prev_dir, next_dir)` for each seam you touch, once both sides exist.

---

## 1. Film map (approximate; each sequence is relative to its own 0)

| Seq | Source | Length | Stops (id ≈ t) | Site section |
|---|---|---|---|---|
| S1 | GE | 15.6 (done) | red 3.3 · amber 9.4 · plates 13.5 | The Voice (about) |
| S2 | PD | 17.4 (done) | shore 6.3 · profile 9.4 · arms 12.4 | Beyond the Seas (**no text**) |
| S3 | MM | ≈12.0 | door ≈6.6 · carpet ≈10.0 | Roots |
| S4 | FS | ≈12.5 | mandala ≈2.9 · forest ≈7.4 | Music |
| S5 | BG | ≈11.5 | walk ≈3.4 · rays ≈7.6 | Videos · Live |
| S6 | BG→GE/PD + generated moon | ≈11.0 | moon ≈2.2 · hat ≈5.6 · hands = final frame | Moon Circle · Support · Contact |

Each `sN.py` exports `SN` (the clip list), `STOPS = {name: t}` (assemble.py prefixes them `sN-name`) and
`TEXT_ROOM` (section 4.3). Lengths may move by ±1.5 s. Stop names are fixed.

---

## 2. Seam contracts (code: `tools/handoffs.py`)

Rule: the earlier sequence ENDS on the handoff. Its last ≥ 6 frames (`HOLD_OUT`) are exactly the handoff:
the top layer at alpha 1, no fx, nothing composited over it. The later sequence STARTS on it: its first ≥ 2
frames (`HOLD_IN`) are identical, and then it eases out (smoothstep, so the first move is gentle). Use
`H.clip(H.HANDOFF_xx, f0, f1)`. Each side builds its own transition into or out of the still.

| Seam | Name | State | Idea on the earlier side | Idea on the later side |
|---|---|---|---|---|
| S2→S3 | `HANDOFF_23` | flat gold (255,218,166) | (done) past the bow into the bright sky, gold | the gold *is* the sun: the pomegranate tree's flare develops out of it |
| S3→S4 | `HANDOFF_34` | MM #64 @104.40, pure sunlit carpet field above-left of her hat. 916 (.15,.32,z1.9) · 169 (.15,.20,z4.0) | glide off her face across the carpet and settle on the field | the carpet turns, and its medallions lock onto the FS mandala; pull back to her face inside the circle |
| S4→S5 | `HANDOFF_45` | flat fog (222,226,231) = the measured FS #55 fog bank | drift off her into the fog bank; exposure rises to the fog colour | the fog is the brightest beam of BG's stage haze; exposure falls and the beams and her silhouette walk out of it |
| S5→S6 | `HANDOFF_56` | BG #61 @120.84: the stage light condensed into a white disc. 916 (.897,.494,z2.8) · 169 (.897,.494,z4.0). Disc in output: 916 (542,962) r≈270, 169 (962,541) r≈217 | she points; the light flares toward her and condenses; the camera follows her finger into the disc | the disc cools, its halo collapses, it gains a surface: the moon |
| S6 end | `ENDING` | PD #116 @186.76 at night, zoomed OUT (916 z .62, 169 z .86) and floating in a generated night sky; `MOON_END` 916 (540,450) r150, 169 (854,175) r100 | — | final frame held ≥ 1.0 s; the site draws the Contact button over the moon |

Handoff previews checked by the supervisor: the carpet windows contain only carpet, the orb windows contain
only the disc and haze (her finger and the male guitarist at x < .06 are outside), and in the ending she sits
under the moon with both hands raised.

---

## 3. Sequences

### S3 — "Roots / the sun" (MM, 25 fps, act (3456,2160,0), clamp=True, ≈12.0 s)
Warm, sunlit, ochre and turquoise. Keep the red of the pomegranates and the carpet saturated, never pushed
orange.

| # | Shot (source s, MM) | Film ≈ | Camera / seam |
|---|---|---|---|
| A | #70 hand takes a pomegranate under a sun flare through leaves. Clean range **115.70–116.70** (115.63 is an inverted-blue flash frame and 115.29 a red flash; exclude them). Play at ~0.55× (≈1.8 s of source time over 2.6 s). | 0–2.6 | **Out of the gold**: the first 2 frames are `HANDOFF_23`. A starts on the sun (the bright flare, top-left of the picture) at gain ≈2.6, glow 1, tint (1.28,1.0,.68). Exposure, glow and warmth fall to normal by ~1.2 s (the mirror of S2's ending). The camera drifts from the flare onto her hand and the red fruit, then pushes in on the pomegranate (z ×2.5) with blur rising in the last 0.5 s. |
| B | #0 she holds a bowl of pomegranates in front of the blue door. **0.05–1.28** only (the MM title starts at 1.32; check every frame for faint text). Slow to ~0.5×. | 2.3–5.0 | **Red to red**: lands inside a pomegranate in the bowl (z≈3, blurred), then a continuous **pull-back** reveals her face and the door. |
| C | #61 wide symmetrical blue door, she stands in it, fruit at her feet. **94.40–97.30**. | 4.7–8.4 | **Continuous pull-back across the cut**: B ends at its widest. C starts at z≈3 matched on her and the door (same screen position and scale of the door frame), dissolves in, and keeps pulling back to the wide frame. **STOP `door` ≈6.6.** Then a **tilt down** to the red fruit at her feet (bottom ~y .90). |
| D | #64 top-down on the red carpet. **103.30–106.00** (102.85–103.2 is a flash). | 8.1–12.0 | **The world turns over** (standing → lying): out of the motion-blurred tilt on the red fruit, land on the carpet rotated −90° and settle to 0° (cam `rot`) with blur clearing. **STOP `carpet` ≈10.0** (her face, the hat, and the carpet field around her). Then glide up-left off her hat onto the sunlit field and settle **exactly** on `HANDOFF_34` (source 104.40 frozen; let the live clip run to ≈104.4 and cross to the frozen handoff inside the glide, so the freeze is invisible). Hold 6+ frames. |

Optional, only if it improves the rhythm: MM #54 (79.55–81.60), a black-hat close-up singing (clean;
mountains behind). Do not use any terrace shot with the band (#6, #9, #11, #14, #18, #20, #28, #34, #37 and
the like: men are in them). Do not use #86 after 139.3 (a hand enters).

Framing notes. #61 in 9:16: she and the door make a perfect vertical. Keep the door's top edge in frame at
the stop. In 16:9 use the full symmetrical wall (z≈1.0, clamp). #64 in 9:16: her body runs diagonally top-left
to bottom-right. Frame face and hat in the upper half, with the carpet field lower-left as the text room.

Pitfalls: MM cuts on white flash frames, so trim every range by 2 frames on each side of a cut. The 480p shot
times are off by up to ~0.1 s on the 4K file, so verify. On the rotation landing, the rotated window must stay
inside the carpet (no floor, no edges).

### S4 — "Poetry / music" (FS, 24 fps, act (3700,2030,65,70), clamp=True, ≈12.5 s)
Winter, cold blue-grey, her maroon coat and BLACK HAT. Keep the maroon rich. The mandala's reds are the
bridge from MM's carpet.

| # | Shot (FS s) | Film ≈ | Camera / seam |
|---|---|---|---|
| A | `HANDOFF_34` (MM carpet freeze) → #53 she sings in front of a painted mandala: concentric circular rings around her head, centre ≈(.50,.44), outer ring radius ≈.37 of the height. **135.20–138.90.** | 0–4.4 | **Pattern lock**: from the frozen carpet, rotate slowly (0→~25°) while pushing in. A luma matte driven by the carpet's own bright motifs lets the mandala's ornament band (the orange/red medallion ring left of her face, ≈x .15–.30) come through, matched in scale and in rotation. The rotation then unwinds to 0°, and the camera pulls back from the ring to reveal her face inside the circle: the mandala becomes a halo. **STOP `mandala` ≈2.9** (her face in the circle; ring text locks to the ring, see 4.4). |
| B | #21 close under the black hat, bare forest behind. **69.70–71.25.** | 3.9–6.3 | **Halo → hat brim, circle to circle**: centre her head on the same screen point, and match the mandala ring's radius to the hat brim. Dissolve while the ring and the brim overlap. |
| C | #13 low angle, she alone among tall bare trees against white sky. **39.85–43.50.** | 5.8–8.9 | **Rack focus**: B's soft forest background sharpens into C's forest (blur B up, C from blur to sharp, in sync). **STOP `forest` ≈7.4** (white sky above, dark branch lace, she small and centred). |
| D | #38 low angle: hat, coat and guitar neck against the pale sky. **98.08–99.95.** | 8.5–10.6 | **Sky to sky**: tilt up out of C into its white sky and come down in D's sky onto the hat and the guitar neck (the "music" image). |
| E | #55 she stands on a hillside, fog bank to the left. **142.95–145.80** (or #65 169.85–173.45, same place, wider). | 10.2–12.5 | **Maroon wipe**: D's coat fills the frame (push into the coat) and reveals E. Then the camera drifts LEFT off her into the fog (x≈.10, y≈.30). Exposure and a cool lift rise until the frame is flat `HANDOFF_45`. Hold 6+ frames. |

Also usable (all her alone): #4 11.8–13.4, #6 18.8–22.7, #8 25.3–29.8 (beach, wind, guitar), #12 38.4–39.7,
#14 43.6–47.4, #25 78.8–80.2, #42 106.95–110.35, #49 117.6–119.3, #56 145.9–149.4. **Never**: #9, #15, #16,
#18–20, #22–24, #26–30, #43 (after 1:51), #50–52, #54, #62–64, #66, #67, #69, #70 (Shaayn). Also never #31,
#33, #35, #40 (guitar hands, identity unverified), #63 or #67 (Shaayn in front of the same mandala). #0–#2
carry the red title.

Framing notes: FS is low-contrast and flat. A gentle contrast lift is allowed, but keep the same treatment
across the sequence. At the mandala stop, 9:16 keeps the full ring width if possible (z≈1.0–1.1 on her face).
In 16:9 the ring is centred and fills the height.

Pitfalls: the rounded corners at low zoom: the 4-tuple act already excludes them, so never use z < 1 and keep
clamp=True. #53 is a slowly moving camera, so stabilise the ring by tracking the camera to it.

### S5 — "The stage" (BG, 25 fps, act (3840,1644,258), clamp=True, ≈11.5 s)
Dark stage, cyan-white beams through haze, her blue hat and denim. **Every band member is out of frame, always.**

| # | Shot (BG s) | Film ≈ | Camera / seam |
|---|---|---|---|
| A | #0 she walks toward camera through crossing beams. **4.40–10.90.** Play ≈1.0×. | 0–4.4 | **Out of the fog**: the first 2 frames are `HANDOFF_45`. The picture enters overexposed (gain ≈2.4, glow 1, cool tint), centred on the brightest beam crossing behind her, so it matches the flat fog. Exposure falls over ~1.4 s: beams, then her silhouette, then her face. **STOP `walk` ≈3.4** (she stands in the X of the beams, centred, hat visible). |
| B | #1 close-up, blue hat, eyes closed, beams behind. **10.98–12.70.** | 4.0–6.4 | **Push-through**: as she walks into the lens in A, push in on her hat (z×3). The brim fills the frame and becomes B's brim at the same scale. Cross inside the motion blur. |
| C | #98 she alone, full figure, arms open in the cross of the beams. **169.98–172.14.** | 6.0–9.1 | **Beam wipe**: B's brightest beam sweeps across (a luma matte, seq `wipe`). C arrives through its own beams. **STOP `rays` ≈7.6.** |
| D | #61 she points at a stage light that flares, then condenses into a white disc. **120.68 → 120.84** played across ~1.6 s (≈0.1×: optical flow carries the flare collapsing into the disc; check every frame for warping). | 8.7–11.5 | **Into the light**: a hard cut hidden in the flare (C's beams bloom to near-white, D starts on its own flare frames). Then follow her pointing finger: the camera pans right and pushes from her (z≈1.2) to the disc, arriving **exactly** at `HANDOFF_56` (frozen 120.84). Hold 6+ frames. |

Also usable (her alone; check the edges): #9 26.70–27.34, #10 27.38–28.90, #12 31.06–31.94, #14 35.18–36.50,
#15 36.54–37.66, #30 65.54–66.86, #31 66.90–69.10, #36 81.30–83.66, #62 121.14–121.78 (her face with a huge
bloom; **right side blurred figures**: keep x < .78), #104–#106 180.9–182.9 (orb, but blurred band at
x > .72 and a guitar headstock at the left edge), #118 198.3–199.5.

Pitfalls: in #61 a male guitarist stands at x < .06 (his guitar to ≈.12 at y .45–.7). Keep the window's left
edge > .14 for the whole of D. The title card ends ≈3.7. BG is 25 fps. The disc moves ≈0.012 of the width per
frame, so the freeze must not jump: cross from the live clip to the frozen handoff only where the live disc is
within 1 px of the frozen one (at 120.84 itself).

### S6 — "The moon" (≈11.0 s; BG handoff, generated moon, GE #28, PD #116, PD #25)
Night. Silver-blue, with red kept alive in her cape and hat band. The moon is a generated layer (`fn`). No stock.

| # | Shot | Film ≈ | Camera / seam |
|---|---|---|---|
| A | `HANDOFF_56` (BG disc). | 0–3.0 | **The light becomes the moon**: over ~1.6 s the disc cools from cyan-white to warm silver (tint), its cyan halo collapses into a thin soft corona, and a procedural moon surface fades in, exactly registered to the disc (fractal-noise maria, a few soft craters, limb darkening; matte, NOT a photo). The surround darkens from stage cyan to night blue (`H.NIGHT` at the top, slightly lighter near the horizon). The camera pulls back so the moon shrinks to its stop size. Stars: PD #25 (41.90–42.40, clean=True) is the shells glinting on dark sand. Threshold and blur it, screen it at low alpha as a star field (her own footage), drifting slowly. **STOP `moon` ≈2.2**: the moon alone, 916 centre (540,820) r≈260, 169 centre (1260,480) r≈230. The ring text locks around it. |
| B | GE #28 B&W: she in the black hat, three-quarter view, against pale sky and power poles. **138.50–142.40** (136.5 is a white flash; check the opening frames). Day-for-night: gain ≈.45, cool tint, sky pulled toward NIGHT; she becomes a silhouette rim-lit by the moon. | 2.6–7.0 | **Tilt down from the moon**: the moon stays locked in screen space while the camera "tilts" down (A's sky slides up, and B enters from below with its sky matched in tone). Then the moon is anchored in B's sky above/beside her hat. GE active is a 2.39 scope frame: to give the moon headroom in 9:16 the window may extend ABOVE the picture (z < 1 or cy high). That area must be a generated night sky, feathered into the picture's top edge (deliberate night, no hard edge). **STOP `hat` ≈5.6.** |
| C | PD #116 from behind, both hands raised to the sea. **186.10–187.08** (clean=True), ending frozen on `ENDING` (186.76). Day-for-night, as in B. | 6.4–11.0 | **Hat to hat**: B's black hat silhouette and C's hat (from behind) are matched in screen position and size, and dissolve through each other. The moon, still screen-locked, glides to its final place above her hat, between her raised hands (Noore Mah homage). Settle on `ENDING`: the picture floats in the generated night (916 z .62, 169 z .86; every picture edge feathered ≥ 120 px into the sky and ground gradient). Hold the final frame ≥ `END_HOLD` (1.0 s). **STOP `hands` = the last frame.** `MOON_END` gives the exact moon position. |

Pitfalls: (1) PD #116 carries the burned subtitle "I must go far, far away." over her skirt. The supervisor's
still of 186.76 still shows it faintly after `clean=True` on a single frozen frame. Fix it in `s6.py` (for
example decode 186.10–187.08 for the persistence mask and apply the same patch to the frozen frame, or inpaint
the subtitle box locally). Do NOT change `seq.BURN` (S2 must not change). (2) Day-for-night must not crush
the red. Grade with a luminance curve and a blue lift, and keep the cape's saturation at ≥ 0.8. (3) The moon
must not be a flat white disc: give it texture and a soft edge with a 1–2 px glow. (4) No grain added (the
global grade adds it later).

---

## 4. Stops, copy and text rooms

4.1 Copy rules. English only. Only safe facts: Moonshid is an Iranian singer and composer. Song titles:
Ghame Eshgh, Poshte Daryaha, Mastat Mikonam, Fele Sharab, Bogzarad. Handles: Instagram @themoonshid, YouTube
@shinenshid. Lyric lines come only from her videos' burned English subtitles, attributed "— Poshte Daryaha".
The site builder must confirm each lyric's exact wording against the PD 4K subtitle band (make a crop sheet
of y .86–.92 every 1.5 s). Confirmed so far: "I must go far, far away." (186.1), "The earth listens to the
music of your feelings." (155.4), "My heart empty of longing for pearls" (41.9). Commerce stays a placeholder:
no dates, no prices, no payment fields, no email collection.

4.2 Copy per stop. Kickers are in Plex Mono, display lines in Bodoni Moda, poetic/lyric lines in Instrument
Serif Italic.

| Stop | Kicker | Main | Secondary / action |
|---|---|---|---|
| hero (S0) | FROM SUNSET TO THE MOON | MOONSHID (wordmark) | "Singer & composer." · button: **Listen — Poshte Daryaha** (youtube.com/watch?v=ycc59HBzZnA) · cue: "Scroll" |
| s1-red | 01 — THE VOICE | "Moonshid is an Iranian singer and composer." | — |
| s1-amber | — | *"A voice like a lamp left on all night."* | — |
| s1-plates | GHAME ESHGH | ring text on the central saucer's rim: "GHAME ESHGH · THE SORROW OF LOVE · " | link: Watch Ghame Eshgh (1xfG2GRXIGg) |
| s2-shore / profile / arms | — | (no text, by the user's decision) | — |
| s3-door | 02 — ROOTS | "Every song begins at a door." | From *Mastat Mikonam* · Watch (NZCmnA4lMxM) |
| s3-carpet | — | *"Woven in old patterns, sung in a voice of now."* | — |
| s4-mandala | 03 — MUSIC | ring text on the mandala: "GHAME ESHGH · POSHTE DARYAHA · MASTAT MIKONAM · FELE SHARAB · BOGZARAD · " | *"The earth listens to the music of your feelings."* — Poshte Daryaha · Now showing: Fele Sharab · Watch (32D7BfLB2R4) |
| s4-forest | LISTEN | *"And the wind carries the cries of mythical birds."* — Poshte Daryaha (verify wording) | "Streaming links coming soon." · YouTube @shinenshid |
| s5-walk | 04 — VIDEOS | "Five songs, five worlds." | five tiles: Ghame Eshgh · Poshte Daryaha · Mastat Mikonam · Fele Sharab · Bogzarad (each opens its YouTube video) |
| s5-rays | 05 — LIVE | "No dates announced yet." | "Join the Moon Circle to hear first." (scrolls to s6-moon) |
| s6-moon | 06 — THE MOON CIRCLE | ring text around the moon: "THE MOON CIRCLE · THE MOON CIRCLE · " | "A circle of listeners, close to the music. Not open yet." · button (disabled): **Opening soon** |
| s6-hat | SUPPORT | "If these songs found you, pass them on." | "Direct support is coming soon." |
| s6-hands (final) | CONTACT | *"Beyond the seas, there is a city."* — Poshte Daryaha (verify wording) | The moon is the button: "Write to the moon" → Instagram @themoonshid (instagram.com/themoonshid), YouTube @shinenshid (youtube.com/@shinenshid), "Booking and press details coming soon." |

4.3 Text rooms (output px, x, y, w, h; ±40 px. The sequence builders measure the real frame, refine the box,
and export it as `TEXT_ROOM = {stop: {"916": (x,y,w,h), "169": (...)}}` in `sN.py`). For S1, the supervisor
gives them here.

| Stop | 9:16 room | 16:9 room | Type colour |
|---|---|---|---|
| s1-red | (60,1420,700,420): dark hair, lower left | (1060,300,780,480): the black right half | warm white, red kicker |
| s1-amber | (560,1300,460,520): her dark profile, lower right | (1240,280,620,520): dark right third | warm white |
| s1-plates | ring centred on the saucer (420,1190) r≈375 | ring on the saucer (445,635) r≈210; kicker in the dark right third | ivory |
| s3-door | (90,120,900,420): ochre wall above the door | (120,360,600,420): ochre wall left of the door | deep oxblood (#4a0f0d) on ochre |
| s3-carpet | (60,1350,560,500): carpet field, lower left | (80,300,520,600): carpet left third | ivory on red |
| s4-mandala | ring concentric with the mandala, plus (90,1500,900,340) below her chin | ring, plus (1300,780,560,220) | ivory |
| s4-forest | (80,100,920,420): white sky | (80,80,700,300): white sky upper left | near-black ink (#14110f) |
| s5-walk | (80,1450,920,420): dark floor | (80,360,560,520): darker haze left | white; tiles as a row (16:9) or a 2-col stack (9:16) in the room |
| s5-rays | (80,100,920,380): dark top | (80,640,620,360): lower left | white |
| s6-moon | ring around the moon (540,820) r 260→ring r≈330; body (90,1260,900,420) | ring around (1260,480) r 230→ring r≈295; body (120,300,640,480) | moon-silver (#e9e6dc) |
| s6-hat | (80,120,920,440): night sky | (120,160,620,400): sky left | moon-silver |
| s6-hands | moon button (540,450,150); text (80,1660,920,230) | moon button (854,175,100); text (80,640,520,380) left and (1400,640,440,380) right | moon-silver; links underline in red (#b3261e) |

4.4 Text tracks (so type can ride the film). Each sequence builder also exports
`TRACKS = {stop: {aspect: [(film_t, x, y, s, blur, rot), ...]}}` sampled every frame from 1.2 s before to
1.2 s after each stop. x, y is the output position of a source anchor point (choose one inside the text room,
on the scenery), computed with `handoffs.screen_xy(act, aspect, cam_at_t, sx, sy)`. s is the zoom relative
to the stop's zoom, blur is the clip's `blur` fx at t, and rot is the cam rot. The site builder extends
`assemble.py` to write TEXT_ROOM and TRACKS into `timeline.js`.

---

## 5. Typography

5.1 Three open-licence families (SIL OFL, self-hosted woff2, subset to Latin):
  - **Bodoni Moda** (variable: opsz 6–96, wght 400–900, + italic). Used for the wordmark, section display
    lines and ring text. It is a high-contrast Didone: its hairlines behave like light catching an edge, and
    it is fashion-editorial rather than "web serif". Wordmark: opsz 96, wght 420, uppercase, tracking +0.22em.
    The opsz and wght axes are animated (see 5.3).
  - **Instrument Serif** (regular + italic). Used for lyric and poetic lines: condensed, intimate, almost
    handwritten in its italic. Always italic, large, leading 1.02, sentence case.
  - **IBM Plex Mono** (400/500). Used for kickers, numbers, labels, links, credits and UI. It is the "liner
    notes" voice: 11–13 px (9:16) and 12–14 px (16:9), uppercase, tracking +0.14em, and kickers numbered
    "01 —".
5.2 Scale. In 9:16 the display is 44–56 px and lyric lines 34–42 px, with a left-aligned measure of ≤ 18
words. In 16:9 the display is 64–88 px and lyric lines 48–60 px, with a measure of ≤ 12 words per line.
The wordmark is 15vw in 9:16 and 9vw in 16:9. Type colour comes from the frame (4.3), never pure #fff:
warm white #f4efe6, ivory #efe6d2, moon-silver #e9e6dc, ink #14110f, red #b3261e. No drop shadows. Where
contrast is weak, use a 0.35-opacity radial vignette under the text room, never a box.
5.3 Choreography (each seam type has a type behaviour; enter and exit both tied to scroll, and reversible):
  - **Exposure burns** (S1→S2 white, S2→S3 gold, S4→S5 fog, the S3 opening from gold): letters lerp to the
    handoff colour, gain an 8–14 px blur and lose tracking as the picture burns. On entry they "develop" out
    of the colour in reverse.
  - **Luma reveal** (S5 `walk` through the beams, S4 pattern lock): a WebGL text layer samples the current
    video frame and reveals glyph pixels where the picture is brightest first, using the same formula as
    `seq` wipe: m = clamp((p·(1+soft) − (1−L))/soft). The beams carry the words in.
  - **Rack focus** (S1 red→road, S4 B→C): text blur follows the exported `blur` track. The Bodoni wght
    animates 420→560 as it sharpens, so the letters gain weight as focus returns.
  - **Ride the camera** (S3 door pull-back, S3 carpet rotation, S6 tilt): text follows TRACKS x/y/s/rot,
    attached to the scenery like a painted sign. The S3 carpet line rotates in with the world-turning landing.
  - **Whip** (S1 red): a horizontal-only SVG blur (feGaussianBlur stdDeviation="N 0") and an x-offset
    matching the whip.
  - **Circle-locked** (s1-plates saucer, s4-mandala ring, s6-moon ring): Bodoni caps on an SVG `textPath`
    concentric with the circle in the frame (centre and radius from TRACKS / 4.3). During the S4 pattern
    lock, the ring text rotates with the rot track and stops when the rotation stops. Around the moon the
    ring turns ≤ 6°/s with scroll, and its opacity breathes 0.85–1.
  - **Moon button** (final): an invisible circular hit area exactly over MOON_END. On hover/tap the generated
    corona brightens (a CSS radial gradient over the video, same centre), and "Write to the moon" appears on
    a ring around it.
5.4 Stops are anchors (FILM-PLAN site note 3): each gesture moves to the next anchor, and the film plays
between them. Text appears only within ±0.6 s of film time around its stop and is fully gone before the next
seam starts. S2 shows no text at all.
5.5 Mobile-first: all type positions are computed from the 1080×1920 room boxes scaled to the viewport
(object-fit: cover maths, the same for video and text), so text never drifts off the scenery on odd
viewports. Respect safe-area insets. Prefer `prefers-reduced-motion`: keep the anchors, and replace the
tracked motion with a short fade.

---

## 6. Site builder notes

6.1 Keep the existing behaviours: an all-intra film per aspect fully loaded in memory, the hero loop zoomed
by CSS for T0, and anchors. Add the sections in the order of section 1 as the sequences arrive
(`assemble.py` auto-discovers sN.py with STOPS plus rendered outputs; the sequences must be contiguous).
6.2 Video tiles and links open YouTube in a new tab. No embeds autoplay. No tracking scripts.
6.3 Commerce placeholders (Moon Circle, Support, Live) are honest and non-functional: disabled buttons
labelled "Opening soon" / "Coming soon". No forms.
6.4 Accessibility: every film-stop text exists in the DOM (not only in WebGL) for screen readers. The
WebGL layer is decorative, and the DOM copy is visually hidden whenever WebGL renders it.

## 7. USER FEEDBACK after viewing the site (2026-12-16 23:50) — BINDING, overrides §5–§6 where they conflict

1. **Hero glitch.** The user sees a glitch in the hero. Find it and fix it: the loop (seam at its wrap, decode stall,
   first frame), the hero still→loop swap, the T0 CSS zoom into the film (any jump in scale/position, any flash of black,
   sub-pixel shimmer, z-fighting of layers), font swap (FOUT) or a layout jump of the name, and the loader→hero reveal.
   Scrutinise each frame of that path in both aspects. Zero glitches.
2. **Typography is not exciting enough. Push it MUCH further.** The reference is special *graffiti* lettering and
   kinetic type that **hits on the beat** of specific songs: expressive, hand-made, rhythmic, a little dangerous.
   Not polite editorial serif captions. Every stop gets a typographic *event*:
   - expressive letterforms (consider a graffiti/brush/hand-drawn display face with an open licence, or custom SVG
     lettering paths drawn with stroke-dashoffset like a spray/brush tag, layered with the existing serif for contrast);
   - **rhythm**: entries are staccato, timed in beats (e.g. the words land one per beat, scale-punch, skew, overshoot,
     jitter-free stops); tie them to the scroll progress so they are reversible, but make them FEEL like beats;
   - **special lighting and effects on the type**: neon-like glow that flickers on, light sweeps / specular streaks
     across letters, the film's own light colouring the type (red neon in S1, sea-grey and gold in S2/S3, stage
     beams in S5, cold moonlight in S6), light leaks, chromatic fringe, grain, mix-blend-mode with the film
     (screen/difference) so text and picture become one image; letters revealed by the same luma wipes/light
     blooms as the film seams;
   - be bolder in scale and placement (huge words cropped by the frame edge, words riding the camera move,
     words locked to circles/moon).
   Keep it 60 fps (transform/opacity/filter on small layers, canvas/WebGL allowed if needed), mobile-first, and
   respect prefers-reduced-motion.
3. The director's own lighting/effects ideas should be made *bolder* in general — the user wants it more spectacular.

## 8. USER FEEDBACK after watching the full film (2026-12-17 00:35) — BINDING

1. **The last 2-3 sequences (S4, S5, S6) are the benchmark.** The user loves their graphics and craft: the pattern lock
   through the carpet's own motifs, the halo→hat-brim circle match, the crash-push through red lips, the beam luma
   wipes, the stage light condensing into a disc, the generated night world (stars made of her own shells, the
   procedural moon) with the footage composited INTO it. "Do that from the very beginning." S1, S2 and S3 must be
   rebuilt to that same level of invention and compositing (generated layers, registered/tracked match cuts, light
   that carries across seams, world-building), keeping their source material and handoffs (S1 starts from black after
   T0; S1→S2 white sky; S2→S3 gold; HANDOFF_34 into S4 unless improved in step with S4).
2. **Every scroll STOP must show her at her most charismatic.** At each resting frame her face/expression must be
   attractive, alive and right: no half-closed eyes, mid-blink, mid-syllable distorted mouth, awkward angle or
   motion smear. Choose the exact source frame for each stop by inspecting candidate frames at full 4K (eyes open
   or deliberately closed in a beautiful way, strong gaze, good profile line, good light on the face). If the
   footage only gives a weak moment, freeze or slow (flow) on the best frame and let the stop rest there. This
   applies to ALL stops, S1–S6.

## 9. USER FEEDBACK (2026-12-17 00:50) — BINDING

1. **Rebuild the HERO (S0 + T0) at the S4–S6 level too** — not just glitch-fixing: make it spectacular and in the same
   language (light, compositing, generated layers, a real idea), while keeping what works: her silhouette walking into the
   sunset field, the living loop that hands off to scroll without any restart, T0 falling into S1.
   Known hero facts (fixed 2026-12-17 00:45, keep them true): the source camera pulls back ~5 % over the loop span, so a
   forward/back loop made the whole frame breathe; and the coat-text cleanup (tools/s0_clean.py) made a dark tree clump right
   of her shoulder pop on/off between frames. Current loop = CINEMAGRAPH: frame 0 frozen everywhere, only her hat+head
   silhouette from the moving footage through a feathered mask (tools/s0_render.py). Any new hero must have ZERO pulsing,
   popping or breathing: measure frame-to-frame differences outside the intended motion.
2. **Site rail arrows** (added by the main agent, keep them): minimal hairline chevrons above and below the stop ticks in
   `.rail` (`.arr.up` / `.arr.down`), one click = one anchor shift via `go(±1)`.
3. **Typography must stay READABLE against the film (user, 00:55):** besides being exciting, every piece of text needs real
   contrast with the picture behind it at every frame of its life (light text on bright sky/fog/gold fails; dark on dark
   fails). Measure it: sample the film frames under each text box (both aspects) and guarantee WCAG-like contrast (≥4.5:1
   for small text, ≥3:1 for display) using the art itself where possible - placement in the image's darker/lighter areas,
   local soft shadows/vignettes/light halos, blend modes, outline or glow - never a flat ugly box.
4. **Clickable things must LOOK clickable:** links/buttons (CTAs, the moon button, rail ticks and arrows, music/video links,
   membership/support/contact) need clear affordance: underline or arrow glyph, hover/focus/active states, cursor, adequate
   hit area (≥44px on touch), visible focus ring. Distinguish them from decorative text.
5. **EVERY resting frame carries text, placed with real invention (user, 01:00).** No stop is "without a point": every
   stop (all 15, plus the hero and the final frame) gets a piece of writing placed in a super-creative spot in the image
   (riding a horizon, wrapped on a hat brim, written into the foam, glowing in a beam, curled around the moon...). This
   OVERRIDES the earlier "S2 stops stay without text": S2's three stops now get text too (lyric lines from her own songs'
   English subtitles are ideal there: "Beyond the seas, there is a city." / "I must go far, far away." / "And the wind
   carries the cries of mythical birds."). Copy stays honest (no invented facts).
6. **Text also lives IN the transitions:** between stops, short graffiti-like words/tags/marks can fly through, get
   sprayed on, smear with the whip pans, ride the luma wipes, burn out in the light blooms, and leave as the next shot
   arrives - scroll-driven and reversible, never cluttering a stop, always readable for the instant they are meant to be.

---

## 10. ROUND 2 PLAN (supervisor, 2026-12-17 01:15) — BINDING; overrides §1–§6 where they conflict (§7–§9 stand)

### 10.0 Round-1 diagnosis (measured on the renders and watch_916 sheets)
1. Hero: the remaining "pulse" is the cinemagraph head itself. It plays forward-back on a cosine (a nod = a breath), and the
   head changes SCALE ~5 % with the source camera's pull-back. Any back-and-forth motion reads as breathing. The 9:16 hero is
   ~70 % flat black coat and nothing else.
2. S1: s1-red rests on a mid-syllable open mouth; s1-amber rests on a dark, blurred face; s1-plates has no her. The headlight
   dive goes through a near-flat amber full frame. Seams are blur/dissolve, not compositing.
3. S2: the B>C foam wipe ghosts her hat/silhouette in the SKY (≈ S2 3.5–4.5 s). Otherwise dissolves + blur.
4. S3: mean luma falls 80 → 26 over the last 2.5 s (the glide ends on a dark carpet). s3-door: her hat sits inside the 9:16
   text room, and she is mid-syllable at the stop.
5. S4–S6: the benchmark. Only the stop audit (10.4) and S4's re-render for HANDOFF_34 v2 (10.6).

### 10.1 Rules for every builder (with §0)
1. **Seam grammar of the benchmark.** Every seam uses ≥ 2 of: (a) REGISTRATION: a measured/tracked shape lands on a shape
   (circle on circle, red on red, line on line), camera solved per frame; (b) a GENERATED layer drawn per frame that lives in
   the world (sun, sky, bokeh, light, particles); (c) a MATTE from the picture's own luma/colour (highlights, foam, beams);
   (d) LIGHT CARRIED across the seam (the same light source exists on both sides). A dissolve-with-blur alone is not a seam.
   Use `fn` layers (s4.py FSLayer / s6.py style) for this work; seq.py gets only generic, backward-compatible additions.
2. Flat colour frames only at colour handoffs, ≤ HOLD_OUT + 2 frames. Never two sharp faces at once; never a ghost of her.
3. Brightness continuity: print mean luma every 0.25 s; no fall > 35 % that comes back within 1.5 s (a "dim").
4. Stops follow 10.4. Exports per sequence: STOPS, TEXT_ROOM, TRACKS (every frame ±1.2 s), RINGS (if a circle carries
   text), and the new LIGHT and SEAM_MARKS (10.5.6). S2 now exports them too (§9.5).
5. Checks before rendering: stills via seq.Source/window or your fn at the exact frames; numbers first (luma, diff, edges,
   contrast, face metrics). After rendering: one sheet per seam (every 3rd frame), one per stop set, both aspects;
   `handoffs.verify(prev, next)` < 0.5 for every seam you touch. ≤ 3 renders per builder, ≤ 2 per fixer.
6. Ownership: hero → tools/s0_render.py, s0_clean.py, footage/work/s0/ · s1 → tools/s1.py, footage/work/s1/ · s2 → tools/s2.py,
   footage/work/s2/ · s3 → tools/s3.py, footage/work/s3/ · stops456 → tools/s4.py, s5.py, s6.py, footage/work/s4–s6/ ·
   site → site/, tools/assemble.py, footage/assembled/, new tools/contrast.py · supervisor → tools/handoffs.py, DIRECTION.md.

### 10.2 HERO (S0 + T0): "ECLIPSE AT SUNSET — the first circle"
1. Base: GE #1 at A = 10.6 (cleaned by s0_clean.py), same windows. HER FIGURE IS COMPLETELY STILL (frame 0), head included:
   no ping-pong, no head motion (10.0.1). Life comes only from one-directional, exactly periodic generated motion.
2. Generated world, composited INTO the picture (sky matte = soft luminance/difference key of the flat peach sky; her
   silhouette, the tree line and the field are the foreground):
   - SKY: a deep sunset gradient (gold at the tree line → rose → violet-indigo at the top), with thin procedural cloud
     streaks drifting slowly one way (noise on a torus so it loops exactly).
   - SUN: a generated low sun behind her head, its centre on her head axis just under the brim, radius ≈ 0.42 × brim width:
     the brim cuts its top, her head and neck cut its centre, the tree line takes its bottom → an eclipse-halo, the film's
     first circle (it returns as the stage disc and the moon). Corona + soft bloom; a 2–4 px gold rim light along her
     silhouette edges that face the sun (from the matte gradient), strongest on the brim.
   - RAYS: crepuscular rays from the sun through the gaps of the tree line and around her (radial blur of the sky matte),
     static or turning by exactly one ray period per loop.
   - FIELD: backlit wheat with travelling wind waves (a periodic travelling sheen/displacement ≤ 2 px), glints.
   - MOTES: sparse pollen/dust drifting up through the rays (wrapping paths, constant brightness, no twinkle).
3. Optional (only if it is clean at 4K): 9:16 at z < 1 with generated sky above, completing the cut hat crown as a pure black
   silhouette fitted to the brim (GE #6/#7 hat shapes as reference). Otherwise keep the current windows.
4. Loop: 6.0 s (144 frames), phone 1080×1920, desktop 2560×1440, ProRes in footage/work/s0/out/loop_*.mov; frame 0 ==
   hero_*.png == film frame 0. ZERO-PULSE PROOF (print the numbers): her silhouette mask diff vs frame 0 = 0.0 every frame;
   global mean luma std over the loop < 0.15 levels; 8×8 tile means: std < 0.6 levels outside the mote/wind/cloud areas;
   wrap step |f[n-1] − f[0]| ≤ 1.2 × median consecutive step.
5. Typography room: the coat (dark) carries the site's red-neon wordmark (both aspects); in 16:9 the dark tree line + coat
   band (y .30–.55) too. Do not paint type into the hero images; leave the coat dark (luma ≤ 20 under the wordmark box).
6. T0 (2.5 s): the site zooms the loop by CSS (core.js heroCam) with H.HERO_T0; film_*.mov renders the same maths for the
   watch film. The push goes into the coat (or into the eclipsed hat: then update H.HERO_T0's target/zmax and tell the
   supervisor), the sun's corona sweeps past, the frame falls into black, and the last ≥ 6 frames of film_*.mov are
   H.HANDOFF_01 rendered by seq (black + the red neon bar at STREAK_01): `handoffs.verify(s0/out, s1/out)` < 0.5.
7. Export footage/work/s0/out/hero_meta.json: per aspect, output px: sun (cx, cy, r), brim rim point, the wordmark dark box
   (x, y, w, h) and its 90th-pct luma, the loop length.

### 10.3 S1, S2, S3 rebuilt (times are film seconds of the sequence, ±1.0)
**S1 — "Night / the voice" (GE, ≈ 15.6 s). The light of the night carried from shape to shape.**
1. IN (0–1.9) "the neon lights her": HANDOFF_01 held 2 frames (the bar = the last stroke of the hero's neon name). The bar
   (GE #16 live from 78.875, ~1×) is the only light. A generated vertical band of the bar's red light (soft, ~.35 W wide)
   slides from the bar across the frame; it is both a light and a matte: where it passes, B is revealed through B's own lit
   pixels and tinted by it (as if the neon lit her). No whip-pan. Export LIGHTBAND (band x per frame) in LIGHT.
2. B (≈1.3–5.4) red face. Candidates: GE #9 46.0–51.5, #23 110.5–113.4, #12 61.7–65.4. STOP red ≈3.3 (10.4).
3. B>C "catchlights become the city": B's speculars (eye catchlight, lip shine; top ~0.3 % luma) become generated bokeh
   discs (soft edge, slight onion ring, source colour) that grow as B defocuses, then travel (≈0.6 s) to the positions and
   radii of C's own brightest bokeh (measured on C, matched by order); C develops under them through its highlights.
4. C (≈4.6–8.2) night road with her face: #21 103.5–110.1 (red lips, road lights) preferred; #17 86.4–88.4, #14 71.2–74.3.
5. C>D "into the headlight": dive into one tracked headlight; a generated flare (halo + horizontal amber streak) never
   flattens the frame (≥ 30 % of the frame keeps structure at every frame); D's highlights come through first, and the
   flare's streak lands on D's warm rim light along her profile (registered to her eye line).
6. D (≈7.7–10.9) amber profile #19 94.1–97.2. STOP amber ≈9.3.
7. D>E "lamps become plates": D's highlights → generated discs → each travels to a plate of E (HoughCircles on E) and takes
   its radius; the porcelain sharpens under them.
8. E (≈10.4–14.0) plates WITH her face: #37 173.0–175.7, #32 162.4–165.2, #34 168.3–169.6. STOP plates ≈12.8: her face +
   the central saucer (RINGS for the ring text).
9. OUT (≈13.6–15.6) "the plate becomes the sky": push into the palest saucer's glaze (registered circle growing past the
   frame); exposure/glow rise and tint to white; last 6 frames = HANDOFF_12. (GE #41's reversed flash is retired.)

**S2 — "The sea" (PD, clean=True, ≈ 17.4 s). One sun behind the clouds builds the world and becomes S3's gold.**
1. WORLD: a generated sun (soft disc, wide glow, crepuscular rays where the clouds are thinnest, keyed on the sky's own
   luma) with ONE continuous screen track across all sky shots; over the sea its light is a generated glitter path anchored
   in each shot's source space and lit by the real wave crests (S6's technique). It grows through F and becomes the gold.
2. A #102 164.62–165.40: clouds and the sun glow develop out of HANDOFF_12; track the single bird.
3. A>B bird to bird: the tilt continues; one bird of #100 (160.10–161.80) is registered to A's bird at the cross.
4. B>C "the wave breaks over the frame": matte = B's whitecap foam (high luma, low saturation, SEA REGION ONLY), advected
   along the wave travel; C #90 (136.58–137.86) arrives through the foam; her figure is held out until the wipe ≥ .85. Proof:
   no frame where any part of her is between alpha .1 and .9 over the sky.
5. C STOP shore ≈6.3 · C>D red to red (cape → hat band, D's camera solved on the tracked band) · D #94 146.00–147.42 STOP
   profile ≈9.4 · D>E the grey post wipe, the glitter path sliding with it · E #116 186.10–187.08 STOP arms ≈12.4 ·
   E>F focus pull · F #120 193.10–195.18 past the bow: the sun breaks out of the clouds (disc, rays), the camera pushes into
   it, last 6 frames = HANDOFF_23 (gold).
6. TEXT (overrides §4: S2 stops now carry text, §9.5): TEXT_ROOM/TRACKS for all three stops. Rooms must be readable
   (measure luma): shore → along the surf line / the foam band; profile → riding the horizon line behind her profile, on
   the side she looks toward; arms → the sky arc between her raised hands and above the horizon.

**S3 — "Roots / the sun" (MM, ≈ 12.0 s).**
1. IN gold → sun: the gold contracts into a generated sun disc (S2's sun, warmer) sitting on #70's tracked real flare
   (116.08–116.64), which takes over; fruit tracked.
2. A>B red to red: B's pomegranate (#0 0.08–1.24) registered to A's fruit (centre + radius from a red segmentation) at the
   cross, inside the red; never two hands sharp at once.
3. B>C "the door turns first": keep the idea, prove no double face.
4. C #61 94.44–97.20 STOP door ≈6.6. **Text-room fix:** 9:16 at z 1.0 cannot gain headroom, so frame her in the LEFT-centre
   third and use the SUNLIT OCHRE WALL right of the door (source x ≈ .60–.75, y ≈ .05–.45; luma ~200) as the room,
   ≈ (600, 140, 440, 800) output px — measure and export. 16:9: the same sunlit right wall (source x .60–.85, y .00–.45),
   not the shaded left wall. The text is a graffiti tag sprayed on that wall in oxblood (§10.5), riding TRACKS. The real
   graffiti at (.70–.75, .10–.14) stays OUT of every window (or is the room's anchor only if fully covered — prefer out).
5. C>D the world turns over (keep). D #64 103.32–104.40 STOP carpet ≈9.9.
6. OUT "the sunlight comes onto the carpet": during the glide a generated soft warm window-light patch (moving with the carpet
   in source space) slides over the field and grows to cover the window, so by the hold the frame is exactly HANDOFF_34 v2
   (gain 1.7, tint 1.06/1.0/.92: mean luma ≈ 46 instead of 26). Last 6 frames = H.clip(HANDOFF_34). No dim after the stop.

### 10.4 STOPS — content and charisma (all 15; §8.2)
Criteria at the resting frame (and ±0.25 s): C1 eyes open with a catchlight, or closed deliberately (lids still: < 15 %
change over ±2 frames, so never a blink); C2 mouth closed or softly parted (lip gap ≤ 15 % of mouth width), never a
syllable shape; C3 face ≤ 45° from frontal or a clean profile line; hat brim not hiding the eyes; C4 key light or a clear
rim on the face, the face the sharpest thing in frame (face-box Laplacian variance ≥ 70 % of the range's best); C5 the
resting frames are REAL source frames (no flow frames within ±6 frames; flow-slow only on the approach), screen motion
≤ 1 px/frame within ±0.4 s; C6 face in the half opposite the text room, never cut by the frame edge.
Method: score every frame of the candidate range in code (face sharpness, eye/mouth openness proxies), shortlist ≤ 6,
ONE sheet of 320×320 face crops, Read it, choose; report the source time. Freeze or slow on it if the range is weak.

| Stop | Her at the stop (source) | Text (honest copy, §4.1) | Owner |
|---|---|---|---|
| s1-red | red face, GE #9/#23/#12 best frame | 01 — THE VOICE · "Moonshid is an Iranian singer and composer." | s1 |
| s1-amber | amber profile GE #19, eye open | *"A voice like a lamp left on all night."* | s1 |
| s1-plates | her face among the plates GE #37/#32/#34 | ring on the saucer: GHAME ESHGH · THE SORROW OF LOVE · link Watch Ghame Eshgh | s1 |
| s2-shore | PD #90 full figure, cape + hat readable (9:16 face ≥ 60 px) | *"My heart empty of longing for pearls"* — Poshte Daryaha | s2 |
| s2-profile | PD #94 profile, eye open to the horizon | *"And the wind carries the cries of mythical birds."* — Poshte Daryaha (verify) | s2 |
| s2-arms | PD #116 arms at their highest, hands open (≈186.1) | *"I must go far, far away."* — Poshte Daryaha | s2 |
| s3-door | MM #61 closed mouth, gaze, hat clear | 02 — ROOTS · graffiti "Every song begins at a door." · Watch Mastat Mikonam | s3 |
| s3-carpet | MM #64 serene face, eyes per C1 | *"Woven in old patterns, sung in a voice of now."* | s3 |
| s4-mandala | FS #53 face in the pale disc | 03 — MUSIC · ring of the five titles · *"The earth listens to the music of your feelings."* · Watch Fele Sharab | stops456 |
| s4-forest | FS #13 she among the trees; 9:16 consider a closer frame if her face is unreadable | LISTEN (huge) · "Streaming links coming soon." · YouTube @shinenshid (the wind/birds lyric moved to s2-profile) | stops456 |
| s5-walk | BG #0 in the X of the beams, face lit, not mid-step smear | 04 — VIDEOS · "Five songs, five worlds." · five tiles | stops456 |
| s5-rays | BG #98 arms at their widest | 05 — LIVE · "No dates announced yet." · Join the Moon Circle ↓ | stops456 |
| s6-moon | the moon. The one figure-less stop by design unless her hat silhouette can enter the lower frame without hurting the ring/body rooms (stops456 tests once; supervisor decides) | 06 — THE MOON CIRCLE · ring · body · Opening soon (disabled) | stops456 |
| s6-hat | GE #28 3/4 hat silhouette, clean profile line, rim-lit | SUPPORT · "If these songs found you, pass them on." | stops456 |
| s6-hands | H.ENDING (fixed contract; audit only) | CONTACT · *"Beyond the seas, there is a city."* (verify) · moon button + links | stops456 / site |
| hero | 10.2 | FROM SUNSET TO THE MOON · MOONSHID neon tag · Singer & composer. · Listen — Poshte Daryaha · Scroll | hero / site |

stops456 changes only frames within ±0.6 s of its stops (source frame, freeze/slow, camera) and must keep every seam and
the user-approved moves intact; then re-renders S4 (needed anyway for HANDOFF_34 v2) and S5/S6 only if a stop changed.

### 10.5 TYPOGRAPHY v2 (§7.2, §9.3–9.6; owner: site)
1. Families (SIL OFL, self-hosted woff2, Latin subset): **Sedgwick Ave Display** (graffiti handstyle: tags, shouts, huge
   cropped words; github.com/google/fonts ofl/sedgwickavedisplay); **custom SVG lettering** for the wordmark MOONSHID
   (single-stroke tag paths, hand-drawn, ≤ 10 KB, no FOUT possible); **Bodoni Moda** (the elegant counterpoint: sentences,
   ring text); **Instrument Serif Italic** (lyrics); **IBM Plex Mono 500** (kickers, links, UI). Drop unused cuts.
2. Light kit (shared): NEON (a near-white core stroke + 2–3 blurred copies in the hue, screen blend, light spill on the film
   under it; ignition = 2–3 flicker steps on the beat, then steady: never idle flicker or pulsing), SPRAY (stroke-dash
   reveal + overspray speckle from an SVG turbulence mask, optional drips), SPECULAR SWEEP (a moving gradient highlight
   synced to the film's LIGHT track), LUMA REVEAL (existing WebGL), CHROMATIC FRINGE (±1–2 px, only while moving), FILM
   COLOUR (type tinted from LIGHT).
3. Beat: word entries are quantised steps of the scroll (8 steps across the ±0.6 s window = 0.15 s); each step lands in
   ~90 ms with 6–10 % overshoot (scale punch, 4–8° skew), jitter-free; the site's travel runs its last 0.6 s at constant
   speed so the steps fall at a regular ~100–120 bpm. Reversible.
4. Events per stop (placement from TEXT_ROOM/TRACKS/RINGS; colour from the frame):
   hero: the red-neon tag MOONSHID written stroke by stroke on her coat at load (NEON_RED, spill on the coat); kicker Plex;
     CTA with arrow. T0: the tag is the nearer plane; its letters burn out except one vertical stroke that becomes the S1
     bar (H.STREAK_01 geometry, last 0.25 s of T0; cross to the film's bar over the last 2 frames).
   s1-red: "THE VOICE" huge neon tag cropped by the frame edge, revealed by S1's LIGHTBAND; the sentence in Bodoni, a word per beat.
   s1-amber: the lyric in Instrument Serif lit by a specular sweep in the amber light.
   s1-plates: ring text locked on the saucer + "GHAME ESHGH" tag; link with arrow.
   s2-shore: the line written into the foam (revealed by the foam luma). s2-profile: riding the horizon, letters
     wind-smeared in from the side she faces. s2-arms: an arc between her raised hands.
   s3-door: the line SPRAYED on the sunlit wall in oxblood (#4a0f0d), riding the camera. s3-carpet: the lyric turns in
     with the carpet (rot track), gold sun sheen.
   s4-mandala: the ring rotates with the lock and stops with it. s4-forest: LISTEN in ink, huge, cropped by the frame.
   s5-walk: words through the beams (luma reveal) with beam streaks. s5-rays: stage-lit letters (cyan-white glow).
   s6-moon: ring around the moon (≤ 6°/s). s6-hat: "PASS THEM ON." in moon-silver with a moonlit sweep. s6-hands: the moon button.
   Seams (§9.6): one short word per seam from SEAM_MARKS (e.g. NIGHT, VOICE, SEA, GOLD, ROOTS, TURN, LIGHT, MOON) that is
   sprayed, smeared with the move, carried by the wipe or burned in the bloom; never on screen at a stop.
5. CONTRAST (§9.3): tools/contrast.py samples, for every text element, every film frame of its visible life in both
   aspects (web masters), the luminance under its box (glyph area if possible) and prints the minimum ratio between the
   text's effective colour and the 90th (light text) / 10th (dark text) percentile background. Pass: ≥ 4.5 (body, kickers,
   links, ≤ 24 px), ≥ 3 (display). Fix by placement first, then glyph-shaped soft halo/shadow, radial vignette (≤ .45),
   blend modes; never a flat box. Report the table.
6. New exports (assemble.py → timeline.js): from handoffs: HERO_T0, STREAK_01, NEON_RED; from sequences: LIGHT =
   {stop: {aspect: [[t, x, y, r, g, b, k], ...]}} (dominant light near the room, every frame ±1.2 s; S1 adds its LIGHTBAND),
   SEAM_MARKS = {seam: {"t": (t0, t1), "mode": "spray|smear|wipe|burn", aspect: [[t, x, y, s, rot, blur], ...]}}
   (the motion a mark must ride), and the hero's hero_meta.json.
7. CLICKABLE (§9.4): links = Plex Mono 500 + arrow (→ internal, ↗ external) + 1 px underline offset 4 px that thickens/
   brightens on hover; buttons = hairline pill + arrow, fill on hover, pressed state; disabled = dashed border, "Opening
   soon", aria-disabled, cursor not-allowed; focus-visible ring 2 px in the stop accent, 3 px offset; hit areas ≥ 44×44
   (padding/pseudo-element); the moon button: corona brightens + ring label + pointer; rail ticks/arrows ≥ 44 px with hover
   labels. Decorative type never gets underline/arrow/pointer.
8. Performance: 60 fps on a mid phone; only transform/opacity/filter; ≤ 4 animated type layers at once; filters only on
   elements ≤ 35 % of the viewport; one WebGL context; no layout reads in rAF; fonts + SVG lettering ≤ 200 KB; reduced
   motion: no flicker/jitter/skew, 200 ms fades at the same anchors.
9. Hero glitch (§7.1): still→loop swap only once the loop has painted (requestVideoFrameCallback or currentTime > 0.05),
   150 ms crossfade; loop encoded near-lossless (CRF ≤ 16) so frame 0 ≈ still; no transform before the first frame;
   the wordmark is inline SVG (no font swap). Keep the rail arrows (§9.2).

### 10.6 Contracts (tools/handoffs.py, updated 2026-12-17)
| Seam | Contract | Change |
|---|---|---|
| hero T0 | HERO_T0 (T 2.5, EXP 1.9, SLIDE 1.3; 916 target (.5,.501) zmax 2.6; 169 (.615,.501) zmax 4.2) | new name for the existing maths; hero may move target/zmax, site reads it |
| T0 → S1 | HANDOFF_01: GE #16 @78.875 frozen, 916 (.86,.50,z1.0), 169 (.66,.50,z1.25), no fx; STREAK_01 bar 916 (724,28)→(652,932) w59, 169 (1674,0)→(1614,520) w42; NEON_RED (229,0,1) | NEW (was: pure black) |
| S1 → S2 | HANDOFF_12 = colour (238,242,247) | formalised (unchanged value) |
| S2 → S3 | HANDOFF_23 = gold (255,218,166) | unchanged |
| S3 → S4 | HANDOFF_34 v2: same frame + cams, constant fx gain 1.7, tint (1.06,1.0,.92) (mean luma 26 → 46, no clipping) | CHANGED: S3 renders into it; S4 must re-render (MM_CLIP inherits the fx through H.clip; matte_lock normalises luma); verify the carpet→mandala lock luma within ±10 % and `handoffs.verify(s3, s4)` |
| S4 → S5, S5 → S6, end | unchanged | — |

### 10.7 Order of work
Parallel: hero, s1, s2, s3, stops456, site. Render priority in the 2 slots: s3 (its end feeds S4) and hero first, then s1,
s2, then stops456's S4 (after s3's final render exists), then S5/S6 only if needed. The site builds against the current
films and swaps in new renders via assemble.py. Each builder reports ≤ 350 words with numbers; the supervisor reviews each
piece (sheets at the seams and stops), fixers get ≤ 2 renders, then the site integrates and re-runs sim/smoke + contrast.

## 11. USER BUG REPORT (01:15) — s1-plates ring is NOT concentric with the saucer
On the live site the "GHAME ESHGH · THE SORROW OF LOVE" ring sits left of and below the saucer (window ~1232x1126).
The film data is right (footage/assembled/web/timeline.js rooms.s1-plates matches the saucer on the current render), so
check the site's screen mapping (cover math, ride/draw transforms, the '916' vs '169' choice at near-square windows), and
keep it right after S1 is re-rendered. Same rule for EVERY text locked to an object (rings, moon, mandala, hat): prove it
by overlaying the computed screen position on the film frame at 390x844, 1232x1126, 1440x900 and 1920x1080.

## 12. USER FEEDBACK (01:20) — BINDING: the HERO uses too many different fonts
Hero: at most TWO families (one display voice for the wordmark/graffiti and one quiet companion for every small line:
kicker, subtitle, CTA, scroll cue), with consistent weights, sizes and tracking. No third or fourth style. Keep the whole
site's type system similarly disciplined: variety comes from motion, light and placement, not from more fonts.

> §11 (plate ring) is WITHDRAWN by the user: that scene was redesigned.

## 13. USER INSTRUCTIONS ON RESTART (2026-12-17) — BINDING, newest; overrides §7–§12 where they conflict
1. Typography must be SYNCED to the video: tied to the film time / the object or motion in the frame, never drifting,
   arriving late or floating over the wrong picture.
2. NOT busy. Text must be meaningful and useful. No forcing words onto every part of the site: this withdraws "every stop
   must have text" (§9.5) and "text in the transitions" (§9.6) as obligations - use them only where they add meaning.
3. The site stays LIGHT and scrolling stays SMOOTH and pleasant: scrolling must never annoy (no heavy effects per frame,
   no long forced travels, no stutter).
4. The HERO can be more attractive - through more professional typography and effects, NOT through more clutter and NOT
   through more font variety (at most two families).
5. Keep working the way that was working so far; do not change approach or lower the standard.

## 14. USER (03:15) — BINDING for the site review, fix and final integration (refines §13.2)
The typography MUST be BOLD and attractive (daring scale, graffiti/hand-made energy, light and motion) - and at the same
time NOT busy: few words, few fonts, each moment one strong typographic idea with room to breathe. "Not busy" must never
be solved by making the type small, timid or plain.

## 15. USER (03:16) — BINDING: typography adapts to the film, never the other way round
The type work must not require any video change or re-render. Fit every piece of text into the finished frames as they are
(placement, size, masks, light, blend, local shading in CSS/canvas, timing). Do not edit tools/s*.py or re-render film for
typography's sake. If a frame truly has no good spot, redesign or drop that text.

## 16. USER BUG (03:18) — BINDING for site review, fix and integration: sections 4, 5, 6 do not show on the site
Make sure the S4, S5 and S6 stops (film + text) actually appear and are reachable in the browser: by wheel, touch, keys,
rail ticks and arrows, at phone and desktop sizes. Prove it with a test that walks every stop in timeline.js to the end and
asserts the film time reached and the stop's content visible. Check the loading of the full film too (a failed or partial
load must not hide later sections).
CAUSE (found 03:20): footage/assembled/web/timeline.js (01:11) is a partial assembly - 58.25 s, stops end at s4-forest,
S5 and S6 missing (assemble.py stops at the first missing sequence; it likely ran while S5 was being re-rendered). All six
renders now exist. The integrator MUST run tools/assemble.py again and confirm the printed list is s1..s6 and all 15 stops;
the site review must not treat the current timeline as complete.

## 17. USER (03:22) — BINDING for the director/supervisor (site review, fix, final integration)
1. CHECK THE TYPOGRAPHY: there used to be some bold type treatments; on the site now there is nothing. Verify in code and by
   proof renders that bold typography is really present and visible at the stops (not hidden by a JS error, a missing
   timeline stop, opacity 0, a failed font or a hold flag). Restore/strengthen it (bold, not busy: §14).
2. NO MORE EDITS TO THE VIDEOS: do not change tools/s*.py, s0_render.py or re-design any shot. Only assembling the existing
   renders (tools/assemble.py) is allowed. All fixes happen in site/.

## 18. USER (03:45) — BINDING for the supervisor/director (refines §13.2 and §14)
The user LOVED the transitional typography and the graffiti-style texts of the earlier build. Where "too busy" led to
deleting them, bring them back - with better order and balance (fewer at once, well placed, synced to the film, readable),
but keep that strong artistic spirit. Bold + balanced, never timid.

## 19. MAIN-AGENT CHANGE (03:44) to site/js/site.js — keep it
Chained scrolling: a further gesture in the same direction during a travel moves the target one more stop and re-plans
from the current position at the current speed (retarget(), cubic Hermite, no dead stop, no gesture lost); stops that are
only passed keep their text off (skipped()). Do not revert to the one-queued-step logic.

## 20. USER CRITIQUE WITH SCREENSHOTS (03:55, phone 9:16 - and the user says the DESKTOP 16:9 versions of these stops are just as weak) — "here the typography is not interesting at all"
What the user saw, and what is wrong (fix in site/ only):
1. s1-red (profile in amber): NO stop typography at all - only the header chrome. A key stop resting empty.
2. s1 Ghame Eshgh close-up: three small mono-caps lines in the top-left corner, like UI labels, and the same name
   three times ("01 — GHAME ESHGH" header, "GHAME ESHGH — THE SORROW OF LOVE", "WATCH GHAME ESHGH ↗"). Timid, repetitive,
   generic, unrelated to the image.
3. s2-arms (from behind, arms to the sea): a small thin italic arc "I must go far, far away." floating in the sky with weak
   contrast, a stray mono "— POSHTE DARYAHA" block, and a header bug "— — BEYOND THE SEAS" (double dash).
4. Header wordmark "MOONSHID" top-left changes colour mid-word ("ID" tinted differently) - looks like a bug.
Direction: each stop = ONE bold, image-specific typographic idea at real display scale (graffiti / hand-made / light),
composed with the picture (her profile line, the eye, the horizon, the hat brim), synced to the film; one small companion
line at most; no repeated names; the small mono caps only for chrome. Bring back the loved transitional graffiti type
(§18), balanced. Check every one of the 15 stops this way on phone and desktop, by proof renders.

## 21. USER SCREENSHOT (04:00, phone) — the final CONTACT stop text is broken
At s6-hands / Contact on a phone:
1. "YOUTUBE @SHINENSHID ↗" is drawn ON TOP of the footer "© MOONSHID · FILM CUT FROM HER OWN MUSIC VIDEOS · TYPE: ..."
   (two blocks overlapping, unreadable).
2. Ghost text from OTHER stops is still faintly visible: "ROOTS / WATCH MASTAT MIKONAM ↗" at top right, a faded word
   under the wordmark, and a faint large italic paragraph ("...feelings...") over her cape. Text of inactive stops must be
   fully hidden (opacity 0 AND not rendered), never half-faded leftovers.
3. The footer credits line (fonts and licences) does not belong on the main frame; move it to a small, separate place.
Fix layout so nothing overlaps at any phone size (360x640 to 430x932) and desktop; add an automated overlap test
(bounding boxes of visible text elements must not intersect; inactive stops' opacity must be 0).

## 22. USER (04:30) — BINDING, overrides "few words only" readings of §13/§14
Layouts were wrong: do not reduce every stop to 2-4 words beside the picture. Type plays with what is IN the frame: around
the hat, along the dress outline, behind the face, in the shadows, on the hands, flowing on the carpet border, on walls,
around moon/plates/beams. Text amount varies per image (long flowing lyric lines are welcome). Desktop freest and most
ambitious; phone re-created on the same ideas. Think hard: one concept per stop tied to an object, then build.
