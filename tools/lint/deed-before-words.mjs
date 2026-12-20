// A deed shown before the words that describe it: a `show_object`/`hide_object` that runs before a later beat of a
// `sequence` whose line names that thing, so the picture jumps ahead of the words (the Marguerite's stern climax,
// round 7: the charge vanished and Sully stood pointing the instant the Morse was solved, while Ida was still saying
// "Sully's hand freezes on the charge. He turns…"). What a beat describes happens in that beat: put the deed in the
// beat whose line names it (`at_voice` for a word inside the line), never before the sequence or in an earlier beat.
// Counted: a show/hide beside a sequence (in the same effect list, so it runs as the sequence starts) of an object
// whose name (as whole words, without its article) the first beat's line says, so the words still describe it as it
// was, and a later beat's line says again, when that later beat doesn't show, hide, move or play the object itself.
// Not counted: a thing the first beat sets moving (a basket sent up the line: the deed is the start of what it says),
// a thing the first line doesn't name (a reaction to a change already shown: "the smoke's going up the chimney"), and
// what a `metadata.lint.deed_before_words` {"<object id> <verb>": "why"} or {"<object id>": "why"} accepts.
import { children, list } from './util.mjs';

/** Every effect list under an effect list, a sequence's beats included. */
function lists(es, out = []) {
  if (!Array.isArray(es)) return out;
  out.push(es);
  for (const e of es) for (const l of children(e)) lists(l, out);
  return out;
}

/** The lines said in an effect list, at any depth (messages, a dialogue's prompt, random lines). */
function lines(es, out = []) {
  for (const l of lists(es)) for (const e of l) {
    if (!e || typeof e !== 'object') continue;
    if (e.type === 'message' && typeof e.text === 'string') out.push(e.text);
    if (e.type === 'random_message') for (const m of e.messages || []) out.push(typeof m === 'string' ? m : m?.text || '');
    if (e.type === 'show_dialogue' && typeof e.prompt === 'string') out.push(e.prompt);
  }
  return out;
}

/** The objects a list shows or hides at once: at its own level or in a conditional_effect's branches (not inside a
 *  sequence, whose beats are counted by beat, nor what a delay, a pose or a traverse runs later). */
function deeds(es) {
  const out = new Set();
  (function walk(l) {
    for (const e of l || []) {
      if (!e || typeof e !== 'object') continue;
      if ((e.type === 'show_object' || e.type === 'hide_object') && e.object) out.add(e.object);
      if (e.type === 'conditional_effect') { walk(e.then); walk(e.else); }
    }
  })(es);
  return out;
}

/** The objects an effect list sets moving or playing at once (move_object, play_animation, set_animation). */
function acted(es) {
  const out = new Set();
  for (const e of es || []) if (e && ['move_object', 'play_animation', 'set_animation'].includes(e.type) && e.object) out.add(e.object);
  return out;
}

const esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** Does a line name the thing: its name, without a leading article, as whole words. */
function names(text, name) {
  const n = String(name || '').replace(/^(the|a|an)\s+/i, '').trim();
  if (n.length < 3) return false;
  return new RegExp(`(^|[^\\w'])${esc(n)}(?![\\w])`, 'i').test(text);
}

export function find(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const exclude = ctx.exclude || [];
  const ok = s.metadata?.lint?.deed_before_words || {};
  const nameOf = new Map((s.objects || []).map((o) => [o.id, o.name]));
  const inView = (id) => id.startsWith(prefix) && !exclude.some((x) => id.startsWith(x));
  const inScope = new Set((s.views || []).filter((v) => inView(v.id)).flatMap((v) => v.objects || []));
  const found = [];
  const scan = (es, where) => {
    for (const l of lists(es)) {
      for (const seq of l.filter((e) => e?.type === 'sequence')) {
        const beats = (seq.beats || []).map((b) => b?.effects || []);
        const before = deeds(l);   // beside the sequence: these run as it starts
        if (!beats.length || !before.size) continue;
        const first = lines(beats[0]);
        const moved0 = acted(beats[0]);
        for (const id of before) {
          const name = nameOf.get(id);
          // the first beat still describes the thing as it was (and doesn't set it moving: then the deed is its start)
          if (moved0.has(id) || !first.some((x) => names(x, name))) continue;
          for (let j = 1; j < beats.length; j++) {
            if (deeds(beats[j]).has(id) || acted(beats[j]).has(id)) continue;
            const t = lines(beats[j]).find((x) => names(x, name));
            if (t) { found.push(`${where}: ${id} shown/hidden before beat ${j + 1} says "${t.length > 60 ? t.slice(0, 57) + '…' : t}"`); break; }
          }
        }
      }
    }
  };
  for (const o of s.objects || []) {
    if (!inScope.has(o.id)) continue;
    for (const i of o.interactions || []) {
      const key = `${o.id} ${i.verb}${i.item ? ' ' + i.item : ''}`;
      if (!ok[key] && !ok[o.id]) scan(i.then, key);
    }
  }
  for (const ev of s.events || []) if (!ok[`event ${ev.id}`]) scan(ev.effects || ev.then, `event ${ev.id}`);
  for (const w of s.puzzle_widgets || []) if (w?.id && !ok[`widget ${w.id}`]) scan(w.on_solve, `widget ${w.id}`);
  for (const c of s.combinations || []) scan(c.then, `combination ${(c.items || []).join('+')}`);
  return [...new Set(found)];
}

export function check(s, ctx = {}) {
  const f = find(s, ctx);
  return f.length ? [`deed before its words: ${f.length} show_object/hide_object(s) run before the later beat of a sequence whose line names the thing, so the picture jumps ahead of the words; put the deed in the beat that says it (at_voice for a word inside the line); metadata.lint.deed_before_words accepts one: ${list(f, 6)}`] : [];
}
