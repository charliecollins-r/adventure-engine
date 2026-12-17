/**
 * The cursor sets: every set's id, name, the Steam product (a DLC) that unlocks it, and its art. A set is one
 * picture for each cursor the player sees (look, move, hand, talk, and the use cursor while an item has no picture
 * of its own; setting.simple_verbs' smart click wears the hand), drawn as pixel art on a 16x16 grid, one character
 * per pixel with keys in the set's palette, and shown at twice that size (cursors.ts renders them).
 *
 * The rule (docs/STEAM.md → The store and the rules): a set is cosmetic only. It changes how the pointer looks on
 * this player's screen and, in co-op, how the others see it; it never changes what a click does.
 *
 * `product` names the Steam DLC that unlocks the set (null: free for everyone). The DLC's App ID is not here: the
 * desktop app's main process maps each product to its App ID (desktop/store.cjs PRODUCTS) and answers only for
 * those, so the page can never ask Steam about any other app. A second set for sale is one more entry here plus one
 * more product there; nothing else in the game names a set.
 *
 * Every set keeps the default's silhouettes and click points, so a look is always an eye, a hand always a hand, and
 * a click lands on the same pixel whatever set a player wears.
 */

export type CursorKind = 'look' | 'move' | 'hand' | 'talk' | 'use';
export const CURSOR_KINDS: readonly CursorKind[] = ['look', 'move', 'hand', 'talk', 'use'];

/** Where each cursor clicks, in grid pixels (the image is drawn at 2x). */
export const CURSOR_HOT: Readonly<Record<CursorKind, readonly [number, number]>> = {
  look: [8, 7], move: [7, 15], hand: [5, 0], talk: [5, 14], use: [8, 7],
};

export interface CursorArt {
  /** grid character → CSS colour ('.' and any character not here are clear) */
  palette: Record<string, string>;
  /** the one-pixel drop shadow's colour */
  shadow: string;
  grids: Record<CursorKind, readonly string[]>;
}

export interface Product {
  id: string;
  name: string;
  /** one plain sentence for the store banner and the Cursors panel */
  blurb: string;
}

export interface CursorSetDef {
  id: string;
  name: string;
  /** one plain line for the Cursors panel */
  blurb: string;
  /** the product that unlocks it (PRODUCTS), or null: free */
  product: string | null;
  art: CursorArt;
}

/** The products that unlock sets. Each one's DLC App ID is in desktop/store.cjs (the main process alone asks Steam). */
export const PRODUCTS: Readonly<Record<string, Product>> = {
  'supporter-pack': {
    id: 'supporter-pack',
    name: 'Supporter Pack',
    blurb: 'Moonsilver, a hand-drawn cursor set for every verb. It changes how your pointer looks, never how the game plays.',
  },
};

// ---- Classic: the default set, all in one classic gold ----

const CLASSIC: CursorSetDef = {
  id: 'classic',
  name: 'Classic',
  blurb: 'The pointers every game starts with, in one classic gold.',
  product: null,
  art: {
    palette: {
      K: '#140c05', // outline
      W: '#fff8dc', // highlight
      // classic gold, light to dark
      Y: '#ffe08a', G: '#e0b440', O: '#9c6c18',
    },
    shadow: 'rgba(0,0,0,0.42)',
    grids: {
      hand: [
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
      ],
      look: [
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
      ],
      move: [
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
      ],
      talk: [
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
      ],
      use: [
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
      ],
    },
  },
};

// ---- Moonsilver: the Supporter Pack. The same shapes in polished silver, each verb with its own jewel (a sapphire
// eye with lashes, an emerald-cloaked walker, a gauntlet with a gold cuff and a ruby ring, an amethyst speech
// bubble, a cut diamond for using an item), and a small gold twinkle in a corner well away from the click point.

