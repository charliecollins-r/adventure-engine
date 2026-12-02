/**
 * The verb cursors: hand-placed pixel art in the Sierra tradition, all in one classic gold (an eye, a walking man,
 * a pointing hand, a speech bubble, and a sigil for using an item), drawn on a 16x16 grid and shown at twice that
 * size so every pixel reads, with a dark outline, three-step shading, a highlight and a soft one-pixel drop shadow.
 * Rendered as crisp-edged SVG, so they stay sharp on high-DPI screens. To change one, edit its grid: one character
 * per pixel, keys in PALETTE.
 */

const PALETTE: Record<string, string> = {
  K: '#140c05', // outline
  W: '#fff8dc', // highlight
  // classic gold, light to dark
  Y: '#ffe08a', G: '#e0b440', O: '#9c6c18',
};
const SHADOW = 'rgba(0,0,0,0.42)';

const HAND = [
  '.....KK.........',
  '....KYGK........',
  '....KYGK........',
  '....KYGK........',
  '....KYGKKK......',
  '....KYGKYGKKK...',
  '....KYGKYGKYGKK.',
  '.KK.KYGKYGKYGKGK',
  'KYGKKYGOGGOGGOGK',
  'KYGGKYGGGGGGGGOK',
  '.KYGGYGGGGGGGGOK',
  '.KYGGGGGGGGGGGOK',
  '..KYGGGGGGGGGGOK',
  '..KOGGGGGGGGGOK.',
  '...KOOGGGGGOOK..',
  '....KKKKKKKKKK..',
];

const EYE = [
  '................',
  '................',
  '................',
  '....KKKKKKKK....',
  '..KKKWOOOOWKKK..',
  '.KWWWOGGGGOWWWK.',
  'KWWWOGKWKKGOWWWK',
  'KWWWOGKKKKGOWWWK',
  'KWWWOGKKKKGOWWWK',
  '.KYWWOGGGGOWWYK.',
  '..KKYYOOOOYYKK..',
  '....KKKKKKKK....',
  '................',
  '................',
  '................',
  '................',
];

const WALK = [
  '......KKK.......',
  '.....KYYGK......',
  '.....KYGGK......',
  '......KGK.......',
  '.....KYYGK......',
  '....KYYGGOK.....',
  '...KYKYGGKOK....',
  '...KYKYGGKKOK...',
  '....KKYGOK.KK...',
  '.....KYGOK......',
  '....KYGKGOK.....',
  '...KYGK.KGOK....',
  '..KYGK...KGOK...',
  '..KYGK....KGOK..',
  '.KYYGK....KOOOK.',
  '.KKKKK....KKKKK.',
];

const TALK = [
  '................',
  '................',
  '..KKKKKKKKKKKK..',
  '.KYYYYYYYYYYYGK.',
  'KYGGGGGGGGGGGGOK',
  'KYGGGGGGGGGGGGOK',
  'KYGKKGGKKGGKKGOK',
  'KYGKKGGKKGGKKGOK',
  'KYGGGGGGGGGGGGOK',
  'KYGGGGGGGGGGGGOK',
  '.KOOGOOOOOOOOOK.',
  '..KKGOKKKKKKKK..',
  '....KGOK........',
  '....KOK.........',
  '....KK..........',
  '................',
];

const USE = [
  '.......KK.......',
  '......KYGK......',
  '.....KYGGOK.....',
  '....KYGKKGOK....',
  '...KYGKOOKGOK...',
  '..KYGKOGGOKGOK..',
  '.KYGKOGWWGOKGOK.',
  'KYGKOGWWWWGOKGOK',
  '.KOKOGGWWGGOKOK.',
  '..KOKOGGGGOKOK..',
  '...KOKOOOOKOK...',
  '....KOKKKKOK....',
  '.....KOOOOK.....',
  '......KOOK......',
  '.......KK.......',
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
  look: cursorOf(EYE, 8, 7, 'help'),
  move: cursorOf(WALK, 7, 15, 'crosshair'),
  hand: cursorOf(HAND, 5, 0, 'pointer'),
  talk: cursorOf(TALK, 5, 14, 'text'),
};
/** setting.simple_verbs: the one smart click wears the pointing hand. */
VERB_CURSORS.auto = VERB_CURSORS.hand;

export const USE_ITEM_CURSOR = cursorOf(USE, 8, 7, 'crosshair');

/** The raw images (data URLs), for showing a verb's icon elsewhere (the verb nudge). */
export const VERB_ICONS: Record<string, string> = Object.fromEntries(
  Object.entries(VERB_CURSORS).map(([k, v]) => [k, v.match(/url\("([^"]+)"\)/)?.[1] ?? '']),
);

/** For previews and tests. */
export const CURSOR_SVGS = { look: svgOf(EYE), move: svgOf(WALK), hand: svgOf(HAND), talk: svgOf(TALK), use: svgOf(USE) };
