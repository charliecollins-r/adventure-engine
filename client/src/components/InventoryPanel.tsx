import { useState, type CSSProperties } from 'react';
import type { Item } from '../engine/types';
import { resolveAsset } from '../engine/assetResolver';
import { ItemIcon } from './ItemIcon';
import { trayNamePx } from '../itemTray';

interface InventoryPanelProps {
  items: Item[];
  selectedItem: string | null;
  adventureId: string;
  onItemSelect: (itemId: string) => void;
  onItemExamine: (itemId: string) => void;
  /** Show the "click two items to combine" tip (until the player has combined something once). */
  showCombineTip?: boolean;
  /** One item per row (the full-screen column on the right edge). */
  vertical?: boolean;
  /** The strip's icon size in px (default about 4x labelPx). */
  iconPx?: number;
  /** Full screen: the strip's item names in px (scaled with the picture by the player). Default 12. */
  labelPx?: number;
  /** With `vertical` (the full-screen strip's buttons): lay them out in a row that wraps, centred, its names flying out
   *  above (the tray in the bar under the picture, itemTray.ts); `"column"`: a column in the bar right of the picture,
   *  wrapping to the right, away from the picture. */
  outside?: 'row' | 'column';
}

function itemStyle(selected: boolean, hovered: boolean, combineTarget = false): CSSProperties {
  return {
    display: 'inline-flex',
    alignItems: 'center',
    padding: '3px 9px',
    fontSize: '12px',
    fontFamily: '"Georgia", serif',
    color: selected ? '#e0c040' : '#c0a030',
    backgroundColor: selected
      ? 'rgba(42, 34, 24, 0.8)'
      : hovered
        ? 'rgba(32, 26, 16, 0.6)'
        : 'transparent',
    border: selected ? '1px solid #c0a030' : combineTarget && hovered ? '1px dashed #e0c040' : '1px solid rgba(42, 34, 24, 0.4)',
    borderRadius: '3px',
    cursor: 'pointer',
    whiteSpace: 'nowrap',
    flexShrink: 0,
    transition: 'all 0.15s ease',
  };
}

export function InventoryPanel({
  items,
  selectedItem,
  adventureId,
  onItemSelect,
  onItemExamine,
  showCombineTip,
  vertical,
  labelPx = 12,
  iconPx,
  outside,
}: InventoryPanelProps) {
  // full-screen strip: icons grow with the picture (about 4x the label size, 48 px at a 12 px label); the strip folds away
  const stripIcon = iconPx ?? Math.max(44, Math.round(labelPx * 4));
  // the button's width (trayButtonSize agrees); the name has this less 10 px (button and chip padding) to wrap in
  const stripButtonW = Math.max(78, Math.round(labelPx * 6.6), stripIcon + 18);
  // one name size for the whole tray: the size the name needing the most room takes (trayNamePx)
  const namePx = trayNamePx(items.map((i) => i.name), Math.round(labelPx * 1.45), stripButtonW - 10);
  const [hovered, setHovered] = useState<string | null>(null);
  const selected = items.find((it) => it.id === selectedItem) ?? null;

  return (
    <div
      data-item-strip={vertical || undefined}
      style={{
        // Wrap onto more rows instead of scrolling sideways, so every item is always in view.
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        gap: '6px',
        padding: '6px 16px',
        // many items grow a second column to the left rather than scrolling (a scroll box would clip the names)
        ...(vertical ? { flexDirection: 'column' as const, flexWrap: 'wrap-reverse' as const, alignContent: 'flex-end', alignItems: 'stretch', padding: '6px', gap: '4px', maxHeight: '100%',
          // the strip's box can be wider than its columns of items: only the items themselves take clicks, the room behind stays clickable
          pointerEvents: 'none' as const } : {}),
        ...(vertical && outside === 'row' ? { flexDirection: 'row' as const, flexWrap: 'wrap' as const, justifyContent: 'center', alignContent: 'flex-start', alignItems: 'stretch', maxHeight: 'none' } : {}),
        ...(vertical && outside === 'column' ? { flexWrap: 'wrap' as const, alignContent: 'flex-start', maxHeight: 'none', height: '100%' } : {}),
      }}
    >
      {/* the strip sits over the picture's right edge: partly see-through until the mouse is on it, so people standing there show through */}
      {vertical && <style>{STRIP_CSS}</style>}
      {items.length === 0 ? (
        <span
          style={{
            fontSize: '12px',
            fontFamily: '"Georgia", serif',
            color: '#4a3a2a',
            fontStyle: 'italic',
          }}
        >
          No items yet
        </span>
      ) : (
        <>
        {selected && !vertical && (
          <span data-using-item style={styles.using}>
            Using <b style={{ color: '#e0c040' }}>{selected.name}</b>: click something in the room, or another item to combine.
          </span>
        )}
        {items.map((item) => {
          const combineTarget = !!selected && selected.id !== item.id;
          return (
          <button
            key={item.id}
            data-item-id={item.id}
            style={{ ...itemStyle(selectedItem === item.id, hovered === item.id, combineTarget), ...(vertical ? {
              position: 'relative', pointerEvents: 'auto', flexDirection: 'column', justifyContent: 'flex-start', width: stripButtonW, padding: '4px 3px 3px', gap: 2,
              backgroundColor: selectedItem === item.id ? 'rgba(90, 70, 24, 0.85)' : hovered === item.id ? 'rgba(40, 32, 18, 0.8)' : 'rgba(10, 9, 7, 0.7)',
            } : {}) }}
            onClick={() => onItemSelect(item.id)}
            onDoubleClick={() => onItemExamine(item.id)}
            onContextMenu={(e) => {
              e.preventDefault();
              onItemExamine(item.id);
            }}
            onMouseEnter={() => setHovered(item.id)}
            onMouseLeave={() => setHovered(null)}
            title={combineTarget ? `${item.name} — combine with ${selected!.name}` : `${item.name} — right-click to examine`}
            data-combine-target={combineTarget || undefined}
          >
            {combineTarget && <span style={vertical ? { ...styles.plus, position: 'absolute', top: 1, left: 4, margin: 0 } : styles.plus} aria-hidden="true">+</span>}
            {item.icon_file ? (
              <img
                src={resolveAsset(adventureId, item.icon_file)}
                alt={item.name}
                style={{
                  height: vertical ? `${stripIcon}px` : '26px',
                  width: 'auto',
                  marginRight: vertical ? 0 : '6px',
                  verticalAlign: 'middle',
                  imageRendering: 'auto',
                  // the strip's icons sit over the painting: a dark rim round each keeps a grey icon (the Lighter) off
                  // pale bark or a lit wall (Follow the Water's first-room panel, round 2: it nearly vanished at 1920)
                  filter: [selectedItem === item.id ? 'brightness(1.3)' : '', vertical ? STRIP_ICON_RIM : ''].filter(Boolean).join(' ') || 'none',
                }}
              />
            ) : (
              <ItemIcon icon={item.icon} size={vertical ? stripIcon : 22} style={{ marginRight: vertical ? 0 : '4px' }} />
            )}
            {!vertical && item.name}
            {/* a short name under every icon, so items can be told apart at a glance (two lines at most) */}
            {vertical && <span data-item-name style={{ ...styles.stripName, fontSize: `${namePx}px` }}>{item.name}</span>}
            {/* the full name (and what a click will do) slides out to the left on hover; the selected item's
                "Using X" sits at the top centre of the picture instead (AdventurePlayer), clear of the room */}
            {/* the selected item has no flyout: its "Using X" is already at the top centre (one label, never two) */}
            {vertical && hovered === item.id && selectedItem !== item.id && (
              <span data-item-label style={{ ...styles.flyout, ...(outside === 'row' ? styles.flyoutUp : null), fontSize: `${Math.round(labelPx * 1.3)}px` }}>
                {combineTarget ? `${item.name}: combine with ${selected!.name}` : item.name}
              </span>
            )}
          </button>
          );
        })}
        {!selected && showCombineTip && items.length >= 2 && !vertical && (
          <span data-combine-tip style={styles.tip}>Click an item to use it. Click two items to combine them.</span>
        )}
        </>
      )}
    </div>
  );
}