const MOONSILVER: CursorSetDef = {
  id: 'moonsilver',
  name: 'Moonsilver',
  blurb: 'Polished silver with a jewel for each verb: sapphire, emerald, ruby, amethyst and diamond.',
  product: 'supporter-pack',
  art: {
    palette: {
      K: '#0d1018', // outline, a cool near-black
      W: '#ffffff',
      // silver, light to dark
      S: '#e9eef6', M: '#aab6c8', D: '#5c6880',
      // the jewels, light to dark
      B: '#5b95ff', b: '#1f3e9c', // sapphire
      L: '#9cf2c6', E: '#2dbf77', e: '#13683f', // emerald
      R: '#ff5a74', r: '#9c1c38', // ruby
      P: '#dcc6ff', A: '#9c6cf0', a: '#55309f', // amethyst
      // the gold trim and twinkle
      Y: '#ffe08a', g: '#e0b440', o: '#9c6c18',
    },
    shadow: 'rgba(0,0,0,0.45)',
    grids: {
      hand: [
        '.....KK......Y..',
        '....KSMK....YWY.',
        '....KSMK.....Y..',
        '....KSMK........',
        '....KSMKKK......',
        '....KRrKSMKKK...',
        '....KSMKSMKSMKK.',
        '.KK.KSMKSMKSMKMK',
        'KSMKKSMDMMDMMDMK',
        'KSMMKSMMMMMMMMDK',
        '.KSMMSMMMMMMMMDK',
        '.KSMMMMMMMMMMMDK',
        '..KSMMMMMMMMMMDK',
        '..KYYYYYYYYYYgK.',
        '...KoggggggggK..',
        '....KKKKKKKKKK..',
      ],
      look: [
        '.............Y..',
        '............YWY.',
        '....K.K..K.K.Y..',
        '....KKKKKKKK....',
        '..KKKWbbbbWKKK..',
        '.KWWWbBBBBbWWWK.',
        'KWWWbBKWKKBbWWWK',
        'KWWWbBKKKKBbWWWK',
        'KWWWbBKKKKBbWWWK',
        '.KSWWbBBBBbWWSK.',
        '..KKSSbbbbSSKK..',
        '....KKKKKKKK....',
        '................',
        '................',
        '................',
        '................',
      ],
      move: [
        '......KKK....Y..',
        '.....KSSMK..YWY.',
        '.....KSMMK...Y..',
        '......KMK.......',
        '.....KLLEK......',
        '....KLLEEeK.....',
        '...KSKLEEKeK....',
        '...KSKLEEKKeK...',
        '....KKLEeK.KK...',
        '.....KLEeK......',
        '....KSMKMDK.....',
        '...KSMK.KMDK....',
        '..KSMK...KMDK...',
        '..KSMK....KMDK..',
        '.KYYgK....KoooK.',
        '.KKKKK....KKKKK.',
      ],
      talk: [
        '..............Y.',
        '.............YWY',
        '..KKKKKKKKKKKKY.',
        '.KPPPPPPPPPPPAK.',
        'KPAAAAAAAAAAAAaK',
        'KPAAAAAAAAAAAAaK',
        'KPAWWAAWWAAWWAaK',
        'KPAWWAAWWAAWWAaK',
        'KPAAAAAAAAAAAAaK',
        'KPAAAAAAAAAAAAaK',
        '.KaaAaaaaaaaaaK.',
        '..KKAaKKKKKKKK..',
        '....KAaK........',
        '....KaK.........',
        '....KK..........',
        '................',
      ],
      use: [
        '.......KK.....Y.',
        '......KWSK...YWY',
        '.....KWSSMK...Y.',
        '....KWSKKSMK....',
        '...KWSKMMKSMK...',
        '..KWSKMSSMKSMK..',
        '.KWSKMSWWSMKSMK.',
        'KWSKMSWWWWSMKSMK',
        '.KMKMSSWWSSMKMK.',
        '..KMKMSSSSMKMK..',
        '...KMKMMMMKMK...',
        '....KMKKKKMK....',
        '.....KMMMMK.....',
        '......KMMK......',
        '.......KK.......',
        '................',
      ],
    },
  },
};

/** Every set, the default first. Add a set here (and its product in PRODUCTS and desktop/store.cjs) to sell another. */
export const CURSOR_SETS: readonly CursorSetDef[] = [CLASSIC, MOONSILVER];

export const DEFAULT_CURSOR_SET = 'classic';

const BY_ID = new Map(CURSOR_SETS.map((s) => [s.id, s]));

/** Whether `id` is a set in the catalog (only those are ever drawn: anything else is the default). */
export function isCursorSetId(id: unknown): id is string {
  return typeof id === 'string' && BY_ID.has(id);
}

/** A set by id; the default for anything not in the catalog. */
export function cursorSetDef(id: unknown): CursorSetDef {
  return (typeof id === 'string' && BY_ID.get(id)) || BY_ID.get(DEFAULT_CURSOR_SET)!;
}

/** Whether a player may wear `id`: it is in the catalog, and free or its product is owned. */
export function canWear(id: unknown, owned: ReadonlySet<string>): boolean {
  if (!isCursorSetId(id)) return false;
  const p = cursorSetDef(id).product;
  return p === null || owned.has(p);
}

/** The set this player wears: the one chosen if it may be worn (owned now: a refund drops it), else the default. */
export function wornSet(chosen: unknown, owned: ReadonlySet<string>): string {
  return canWear(chosen, owned) ? (chosen as string) : DEFAULT_CURSOR_SET;
}

/** The sets a product unlocks. */
export function setsOf(product: string): CursorSetDef[] {
  return CURSOR_SETS.filter((s) => s.product === product);
}
