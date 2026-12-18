// Camera counts in the words: a line that says "three cameras" in a game whose security feed (view.cctv) shows two is
// a slip a player checks at once (The Harvest's round 12: "two/three cameras" in the words and the docs). Every
// number word or digit right before "camera(s)" or "feed(s)" (a "security"/"camera" in between allowed) in any line,
// description or hint must be one of the games' cctv camera counts. Only for games with a view.cctv.
const NUM = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12 };
const RX = /\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)\s+(?:(?:security|camera|video|live)\s+)?(?:cameras?|feeds?)\b/gi;

function strings(x, out = []) {
  if (typeof x === 'string') out.push(x);
  else if (Array.isArray(x)) x.forEach((y) => strings(y, out));
  else if (x && typeof x === 'object') for (const [k, v] of Object.entries(x)) if (k !== 'id' && k !== 'when') strings(v, out);
  return out;
}

export function find(s, ctx = {}) {
  const counts = new Set((s.views || []).filter((v) => Array.isArray(v.cctv?.cameras)).map((v) => v.cctv.cameras.length));
  if (!counts.size) return [];
  const prefix = ctx.prefix || '', exclude = ctx.exclude || [];
  const inView = (id) => id.startsWith(prefix) && !exclude.some((x) => id.startsWith(x));
  const views = (s.views || []).filter((v) => inView(v.id));
  const objs = new Set(views.flatMap((v) => v.objects || []));
  const texts = [...strings(views.map((v) => ({ ...v, cctv: undefined }))), ...strings((s.objects || []).filter((o) => objs.has(o.id)))];
  const out = [];
  for (const t of new Set(texts)) {
    for (const m of t.matchAll(RX)) {
      const n = NUM[m[1].toLowerCase()] ?? Number(m[1]);
      if (!counts.has(n)) out.push(`"${m[0]}" in "${t.length > 70 ? t.slice(0, 67) + '…' : t}"`);
    }
  }
  return out;
}

export function check(s, ctx = {}) {
  const f = find(s, ctx);
  if (!f.length) return [];
  const counts = [...new Set((s.views || []).filter((v) => Array.isArray(v.cctv?.cameras)).map((v) => v.cctv.cameras.length))];
  return [`camera count: ${f.length} line(s) name a number of cameras the security feed doesn't show (it has ${counts.join(' or ')}): ${f.slice(0, 4).join('; ')}${f.length > 4 ? '; …' : ''}`];
}
