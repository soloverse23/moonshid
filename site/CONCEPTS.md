# MOONSHID: on-screen lettering, round 3 ("ink & spray")

Brief (user, verbatim intent): no more 3-4 words placed beside the picture. The lettering plays with what is IN the frame:
on the hat, around the dress, behind the face, in the shadows, on the hands, along the carpet border, on the mud-plaster
wall. Tattoo-artist lettering on her and her objects, graffiti on walls and surfaces and in the transitions. The amount
varies per frame. Desktop is the freest; phone is re-composed on the same idea. Her face stays clear. Iran may appear,
poetic and personal. Words are chosen like a tattoo piece for a client: short, charged and true to the image.

## The system

**Two voices and one utility face (four files, every one OFL):**

| voice | face | use |
|---|---|---|
| A. TATTOO SCRIPT | **Pinyon Script** (copperplate: hairlines against swelling shades) | long lines that follow a contour: a jaw, a rim light, a brim, a horizon, a branch |
| A. TATTOO BLACKLETTER | **UnifrakturCook** (Old English, bold) | one iconic word or title per piece, stamped like a flash |
| B. GRAFFITI | **Sedgwick Ave Display** (the hand the user loved), with overspray and drips | walls, doors, light beams, and the seam words in transitions |
| utility | IBM Plex Mono 500 | links and chrome only |

The hero keeps its own custom neon lettering plus Plex Mono, so it uses two families.

**Ornaments** are drawn as single-needle lines in the same ink: crescent, eight-point star (khatam), boteh, swallow,
boat, string of pearls, pointed Persian arch, small birds, dotted lines, ribbon banner, stars joined into a constellation.

**Ink**: ink black `#140e0c` (multiply on light surfaces: sky, sea, amber, plaster), bone `#f3eadb` (on dark), oxblood
`#5a0f0e` (spray on plaster and teal), moon silver `#e6ebf4`, carpet gold `#e8c27a`. The colour is taken from the frame's
own light.

**Geometry**: every piece is authored in FILM pixels (1920x1080 / 1080x1920) as one SVG laid over the film with the same
cover transform as the video. It rides the stop's camera track, so it stays on its object. Contours (rim light, brim,
jaw, horizon, branch, beams, plate rims, moon) are traced once from the stop frames. They are kept as precomputed path
data, never computed per frame. Occlusion masks (her head, hat, hair) let a line pass BEHIND her.

**Safe areas**: on a phone, film x 110..870 stays visible (a 390x844 screen crops about 96 px per side, and the rail
takes the right edge). On desktop, 16:9 film y 140..940 survives a 21:9 crop and x 100..1820 survives 16:10.

**Motion vocabulary** (each one is a pure function of film time, so it scrubs both ways with the scroll and runs only on
dashoffset, opacity and transform):
- NEEDLE: script is revealed along its own path by a mask stroke, as if a needle travels the contour. Ornaments draw on
  with stroke-dashoffset.
- STENCIL & INK: a blackletter word first appears as a thin traced outline (the stencil), then fills with ink.
- SPRAY: graffiti is swept in by a wide nib along its baseline, the overspray halo leads, then the drips run.
- RIDE / DRIFT: at rest the piece is attached to its object (camera track). On exit it rides out with the camera, with a
  slight parallax (depth > 1 = in front of the scene), and fades.
- Seam graffiti (transitions): one word per chosen seam, travelling with the seam's own motion (SEAM_MARKS), sprayed in
  and out with the scrub, and never inside a stop's window.

Text outside its window is hidden (visibility hidden and opacity 0), and the same holds after an instant far jump from
the rail.

## The fifteen pieces

Copy sources: Poshte Daryaha's English subtitles (Sohrab Sepehri's poem, as subtitled in her video), song titles, and a
few new lines written for the image (never presented as quotes, facts or dates).

### S1, the voice (Ghame Eshgh, night)

**s1-red: "the breath line".** Object: her parted lips and jaw. Space: the black in front of her face, the neon bars.
Voice: script.
- Copy: *Still, I shall keep singing.* (Poshte Daryaha)
- 16:9: one long line leaves her lips and travels right through the black in front of her face. It rises like a held
  note and passes BEHIND the red neon tubes on the right (they occlude it), ending in a swash. Bone ink lit red. A
  small crescent sits at the end.
- 9:16: the line follows the line of her jaw and neck as a neck tattoo would: from the lips it curves down along the
  jaw into the dark under it.
