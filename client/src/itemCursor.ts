import { useEffect, useState } from 'react';
import type { AdventureEngine } from './engine/AdventureEngine';
import { resolveAsset } from './engine/assetResolver';
import { USE_ITEM_CURSOR, useCursors } from './cursors';
import { ICON_PATHS } from './components/ItemIcon';

/** While an item is selected, the cursor is that item: its `icon_file` picture (or its built-in `icon`), drawn at
 *  44 px with a dark halo so it reads on any painting, clicking with its centre. Falls back to the use cursor while
 *  the picture loads or if it can't be drawn. */
const SIZE = 44;
const cache = new Map<string, string>();

function draw(paint: (ctx: CanvasRenderingContext2D) => void): string | null {
  try {
    const c = document.createElement('canvas');
    c.width = SIZE; c.height = SIZE;
    const ctx = c.getContext('2d');
    if (!ctx) return null;
    ctx.shadowColor = 'rgba(0,0,0,0.85)';
    ctx.shadowBlur = 3;
    paint(ctx);
    return `url("${c.toDataURL('image/png')}") ${SIZE / 2} ${SIZE / 2}, ${USE_ITEM_CURSOR.split(', ').pop()}`;
  } catch {
    return null;
  }
}

export function useItemCursor(engine: AdventureEngine, itemId: string | null): string {
  // the worn cursor set's use cursor while there is no item picture (cursorSets.ts: cosmetic only)
  const use = useCursors().use;
  const [cursor, setCursor] = useState(use);
  const adventureId = engine.getAdventure().metadata.id;
  useEffect(() => {
    if (!itemId) { setCursor(use); return; }
    const key = `${adventureId}/${itemId}`;
    const hit = cache.get(key);
    if (hit) { setCursor(hit); return; }
    setCursor(use);
    const item = engine.getAdventure().items?.find((it) => it.id === itemId);
    if (!item) return;
    let live = true;
    const done = (v: string | null) => { if (v) { cache.set(key, v); if (live) setCursor(v); } };
    if (item.icon_file) {
      const img = new Image();
      img.onload = () => done(draw((ctx) => {
        const pad = 4, box = SIZE - 2 * pad;
        const s = Math.min(box / img.width, box / img.height);
        const w = img.width * s, h = img.height * s;
        ctx.imageSmoothingQuality = 'high';
        ctx.drawImage(img, (SIZE - w) / 2, (SIZE - h) / 2, w, h);
      }));
      img.src = resolveAsset(adventureId, item.icon_file);
    } else if (item.icon && ICON_PATHS[item.icon]) {
      done(draw((ctx) => {
        ctx.translate(4, 4); ctx.scale((SIZE - 8) / 24, (SIZE - 8) / 24);
        ctx.strokeStyle = '#f0c860'; ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
        ctx.stroke(new Path2D(ICON_PATHS[item.icon!]));
      }));
    }
    return () => { live = false; };
  }, [engine, adventureId, itemId, use]);
  return cursor;
}
