/**
 * The verb cursors: hand-placed pixel art in the Sierra tradition (KQ5/KQ6's eye, walking man, hand and mouth),
 * drawn on a 16x16 grid and shown at twice that size so every pixel reads, with a dark outline, three-step
 * shading, a highlight and a soft one-pixel drop shadow. Rendered as crisp-edged SVG, so they stay sharp on
 * high-DPI screens. To change one, edit its grid: one character per pixel, keys in PALETTE.
 */

const PALETTE: Record<string, string> = {
  K: '#140c05', // outline
  W: '#fffaf0', // white / specular
  // skin (hand, walker)
  l: '#ffe2bd', s: '#f0bf8a', d: '#c4875a', e: '#8f5634',
  // eye
  w: '#f4f1ea', g: '#c9c3b6', B: '#5aa0ff', b: '#2d62c8', n: '#173a7a',
  // gold (walker's tunic, use-item star)
  Y: '#ffe48a', G: '#e0b440', O: '#a8781c',
  // trousers and boots
  t: '#6a4a2c', T: '#3e2a18',
  // lips
  P: '#ff9a8a', R: '#d8443c', r: '#8e1f1c',
};
const SHADOW = 'rgba(0,0,0,0.38)';

const HAND = [
  '.....KK.........',
  '....KlsK........',
  '....KlsK........',
  '....KlsK........',
  '....KlsKKK......',
  '....KlsKlsKKK...',
  '....KlsKlsKlsKK.',
  '.KK.KlsKlsKlsKsK',
  'KlsKKlsdssdssdsK',
  'KlssKlssssssssdK',
  '.KlsslssssssssdK',
  '.Klsssssssssssd K',
  '..Klssssssssssd K',
  '..Kdsssssssssd K.',
  '...Kddsssssddd K..',
  '....KKKKKKKKKK..',
];

const EYE = [
  '................',
  '................',
  '................',
  '.....KKKKKK.....',
  '...KKwwwwwwKK...',
  '..KwwwwnnnwwwK..',
  '.KwwwwnbbbnwwgK.',
  'KwwwwnbWBbbnwwgK',
  'KwwwwnbBKKbnwwgK',
  '.KgwwnbbKKbnwgK.',
  '..KggwnbbbnwgK..',
  '...KKgggggggKK..',
  '.....KKKKKKK....',
  '................',
  '................',
  '................',
];

const WALK = [
  '.....KKKKK......',
  '.....KTlsK......',
  '.....KlsdK......',
  '......KdK.......',
  '.....KYGGK......',
  '....KYGGGOK.....',
  '...KsKYGGKsK....',
  '...KsKYGOKKsK...',
  '....KKYGOK.KK...',
  '.....KttTK......',
  '....KtTKtTK.....',
  '...KtTK.KtTK....',
  '..KtTK...KtTK...',
  '..KtTK....KtTK..',
  '.KTTTK....KTTTK.',
  '.KKKKK....KKKKK.',
];

const TALK = [
  '................',
  '................',
  '................',
  '................',
  '....KKKK.KKKK...',
  '...KPRRRKRRRPK..',
  '..KPRRRRRRRRRRK.',
  '.KRRRRRRRRRRRRrK',
  'KrRKKKKKKKKKKRrK',
  'KrKWWWWWWWWWWKrK',
  '.KrKWWWWWWWWKrK.',
  '.KrrKKKKKKKKrrK.',
  '..KrRRRRRRRRrK..',
  '...KrrRRRRrrK...',
  '....KKrrrrKK....',
  '......KKKK......',
];

const USE = [
  '.......KK.......',
  '.......KK.......',
  '......KYGK......',
  '......KYGK......',
  '.....KYYGOK.....',
  '.KKKKKYWYGOKKKK.',
  'KYYYYYYWYYGGGGOK',
  '.KKOOGYYYGOKKKK.',
  '....KKGYGOK.....',
  '.....KGYGOK.....',
  '....KGOKKGOK....',
  '....KOK..KOK....',
  '...KOK....KOK...',
  '...KK......KK...',
  '................',
  '................',
];

/** One SVG per grid: a path per colour, the shadow first, offset one pixel down and right. */
function svgOf(grid: string[]): string {
  const rows = grid.map((r) => r.replace(/ /g, '').padEnd(16, '.').slice(0, 16));
  const byColour: Record<string, string> = {};
  let shadow = '';
  rows.forEach((row, y) => {
    [...row].forEach((c, x) => {
      const fill = PALETTE[c];
      if (!fill) return;
      byColour[fill] = (byColour[fill] ?? '') + `M${x} ${y}h1v1h-1z`;
      shadow += `M${x + 1} ${y + 1}h1v1h-1z`;
    });
  });
  const paths = Object.entries(byColour).map(([fill, d]) => `<path fill='${fill}' d='${d}'/>`).join('');
  return `<svg xmlns='http://www.w3.org/2000/svg' width='34' height='34' viewBox='0 0 17 17' shape-rendering='crispEdges'><path fill='${SHADOW}' d='${shadow}'/>${paths}</svg>`;
}

/** A CSS cursor value. `hot` is in grid pixels; the cursor is drawn at 2x. */
function cursorOf(grid: string[], hotX: number, hotY: number, fallback: string): string {
  return `url("data:image/svg+xml,${encodeURIComponent(svgOf(grid))}") ${hotX * 2} ${hotY * 2}, ${fallback}`;
}

export const VERB_CURSORS: Record<string, string> = {
  look: cursorOf(EYE, 8, 8, 'help'),
  move: cursorOf(WALK, 7, 15, 'crosshair'),
  hand: cursorOf(HAND, 5, 0, 'pointer'),
  talk: cursorOf(TALK, 8, 9, 'text'),
};

export const USE_ITEM_CURSOR = cursorOf(USE, 8, 6, 'crosshair');

/** The raw images (data URLs), for showing a verb's icon elsewhere (the verb nudge). */
export const VERB_ICONS: Record<string, string> = Object.fromEntries(
  Object.entries(VERB_CURSORS).map(([k, v]) => [k, v.match(/url\("([^"]+)"\)/)?.[1] ?? '']),
);

/** For previews and tests. */
export const CURSOR_SVGS = { look: svgOf(EYE), move: svgOf(WALK), hand: svgOf(HAND), talk: svgOf(TALK), use: svgOf(USE) };
