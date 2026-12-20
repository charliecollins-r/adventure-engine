// Everyone who speaks on screen has a moving mouth (agent guide, Ground Rule 26). A person other than the hero who
// says voiced lines in a room where a sprite draws them needs a sprite there naming them in `sprite.speaker` with
// mouth art (`talk_overlay`, `talk` or `mouth`): the player moves that sprite's mouth on their lines and only theirs.
// Without it the face stays still while the voice plays, and the player reads it as a picture with a sound on it.
//
// A line is someone's when its `speaker` (else its portrait's `name`) isn't the hero's `character.name`; radio and
// telepathic lines, `lip_sync: false` and `spoken: false` move no mouth, so they don't count. Names match through
// `setting.speakers` (an entry's id, its `name`, its portraits' names: Follow the Water's "tito" is also "The old man"
// and "Don Tito"). A sprite draws them when its object id or name holds one of those names as a word (a leading "the"
// dropped: "Old man" draws "The old man"; `tito_sprite` draws "tito"), or it names them in `sprite.speaker` (a figure
// named otherwise, a boat with its boatman, needs `speaker` to be seen here). Lines are placed by the room of the object they belong to, a
// room's on_enter, or an event whose trigger reads view_is; a set_view before a line moves it to that room.
//
// metadata.lint.npc_mouth: { "<speaker>": "why their mouth may stay still" } accepts one (a face too small for a
// mouth, a figure seen from behind). Draw a pixel-art mouth with no new pictures: advkit.sprites.drawn_mouth_overlay.
// Warnings; class "npc-mouth", one per speaker.
import { children, condsDeep } from './util.mjs';

const norm = (x) => String(x).trim().toLowerCase();
const esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** Every name a speaker goes by (lower case), through setting.speakers. Mirrors client/src/talkSignal.ts speakerAliases. */
export function aliases(who, speakers = {}) {
  const n = norm(who);
  const out = new Set([n]);
  for (const [id, def] of Object.entries(speakers || {})) {
    const names = [id, def?.name, typeof def?.portrait === 'object' ? def.portrait?.name : null,
      ...(def?.variants || []).map((v) => (typeof v?.portrait === 'object' ? v.portrait?.name : null))]
      .filter((x) => typeof x === 'string' && x.trim()).map(norm);
    if (names.includes(n)) names.forEach((x) => out.add(x));
  }
  return [...out];
}

/** Who (other than the hero) says this effect aloud, or null. Mirrors talkSignal.ts npcMouthNames. */
function speakerOf(e, hero) {
  if (e.type !== 'message' && e.type !== 'show_dialogue') return null;
  if (typeof e.voice !== 'string' || !e.voice) return null;
  if (e.lip_sync === false || e.lip_sync === true || e.spoken === false) return null;
  if (e.style === 'radio' || e.style === 'telepathic') return null;
  const who = e.speaker || (e.portrait && typeof e.portrait === 'object' ? e.portrait.name : null);
  if (!who || !String(who).trim() || (hero && norm(who) === hero)) return null;
  return String(who);
}

const hasMouth = (sp) => !!(sp && (sp.talk_overlay || sp.talk || sp.mouth));
const spriteNames = (sp) => (sp?.speaker === undefined ? [] : (Array.isArray(sp.speaker) ? sp.speaker : [sp.speaker]).map(norm));

