/**
 * The host's checks (docs/STEAM.md → Part 3, untrusted peers): a command from another player is played only if the
 * same click could have been made on the host's screen right now. And a guest takes a state from its host only if it
 * fits the adventure both have loaded. Nothing a peer sends ever runs as code: commands name things the adventure
 * already has, and the state is plain data the engine reads.
 */
import type { AdventureEngine, EngineSnapshot } from '../engine/AdventureEngine';
import type { Adventure } from '../engine/types';
import type { Cmd } from './protocol';
import { adventureHash } from './stateHash';

/** The question open now, as a short key: an answer names it, so an answer meant for one question is never taken as
 *  the answer to the next (two players picking the first answer of two questions in a row, or a suggestion taken
 *  after the conversation moved on). null when no question is open. */
export function dialogueKey(engine: AdventureEngine): string | null {
  const d = engine.getDialogue();
  return d ? adventureHash({ p: d.prompt, c: d.choices.map((c) => c.label) }) : null;
}

/** `dark`: the host's picture is faded to black (visual_cue fade_to_black), which takes no clicks on any screen. */
export function validateCmd(engine: AdventureEngine, cmd: Cmd, opts: { dark?: boolean } = {}): boolean {
  if (engine.isGameOver() && cmd.k !== 'skip') return false;
  // nothing in the room can be clicked through the dark, or through a close-up (a click on one closes it)
  if ((opts.dark || engine.getCloseupImage()) && (cmd.k === 'click' || cmd.k === 'walk')) return false;
  const held = () => new Set(engine.getInventoryIds());
  switch (cmd.k) {
    case 'click': {
      if (!engine.getVisibleObjects().some((o) => o.id === cmd.obj)) return false;
      if (cmd.verb === 'use_item') return !!cmd.item && held().has(cmd.item);
      return true;
    }
    case 'walk': return !!engine.getWalkArea();
    case 'combine': { const h = held(); return h.has(cmd.a) && h.has(cmd.b); }
    case 'examine': return held().has(cmd.item);
    case 'choose': {
      // a returning conversation (show_dialogue.return) the player answered as it came back on their screen, before
      // this one got to rest: it comes back here now, so the answer means the same
      if (!engine.getDialogue() && engine.hasDialogueReturn()) engine.reopenDialogue();
      const d = engine.getDialogue();
      return !!d && cmd.i < d.choices.length + (d.leave ? 1 : 0) && (cmd.q === undefined || cmd.q === dialogueKey(engine));
    }
    case 'wkey': {
      const w = engine.getActiveWidget();
      if (!w) return false;
      return cmd.i === undefined || (w.widget_type === 'keypad' && cmd.i < (w.config.keys?.length ?? 0));
    }
    case 'wsubmit': case 'wclose': case 'wclear': return !!engine.getActiveWidget();
    case 'rhythm': return engine.getActiveWidget()?.widget_type === 'rhythm';
    case 'action': return engine.getActions().some((a) => a.id === cmd.id);
    case 'back': return engine.snapshot().viewHistory.length > 0;
    case 'skip': case 'closeup': return true;
    case 'intronext': case 'introdone': case 'cutend': return true;   // the opening's beats (the session takes the last two from the host only)
    default: return false;
  }
}

const isRec = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);
const strMap = (v: unknown) => isRec(v) && Object.values(v).every((x) => typeof x === 'string');

/** Does this host state fit `adventure` (its room, items and the engine's own fields)? */
export function snapshotFits(adventure: Adventure, snap: unknown): snap is EngineSnapshot {
  if (!isRec(snap)) return false;
  const views = new Set(adventure.views.map((v) => v.id));
  const items = new Set((adventure.items ?? []).map((i) => i.id));
  if (typeof snap.view !== 'string' || !views.has(snap.view)) return false;
  if (!Array.isArray(snap.inventory) || !snap.inventory.every((i) => typeof i === 'string' && items.has(i))) return false;
  if (!Array.isArray(snap.viewHistory) || !snap.viewHistory.every((v) => typeof v === 'string' && views.has(v))) return false;
  if (!strMap(snap.flags) || !strMap(snap.objectStates)) return false;
  if (!isRec(snap.objectVisibility) || !isRec(snap.objectAnimations)) return false;
  if (typeof snap.score !== 'number' || !Number.isFinite(snap.score)) return false;
  for (const k of ['eventsFired', 'eventsActive', 'scoredIds', 'equipped'] as const) if (!Array.isArray(snap[k])) return false;
  return true;
}
