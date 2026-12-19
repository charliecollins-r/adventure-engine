import { describe, it, expect } from 'vitest';
import { readFileSync, existsSync } from 'fs';
import { resolve } from 'path';
import { heroMouthMoves, type MouthLine } from './talkSignal';

const gus = { name: 'Gus', lip_sync: 'always' as const };

describe('heroMouthMoves: the hero talks only on his own lines', () => {
  it('lip_sync "always": his narration and his own quotes move it', () => {
    expect(heroMouthMoves({ text: 'Concrete. All of it.' }, gus)).toBe(true);
    expect(heroMouthMoves({ text: '"Keep going, kid."', speaker: 'Gus' }, gus)).toBe(true);
    expect(heroMouthMoves({ text: '"Me."', speaker: ' gus ' }, gus)).toBe(true);
  });
  it('a line someone else says never moves it (speaker or portrait)', () => {
    expect(heroMouthMoves({ text: '"Suit yourself."', speaker: 'Dunleavy' }, gus)).toBe(false);
    expect(heroMouthMoves({ text: '"Yard\'s open."', portrait: { image: 'p.png', name: 'Officer Dunleavy' } } as MouthLine, gus)).toBe(false);
    expect(heroMouthMoves({ text: '"Hi."', portrait: 'portraits/shoes.png' }, gus)).toBe(false);
    // a speaker with no hero name to compare with is someone else
    expect(heroMouthMoves({ text: '"Hi."', speaker: 'Grandpa' }, { lip_sync: 'always' })).toBe(false);
  });
  it('message.lip_sync overrides the rule both ways', () => {
    expect(heroMouthMoves({ text: 'I knock. "Use the phone, son."', lip_sync: false }, gus)).toBe(false);
    expect(heroMouthMoves({ text: '"Hi."', speaker: 'Dunleavy', lip_sync: true }, gus)).toBe(true);
  });
  it('radio and telepathic lines never move it', () => {
    expect(heroMouthMoves({ text: 'Relay here.', style: 'radio' }, gus)).toBe(false);
    expect(heroMouthMoves({ text: 'We are many.', style: 'telepathic' }, gus)).toBe(false);
  });
  it('default "spoken": only lines said out loud (unchanged)', () => {
    expect(heroMouthMoves({ text: 'I think about it.' }, {})).toBe(false);
    expect(heroMouthMoves({ text: '"That\'s not noise, Relay."' }, {})).toBe(true);
    expect(heroMouthMoves({ text: 'Out loud.', spoken: true }, undefined)).toBe(true);
  });
});

/** Every voiced message in the three showcases: other people's lines never move the hero's mouth. */
describe('the showcases: nobody else moves the hero\'s mouth', () => {
  const lines = (id: string) => {
    const file = resolve(__dirname, '../../adventures', id, 'adventure.json');
    if (!existsSync(file)) return null;
    const scn = JSON.parse(readFileSync(file, 'utf8'));
    const out: MouthLine[] = [];
    const walk = (x: unknown) => {
      if (Array.isArray(x)) { x.forEach(walk); return; }
      if (x && typeof x === 'object') {
        const o = x as Record<string, unknown>;
        if (o.type === 'message' && typeof o.voice === 'string') out.push(o as MouthLine);
        Object.values(o).forEach(walk);
      }
    };
    walk(scn);
    return { scn, out };
  };
  it('Blackmarsh: every line with another speaker or a portrait keeps Gus\'s mouth still; his own still move it', () => {
    const r = lines('blackmarsh'); if (!r) return;
    expect(r.scn.character.name).toBe('Gus');
    const others = r.out.filter((l) => (l.speaker && l.speaker !== 'Gus') || l.portrait);
    expect(others.length).toBeGreaterThan(50);
    for (const l of others) expect(heroMouthMoves(l, r.scn.character), l.text).toBe(false);
    // his own lines carry no name tag (a line with no speaker is the hero's); a spoken one moves his mouth
    for (const l of r.out.filter((x) => x.speaker === 'Gus')) expect(heroMouthMoves(l, r.scn.character), l.text).toBe(true);
    const his = r.out.filter((l) => !l.speaker && !l.portrait && l.style !== 'radio' && l.style !== 'telepathic' && l.lip_sync === undefined);
    expect(his.length).toBeGreaterThan(50);
    expect(his.filter((l) => heroMouthMoves(l, r.scn.character)).length).toBeGreaterThan(0);
  });
  it('The Harvest: telepathic and radio lines never move the pilot\'s mouth', () => {
    const r = lines('the-harvest'); if (!r) return;
    for (const l of r.out.filter((x) => x.style === 'telepathic' || x.style === 'radio')) expect(heroMouthMoves(l, r.scn.character)).toBe(false);
  });
});
