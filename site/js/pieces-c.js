/* INK pieces, S5 rays + S6 (site/CONCEPTS.md). Film px; contours traced from the stop frames (cv2). */
(function (I) {
  'use strict';
  const K = I.INK;
  /* Catmull-Rom through points -> cubic bezier path (film px) */
  const cr = p => {
    let s = `M${p[0][0]},${p[0][1]}`;
    for (let i = 0; i < p.length - 1; i++) {
      const p0 = p[Math.max(i - 1, 0)], p1 = p[i], p2 = p[i + 1], p3 = p[Math.min(i + 2, p.length - 1)];
      const r = v => Math.round(v);
      s += `C${r(p1[0] + (p2[0] - p0[0]) / 6)},${r(p1[1] + (p2[1] - p0[1]) / 6)} ${r(p2[0] - (p3[0] - p1[0]) / 6)},${r(p2[1] - (p3[1] - p1[1]) / 6)} ${p2[0]},${p2[1]}`;
    }
    return s;
  };
  /* ellipse as a closed path */
  const ell = (cx, cy, rx, ry) => `M${cx - rx},${cy}A${rx},${ry} 0 1,0 ${cx + rx},${cy}A${rx},${ry} 0 1,0 ${cx - rx},${cy}Z`;
  /* a tilted ellipse (rot in degrees) as two SVG arcs */
  const ellR = (cx, cy, rx, ry, rot) => {
    const a = rot * Math.PI / 180, dx = Math.round(rx * Math.cos(a)), dy = Math.round(rx * Math.sin(a));
    return `M${cx - dx},${cy - dy}A${rx},${ry} ${rot} 1,0 ${cx + dx},${cy + dy}A${rx},${ry} ${rot} 1,0 ${cx - dx},${cy - dy}Z`;
  };
  const HALO = { c: '#060a14', o: .55, w: .16 };

  // s5-rays: "sunburst flash" - LIVE thrown up in the dark between the rays, the line written along her open arms
  I.add('s5-rays', {
    '169': {
      layers: [
        { blend: 'screen', items: [
          // the cyan glow behind the throw-up (spray mist)
          { k: 'text', v: 'graf', t: 'LIVE', size: 330, at: [404, 452], rot: -7, fill: '#1d8fd0', o: .55, od: true, odc: '#2fb4ff', rv: { a: 0, b: .5 } }
        ] },
        { blend: 'normal', items: [
          { k: 'text', v: 'graf', t: 'LIVE', size: 330, at: [392, 440], rot: -7, fill: '#eef7ff', odc: '#5fd0ff', rv: { a: .04, b: .55 },
            drips: [[214, 462, 56], [318, 448, 56], [600, 410, 40]] },
          { k: 'text', v: 'script', t: 'when the lights come on,', size: 54, d: cr([[290, 596], [380, 568], [462, 538], [530, 518], [600, 488], [650, 456], [690, 418], [722, 382], [752, 346]]), off: 1, fill: K.bone, sh: HALO, rv: { a: .45, b: .78 } },
          { k: 'text', v: 'script', t: 'the circle hears first', size: 56, d: cr([[960, 330], [1036, 380], [1088, 420], [1140, 446], [1200, 451], [1262, 446], [1345, 430], [1420, 420]]), off: 2, fill: K.bone, sh: HALO, rv: { a: .62, b: 1 } },
          { k: 'orn', n: 'spark', at: [652, 168], s: .44, sw: 2.4, stroke: '#eef7ff', fillc: '#eef7ff', rv: { a: .88, b: 1 } }
        ] }
      ],
      room: { box: [110, 820, 620, 120] }
    },
    '916': {
      masks: { hat: ell(445, 425, 186, 168) },
      layers: [
        { blend: 'screen', items: [
          { k: 'text', v: 'graf', t: 'LIVE', size: 232, at: [552, 366], rot: -4, fill: '#1d8fd0', o: .55, odc: '#2fb4ff', behind: 'hat', rv: { a: 0, b: .5 } }
        ] },
        { blend: 'normal', items: [
          { k: 'text', v: 'graf', t: 'LIVE', size: 232, at: [542, 356], rot: -4, ls: .06, fill: '#eef7ff', odc: '#5fd0ff', behind: 'hat', rv: { a: .04, b: .55 },
            drips: [[704, 326, 70]] },
          { k: 'text', v: 'script', t: 'when the lights', size: 56, d: cr([[136, 822], [196, 762], [240, 706], [280, 644], [318, 588], [348, 550]]), off: 1, fill: K.bone, sh: HALO, rv: { a: .45, b: .66 } },
          { k: 'text', v: 'script', t: 'come on,', size: 56, d: cr([[214, 838], [258, 792], [298, 742], [336, 688]]), off: 2, fill: K.bone, sh: HALO, rv: { a: .62, b: .76 } },
          { k: 'text', v: 'script', t: 'the circle hears first', size: 58, d: cr([[524, 552], [610, 576], [690, 598], [770, 624], [830, 664], [892, 712]]), off: 0, fill: K.bone, sh: HALO, rv: { a: .62, b: 1 } },
          { k: 'orn', n: 'spark', at: [806, 172], s: .36, sw: 2.2, stroke: '#eef7ff', fillc: '#eef7ff', rv: { a: .88, b: 1 } }
        ] }
      ],
      room: { box: [80, 1640, 920, 130] }
    }
  });

  /* a constellation: fine needle lines between real stars (stopping short of each star) + the star dots */
  const constel = (pts, gap) => {
    let d = '';
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L;
      d += `M${Math.round(x0 + ux * gap)},${Math.round(y0 + uy * gap)}L${Math.round(x1 - ux * gap)},${Math.round(y1 - uy * gap)}`;
    }
    return d;
  };
  /* the top arc of a circle, drawn left to right (text on it stands upright, outward) */
  const topArc = (cx, cy, r) => `M${cx - r},${cy}A${r},${r} 0 0,1 ${cx + r},${cy}`;
  /* a ribbon's text baseline: a sagging line across the banner centred on (cx, cy) */
  const sagLine = (cx, cy, L, c) => `M${cx - L / 2},${cy}Q${cx},${cy + c} ${cx + L / 2},${cy}`;

  // s6-moon: "the Moon Circle" - five real stars joined into an M, a script ring on the limb, the title on a ribbon
  const M169 = [[260, 662], [321, 196], [519, 625], [682, 275], [707, 627]];
  const M916 = [[283, 461], [421, 170], [626, 399], [766, 173], [818, 419]];
  I.add('s6-moon', {
    '169': {
      layers: [{ blend: 'normal', items: [
        { k: 'line', d: constel(M169, 11), stroke: K.moon, sw: 1.1, o: .55, rv: { a: 0, b: .38 } },
        { k: 'dots', pts: M169.map(([x, y]) => [x, y, 3.5]), fill: K.moon, rv: { a: 0, b: .3 } },
        { k: 'text', v: 'script', t: 'a circle of listeners, close to the music', size: 50, d: topArc(1258, 482, 246), off: 50, anchor: 'middle', fill: K.moon, sh: { c: '#060a14', o: .4, w: .12 }, rv: { a: .3, b: .78 } },
        { k: 'orn', n: 'banner', at: [1258, 800], L: 600, h: 104, c: 34, sw: 2.4, stroke: K.moon, fillc: '#0a1120', rv: { a: .55, b: .8 } },
        { k: 'text', v: 'black', t: 'The Moon Circle', size: 84, d: sagLine(1258, 828, 700, 34), off: 50, anchor: 'middle', fill: K.moon, rv: { a: .68, b: 1 } }
      ] }],
      room: { box: [160, 740, 520, 120] }
    },
    '916': {
      layers: [{ blend: 'normal', items: [
        { k: 'line', d: constel(M916, 12), stroke: K.moon, sw: 1.4, o: .55, rv: { a: 0, b: .38 } },
        { k: 'dots', pts: M916.map(([x, y]) => [x, y, 4.5]), fill: K.moon, rv: { a: 0, b: .3 } },
        { k: 'text', v: 'script', t: 'a circle of listeners, close to the music', size: 56, d: topArc(538, 823, 274), off: 50, anchor: 'middle', fill: K.moon, sh: { c: '#060a14', o: .4, w: .12 }, rv: { a: .3, b: .78 } },
        { k: 'orn', n: 'banner', at: [530, 1170], L: 500, h: 92, c: 30, sw: 2.6, stroke: K.moon, fillc: '#0a1120', rv: { a: .55, b: .8 } },
        { k: 'text', v: 'black', t: 'The Moon Circle', size: 72, d: sagLine(530, 1193, 600, 30), off: 50, anchor: 'middle', fill: K.moon, rv: { a: .68, b: 1 } }
      ] }],
      room: { box: [120, 1360, 840, 160] }
    }
  });

  // s6-hat: "pass them on" - the script rides her hat brim, the blackletter stands in the night, a fine ring circles the
  // moon and passes BEHIND her hat (mask = the hat silhouette, traced as dark pixels)
  const HAT169 = 'M1245,589L1240,565L1228,543L1200,517L1174,502L1095,477L1065,475L1048,470L1017,470L1010,455L1007,436L1000,429L1001,414L993,413L989,403L994,401L997,389L990,389L987,385L986,378L979,368L979,355L966,351L962,344L950,338L929,333L908,333L798,353L747,371L723,386L699,421L688,453L679,497L678,538L672,543L627,560L535,613L512,635L506,648L506,656L518,675L547,691L628,716L631,721L625,760L798,760L803,738L810,729L818,705L824,700L825,686L829,682L832,667L837,664L839,657L845,656L846,651L851,651L851,634L873,621L897,619L928,621L935,629L975,629L981,621L981,614L977,611L989,609L995,614L1004,613L1013,624L1018,647L1022,651L1021,660L1034,672L1031,674L1031,680L1039,680L1045,685L1053,686L1056,694L1054,708L1058,714L1058,753L1062,755L1062,760L1121,760L1112,734L1112,721L1116,711L1160,693L1208,663L1233,635L1243,614Z';
  const HAT916 = 'M898,1319L885,1290L853,1260L846,1259L830,1247L817,1245L802,1237L778,1230L758,1228L749,1224L733,1224L704,1217L674,1217L670,1212L669,1197L662,1191L659,1180L661,1165L650,1158L651,1141L648,1140L643,1124L637,1119L637,1105L594,1085L569,1084L563,1087L513,1092L507,1097L492,1096L445,1107L408,1121L387,1135L371,1154L355,1191L343,1244L342,1284L334,1290L271,1317L207,1354L180,1377L173,1398L181,1414L199,1427L232,1441L294,1458L296,1469L290,1500L463,1500L469,1473L485,1442L485,1433L491,1424L491,1418L495,1415L496,1409L509,1400L514,1373L546,1363L573,1362L581,1370L574,1377L573,1389L591,1389L597,1383L596,1373L634,1373L635,1366L641,1363L640,1354L644,1353L647,1357L657,1356L664,1363L671,1365L674,1369L674,1391L679,1402L687,1407L690,1424L701,1427L710,1434L710,1450L713,1454L716,1483L722,1491L722,1500L777,1500L777,1493L767,1471L770,1456L782,1448L808,1439L835,1425L876,1393L897,1358Z';
  I.add('s6-hat', {
    '169': {
      masks: { hat: HAT169 },
      layers: [{ blend: 'normal', items: [
        { k: 'text', v: 'script', t: 'if these songs found you,', size: 58, d: cr([[600, 582], [650, 556], [690, 540], [760, 530], [840, 518], [920, 504], [1000, 490], [1070, 478], [1130, 476]]), off: 1, fill: K.moon, sh: { c: '#03060c', o: .5, w: .12 }, rv: { a: 0, b: .5 } },
        { k: 'text', v: 'black', t: 'pass them on.', size: 112, at: [1530, 790], rot: -4, fill: K.moon, rv: { a: .42, b: .85 } },
        { k: 'line', d: ellR(1300, 400, 334, 258, -9), stroke: K.moon, sw: 1.6, o: .75, behind: 'hat', rv: { a: .6, b: 1 } },
        { k: 'line', d: ellR(1300, 400, 348, 272, -9), stroke: K.moon, sw: 1, o: .4, behind: 'hat', rv: { a: .7, b: 1 } }
      ] }]
    },
    '916': {
      masks: { hat: HAT916 },
      layers: [{ blend: 'normal', items: [
        { k: 'text', v: 'script', t: 'if these songs found you,', size: 58, d: cr([[226, 1350], [288, 1315], [345, 1289], [420, 1268], [500, 1252], [580, 1237], [660, 1222], [720, 1219], [790, 1228]]), off: 1, fill: K.moon, sh: { c: '#03060c', o: .5, w: .12 }, rv: { a: 0, b: .5 } },
        { k: 'text', v: 'black', t: 'pass them on.', size: 116, d: topArc(540, 1350, 900), off: 50, anchor: 'middle', fill: K.moon, rv: { a: .42, b: .85 } },
        { k: 'line', d: ellR(540, 836, 296, 320, -8), stroke: K.moon, sw: 1.8, o: .75, behind: 'hat', rv: { a: .6, b: 1 } },
        { k: 'line', d: ellR(540, 836, 312, 336, -8), stroke: K.moon, sw: 1.1, o: .4, behind: 'hat', rv: { a: .7, b: 1 } }
      ] }]
    }
  });

  // s6-hands (the end): "the city on the horizon" - the line stands ON the horizon, small and far, split by her hat
  // (she stands between the seas and the city), with the city's glint on the water. The moon is the site's button:
  // nothing here comes within 40 px of its disc.
  const glint = (x, y, s, rows) => rows
    .map(([dx, dy, w]) => `M${Math.round(x + dx * s - w * s / 2)},${Math.round(y + dy * s)}h${Math.round(w * s)}`).join('');
  I.add('s6-hands', {
    '169': {
      masks: { crown: 'M790,430L795,378L812,366L870,360L925,366L942,380L948,430Z' },
      layers: [{ blend: 'normal', items: [
        { k: 'text', v: 'script', t: 'Beyond the seas,', size: 50, d: 'M300,381H786', off: 100, anchor: 'end', ls: .02, fill: K.moon, o: .92, behind: 'crown', rv: { a: .1, b: .6 } },
        { k: 'text', v: 'script', t: 'there is a city.', size: 50, d: 'M958,381H1500', off: 0, ls: .02, fill: K.moon, o: .92, behind: 'crown', rv: { a: .45, b: .9 } },
        { k: 'line', d: glint(1180, 414, 1, [[0, 0, 40], [8, 10, 22], [-6, 21, 30]]), stroke: K.moon, sw: 1.8, o: .75, rv: { a: .8, b: .95 } },
        { k: 'line', d: glint(1180, 414, 1, [[4, 34, 16], [-3, 48, 20], [6, 65, 8], [-2, 84, 11], [3, 106, 5]]), stroke: K.moon, sw: 1.5, o: .38, rv: { a: .86, b: 1 } }
      ] }],
      room: { box: [1290, 560, 520, 150] }
    },
    '916': {
      masks: { crown: 'M436,840L440,786L458,772L525,767L580,772L600,786L606,840Z' },
      layers: [{ blend: 'normal', items: [
        { k: 'text', v: 'script', t: 'Beyond the seas,', size: 54, d: 'M60,793H437', off: 100, anchor: 'end', ls: -.015, fill: K.moon, o: .92, behind: 'crown', rv: { a: .1, b: .6 } },
        { k: 'text', v: 'script', t: 'there is a city.', size: 54, d: 'M598,793H1000', off: 0, fill: K.moon, o: .92, behind: 'crown', rv: { a: .45, b: .9 } },
        { k: 'line', d: glint(808, 830, 1.15, [[0, 0, 40], [8, 10, 22], [-6, 21, 30]]), stroke: K.moon, sw: 2, o: .75, rv: { a: .8, b: .95 } },
        { k: 'line', d: glint(808, 830, 1.15, [[4, 34, 16], [-3, 48, 20], [6, 65, 8], [-2, 84, 11], [3, 106, 5]]), stroke: K.moon, sw: 1.7, o: .38, rv: { a: .86, b: 1 } }
      ] }],
      room: { box: [110, 1490, 760, 270] }
    }
  });
})(typeof MoonInk !== 'undefined' ? MoonInk : require('./ink.js'));
