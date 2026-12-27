import { describe, it, expect } from 'vitest';
import { readFileSync, existsSync } from 'fs';
import { resolve } from 'path';
import { heroMouthMoves, npcMouthNames, unnamedClipMoves, speakerAliases, npcTalkSignal, talkSignal, startMouth, type MouthLine } from './talkSignal';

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
describe('unnamedClipMoves: a clip no line names', () => {
  it('moves a lip_sync "always" hero only on the opening\'s intro_voice', () => {
    expect(unnamedClipMoves('audio/voice/intro.mp3', gus, 'audio/voice/intro.mp3')).toBe(true);
    expect(unnamedClipMoves('audio/voice/intro.mp3', { lip_sync: 'spoken' }, 'audio/voice/intro.mp3')).toBe(false);
  });
  it('never a death card\'s voice or a guard\'s patrol warning', () => {
    expect(unnamedClipMoves('audio/voice/death_shakedown.mp3', gus, 'audio/voice/intro.mp3')).toBe(false);
    expect(unnamedClipMoves('audio/voice/b5_kroll_warn.mp3', gus)).toBe(false);
  });
});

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
  it('The Wreck of the Marguerite: Teo\'s radio lines never move Ida\'s mouth', () => {
    const r = lines('wreck-of-the-marguerite'); if (!r) return;
    const radio = r.out.filter((x) => x.style === 'telepathic' || x.style === 'radio');
    expect(radio.length).toBeGreaterThan(0);
    for (const l of radio) expect(heroMouthMoves(l, r.scn.character)).toBe(false);
  });
});

describe('other people talk: a speaker\'s line moves their sprite, never the hero', () => {
  const nell = { name: 'Nell', lip_sync: 'always' as const };
  const speakers = {
    tito: { name: 'The old man', portrait: { image: 'p.png', name: 'The old man' },
      variants: [{ when: [], portrait: { image: 'p.png', name: 'Don Tito' } }] },
    boatman: { name: 'The boatman' },
  };
  it('names every alias of a setting.speakers entry', () => {
    expect(speakerAliases('tito', speakers).sort()).toEqual(['don tito', 'the old man', 'tito']);
    expect(speakerAliases('Don Tito', speakers)).toContain('tito');
    expect(speakerAliases('Shoes', speakers)).toEqual(['shoes']);
  });
  it('a hero line moves nobody else', () => {
    expect(npcMouthNames({ text: 'Water.' }, nell, speakers)).toBeNull();
    expect(npcMouthNames({ text: '"Hi."', speaker: 'Nell' }, nell, speakers)).toBeNull();
  });
  it("Tito's line moves Tito, quotation marks or not; the hero's mouth stays still", () => {
    const line = { text: 'Boil it first.', speaker: 'tito' };
    expect(heroMouthMoves(line, nell)).toBe(false);
    expect(npcMouthNames(line, nell, speakers)).toContain('don tito');
    expect(npcMouthNames({ text: 'Hm.', portrait: { name: 'The boatman' } } as MouthLine, nell, speakers)).toContain('boatman');
  });
  it('lip_sync false, spoken false, radio and telepathic keep it still', () => {
    expect(npcMouthNames({ text: '"x"', speaker: 'tito', lip_sync: false }, nell, speakers)).toBeNull();
    expect(npcMouthNames({ text: 'x', speaker: 'tito', spoken: false }, nell, speakers)).toBeNull();
    expect(npcMouthNames({ text: 'x', speaker: 'tito', style: 'radio' }, nell, speakers)).toBeNull();
    expect(npcMouthNames({ text: 'x', speaker: 'tito', style: 'telepathic' }, nell, speakers)).toBeNull();
    // lip_sync true on someone else's line is the hero's old override: his mouth, not theirs
    expect(npcMouthNames({ text: 'x', speaker: 'tito', lip_sync: true }, nell, speakers)).toBeNull();
  });
  it('a dialogue prompt with a speaker is theirs (as the player walks it: the prompt as the text)', () => {
    const prompt = { type: 'show_dialogue', prompt: 'You came down the creek?', speaker: 'tito' };
    expect(npcMouthNames({ ...(prompt as MouthLine), text: prompt.prompt }, nell, speakers)).toContain('tito');
  });
  it('the signal: openFor answers only for a sprite naming the speaker', () => {
    npcTalkSignal.set(speakerAliases('tito', speakers), 0.5);
    expect(npcTalkSignal.openFor('Don Tito')).toBe(0.5);
    expect(npcTalkSignal.openFor(['x', 'the old man'])).toBe(0.5);
    expect(npcTalkSignal.openFor('boatman')).toBeNull();
    expect(npcTalkSignal.openFor(undefined)).toBeNull();
    npcTalkSignal.set(null, null);
    expect(npcTalkSignal.openFor('tito')).toBeNull();
  });
  it('startMouth drives the hero signal for his line and only the speaker signal for theirs', () => {
    const frames: FrameRequestCallback[] = [];
    const g = globalThis as unknown as Record<string, unknown>;
    const [raf, caf] = [g.requestAnimationFrame, g.cancelAnimationFrame];
    g.requestAnimationFrame = (cb: FrameRequestCallback) => { frames.push(cb); return frames.length; };
    g.cancelAnimationFrame = () => {};
    try {
      const audio = Object.assign(new EventTarget(), { paused: false }) as unknown as HTMLAudioElement;
      const step = () => frames.splice(0).forEach((f) => f(0));
      const stopHero = startMouth(audio, () => 0.2);
      step();
      expect(talkSignal.get()).not.toBeNull();
      expect(npcTalkSignal.get()).toBeNull();
      stopHero();
      expect(talkSignal.get()).toBeNull();
      const stopTito = startMouth(audio, () => 0.2, speakerAliases('tito', speakers));
      step();
      expect(talkSignal.get()).toBeNull();
      expect(npcTalkSignal.openFor('tito')).toBeGreaterThan(0);
      expect(npcTalkSignal.openFor('boatman')).toBeNull();
      audio.dispatchEvent(new Event('ended'));
      expect(npcTalkSignal.get()).toBeNull();
      stopTito();
    } finally { g.requestAnimationFrame = raf; g.cancelAnimationFrame = caf; }
  });
});
