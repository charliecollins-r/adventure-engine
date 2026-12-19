// Reworded lines that lost their voice. Voices attach by exact text (advkit.voice.attach), so a line reworded after
// recording goes unvoiced and its clip goes unused: two warnings that are one event. pairs() matches each unused clip
// (its recorded words, from audio/voice/voices.json) with the closest unvoiced line, by the same similarity Python's
// difflib.SequenceMatcher(None, a, b).ratio() gives (ported below, autojunk included), at 0.75 or more.
// tools/advkit/voice.py --report does the same in Python. Used by tools/validate-adventure.mjs.

export const REWORDED_RATIO = 0.75;

/** difflib.SequenceMatcher(None, a, b).ratio(): 2 x matched characters / total characters. */
export function ratio(a, b) {
  const la = a.length, lb = b.length;
  if (!la && !lb) return 1;
  const b2j = new Map();
  for (let j = 0; j < lb; j++) { const c = b[j]; if (!b2j.has(c)) b2j.set(c, []); b2j.get(c).push(j); }
  if (lb >= 200) {   // difflib's autojunk: characters in more than 1% of a long b never start a match
    const ntest = Math.floor(lb / 100) + 1;
    for (const [c, js] of [...b2j]) if (js.length > ntest) b2j.delete(c);
  }
  const longest = (alo, ahi, blo, bhi) => {
    let besti = alo, bestj = blo, bestsize = 0, j2len = new Map();
    for (let i = alo; i < ahi; i++) {
      const next = new Map();
      for (const j of b2j.get(a[i]) || []) {
        if (j < blo) continue;
        if (j >= bhi) break;
        const k = (j2len.get(j - 1) || 0) + 1;
        next.set(j, k);
        if (k > bestsize) { besti = i - k + 1; bestj = j - k + 1; bestsize = k; }
      }
      j2len = next;
    }
    // extend over characters autojunk dropped (they are not junk, only not used to start a match)
    while (besti > alo && bestj > blo && a[besti - 1] === b[bestj - 1]) { besti--; bestj--; bestsize++; }
    while (besti + bestsize < ahi && bestj + bestsize < bhi && a[besti + bestsize] === b[bestj + bestsize]) bestsize++;
    return [besti, bestj, bestsize];
  };
  let matched = 0;
  const queue = [[0, la, 0, lb]];
  while (queue.length) {
    const [alo, ahi, blo, bhi] = queue.pop();
    const [i, j, k] = longest(alo, ahi, blo, bhi);
    if (!k) continue;
    matched += k;
    if (alo < i && blo < j) queue.push([alo, i, blo, j]);
    if (i + k < ahi && j + k < bhi) queue.push([i + k, ahi, j + k, bhi]);
  }
  return (2 * matched) / (la + lb);
}

const norm = (t) => String(t).replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/\s+/g, ' ').trim();

/** Every spoken line with no voice: messages, end cards (game_over reason, and the reason with each epilogue part) and
 *  hints (text and nudge). */
export function unvoicedLines(s) {
  const out = [];
  (function walk(x) {
    if (Array.isArray(x)) { x.forEach(walk); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'message' && typeof x.text === 'string' && !x.voice) out.push(x.text);
    else if (x.type === 'show_dialogue' && typeof x.prompt === 'string' && !x.voice) out.push(x.prompt);
    else if (x.type === 'random_message') (x.messages || []).forEach((m, i) => { if (typeof m === 'string' && !(x.voices || [])[i]) out.push(m); });
    else if (x.type === 'game_over' && x.voice_parts) {
      // said in turn: the reason and each part are lines of their own
      if (typeof x.reason === 'string' && !x.voice) out.push(x.reason);
      for (const p of x.epilogue || []) if (typeof p?.text === 'string' && !p.voice) out.push(p.text);
    }
    else if (x.type === 'game_over' && typeof x.reason === 'string' && !x.voice && !(x.epilogue || []).some((p) => p?.voice)) {
      // the card as composed: a take recorded for the reason with one part pairs with it when the card is split
      out.push(x.reason, ...(x.epilogue || []).filter((p) => typeof p?.text === 'string').map((p) => `${x.reason} ${p.text}`));
    }
    else if (!x.type && typeof x.text === 'string' && ('nudge' in x || 'voice' in x || 'when' in x)) {
      if (!x.voice) out.push(x.text);
      if (typeof x.nudge === 'string' && !x.nudge_voice) out.push(x.nudge);
    }
    for (const v of Object.values(x)) walk(v);
  })(s);
  return [...new Set(out)];
}

/** For each unused clip, the unvoiced line it was most likely recorded for: [{ clip, recorded, now, ratio }].
 *  `voices` is voices.json (text -> clip); `unused` the clip paths (as voices.json writes them) no line plays. */
export function pairs(s, voices, unused, min = REWORDED_RATIO) {
  const byClip = new Map();
  for (const [t, c] of Object.entries(voices || {})) { if (!byClip.has(c)) byClip.set(c, []); byClip.get(c).push(t); }
  const lines = unvoicedLines(s).map((t) => [t, norm(t)]);
  const out = [];
  for (const clip of unused) {
    let best = null;
    for (const rec of byClip.get(clip) || []) {
      const r = norm(rec);
      for (const [t, n] of lines) {
        if ((2 * Math.min(r.length, n.length)) / (r.length + n.length || 1) < min) continue;   // can't reach min
        const q = ratio(r, n);
        if (q >= min && (!best || q > best.ratio)) best = { clip, recorded: rec, now: t, ratio: q };
      }
    }
    if (best) out.push(best);
  }
  return out;
}

/** Both texts from a little before where they first differ (a shared opening is shown as "…"), at most n long. */
function around(a, b, n = 90) {
  let k = 0;
  while (k < a.length && k < b.length && a[k] === b[k]) k++;
  const from = k > 30 ? a.lastIndexOf(' ', k - 20) + 1 : 0;
  const cut = (t) => { const x = (from ? '…' : '') + t.slice(from); return x.length > n ? x.slice(0, n - 1) + '…' : x; };
  return [cut(a), cut(b)];
}

/** The message the validator prints for a pair (advkit/voice.py --report prints the same). */
export const say = (p) => {
  const [was, now] = around(p.recorded, p.now);
  return `reworded: "${was}" (clip ${p.clip}) is now "${now}" (${Math.round(p.ratio * 100)}% alike): revert the words, split the new words into their own line, or re-record`;
};
