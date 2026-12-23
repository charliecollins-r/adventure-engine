// A deed pose facing away from the thing it acts on (Follow the Water round 23, the builder: at the fig she stood
// under the termite nest facing left and chopped into the roots while the nest hung up and to her right). For every
// play_pose on an object's interaction whose steps are a deed (a chop, a reach, a kneel, a strike, a cut, a scoop),
// the side it faces (the pose's `facing`, or a pose prop's sheet named `…_l`/`…_r`, `flip` turning it) is checked
// against the side of the object's box from her stand spot (`walk_to`). A spot within DEAD units of the box's centre
// is under it and passes either way. `metadata.lint.deed_facing` accepts an object: `{id: why}`.
import { deep, list } from './util.mjs';

const DEED = /chop|reach|kneel|strike|cut|scoop|dig|hack/i;
const DEAD = 10;

function centreX(o) {
  const p = o.position || {};
  if (o.sprite) return p.x;   // a sprite's position is its bottom-centre
  const w = o.size?.width ?? p.width ?? 0;
  return (p.x ?? 0) + w / 2;
}

function sheetSide(p) {
  const f = p?.sprite?.file || '';
  const m = /_(l|r)\.png$/.exec(f);
  if (!m) return null;
  const side = m[1] === 'l' ? 'left' : 'right';
  return p.sprite.flip ? (side === 'left' ? 'right' : 'left') : side;
}

export function find(s) {
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const accept = s.metadata?.lint?.deed_facing || {};
  const out = [];
  for (const o of s.objects || []) {
    const wt = o.walk_to;
    if (!wt || typeof wt.x !== 'number' || accept[o.id] !== undefined) continue;
    const dx = centreX(o) - wt.x;
    if (Math.abs(dx) <= DEAD) continue;
    const want = dx < 0 ? 'left' : 'right';
    for (const it of o.interactions || []) {
      const then = Array.isArray(it.then) ? it.then : [it.then];
      for (const e of deep(then)) {
        if (e.type !== 'play_pose' || !Array.isArray(e.steps)) continue;
        for (const st of e.steps) {
          const p = st.object ? objs.get(st.object) : null;
          const name = st.sprite_set || p?.sprite?.file || st.object || '';
          if (!DEED.test(name)) continue;
          const side = st.sprite_set ? (e.facing ?? null) : (e.facing ?? sheetSide(p));
          if ((side === 'left' || side === 'right') && side !== want) {
            const key = `${o.id} (${it.verb}${it.item ? ' ' + it.item : ''}): ${st.sprite_set || st.object} faces ${side}, the thing is to her ${want}`;
            if (!out.includes(key)) out.push(key);
          }
          break;   // the first deed step sets the pose's side
        }
      }
    }
  }
  return out;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`deed facing away: a chop, reach or kneel posed facing away from the thing it acts on (turn her toward it, or move her stand spot to its other side; metadata.lint.deed_facing accepts one): ${list(f, 8)}`] : [];
}