- In: NEEDLE from the lips outward, on the whip-in. Out: rides away with the rack, fading.

**s1-amber: "flash on amber".** Object: her profile rim light. Space: the amber field. Voice: blackletter plus script.
- Copy: **Ghame Eshgh** (blackletter) · *the sorrow of love, sung with her eyes closed* (script, along the rim)
- 16:9: GHAME / ESHGH stacked in the amber field in ink black (multiply, as if inked on warm paper). The translation
  runs exactly along her profile's rim light, forehead to chin, 30 px outside the edge. A small eight-point star sits
  beside it.
- 9:16: the same stack at the top of the amber strip, and the script follows the rim down the strip.
- In: STENCIL & INK for the title, then NEEDLE down the rim. Out: burns into the amber (fades toward the amber colour).

**s1-plates: "my mother's plates".** Objects: the painted plates (16:9, bokeh discs); her hairline (9:16). Voice: script
rings.
- Copy: *my mother's plates, my grandmother's songs* · link **Watch Ghame Eshgh**
- 16:9: the line is written around the rim of the big teal-rimmed plate at the bottom, like the inscription on a
  Persian dish: sharp ink on a blurred plate, with the focus split between ink and picture. The smaller cream disc
  carries a ring of dots.
- 9:16 (no plates in frame): the line arcs along her hairline in the dark hair above her eye, bone ink.
- In: the ring draws around the rim as the plates come into focus. Out: burns into white.

### S2, the sea (Poshte Daryaha)

**s2-shore: "written on the water".** Objects: foam lines on the sea, the horizon. Space: the open sea beside her.
Voice: script in navy ink, plus a boat.
- Copy: three lines in perspective, *I shall build a boat, / and set it out upon the water. / I shall sail away from
  this strange land.*
- Each line lies on a foam band, nearer lines larger and further lines smaller, all drifting with the water (the camera
  track). A small single-line boat sits on the horizon.
- 16:9: the sea right of her (x 1060..1860), three bands. 9:16: the sea right of her (x 370..980), three bands.
- In: each line is needled left to right, near line first, then the boat draws. Out: rides with the push.

**s2-profile: "the hat band".** Objects: the termeh-red hat band, the brim, the pearl earring. Space: the pale sky in
front of her gaze. Voice: blackletter on the band, script in the sky.
- Copy: **Poshte Daryaha** on the band · *My boat empty of nets, my heart empty of longing for pearls.* in her gaze ·
  a string of pearl dots echoing her earring.
- 16:9: the song title rides the curve of the band like a ribbon banner, in bone ink. The two-line lyric hangs in the
  sky before her eyes, in navy ink, right-aligned toward her profile.
- 9:16: the title on the band, and the lyric runs along the top edge of the brim into the sky strip.
- In: STENCIL & INK on the band, then NEEDLE in the sky. Out: smear-ride to the left with the wind.

**s2-arms: "far, far away".** Objects: her raised hands, the veiled sun. Voice: script plus sailor swallows (the
tattoo of a long voyage).
- Copy: *I must go far, far away.*
- 16:9: one big arc from her left hand, over the sun's halo, down to her right hand, as if the words are held between
  her hands. Two swallows fly off the ends.
- 9:16: the line rings the sun's halo above her hat, with a swallow leaving it.
- In: NEEDLE from hand to hand. Out: rides the push-in (scale up) and fades.

### S3, roots (Mastat Mikonam, Iran)

**s3-door: "kahgel"**. Objects: the mud-and-straw plaster wall, the teal door, the fruit bowl (9:16). Voice: graffiti on
the wall, banner on the bowl.
- Copy: **ROOTS** (throw-up) · *mud, straw & a song* (handstyle under it) · link **Watch Mastat Mikonam**
- 16:9: the right-hand plaster wall carries a big oxblood throw-up, multiplied so the plaster shows through. Overspray,
  two drips, and the handstyle line under it.
- 9:16: ROOTS sprayed down the teal door, the handstyle on the wall strip at the top, and a tattoo ribbon banner
  draped over the fruit bowl reading **Mastat Mikonam**.
- In: SPRAY. Out: rides away with the camera.

**s3-carpet: "the inscription border".** Object: the Persian carpet. A woven inscription band runs round the frame
like a carpet's border. Voice: script in carpet gold.
- Copy: *The earth listens to the music of your feelings* ✦ *Kashan · Tabriz · Isfahan · Kerman* (carpets carry the
  names of their cities)