const STRIP_ICON_RIM = 'drop-shadow(0 0 1.5px rgba(0, 0, 0, 0.95)) drop-shadow(0 1px 2px rgba(0, 0, 0, 0.8))';

const STRIP_CSS =
  '[data-item-strip] { opacity: 0.85; transition: opacity 0.3s ease; }' +
  '[data-item-strip]:hover { opacity: 1; }';

const styles: Record<string, CSSProperties> = {
  using: { fontSize: '12px', fontFamily: '"Georgia", serif', color: '#b8a070', flexBasis: '100%' },
  plus: { color: '#e0c040', fontWeight: 'bold', marginRight: '4px', fontSize: '13px' },
  flyout: {
    position: 'absolute', right: 'calc(100% + 8px)', top: '50%', transform: 'translateY(-50%)', whiteSpace: 'nowrap', pointerEvents: 'none',
    background: 'rgba(10, 9, 7, 0.9)', border: '1px solid rgba(120, 100, 60, 0.5)', borderRadius: '4px', padding: '4px 10px',
    fontSize: '13px', fontFamily: '"Georgia", serif', color: '#e0c060',
  },
  // the tray under the picture: the name flies out above the button (a column right of the picture keeps the left)
  flyoutUp: { right: 'auto', left: '50%', top: 'auto', bottom: 'calc(100% + 6px)', transform: 'translateX(-50%)' },
  stripName: {
    display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden', textOverflow: 'ellipsis',
    width: '100%', whiteSpace: 'normal', textAlign: 'center', lineHeight: 1.15, wordBreak: 'normal', overflowWrap: 'normal',
    // wraps only at spaces: a word too long for the button gets a smaller font (stripNamePx), never a break mid-word
    fontSize: '12px', fontFamily: '"Georgia", serif', color: '#f0dc96', textShadow: '0 1px 2px #000, 0 0 3px #000',
    // a dark chip behind the name: the strip sits over the picture, often over pale walls
    background: 'rgba(8, 7, 5, 0.8)', borderRadius: '3px', padding: '1px 2px',
  },
  tip: { fontSize: '11px', fontFamily: '"Georgia", serif', color: '#6a5a40', fontStyle: 'italic', flexBasis: '100%' },
};
