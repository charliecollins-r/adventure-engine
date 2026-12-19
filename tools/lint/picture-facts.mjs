// metadata.lint.picture_facts: what the words say a clue picture shows, put beside a crop of that picture, so a reader
// (the review panel, the builder) checks the painting against the script instead of trusting it. Tilly, round 15:
// "Grandpa drew our round door" passed every check while the drawing showed an arched door, three rounds running.
//
//   "metadata": { "lint": { "picture_facts": {
//     "grandpas_drawing": ["a round door", "balloons red, yellow, blue, green, left to right"],   // an object: its box in its room
//     "item:grandpas_drawing": ["the round door"],                                               // an item: its icon
//     "closeups/grandpas_drawing.webp": ["the round door"] } } }                                 // a picture file, whole
//
// facts(adventure, dir) -> [{ key, facts, file, box?, error? }]; writeSheet(list, outDir) writes one crop per entry
// and index.md (the crop, then its facts), with ImageMagick's `convert`. validate-adventure.mjs --showcase writes them to
// playthrough-out/picture-facts/<adventure id>/ and the Showcase checklist lists the sheet as a row to check by eye.
// Tests: node --test tools/test/lint.test.mjs
import { existsSync, mkdirSync, writeFileSync } from 'fs';
import { join } from 'path';
import { execFileSync } from 'child_process';

/** Every picture_facts entry, resolved to a file and (for an object) its hotspot box in that file's pixels. */
export function facts(s, dir = '.') {
  const spec = s.metadata?.lint?.picture_facts;
  if (!spec || typeof spec !== 'object') return [];
  const objOf = Object.fromEntries((s.objects || []).map((o) => [o.id, o]));
  const itemOf = Object.fromEntries((s.items || []).map((i) => [i.id, i]));
  const out = [];
  for (const [key, raw] of Object.entries(spec)) {
    const list = (Array.isArray(raw) ? raw : [raw]).filter((f) => typeof f === 'string' && f.trim());
    const entry = { key, facts: list };
    if (key.startsWith('item:')) {
      const it = itemOf[key.slice(5)];
      const icon = it && it.icon_file;
      if (!it) entry.error = `no item "${key.slice(5)}"`;
      else if (!icon) entry.error = `item "${it.id}" has no icon_file`;
      else entry.file = icon;
    } else if (objOf[key]) {
      const o = objOf[key];
      const view = (s.views || []).find((v) => (v.objects || []).includes(key));
      if (o.sprite?.file) entry.file = o.sprite.file;   // a sprite: the sheet's first frame
      else if (!view?.background_file) entry.error = `object "${key}" is in no room with a background_file`;
      else { entry.file = view.background_file; entry.box = { x: o.position?.x ?? 0, y: o.position?.y ?? 0, w: o.size?.width ?? 0, h: o.size?.height ?? 0 }; }
      if (o.sprite?.file) entry.frame = { w: o.sprite.frame_width, h: o.sprite.frame_height };
    } else if (/\.(png|webp|jpe?g|gif)$/i.test(key)) entry.file = key;
    else entry.error = `"${key}" is not an object id, item:<id> or a picture file`;
    if (entry.file && !existsSync(join(dir, entry.file))) entry.error = `${entry.file} is missing`;
    if (!list.length) entry.error = entry.error || 'no facts listed';
    out.push(entry);
  }
  return out;
}

const safe = (k) => k.replace(/[^a-z0-9_.-]+/gi, '_');

/** Write a crop per entry and index.md into outDir; returns the index path. Needs ImageMagick (`convert`). */
export function writeSheet(list, dir, outDir) {
  mkdirSync(outDir, { recursive: true });
  const md = ['# Picture facts', '', 'Each picture, then what the words say it shows. Check every line against the picture; a fact the picture does not show is a re-prompt (or new words).', ''];
  for (const e of list) {
    md.push(`## ${e.key}`, '');
    if (e.error) { md.push(`(${e.error})`, ''); continue; }
    const src = join(dir, e.file), dest = join(outDir, `${safe(e.key)}.png`);
    try {
      const args = [src];
      if (e.box) {
        const [W, H] = execFileSync('identify', ['-format', '%w %h', `${src}[0]`]).toString().trim().split(/\s+/).map(Number);
        const kx = W / 960, ky = H / 720, pad = 12;
        const x = Math.max(0, Math.round((e.box.x - pad) * kx)), y = Math.max(0, Math.round((e.box.y - pad) * ky));
        const w = Math.min(W - x, Math.round((e.box.w + 2 * pad) * kx)), h = Math.min(H - y, Math.round((e.box.h + 2 * pad) * ky));
        args.push('-crop', `${w}x${h}+${x}+${y}`, '+repage');
      } else if (e.frame?.w && e.frame?.h) args.push('-crop', `${e.frame.w}x${e.frame.h}+0+0`, '+repage');
      args.push('-resize', '640x640>', dest);
      execFileSync('convert', args, { stdio: 'ignore' });
      md.push(`![${e.key}](${safe(e.key)}.png)`, '', `From ${e.file}${e.box ? ` (the hotspot box, ${e.box.w}x${e.box.h} at ${e.box.x},${e.box.y})` : ''}.`, '');
    } catch (err) { md.push(`(could not crop ${e.file}: ${String(err.message || err).split('\n')[0]})`, ''); }
    for (const f of e.facts) md.push(`- [ ] ${f}`);
    md.push('');
  }
  const index = join(outDir, 'index.md');
  writeFileSync(index, md.join('\n'));
  return index;
}