- 16:9: a double-ruled border band inset from the frame edges (left, top, bottom). The lyric flows along it and
  corners are marked with eight-point stars. The city names run on the short side.
- 9:16: the same band down the left and along the bottom, round her figure.
- In: the rules draw around the frame, then the text needles along them. Out: turns with the camera.

### S4, music (Fele Sharab)

**s4-mandala: "the ring behind her".** Objects: the pale ring of the mandala, her black coat. Voice: script ring,
blackletter on the coat.
- Copy: ring: *Ghame Eshgh ✦ Poshte Daryaha ✦ Mastat Mikonam ✦ Fele Sharab ✦ Bogzarad ✦*. Coat: **Fele Sharab**.
  Link **Now showing: Fele Sharab**.
- The five titles run on the mandala's pale ring and pass BEHIND her hair and head (occlusion). The title currently
  showing is stamped in gold blackletter on the black coat.
- 9:16: the ring is larger than the frame, so it crosses the top and the sides behind her. The title sits across the
  turtleneck.
- In: the ring needles round, then the stamp. Out: rack-focus fade.

**s4-forest: "written in the branches".** Objects: the bare branches, the white sky. Voice: blackletter plus script
plus birds.
- Copy: **Listen** · *and the wind carries the cries of mythical birds* (along a branch) · link **YouTube @shinenshid**
- 16:9: LISTEN in big ink black in the white sky left of her, multiplied so the branches pass through the letters.
  The wind line rides along a branch, and three small birds lift off its end.
- 9:16: LISTEN above the hat, and the wind line along a branch at the top.
- In: STENCIL & INK, then NEEDLE, then the birds draw. Out: rides with the rack.

### S5, the stage (Bogzarad)

**s5-walk: "sprayed on the beams".** Objects: the light beams and the smoke. Voice: graffiti in light.
- Copy: *five songs, five worlds* along a beam, plus the five tiles (links).
- 16:9: the line is sprayed along the rising beam left of her, bone white with blue overspray, angled exactly on the
  beam's axis. 9:16: along the beam crossing behind her shoulder at the top.
- In: SPRAY along the beam (it ignites with the luma reveal). Out: fades.

**s5-rays: "sunburst flash".** Objects: the radiating beams and her open arms. Voice: graffiti plus script.
- Copy: **LIVE** (throw-up) · *no dates yet, the circle hears first* (along her open arms) · link **Join the Moon
  Circle**
- 16:9: LIVE is a big throw-up in the dark upper left between rays, with cyan overspray. The script runs along the
  line of her outstretched arms. 9:16: LIVE at the top, and the script runs across her arms.
- In: SPRAY on the light band. Out: blooms white.

### S6, the moon

**s6-moon: "the Moon Circle".** Objects: the moon and the real stars. Voice: banner plus script ring plus constellation.
- Copy: banner **The Moon Circle** · ring *a circle of listeners, close to the music* · link **Write to the moon to join**
- The script ring hugs the moon's limb. A tattoo ribbon banner crosses under the moon carrying the title, and five
  real stars of the frame are joined by fine lines into an M.
- In: the constellation draws, then the ring, then the banner. Out: rides.

**s6-hat: "pass them on".** Objects: the hat brim, the moon behind the hat. Voice: script on the brim, blackletter in
the sky.
- Copy: *if these songs found you,* (riding the brim's top edge) · **pass them on.** (blackletter in the night)
- 16:9: the script rides the brim, the blackletter sits in the night sky left of the hat, and a fine ring around the
  moon passes BEHIND the hat crown.
- 9:16: the blackletter sits between the moon and the hat, and the script rides the brim.
- In: NEEDLE along the brim, then STENCIL & INK. Out: wipe.

**s6-hands (end): "the city on the horizon".** Objects: the horizon line and the moon's path on the water. Voice:
script.
- Copy: *Beyond the seas, there is a city.* laid ON the horizon line · contact links · the moon is the button
  ("write to the moon").
- The words sit on the horizon as if the city were there, in moon silver, small and far, with a glint under them on the
  water.
- In: NEEDLE along the horizon. No exit (this is the end).

### Seams (transitions, graffiti)
dusk · glow · sail on · gold · turn · hush · spells · moon · city: Sedgwick with overspray and drips, riding SEAM_MARKS,
sprayed in and out with the scrub.
