import { useEffect, useRef, useState } from 'react';
import type { MeterView } from '../engine/AdventureEngine';

/**
 * The meters (adventure.meters) as a gauge the eye finds: in full screen a panel of its own at the top left that never
 * fades with the rest of the HUD, each meter a label and a row of large pips (or a bar). A meter pulses when its value
 * changes and keeps pulsing, red, while it is low (at or under its first warning) or its `alert_when` holds. Hover or focus shows a popover:
 * the value, the meter's `tip` (what it tracks and how to keep it up) or, without one, that travel uses it up.
 * `unit` is the HUD's text size in px (it scales with the picture).
 */
/** `compact`: a picture drawn small (a phone, under 760 CSS px wide): smaller words and pips and no "20/20" (the pips say
 *  it, the label and tooltip keep the number), so the panel is about 60% of its size over the room (the first-room panel
 *  on an 844x390 phone: a third of the picture's width over the Cub's tail). */
export default function MeterGauge({ meters, unit, fullscreen, compact = false }: { meters: MeterView[]; unit: number; fullscreen: boolean; compact?: boolean }) {
  const [open, setOpen] = useState<string | null>(null);
  const [flash, setFlash] = useState<Record<string, number>>({});
  const last = useRef<Record<string, number>>({});
  useEffect(() => {
    const changed: Record<string, number> = {};
    for (const m of meters) {
      const was = last.current[m.id];
      if (was !== undefined && was !== m.value) changed[m.id] = Date.now();
      last.current[m.id] = m.value;
    }
    if (Object.keys(changed).length) setFlash((f) => ({ ...f, ...changed }));
  }, [meters]);
  if (!meters.length) return null;

  const u = fullscreen ? (compact ? 12 : Math.max(14, Math.round(unit * 1.45))) : 13;   // label size: about 19px at 1080p
  const pip = Math.round(u * 0.95);
  const css = '@keyframes ae-meter-flash { 0% { transform: scale(1); } 30% { transform: scale(1.18); } 100% { transform: scale(1); } }'
    + '@keyframes ae-meter-low { 0%,100% { box-shadow: 0 0 0 0 rgba(230,80,50,0); } 50% { box-shadow: 0 0 14px 3px rgba(230,80,50,0.75); } }';
  return (
    <div data-meters style={{
      display: 'flex', flexDirection: 'column', gap: Math.round(u * 0.35), pointerEvents: 'auto',
      ...(fullscreen ? { background: 'rgba(8,8,6,0.72)', border: '1px solid rgba(160,130,70,0.6)', borderRadius: 6,
        padding: `${Math.round(u * 0.45)}px ${Math.round(u * 0.7)}px`, boxShadow: '0 2px 10px rgba(0,0,0,0.45)' } : { marginLeft: 12 }),
    }} onClick={(e) => e.stopPropagation()} onMouseDown={(e) => e.stopPropagation()}>
      <style>{css}</style>
      {meters.map((m) => {
        const low = m.value <= (m.lowAt ?? Math.ceil(m.max / 3));
        const hot = low || !!m.alert;   // low, or draining (meter.alert_when): red and pulsing either way
        const color = hot ? '#e65a3c' : (m.color ?? '#9ad0e0');
        const fresh = flash[m.id] && Date.now() - flash[m.id] < 1200;
        const pct = (100 * m.value) / Math.max(1, m.max);
        const per = Math.max(1, Math.round(m.pipValue ?? 1));
        const say = m.tip ?? (m.perMove ? `Every trip to another place uses ${m.perMove === 1 ? 'one' : m.perMove}. Keep it topped up.` : '');
        return (
          <div key={m.id} data-meter={m.id} data-value={m.value} data-low={low || undefined} data-alert={m.alert || undefined} tabIndex={0}
            aria-label={`${m.label}: ${m.value} of ${m.max}${low ? ', low' : m.alert ? ', going down' : ''}. ${say}`}
            onMouseEnter={() => setOpen(m.id)} onMouseLeave={() => setOpen((o) => (o === m.id ? null : o))}
            onFocus={() => setOpen(m.id)} onBlur={() => setOpen((o) => (o === m.id ? null : o))}
            style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: Math.round(u * 0.5), cursor: 'help', outline: 'none',
              borderRadius: 4, padding: '2px 4px', margin: '-2px -4px',
              animation: hot ? 'ae-meter-low 1.6s ease-in-out infinite' : undefined }}>
            <span style={{ fontFamily: 'Georgia, serif', fontSize: u, color: hot ? '#ff8a6a' : '#e8d8b0', minWidth: `${Math.round(u * (compact ? 3.3 : 3.6))}px`, letterSpacing: '0.5px' }}>{m.label}</span>
            <span key={fresh ? flash[m.id] : 'still'} style={{ display: 'inline-flex', gap: Math.max(2, Math.round(pip * 0.22)), alignItems: 'center',
              animation: fresh ? 'ae-meter-flash 0.6s ease-out' : undefined }}>
              {m.style === 'bar'
                ? <span style={{ display: 'inline-block', width: pip * 9, height: Math.round(pip * 0.8), border: `1px solid ${color}`, borderRadius: 3, background: 'rgba(0,0,0,0.4)' }}>
                    <span style={{ display: 'block', height: '100%', width: `${pct}%`, background: color, borderRadius: 2, transition: 'width 0.4s ease' }} />
                  </span>
                : Array.from({ length: Math.ceil(m.max / per) }, (_, i) => {
                    // a pip holds `per` points (meter.pip_value) and fills from the bottom as they go
                    const fill = Math.max(0, Math.min(1, (m.value - i * per) / Math.min(per, m.max - i * per)));
                    return (
                      <span key={i} data-pip-fill={Math.round(fill * 100)} style={{ display: 'inline-block', width: pip, height: pip, borderRadius: Math.round(pip * 0.3),
                        border: `1px solid ${fill > 0 ? 'rgba(255,255,255,0.35)' : color}`, transition: 'background 0.3s ease',
                        background: fill >= 1 ? color : fill <= 0 ? 'rgba(0,0,0,0.35)'
                          : `linear-gradient(to top, ${color} ${fill * 100}%, rgba(0,0,0,0.35) ${fill * 100}%)` }} />
                    );
                  })}
            </span>
            {!compact && <span style={{ fontFamily: 'Georgia, serif', fontSize: Math.round(u * 0.8), color: hot ? '#ff8a6a' : '#b8a888', fontVariantNumeric: 'tabular-nums' }}>{m.value}/{m.max}</span>}
            {open === m.id && (
              <div role="tooltip" data-meter-tip={m.id} style={{ position: 'absolute', left: 0, top: '100%', marginTop: Math.round(u * 0.5), zIndex: 90,
                width: Math.max(200, Math.round(u * 18)), background: 'rgba(12,10,6,0.95)', border: `1px solid ${color}`, borderRadius: 6,
                padding: `${Math.round(u * 0.5)}px ${Math.round(u * 0.7)}px`, boxShadow: '0 4px 16px rgba(0,0,0,0.6)', pointerEvents: 'none' }}>
                <div style={{ fontFamily: 'Georgia, serif', fontSize: u, color: '#f0e0b8', marginBottom: 4 }}>{m.label}: {m.value} of {m.max}{low ? ' (low!)' : m.alert ? ' (going down!)' : ''}</div>
                {say && <div style={{ fontSize: Math.round(u * 0.78), lineHeight: 1.4, color: '#d8c8a0' }}>{say}</div>}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
