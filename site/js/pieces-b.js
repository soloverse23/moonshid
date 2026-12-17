/* INK pieces, S3 + S4 + S5-walk (site/CONCEPTS.md). Film px; contours traced from the stop frames. */
(function (I) {
  'use strict';
  const K = I.INK;
  const OX = K.ox, INKC = K.ink;

  // s3-door: "kahgel" - an oxblood throw-up sprayed on the mud-and-straw plaster, a handstyle line under it
  I.add('s3-door', {
    '169': { layers: [
      { blend: 'multiply', items: [
        // throw-up: a drop shadow, then the oxblood body with an ink outline
        { k: 'text', v: 'graf', t: 'ROOTS', size: 220, at: [1570, 562], rot: -7, fill: INKC, o: .3, od: false, rv: { a: 0, b: .5 } },
        { k: 'text', v: 'graf', t: 'ROOTS', size: 220, at: [1556, 548], rot: -7, fill: OX, stroke: INKC, sw: 4, rv: { a: .04, b: .55 },
          drips: [[1404, 566, 70], [1500, 556, 46], [1716, 530, 88]] },
        { k: 'text', v: 'graf', t: 'mud, straw & a song', size: 60, at: [1572, 700], rot: -4, fill: INKC, odc: OX, rv: { a: .5, b: .85 } },
        // a sprayed crown over the throw-up (king of the wall), and a pomegranate for the dot
        { k: 'line', d: 'M1500,345L1488,268L1532,306L1560,248L1588,300L1636,256L1630,334Z', stroke: OX, sw: 26, o: .14, rv: { a: .55, b: .75 } },
        { k: 'line', d: 'M1500,345L1488,268L1532,306L1560,248L1588,300L1636,256L1630,334Z', stroke: OX, sw: 11, o: .95, rv: { a: .55, b: .75 } },
        { k: 'dots', pts: [[1486, 254, 12], [1560, 232, 12], [1638, 241, 12]], fill: OX, rv: { a: .72, b: .8 } },
        { k: 'orn', n: 'pomegranate', at: [1760, 800], s: .7, sw: 5, stroke: INKC, fillc: OX, rot: 14, rv: { a: .8, b: 1 } }
      ] }
    ] },
    '916': { layers: [
      { blend: 'multiply', items: [
        { k: 'text', v: 'graf', t: 'ROOTS', size: 186, d: 'M784,404V1200', off: 0, fill: INKC, o: .45, od: false, rv: { a: 0, b: .5 } },
        { k: 'text', v: 'graf', t: 'ROOTS', size: 186, d: 'M774,396V1200', off: 0, fill: OX, stroke: INKC, sw: 4, rv: { a: .04, b: .55 } },
        { k: 'text', v: 'graf', t: 'mud, straw & a song', size: 52, at: [640, 150], rot: -2, fill: INKC, odc: OX, rv: { a: .45, b: .8 } }
      ] },
      { blend: 'normal', items: [
        { k: 'orn', n: 'banner', L: 420, h: 92, c: 22, at: [380, 1475], rot: -5, sw: 3, stroke: INKC, fillc: K.bone, rv: { a: .6, b: .85 } },
        { k: 'text', v: 'script', t: 'Mastat Mikonam', size: 60, d: 'M172,1513Q384,1517 591,1477', anchor: 'middle', off: 50, fill: INKC, rv: { a: .75, b: 1 } }
      ] }
    ] }
  });
  // s3-carpet: "the inscription border" - a woven band inset from the frame edges, double-ruled, a lyric and the carpet
  // cities written along it in carpet gold, eight-point stars at the corners; it passes UNDER her (mask)
  I.add('s3-carpet', {
    '169': { masks: { her: 'M928,300L929,305L909,314L876,314L875,336L832,343L832,368L823,373L814,402L792,413L804,472L816,473L815,551L833,555L833,591L850,621L850,644L878,644L885,607L885,518L904,508L947,508L978,574L1004,574L1020,592L1053,607L1054,649L1071,654L1072,661L1088,662L1088,705L1068,708L1060,729L1013,729L1009,703L978,701L958,714L912,829L899,924L903,982L940,1055L941,1079L1894,1079L1894,1047L1862,1047L1855,1030L1841,1022L1820,1022L1819,1012L1775,1012L1774,1006L1757,1006L1728,969L1728,947L1708,947L1682,922L1682,914L1669,912L1668,892L1640,890L1639,882L1608,882L1568,862L1571,814L1602,810L1602,796L1593,795L1593,755L1640,754L1640,714L1624,712L1618,616L1624,615L1624,588L1595,584L1594,569L1559,569L1555,555L1538,537L1536,517L1502,516L1496,504L1469,500L1467,480L1426,480L1425,471L1388,471L1387,447L1365,447L1364,456L1296,456L1294,481L1264,496L1264,513L1251,519L1125,520L1124,471L1117,461L1107,460L1081,427L1081,387L1123,386L1143,402L1170,407L1170,390L1153,375L1153,327L1115,320L1086,300L1086,300L1075,300L1072,300L973,300L972,300Z' }, layers: [
      { blend: 'normal', items: [
        { k: 'line', d: 'M160,190H1760V890H160Z', stroke: '#2a0806', sw: 92, o: .8, behind: 'her', rv: { a: 0, b: .35 } }
      ] },
      { blend: 'normal', items: [
        { k: 'line', d: 'M114,144H1806V936H114ZM206,236H1714V844H206Z', stroke: K.gold, sw: 3, o: .9, behind: 'her', rv: { a: 0, b: .45 } },
        { k: 'line', d: 'M123,153H1797V927H123ZM197,227H1723V853H197Z', stroke: K.gold, sw: 1.3, o: .75, behind: 'her', rv: { a: .08, b: .5 } },
        { k: 'text', v: 'script', t: 'The earth listens to the music of your feelings', size: 74, d: 'M236,210H1684', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#1a0605', o: .5, w: .1 }, behind: 'her', rv: { a: .4, b: .9 } },
        { k: 'text', v: 'script', t: 'Kashan · Tabriz', size: 58, d: 'M178,844V236', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#1a0605', o: .5, w: .1 }, rv: { a: .55, b: .85 } },
        { k: 'text', v: 'script', t: 'Isfahan · Kerman', size: 58, d: 'M1742,236V844', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#1a0605', o: .5, w: .1 }, behind: 'her', rv: { a: .6, b: .9 } },
        { k: 'dots', pts: [[236, 890, 7], [262, 890, 3.5], [288, 890, 7], [314, 890, 3.5], [340, 890, 7], [366, 890, 3.5], [392, 890, 7], [418, 890, 3.5], [444, 890, 7], [470, 890, 3.5], [496, 890, 7], [522, 890, 3.5], [548, 890, 7], [574, 890, 3.5], [600, 890, 7], [626, 890, 3.5], [652, 890, 7], [678, 890, 3.5], [704, 890, 7], [730, 890, 3.5], [756, 890, 7], [782, 890, 3.5], [808, 890, 7], [834, 890, 3.5], [860, 890, 7], [886, 890, 3.5], [912, 890, 7], [938, 890, 3.5], [964, 890, 7], [990, 890, 3.5], [1016, 890, 7], [1042, 890, 3.5], [1068, 890, 7], [1094, 890, 3.5], [1120, 890, 7], [1146, 890, 3.5], [1172, 890, 7], [1198, 890, 3.5], [1224, 890, 7], [1250, 890, 3.5], [1276, 890, 7], [1302, 890, 3.5], [1328, 890, 7], [1354, 890, 3.5], [1380, 890, 7], [1406, 890, 3.5], [1432, 890, 7], [1458, 890, 3.5], [1484, 890, 7], [1510, 890, 3.5], [1536, 890, 7], [1562, 890, 3.5], [1588, 890, 7], [1614, 890, 3.5], [1640, 890, 7], [1666, 890, 3.5], [1692, 890, 7]], fill: K.gold, o: .85, behind: 'her', rv: { a: .5, b: .95 } },
        { k: 'orn', n: 'khatam', at: [160, 190], s: .9, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', rv: { a: .3, b: .5 } },
        { k: 'orn', n: 'khatam', at: [1760, 190], s: .9, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', rv: { a: .35, b: .55 } },
        { k: 'orn', n: 'khatam', at: [160, 890], s: .9, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', rv: { a: .4, b: .6 } },
        { k: 'orn', n: 'khatam', at: [1760, 890], s: .9, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', behind: 'her', rv: { a: .45, b: .65 } }
      ] }
    ] },
    '916': { masks: { her: 'M667,339L666,380L635,407L616,410L612,416L564,416L563,426L544,427L544,484L558,490L557,531L535,538L495,538L494,519L474,508L415,507L414,540L382,545L382,559L398,560L398,580L420,581L420,622L400,659L372,659L378,704L386,710L386,735L410,736L408,832L418,832L431,848L432,900L436,914L454,935L454,948L490,951L495,818L503,798L523,786L569,785L588,830L610,857L610,871L636,871L665,895L663,973L722,968L723,978L744,979L744,1024L723,1026L707,1043L667,1043L664,1015L627,1015L593,1032L575,1049L528,1159L508,1303L514,1386L564,1478L612,1525L663,1557L734,1568L838,1526L922,1521L931,1655L958,1755L956,1832L943,1865L946,1919L1079,1919L1079,741L1052,739L1048,724L1002,722L999,753L963,770L958,791L935,800L836,802L834,810L794,810L788,801L789,741L781,731L781,717L763,717L723,673L723,633L777,632L803,655L837,669L853,669L852,649L832,618L832,578L857,577L853,556L797,554L786,543L786,531L761,531L735,514L730,477L697,477L680,470L680,430L697,417L699,398L695,381L685,373L685,339Z' }, layers: [
      { blend: 'normal', items: [
        { k: 'line', d: 'M175,210H860V1790H175Z', stroke: '#2a0806', sw: 90, o: .8, behind: 'her', rv: { a: 0, b: .35 } }
      ] },
      { blend: 'normal', items: [
        { k: 'line', d: 'M130,165H905V1835H130ZM220,255H815V1745H220Z', stroke: K.gold, sw: 3, o: .9, behind: 'her', rv: { a: 0, b: .45 } },
        { k: 'line', d: 'M139,174H896V1826H139ZM211,246H824V1754H211Z', stroke: K.gold, sw: 1.3, o: .75, behind: 'her', rv: { a: .08, b: .5 } },
        { k: 'text', v: 'script', t: 'The earth listens to the music of your feelings', size: 64, d: 'M193,1744V256', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#1a0605', o: .5, w: .1 }, rv: { a: .4, b: .95 } },
        { k: 'text', v: 'script', t: 'Kashan · Tabriz', size: 58, d: 'M220,228H815', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#1a0605', o: .5, w: .1 }, rv: { a: .55, b: .9 } },
        { k: 'dots', pts: [[250, 1790, 7], [276, 1790, 3.5], [302, 1790, 7], [328, 1790, 3.5], [354, 1790, 7], [380, 1790, 3.5], [406, 1790, 7], [432, 1790, 3.5], [458, 1790, 7], [484, 1790, 3.5], [510, 1790, 7], [536, 1790, 3.5], [562, 1790, 7], [588, 1790, 3.5], [614, 1790, 7], [640, 1790, 3.5], [666, 1790, 7], [692, 1790, 3.5], [718, 1790, 7], [744, 1790, 3.5], [770, 1790, 7], [796, 1790, 3.5]], fill: K.gold, o: .85, behind: 'her', rv: { a: .5, b: .95 } },
        { k: 'text', v: 'script', t: 'Isfahan · Kerman', size: 58, d: 'M842,256V744', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#1a0605', o: .5, w: .1 }, rv: { a: .6, b: .95 } },
        { k: 'orn', n: 'khatam', at: [175, 210], s: .88, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', rv: { a: .3, b: .5 } },
        { k: 'orn', n: 'khatam', at: [860, 210], s: .88, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', rv: { a: .35, b: .55 } },
        { k: 'orn', n: 'khatam', at: [175, 1790], s: .88, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', rv: { a: .4, b: .6 } },
        { k: 'orn', n: 'khatam', at: [860, 1790], s: .88, sw: 2.6, stroke: K.gold, fillc: '#2a0a07', behind: 'her', rv: { a: .45, b: .65 } }
      ] }
    ] }
  });
  // ---- ring helpers (static geometry, computed once at load) ----
  const P1 = x => Math.round(x * 10) / 10;
  const pt = (cx, cy, r, a) => [P1(cx + r * Math.cos(a * Math.PI / 180)), P1(cy + r * Math.sin(a * Math.PI / 180))];
  // a clockwise arc (screen coords): text on it stands upright at the top, its tops pointing outward
  const arcD = (cx, cy, r, a0, a1) => { const [x0, y0] = pt(cx, cy, r, a0), [x1, y1] = pt(cx, cy, r, a1); return `M${x0},${y0}A${r},${r} 0 ${a1 - a0 > 180 ? 1 : 0},1 ${x1},${y1}`; };
  const circD = (cx, cy, r) => arcD(cx, cy, r, 0, 180) + arcD(cx, cy, r, 180, 359.9).replace(/^M[^A]+/, '');
  /* titles round a ring: [text, a0, a1] slots (degrees, clockwise from +x), a khatam in each gap after a slot */
  function ringItems(cx, cy, r, size, slots, ink, behind, rv0, starAt) {
    const out = [];
    slots.forEach(([t, a0, a1], n) => {
      out.push({ k: 'text', v: 'script', t, size, d: arcD(cx, cy, r, a0 - 3, a1 + 3), anchor: 'middle', off: 50, fill: ink, behind,
        rv: { a: rv0 + n * .1, b: rv0 + n * .1 + .3 } });
    });
    starAt.forEach((a, n) => out.push({ k: 'orn', n: 'khatam', at: pt(cx, cy, r + size * .3, a), s: size * .0062, rot: a + 90, sw: 1.6, stroke: ink, behind,
      rv: { a: rv0 + .05 + n * .1, b: rv0 + .2 + n * .1 } }));
    return out;
  }
  const RING = '#3a0909';

  // s4-mandala: "the ring behind her" - the five titles needled round the mandala's pale ring, passing behind her head
  // and hair (mask traced with GrabCut); the title now showing stamped in gold blackletter on the black turtleneck
  I.add('s4-mandala', {
    '169': { masks: { her: 'M804,162L778,188L770,204L770,217L762,226L762,249L742,278L742,283L730,292L730,311L724,323L716,328L708,352L704,399L696,408L692,427L678,440L672,475L662,494L662,531L636,558L622,584L620,603L624,606L624,631L634,652L634,681L628,692L628,735L596,744L588,750L588,755L566,784L566,795L551,810L536,816L526,828L526,841L532,848L532,879L520,908L520,1079L625,1079L628,1065L653,1065L654,1079L1545,1079L1541,1036L1537,1031L1535,1014L1529,1009L1529,990L1523,975L1519,860L1513,840L1503,829L1503,824L1491,812L1478,810L1471,802L1460,800L1459,794L1453,790L1434,790L1433,782L1398,782L1389,774L1366,774L1357,762L1345,759L1345,750L1335,747L1333,710L1343,705L1347,598L1337,585L1337,572L1317,532L1301,523L1301,512L1297,509L1299,456L1295,453L1295,446L1287,439L1287,434L1274,432L1243,403L1243,390L1237,387L1223,349L1223,328L1245,327L1246,331L1255,331L1259,306L1238,304L1229,295L1215,268L1193,241L1193,236L1179,223L1179,218L1170,214L1137,180L1101,156L1033,128L1020,128L1013,124L952,124L912,132L911,136L902,136L895,142L852,140L835,152L822,152L813,160Z' }, layers: [
      { blend: 'multiply', items: [
        { k: 'line', d: circD(974, 521, 352), stroke: RING, sw: 1.6, o: .7, behind: 'her', rv: { a: 0, b: .4 } },
        { k: 'line', d: circD(974, 521, 446), stroke: RING, sw: 1.6, o: .7, behind: 'her', rv: { a: .05, b: .45 } },
        ...ringItems(974, 521, 396, 52, [['Ghame Eshgh', 155, 190.8], ['Poshte Daryaha', 200.1, 243.7], ['Mastat Mikonam', 253, 300.6], ['Fele Sharab', 309.9, 341.8], ['Bogzarad', 351.1, 378]],
          RING, 'her', .1, [195.45, 248.35, 305.25, 346.45, 382.6])
      ] },
      { blend: 'normal', items: [
        { k: 'text', v: 'black', t: 'Fele Sharab', size: 84, d: 'M744,884Q974,850 1204,884', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#000', o: .5, w: .08 }, rv: { a: .55, b: 1 } }
      ] }
    ] },
    '916': { masks: { her: 'M302,324L250,372L236,415L220,442L220,477L214,482L208,501L198,510L186,535L166,552L166,575L160,580L160,589L142,606L142,619L128,634L126,713L110,748L104,785L84,810L76,832L72,859L62,872L54,939L24,970L11,992L0,992L0,1919L1079,1919L1079,562L984,562L973,551L969,536L951,517L951,510L937,495L937,490L929,483L929,478L921,471L911,452L891,435L887,426L879,423L839,378L834,378L783,338L774,336L757,324L736,318L727,310L706,306L671,288L619,276L530,276L450,296L423,310L396,310L391,304L370,304L354,308L335,324Z' }, layers: [
      { blend: 'multiply', items: [
        { k: 'line', d: circD(568, 1001, 690), stroke: RING, sw: 2, o: .7, behind: 'her', rv: { a: 0, b: .4 } },
        { k: 'line', d: circD(568, 1001, 772), stroke: RING, sw: 2, o: .7, behind: 'her', rv: { a: .05, b: .45 } },
        ...ringItems(568, 1001, 732, 60, [['Bogzarad', 189.1, 205.9], ['Ghame Eshgh', 210.9, 233.3], ['Poshte Daryaha', 238.3, 265.5], ['Mastat Mikonam', 270.5, 300.2], ['Fele Sharab', 305.2, 325.1]],
          RING, 'her', .1, [208.4, 235.8, 268, 302.7, 327.6])
      ] },
      { blend: 'normal', items: [
        { k: 'text', v: 'black', t: 'Fele Sharab', size: 120, d: 'M220,1452Q540,1410 860,1452', anchor: 'middle', off: 50, fill: K.gold, sh: { c: '#000', o: .5, w: .08 }, rv: { a: .55, b: 1 } }
      ] }
    ] }
  });
  // s4-forest: "written in the branches" - LISTEN inked into the white sky (multiply: the trunk and twigs pass through
  // it), the wind line riding real branches (traced and snapped to the darkest centreline), birds lifting off its end
  I.add('s4-forest', {
    '169': { layers: [
      { blend: 'multiply', items: [
        { k: 'text', v: 'black', t: 'Listen', size: 240, d: 'M110,575H760', fill: INKC, rv: { a: 0, b: .55 } },
        { k: 'text', v: 'script', t: 'the wind carries', size: 50, d: 'M110,259C121,259 141,259 154,261C167,263 179,268 192,272C205,275 218,279 231,282C244,285 257,287 270,289C283,291 297,293 310,293C323,294 336,293 350,293C363,292 383,290 395,290L436,294', anchor: 'middle', off: 50, fill: INKC, rv: { a: .4, b: .7 } },
        { k: 'text', v: 'script', t: 'the cries of mythical birds', size: 50, d: 'M494,294C501,295 521,298 534,300C547,301 560,302 574,302C587,302 600,301 614,300C627,298 640,296 653,292C666,288 677,281 690,278C703,275 717,274 730,274C743,274 757,276 770,278C783,280 796,284 809,287C822,290 835,291 848,294C861,296 874,300 887,303C900,306 913,308 926,311C939,314 959,317 966,318', off: 1, fill: INKC, rv: { a: .62, b: .92 } },
        { k: 'orn', n: 'bird', at: [1004, 262], s: .55, rot: -8, sw: 3.4, stroke: INKC, rv: { a: .85, b: .93 } },
        { k: 'orn', n: 'bird', at: [1084, 208], s: .78, rot: -14, sw: 3.8, stroke: INKC, rv: { a: .89, b: .97 } },
        { k: 'orn', n: 'bird', at: [1176, 172], s: .5, rot: -4, sw: 3.2, stroke: INKC, rv: { a: .93, b: 1 } }
      ] }
    ] },
    '916': { layers: [
      { blend: 'multiply', items: [
        { k: 'text', v: 'black', t: 'Listen', size: 260, d: 'M160,450H1040', anchor: 'middle', off: 50, fill: INKC, rv: { a: 0, b: .55 } },
        { k: 'text', v: 'script', t: 'the wind carries the cries of mythical birds', size: 54, d: 'M30,555C36,554 56,552 69,550C82,547 95,545 109,542C122,540 135,538 148,535C161,531 174,528 186,523C199,519 211,512 223,509C236,506 250,505 263,505C276,504 290,506 303,506C316,507 330,505 343,507C356,509 368,515 381,518C394,521 407,524 420,527C433,529 447,531 460,534C473,537 486,540 499,543C512,546 525,549 538,551C551,554 564,557 577,560C590,562 603,564 616,566C629,569 642,573 655,575C668,578 681,580 695,581C708,583 721,584 735,585C748,586 761,587 774,588C788,590 801,592 814,595C827,597 840,601 853,605C865,608 878,611 891,614C904,618 917,620 930,623C943,627 962,634 968,636', off: 10, fill: INKC, rv: { a: .45, b: .9 } },
        { k: 'orn', n: 'bird', at: [884, 532], s: .4, rot: -10, sw: 3.2, stroke: INKC, rv: { a: .85, b: .93 } },
        { k: 'orn', n: 'bird', at: [934, 486], s: .56, rot: -16, sw: 3.6, stroke: INKC, rv: { a: .89, b: .97 } },
        { k: 'orn', n: 'bird', at: [890, 434], s: .36, rot: -4, sw: 3, stroke: INKC, rv: { a: .93, b: 1 } }
      ] }
    ] }
  });
  // s5-walk: "sprayed on the beams" - the line sprayed in light exactly on the stage beam's axis (ridge fitted from
  // the frame: 16:9 45.7 deg, 9:16 5.1 deg off vertical), bone ink with blue overspray and a navy under-halo so it
  // holds on the bright beam; glints where the beam meets her
  const BLUE = '#3f6dff', NAVY = '#0b1a4a';
  I.add('s5-walk', {
    '169': { room: { tiles: [1350, 150, 400, 230] }, layers: [
      { blend: 'screen', items: [
        { k: 'text', v: 'graf', t: 'five songs, five worlds', size: 76, d: 'M360,172L883,708', anchor: 'middle', off: 50, fill: BLUE, stroke: BLUE, sw: 16, o: .45, od: false, rv: { a: .05, b: .8 } }
      ] },
      { blend: 'normal', items: [
        { k: 'text', v: 'graf', t: 'five songs, five worlds', size: 76, d: 'M360,172L883,708', anchor: 'middle', off: 50, fill: K.bone, odc: BLUE, sh: { c: NAVY, o: .26, w: .1 }, rv: { a: .1, b: .85 } },
        { k: 'orn', n: 'spark', at: [918, 640], s: .34, sw: 2, stroke: K.bone, fillc: K.bone, rv: { a: .8, b: .9 } },
        { k: 'orn', n: 'spark', at: [880, 720], s: .2, sw: 2, stroke: K.bone, fillc: K.bone, rv: { a: .86, b: .96 } }
      ] }
    ] },
    '916': { layers: [
      { blend: 'screen', items: [
        { k: 'text', v: 'graf', t: 'five songs, five worlds', size: 72, d: 'M337,240L397,935', anchor: 'middle', off: 50, fill: BLUE, stroke: BLUE, sw: 15, o: .45, od: false, rv: { a: .05, b: .8 } }
      ] },
      { blend: 'normal', items: [
        { k: 'text', v: 'graf', t: 'five songs, five worlds', size: 72, d: 'M337,240L397,935', anchor: 'middle', off: 50, fill: K.bone, odc: BLUE, sh: { c: NAVY, o: .26, w: .1 }, rv: { a: .1, b: .85 } },
        { k: 'orn', n: 'spark', at: [440, 846], s: .32, sw: 2, stroke: K.bone, fillc: K.bone, rv: { a: .8, b: .9 } },
        { k: 'orn', n: 'spark', at: [396, 902], s: .18, sw: 2, stroke: K.bone, fillc: K.bone, rv: { a: .86, b: .96 } }
      ] }
    ] }
  });
})(typeof MoonInk !== 'undefined' ? MoonInk : require('./ink.js'));