export function check(s, { prefix = '' } = {}) {
  const hero = s.character?.name ? norm(s.character.name) : null;
  const speakers = s.setting?.speakers || {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const views = (s.views || []).filter((v) => !prefix || v.id.startsWith(prefix));
  const roomsOf = new Map();   // object id -> views listing it
  for (const v of views) for (const id of v.objects || []) (roomsOf.get(id) || roomsOf.set(id, []).get(id)).push(v.id);

  // speaker -> view -> { lines }
  const said = new Map();
  // A set_view moves the lines after it (in its list, and the lists nested in them) to the new room: the win's
  // staging that takes the hero up the shot line to the boat speaks there, not where the click was.
  const note = (effects, rooms) => {
    for (const e of effects || []) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_view' && typeof e.view === 'string') { rooms = [e.view]; continue; }
      const who = speakerOf(e, hero);
      if (who) {
        const byView = said.get(who) || said.set(who, new Map()).get(who);
        for (const r of rooms) {
          const rec = byView.get(r) || byView.set(r, { lines: 0 }).get(r);
          rec.lines++;
        }
      }
      for (const l of children(e)) {
        note(l, rooms);
        const moved = l.filter((x) => x?.type === 'set_view' && typeof x.view === 'string').pop();
        if (moved && e.type !== 'conditional_effect') rooms = [moved.view];   // a traverse's then, a delay's chain
      }
    }
  };
  for (const o of s.objects || []) {
    const rooms = roomsOf.get(o.id);
    if (!rooms) continue;
    for (const it of o.interactions || []) note(it.then, rooms);
  }
  for (const v of views) note(v.on_enter, [v.id]);
  const inScope = new Set(views.map((v) => v.id));
  for (const ev of s.events || []) {
    const rooms = [...new Set(condsDeep(Array.isArray(ev.trigger) ? ev.trigger : [ev.trigger]).filter((c) => c?.type === 'view_is').map((c) => c.view))].filter((v) => inScope.has(v));
    if (rooms.length) note(ev.effects, rooms);
  }

  const accepted = s.metadata?.lint?.npc_mouth || {};
  const acceptedNames = new Set(Object.keys(accepted).flatMap((k) => aliases(k, speakers)));
  const out = [];
  for (const [who, byView] of said) {
    const names = aliases(who, speakers);
    if (names.some((n) => acceptedNames.has(n))) continue;
    const words = [...new Set(names.map((n) => n.replace(/^(the|a|an)\s+/, '')).filter((n) => n.length >= 3))];
    const res = words.map((w) => new RegExp(`(^|[^a-z0-9])${esc(w)}([^a-z0-9]|$)`, 'i'));
    const draws = (o) => {
      if (!o?.sprite) return false;
      if (spriteNames(o.sprite).some((n) => names.includes(n))) return true;
      const id = String(o.id).replace(/_/g, ' '), nm = String(o.name || '');
      return res.some((re) => re.test(id) || re.test(nm));
    };
    const still = [], unnamed = [];
    let lines = 0;
    for (const [vid, rec] of byView) {
      const view = (s.views || []).find((v) => v.id === vid);
      const here = (view?.objects || []).map((id) => objs.get(id)).filter(Boolean);
      const drawn = here.filter(draws);
      if (!drawn.length) continue;                                    // heard, not seen, here
      const moving = drawn.filter((o) => hasMouth(o.sprite) && spriteNames(o.sprite).some((n) => names.includes(n)));
      if (moving.length) continue;
      lines += rec.lines;
      still.push(`${vid} (${drawn.map((o) => o.id).slice(0, 3).join(', ')})`);
      for (const o of drawn) if (hasMouth(o.sprite) && !spriteNames(o.sprite).length) unnamed.push(o.id);
    }
    if (!still.length) continue;
    const tip = unnamed.length
      ? `${[...new Set(unnamed)].slice(0, 3).join(', ')} has mouth art but no sprite.speaker, so it moves on the hero's lines instead: add "speaker": ${JSON.stringify(who)}`
      : `give their sprite "speaker": ${JSON.stringify(who)} and a talk_overlay (pixel art with no new pictures: advkit.sprites.drawn_mouth_overlay)`;
    out.push(`npc mouth: ${who} says ${lines} voiced line(s) on screen in ${still.slice(0, 4).join('; ')}${still.length > 4 ? `; … ${still.length - 4} more` : ''} and no sprite there moves its mouth with them: ${tip}, or accept it in metadata.lint.npc_mouth with a reason (Ground Rule 26; ADVENTURE_SCHEMA → Lip movement for other people)`);
  }
  return out;
}
