import type { CSSProperties, ReactNode } from 'react';
import { VERB_ICONS } from '../cursors';
import type { Clip } from './BuildClips';

/**
 * The gallery's diagrams: small animated drawings for the features footage can't show well (a meter draining, a
 * cycle's phases, first match against last match). Each is drawn in a 480x270 box (an SVG viewBox, so it scales with
 * its tile) from the tile's own data, which tools/make-build-clips.mjs reads from the scenario: the lines, names and
 * numbers are the game's own. Pure CSS animation, paused while off screen (`play`), still under reduced motion.
 */

type Data = Record<string, unknown>;
const GOLD = '#f2c86b', INK = '#f6efe1', DIM = '#b7ab97', SAGE = '#b3c48e', CLAY = '#e0907a', LAV = '#c3a8d6';
const MONO = 'ui-monospace, Menlo, monospace';
const UI = 'Inter, system-ui, sans-serif';

/** HTML text inside the SVG, so it wraps (sizes are in the 480x270 units). */
function Txt({ x, y, w, h, size = 13, color = INK, mono, align = 'left', children, cls, style }: {
  x: number; y: number; w: number; h: number; size?: number; color?: string; mono?: boolean; align?: 'left' | 'center' | 'right';
  children: ReactNode; cls?: string; style?: CSSProperties;
}) {
  return (
    <foreignObject x={x} y={y} width={w} height={h} className={cls} style={style}>
      <div style={{ fontFamily: mono ? MONO : UI, fontSize: size, lineHeight: 1.3, color, textAlign: align, whiteSpace: 'pre-line', overflow: 'hidden', height: '100%' }}>{children}</div>
    </foreignObject>
  );
}
const cut = (s: unknown, n: number) => { const t = String(s ?? ''); return t.length > n ? `${t.slice(0, n - 1).trimEnd()}…` : t; };
/** A little person, standing at (x, y) (his feet). */
const Figure = ({ x, y, color = INK, s = 1 }: { x: number; y: number; color?: string; s?: number }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <circle cx={0} cy={-46} r={8} fill={color} />
    <rect x={-8} y={-37} width={16} height={24} rx={4} fill={color} />
    <rect x={-7} y={-14} width={5} height={14} rx={2} fill={color} /><rect x={2} y={-14} width={5} height={14} rx={2} fill={color} />
  </g>
);

/** The verb's cursor, or a little clock for something the game does on its own (an event, a view's entry). */
function VerbMark({ verb, x, y, size = 34 }: { verb?: unknown; x: number; y: number; size?: number }) {
  const v = verb === 'use_item' ? 'hand' : String(verb ?? '');
  if (v in VERB_ICONS) return <image href={VERB_ICONS[v as keyof typeof VERB_ICONS]} x={x} y={y} width={size} height={size} style={{ imageRendering: 'pixelated' }} />;
  return (
    <g transform={`translate(${x + size / 2} ${y + size / 2})`}>
      <circle r={size / 2 - 2} fill="none" stroke={DIM} strokeWidth={2.5} />
      <line x1={0} y1={0} x2={0} y2={-size / 3} stroke={DIM} strokeWidth={2.5} /><line x1={0} y1={0} x2={size / 4} y2={0} stroke={DIM} strokeWidth={2.5} />
    </g>
  );
}
/** A rounded box with a line of text in it. */
const Box = ({ x, y, w, h, stroke, fill, children, size = 12.5, mono, color = INK, cls, style }: {
  x: number; y: number; w: number; h: number; stroke: string; fill: string; children: ReactNode; size?: number; mono?: boolean; color?: string; cls?: string; style?: CSSProperties;
}) => (
  <g className={cls} style={style}>
    <rect x={x} y={y} width={w} height={h} rx={7} fill={fill} stroke={stroke} strokeWidth={1.5} />
    <foreignObject x={x + 6} y={y + 2} width={w - 12} height={h - 4}>
      <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontFamily: mono ? MONO : UI, fontSize: size, lineHeight: 1.2, color, overflow: 'hidden' }}>{children}</div>
    </foreignObject>
  </g>
);
const Arrow = ({ x1, y1, x2, y2, color = DIM, cls }: { x1: number; y1: number; x2: number; y2: number; color?: string; cls?: string }) => {
  const a = Math.atan2(y2 - y1, x2 - x1), h = 7;
  return (
    <g className={cls}>
      <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={color} strokeWidth={2} />
      <path d={`M${x2} ${y2} L${x2 - h * Math.cos(a - 0.45)} ${y2 - h * Math.sin(a - 0.45)} L${x2 - h * Math.cos(a + 0.45)} ${y2 - h * Math.sin(a + 0.45)} Z`} fill={color} />
    </g>
  );
};

const DEMOS: Record<string, (d: Data, t: Clip) => ReactNode> = {
  // an effect: a click on a thing (or the game itself) → the effect with its fields → what the player sees
  fx: (d) => (
    <>
      <VerbMark verb={d.verb} x={26} y={40} />
      <Txt x={68} y={38} w={170} h={20} size={11} mono color={GOLD}>{String(d.verb ?? '')}</Txt>
      <Txt x={68} y={54} w={190} h={40} size={14}>{cut(d.obj, 40)}{d.item ? <span style={{ color: DIM }}>{` ← ${cut(d.item, 26)}`}</span> : null}</Txt>
      <Arrow x1={60} y1={98} x2={60} y2={124} cls="dm-s2" />
      <Box x={26} y={128} w={428} h={50} stroke={GOLD} fill="rgba(242,200,107,0.13)" cls="dm-s2" mono size={11.5} color={DIM}>
        <span><span style={{ color: GOLD, fontSize: 17, fontWeight: 700 }}>{String(d.type)}</span><br />{cut(d.args, 70)}</span>
      </Box>
      {d.line ? <Txt x={26} y={192} w={428} h={60} size={13.5} cls="dm-s3" style={{ fontStyle: 'italic' }}>{`“${cut(d.line, 130)}”`}</Txt> : null}
    </>
  ),
  // a condition: the same click answered two ways, as the condition holds or not
  cond: (d) => (
    <>
      {d.verb ? <VerbMark verb={d.verb} x={24} y={22} size={28} /> : null}
      <Txt x={d.verb ? 58 : 24} y={26} w={300} h={22} size={13} color={DIM}>{d.obj ? cut(d.obj, 40) : 'when it holds…'}</Txt>
      <Box x={24} y={56} w={300} h={40} stroke={LAV} fill="rgba(195,168,214,0.16)" mono size={13}>{cut(d.cond, 38)}</Box>
      <g className="dm-a"><rect x={336} y={60} width={58} height={32} rx={16} fill="rgba(179,196,142,0.3)" stroke={SAGE} /><Txt x={336} y={66} w={58} h={22} size={13} align="center" color={SAGE}>true</Txt></g>
      <g className="dm-b"><rect x={400} y={60} width={58} height={32} rx={16} fill="rgba(224,144,122,0.25)" stroke={CLAY} /><Txt x={400} y={66} w={58} h={22} size={13} align="center" color={CLAY}>false</Txt></g>
      <g className="dm-a">
        <Txt x={24} y={110} w={80} h={18} size={11} mono color={SAGE}>holds</Txt>
        <Txt x={24} y={126} w={432} h={56} size={13} style={{ fontStyle: 'italic' }}>{d.yes ? `“${cut(d.yes, 110)}”` : 'its effects run'}</Txt>
      </g>
      <g className="dm-b">
        <Txt x={24} y={186} w={80} h={18} size={11} mono color={CLAY}>otherwise</Txt>
        <Txt x={24} y={202} w={432} h={56} size={13} style={{ fontStyle: d.no ? 'italic' : 'normal' }} color={d.no ? INK : DIM}>{d.no ? `“${cut(d.no, 110)}”` : 'the next interaction answers instead'}</Txt>
      </g>
    </>
  ),
  // a puzzle pattern's shape: rows of steps that run into one end (alt: two ways to it, lit in turn)
  pattern: (d) => {
    const rows = (d.rows as string[][]) ?? [];
    const top = 34, bottom = 236, rowH = Math.min(62, (bottom - top) / Math.max(1, rows.length));
    const y0 = (top + bottom) / 2 - (rowH * rows.length) / 2;
    const endY = (top + bottom) / 2, endX = 344, endW = 120, h = Math.min(46, rowH - 12);
    let step = 0;
    return (
      <>
        <text x={466} y={258} textAnchor="end" fontFamily={UI} fontSize={44} fontWeight={800} fill="rgba(255,240,210,0.07)">{`#${d.n}`}</text>
        {rows.map((row, r) => {
          const cy = y0 + rowH * r + rowH / 2, gap = 22, w = (300 - gap * (row.length - 1)) / row.length;
          const cls = d.alt ? (r % 2 ? 'dm-b' : 'dm-a') : undefined;
          return (
            <g key={r} className={cls}>
              {row.map((label, k) => {
                const x = 20 + k * (w + gap), delay = step++ * 0.9;
                return (
                  <g key={k}>
                    {k > 0 && <Arrow x1={x - gap + 2} y1={cy} x2={x - 3} y2={cy} />}
                    <Box x={x} y={cy - h / 2} w={w} h={h} stroke={r % 2 && d.alt ? CLAY : SAGE} fill="rgba(255,255,255,0.05)" size={row.length > 3 ? 10.5 : 12}
                      cls={d.alt ? undefined : 'dm-lit'} style={d.alt ? undefined : { animationDelay: `${delay}s` }}>{label}</Box>
                  </g>
                );
              })}
              <Arrow x1={320} y1={cy} x2={endX - 4} y2={endY + (cy - endY) * 0.25} />
            </g>
          );
        })}
        <Box x={endX} y={endY - 28} w={endW} h={56} stroke={GOLD} fill="rgba(242,200,107,0.16)" size={13} color={GOLD}>{String(d.end ?? '')}</Box>
      </>
    );
  },
  range: (d) => (
    <>
      <line x1={20} y1={215} x2={460} y2={215} stroke="rgba(255,255,255,0.18)" strokeWidth={2} />
      <circle cx={380} cy={205} r={Number(d.look) / 2.2} fill="rgba(242,200,107,0.07)" stroke={GOLD} strokeDasharray="5 5" />
      <circle cx={380} cy={205} r={Number(d.talk) / 2.2} fill="none" stroke={LAV} strokeDasharray="3 4" />
      <rect x={366} y={150} width={28} height={55} rx={6} fill="#6d5a48" /><circle cx={380} cy={140} r={11} fill="#8a7460" />
      <Txt x={330} y={110} w={100} h={18} size={12} color={DIM} align="center">{String(d.name)}</Txt>
      <g className="dm-walk"><Figure x={70} y={215} color={SAGE} /></g>
      <image href={VERB_ICONS.look} x={372} y={160} width={26} height={26} className="dm-blink" style={{ imageRendering: 'pixelated' }} />
      <g className="dm-late"><rect x={150} y={44} width={190} height={34} rx={8} fill="rgba(0,0,0,0.55)" stroke={GOLD} />
        <Txt x={156} y={52} w={180} h={22} size={12.5} align="center">walks into range, then looks</Txt></g>
      <Txt x={20} y={232} w={440} h={20} size={12} mono color={DIM}>{`look_range: ${d.look}   talk_range: ${d.talk}`}</Txt>
    </>
  ),
  sequence: (d) => {
    const beats = (d.beats as { wait: number; after_voice: boolean; line: string; closeup: boolean }[]) ?? [];
    return (
      <>
        {beats.map((b, i) => (
          <g key={i}>
            <Txt x={20} y={44 + i * 82} w={90} h={36} size={12} mono color={GOLD}>{`beat ${i + 1}`}<br /><span style={{ color: DIM }}>{i === 0 ? 'at once' : `${b.after_voice ? 'after the voice' : ''} + ${b.wait} s`}</span></Txt>
            <rect x={i === 0 ? 120 : 300} y={44 + i * 82} width={i === 0 ? 170 : 150} height={26} rx={5} fill={i === 0 ? 'rgba(195,168,214,0.35)' : 'rgba(179,196,142,0.35)'} stroke={i === 0 ? LAV : SAGE} />
            <Txt x={(i === 0 ? 126 : 306)} y={49 + i * 82} w={i === 0 ? 160 : 140} h={20} size={11} mono>{b.closeup ? 'close-up + voice' : 'voice'}</Txt>
            <Txt x={120} y={74 + i * 82} w={340} h={34} size={11.5} color={DIM}>{cut(b.line, 92)}</Txt>
          </g>
        ))}
        <line x1={290} y1={40} x2={290} y2={230} stroke="rgba(255,255,255,0.25)" strokeDasharray="3 4" />
        <g className="dm-playhead"><line x1={120} y1={34} x2={120} y2={236} stroke={GOLD} strokeWidth={2} /><circle cx={120} cy={34} r={4} fill={GOLD} /></g>
        <Txt x={20} y={240} w={440} h={20} size={11.5} color={DIM}>Re-record a line and the next beat moves with it.</Txt>
      </>
    );
  },
  fallbacks: (d) => {
    const lines = (d.lines as { verb: string; line: string }[]) ?? [];
    return (
      <>
        {lines.map((l, i) => (
          <g key={i} className="dm-step" style={{ animationDelay: `${i * 1.6}s` }}>
            <image href={VERB_ICONS[l.verb === 'use_item' ? 'hand' : l.verb]} x={24} y={30 + i * 56} width={30} height={30} style={{ imageRendering: 'pixelated' }} />
            <Txt x={62} y={28 + i * 56} w={70} h={18} size={11} mono color={GOLD}>{l.verb}</Txt>
            <Txt x={62} y={44 + i * 56} w={400} h={22} size={13.5}>{`“${l.line}”`}</Txt>
          </g>
        ))}
      </>
    );
  },
  branch: (d) => (
    <>
      <Txt x={20} y={22} w={440} h={22} size={12} mono color={DIM} align="center">{`when: ${((d.flags as string[]) ?? []).join(' · ')}`}</Txt>
      <rect x={190} y={48} width={100} height={30} rx={15} fill="rgba(242,200,107,0.16)" stroke={GOLD} />
      <Txt x={190} y={55} w={100} h={20} size={12} mono align="center">yard, on enter</Txt>
      <path d="M240 78 C240 110 120 100 120 130" stroke={SAGE} strokeWidth={2.5} fill="none" className="dm-a" />
      <path d="M240 78 C240 110 360 100 360 130" stroke={CLAY} strokeWidth={2.5} fill="none" className="dm-b" />
      <g className="dm-a"><rect x={24} y={130} width={200} height={92} rx={10} fill="rgba(179,196,142,0.14)" stroke={SAGE} />
        <Txt x={34} y={138} w={180} h={20} size={11} mono color={SAGE}>then (bribed)</Txt><Txt x={34} y={158} w={180} h={60} size={13}>{cut(d.yes, 80)}</Txt></g>
      <g className="dm-b"><rect x={256} y={130} width={200} height={92} rx={10} fill="rgba(224,144,122,0.14)" stroke={CLAY} />
        <Txt x={266} y={138} w={180} h={20} size={11} mono color={CLAY}>else</Txt><Txt x={266} y={158} w={180} h={60} size={13}>{cut(d.no, 80)}</Txt></g>
      <Txt x={20} y={236} w={440} h={20} size={11.5} color={DIM} align="center">The same yard, two different afternoons.</Txt>
    </>
  ),
  combine: (d, t) => {
    const [a, b, c] = t.icons ?? [];
    return (
      <>
        {a && <g className="dm-in-l"><image href={a.src} x={70} y={60} width={90} height={90} /><Txt x={40} y={152} w={150} h={18} size={12} align="center" color={DIM} cls="dm-out">{a.name}</Txt></g>}
        {b && <g className="dm-in-r"><image href={b.src} x={320} y={60} width={90} height={90} /><Txt x={290} y={152} w={150} h={18} size={12} align="center" color={DIM} cls="dm-out">{b.name}</Txt></g>}
        <circle cx={240} cy={105} r={46} fill="rgba(242,200,107,0.25)" className="dm-flash" />
        {c && <g className="dm-pop"><image href={c.src} x={190} y={55} width={100} height={100} /><Txt x={140} y={156} w={200} h={18} size={13} align="center" color={GOLD}>{c.name}</Txt></g>}
        <Txt x={30} y={190} w={420} h={60} size={12.5} align="center" cls="dm-pop">{`“${cut(d.line, 118)}”`}</Txt>
      </>
    );
  },
  items: (d, t) => {
    const icons = t.icons ?? [];
    return (
      <>
        <rect x={60} y={196} width={360} height={58} rx={10} fill="rgba(0,0,0,0.5)" stroke="rgba(255,240,210,0.2)" />
        {icons.map((ic, i) => (
          <g key={ic.id} className="dm-drop" style={{ animationDelay: `${i * 0.6}s` }}>
            <image href={ic.src} x={78 + i * 86} y={201} width={48} height={48} />
          </g>
        ))}
        <rect x={74} y={197} width={56} height={56} rx={8} fill="none" stroke={GOLD} strokeWidth={2} className="dm-late" />
        <rect x={300} y={40} width={120} height={84} rx={10} fill="rgba(179,196,142,0.12)" stroke={SAGE} strokeDasharray="4 4" />
        <Txt x={300} y={72} w={120} h={20} size={12.5} align="center" color={SAGE}>{String(d.target ?? '')}</Txt>
        <g className="dm-carry"><image href={icons[0]?.src} x={92} y={200} width={34} height={34} /></g>
        <Txt x={40} y={132} w={250} h={60} size={12} cls="dm-late">{`use_item: ${icons[0]?.id} → “${cut(d.line, 70)}”`}</Txt>
      </>
    );
  },
  score: (d) => {
    const fmt = (s: string, score: number, bonus: number) => s.replace('{score}', String(score)).replace('{max}', String(d.max)).replace('{bonus}', String(bonus)).replace('{max_bonus}', String(d.bonus));
    const steps = [3, 9, 14, 20];
    return (
      <>
        <rect x={60} y={110} width={360} height={14} rx={7} fill="rgba(255,255,255,0.1)" />
        <rect x={60} y={110} width={360} height={14} rx={7} fill={GOLD} className="dm-fill" />
        {steps.map((n, i) => (
          <Txt key={n} x={60} y={50} w={360} h={44} size={26} align="center" cls="dm-step4" style={{ animationDelay: `${i * 1.5}s` }}>{fmt(String(d.score_format), n, 0)}</Txt>
        ))}
        <Txt x={60} y={140} w={360} h={24} size={15} align="center" color={LAV} cls="dm-late">{fmt(String(d.bonus_format), 20, 2)}</Txt>
        <Txt x={30} y={196} w={420} h={50} size={12} align="center" color={DIM}>{`add_score once per id · bonus: true sits outside max_score (${d.max}) · max_bonus ${d.bonus}`}</Txt>
      </>
    );
  },
  states: (d) => {
    const st = (d.states as string[]) ?? [];
    return (
      <>
        <rect x={180} y={40} width={120} height={170} rx={60} fill="#4a3424" stroke="#8a6a48" strokeWidth={4} />
        <g className="dm-door"><rect x={192} y={52} width={96} height={146} rx={48} fill="#7a5638" /><circle cx={270} cy={130} r={6} fill={GOLD} /></g>
        {st.map((s, i) => (
          <g key={s} className="dm-step3" style={{ animationDelay: `${i * 2}s` }}>
            <rect x={330} y={100} width={120} height={32} rx={16} fill="rgba(0,0,0,0.6)" stroke={[CLAY, GOLD, SAGE][i % 3]} />
            <Txt x={330} y={107} w={120} h={20} size={13} mono align="center" color={[CLAY, GOLD, SAGE][i % 3]}>{s}</Txt>
          </g>
        ))}
        <Txt x={20} y={100} w={150} h={60} size={12} mono color={DIM}>{'set_state →\nobject_state'}</Txt>
        <Txt x={20} y={226} w={440} h={24} size={12} align="center" color={DIM}>{`round_door: ${st.join(' → ')}`}</Txt>
      </>
    );
  },
  clock: (d) => {
    const chips = (d.chips as string[]) ?? [];
    return (
      <>
        <circle cx={120} cy={120} r={78} fill="rgba(0,0,0,0.4)" stroke="rgba(255,240,210,0.3)" strokeWidth={2} />
        {Array.from({ length: 12 }, (_, i) => { const a = (i * Math.PI) / 6, sx = Math.sin(a), cy = -Math.cos(a); return <line key={i} x1={120 + 72 * sx} y1={120 + 72 * cy} x2={120 + 64 * sx} y2={120 + 64 * cy} stroke={DIM} />; })}
        <line x1={120} y1={120} x2={120} y2={56} stroke={GOLD} strokeWidth={3} strokeLinecap="round" className="dm-hand" />
        <circle cx={120} cy={120} r={5} fill={GOLD} />
        {chips.map((c, i) => (
          <g key={c} className={i === 0 ? 'dm-chip dm-chip0' : 'dm-chip'} style={{ animationDelay: `${i * 2.4}s` }}>
            <rect x={220} y={44 + i * 40} width={246} height={30} rx={8} fill="rgba(10,8,5,0.8)" stroke={GOLD} />
            <Txt x={228} y={51 + i * 40} w={234} h={20} size={12}>{c}</Txt>
          </g>
        ))}
        <Txt x={220} y={172} w={246} h={40} size={11.5} mono color={DIM}>status_line: the first chip whose when holds</Txt>
        <Txt x={20} y={222} w={440} h={30} size={12} color={DIM} align="center">time_after / time_before read the game clock</Txt>
      </>
    );
  },
  meter: (d) => {
    const max = Number(d.max) || 9;
    const warns = (d.warnings as { at: number; line: string }[]) ?? [];
    return (
      <>
        <Txt x={40} y={36} w={200} h={22} size={14} color={String(d.color || GOLD)}>{String(d.label)}</Txt>
        {Array.from({ length: max }, (_, i) => (
          <rect key={i} x={40 + i * 44} y={64} width={38} height={22} rx={4} fill={String(d.color || GOLD)} className="dm-seg"
            style={{ animationDelay: `${(max - 1 - i) * 0.55}s` }} />
        ))}
        {warns.map((w, i) => (
          <g key={w.at} className="dm-warn" style={{ animationDelay: `${(max - w.at) * 0.55}s` }}>
            <Txt x={40} y={104 + i * 54} w={400} h={48} size={12.5}>{`at ${w.at}: “${cut(w.line, 90)}”`}</Txt>
          </g>
        ))}
        <Txt x={40} y={220} w={400} h={30} size={12} mono color={DIM}>{'cost_per_move: 1 · meter_set refills · on_empty: game_over'}</Txt>
      </>
    );
  },
  cycle: (d) => {
    const ph = (d.phases as { id: string; seconds: number }[]) ?? [];
    const total = ph.reduce((a, p) => a + p.seconds, 0) || 1;
    const R = 70, C = 2 * Math.PI * R;
    let acc = 0;
    return (
      <>
        <g transform="rotate(-90 130 130)" style={{ transformBox: 'view-box' }}>
          {ph.map((p, i) => {
            const len = (p.seconds / total) * C;
            const el = <circle key={p.id} cx={130} cy={130} r={R} fill="none" stroke={i ? CLAY : SAGE} strokeWidth={22} strokeDasharray={`${len - 3} ${C - len + 3}`} strokeDashoffset={-acc} />;
            acc += len;
            return el;
          })}
        </g>
        <g className="dm-spin" style={{ animationDuration: `${total}s` }}><line x1={130} y1={130} x2={130} y2={46} stroke={GOLD} strokeWidth={3} strokeLinecap="round" /></g>
        <circle cx={130} cy={130} r={6} fill={GOLD} />
        {ph.map((p, i) => (
          <Txt key={p.id} x={250} y={70 + i * 46} w={210} h={40} size={14} color={i ? CLAY : SAGE}>{`${p.id} · ${p.seconds} s`}<br /><span style={{ fontSize: 11.5, color: DIM }}>{i ? 'the duct blows you back' : 'safe to crawl through'}</span></Txt>
        ))}
        <Txt x={250} y={180} w={210} h={20} size={11.5} mono color={DIM}>cycle_is: "in"</Txt>
        <Txt x={250} y={200} w={210} h={20} size={11.5} mono color={DIM}>sprites: sync_cycle</Txt>
      </>
    );
  },
  pursuer: (d) => (
    <>
      {Array.from({ length: 18 }, (_, i) => (
        <rect key={i} x={40 + (i % 6) * 66} y={30 + Math.floor(i / 6) * 56} width={58} height={48} rx={6} fill="rgba(255,255,255,0.05)" stroke="rgba(255,240,210,0.16)" />
      ))}
      <circle cx={69} cy={166} r={9} fill={SAGE} />
      <circle cx={69} cy={166} r={9} fill="none" stroke={SAGE} className="dm-ping" />
      <g className="dm-hunt"><circle cx={0} cy={0} r={10} fill={CLAY} /></g>
      <Txt x={300} y={192} w={170} h={20} size={11} mono color={DIM}>{`start_distance: ${d.start}`}</Txt>
      <Txt x={20} y={210} w={280} h={50} size={12} cls="dm-late">{`“${cut(d.hum, 90)}”`}</Txt>
      <Txt x={300} y={210} w={170} h={40} size={12} color={CLAY}>{String(d.name)}</Txt>
    </>
  ),
  checkpoint: (d) => (
    <>
      {[0, 1, 2, 3, 4].map((i) => <rect key={i} x={30 + i * 88} y={90} width={72} height={56} rx={8} fill="rgba(255,255,255,0.05)" stroke="rgba(255,240,210,0.18)" />)}
      <path d="M232 62 L232 92 M232 62 L254 70 L232 78" stroke={GOLD} strokeWidth={3} fill="rgba(242,200,107,0.4)" />
      <Txt x={170} y={36} w={130} h={22} size={12} align="center" color={GOLD}>{String(d.text)}</Txt>
      <g className="dm-run"><circle cx={0} cy={0} r={9} fill={SAGE} /></g>
      <g className="dm-x"><path d="M402 108 l20 20 M422 108 l-20 20" stroke={CLAY} strokeWidth={4} /></g>
      <Txt x={30} y={170} w={420} h={30} size={14} align="center" cls="dm-x">Restart from {String(d.text)}</Txt>
      <Txt x={30} y={214} w={420} h={30} size={11.5} mono color={DIM} align="center">set_checkpoint · checkpoint_is · clear_checkpoint</Txt>
    </>
  ),
  music: (d) => (
    <>
      {[0, 1].map((lane) => (
        <g key={lane} className={lane ? 'dm-b' : 'dm-a'}>
          <Txt x={30} y={46 + lane * 90} w={200} h={20} size={12} mono color={lane ? CLAY : SAGE}>{String(lane ? d.music : d.base)}</Txt>
          {Array.from({ length: 30 }, (_, i) => (
            <rect key={i} x={30 + i * 14} y={70 + lane * 90} width={8} height={40} rx={2} fill={lane ? CLAY : SAGE} className="dm-bar"
              style={{ animationDelay: `${(i * 0.13) % 1.1}s`, transformOrigin: `${34 + i * 14}px ${90 + lane * 90}px` }} />
          ))}
        </g>
      ))}
      <g className="dm-b"><rect x={300} y={22} width={160} height={26} rx={13} fill="rgba(224,144,122,0.2)" stroke={CLAY} />
        <Txt x={300} y={28} w={160} h={18} size={11.5} mono align="center">{`${d.flag}`}</Txt></g>
      <Txt x={30} y={236} w={420} h={24} size={11.5} color={DIM}>music_variants: another piece while its condition holds</Txt>
    </>
  ),
  hints: (d) => {
    const hs = (d.hints as { text: string; nudge: string | null; when: number }[]) ?? [];
    return (
      <>
        {hs.map((h, i) => (
          <g key={i}>
            <rect x={20} y={26 + i * 50} width={300} height={42} rx={8} fill="rgba(255,255,255,0.04)" stroke="rgba(255,240,210,0.18)" className={i === hs.length - 1 ? 'dm-pick' : ''} />
            <Txt x={30} y={30 + i * 50} w={280} h={36} size={11.5}>{cut(h.text, 70)}</Txt>
          </g>
        ))}
        <g className="dm-scanup"><path d="M330 0 l14 -8 v16 z" fill={GOLD} /></g>
        <g className="dm-late">
          <rect x={352} y={60} width={112} height={110} rx={10} fill="rgba(240,201,90,0.12)" stroke={GOLD} />
          <Txt x={360} y={66} w={98} h={100} size={11.5}>{hs.at(-1)?.nudge ? `Nudge first: “${cut(hs.at(-1)?.nudge, 60)}”` : 'The last hint that holds'}</Txt>
        </g>
        <Txt x={20} y={232} w={440} h={24} size={11.5} color={DIM}>Read bottom up: the last hint whose when holds is shown.</Txt>
      </>
    );
  },
  match: (d) => {
    const rows = (d.rows as { when: string[]; line: string }[])?.slice(0, 4) ?? [];
    return (
      <>
        {rows.map((r, i) => (
          <g key={i}>
            <rect x={36} y={22 + i * 48} width={424} height={40} rx={8} fill="rgba(255,255,255,0.04)" stroke="rgba(255,240,210,0.18)" className={`dm-row${i}`} />
            <Txt x={46} y={26 + i * 48} w={180} h={34} size={10.5} mono color={GOLD}>{r.when.length ? r.when.join(', ') : 'when: [] (always)'}</Txt>
            <Txt x={226} y={26 + i * 48} w={228} h={34} size={11}>{cut(r.line, 64)}</Txt>
          </g>
        ))}
        <g className="dm-scandown"><path d="M28 0 l-14 -8 v16 z" fill={GOLD} /></g>
        <Txt x={20} y={222} w={440} h={36} size={11.5} color={DIM}>The stair's Move answers, top down: the first whose when holds runs. Carry all three and the last one, the climb, runs.</Txt>
      </>
    );
  },
  verbs: () => (
    <>
      {(['look', 'move', 'hand', 'talk'] as const).map((v, i) => (
        <g key={v} className="dm-step4" style={{ animationDelay: `${i * 1.5}s` }}>
          <image href={VERB_ICONS[v]} x={170} y={40} width={140} height={140} style={{ imageRendering: 'pixelated' }} />
          <Txt x={140} y={186} w={200} h={30} size={22} align="center" color={GOLD}>{v[0].toUpperCase() + v.slice(1)}</Txt>
        </g>
      ))}
      <g transform="translate(372 70)">
        <rect x={0} y={0} width={56} height={84} rx={28} fill="none" stroke={DIM} strokeWidth={3} />
        <line x1={28} y1={0} x2={28} y2={34} stroke={DIM} strokeWidth={3} />
        <path d="M28 3 A25 25 0 0 1 53 28 L53 34 L28 34 Z" fill={GOLD} className="dm-click" />
      </g>
      <Txt x={350} y={160} w={100} h={20} size={11.5} align="center" color={DIM}>right-click</Txt>
      <Txt x={20} y={226} w={440} h={30} size={11.5} color={DIM} align="center">Selecting an item and clicking a thing runs use_item.</Txt>
    </>
  ),
};

/** The few diagrams drawn over a game's own picture (HTML, not SVG). */
function OverPicture({ t, play }: { t: Clip; play: boolean }) {
  if (t.demo === 'cues') {
    const cues = ['shake', 'red_pulse', 'flash', 'dim', 'fade_to_black'];
    return (
      <div className="dm-root" data-play={play ? '' : undefined} style={{ position: 'absolute', inset: 0, overflow: 'hidden' }}>
        <div className="dm-shake" style={{ position: 'absolute', inset: '-4%', backgroundImage: `url(${t.poster})`, backgroundSize: 'cover', backgroundPosition: 'center' }} />
        <div className="dm-red" style={{ position: 'absolute', inset: 0, background: 'radial-gradient(circle, rgba(200,20,10,0.15), rgba(200,20,10,0.65))' }} />
        <div className="dm-white" style={{ position: 'absolute', inset: 0, background: '#fff8e8' }} />
        <div className="dm-dim" style={{ position: 'absolute', inset: 0, background: '#000' }} />
        <div className="dm-black" style={{ position: 'absolute', inset: 0, background: '#000' }} />
        {cues.map((c, i) => (
          <div key={c} className="dm-label5" style={{ animationDelay: `${i * 1.6}s`, position: 'absolute', left: '4%', bottom: '6%', fontFamily: MONO, fontSize: 'clamp(10px, 3.2cqw, 18px)', color: '#fff', background: 'rgba(0,0,0,0.6)', padding: '0.2em 0.6em', borderRadius: 6 }}>{`cue: ${c}`}</div>
        ))}
      </div>
    );
  }
  // co-op: four players' cursors over the room, each with its verb
  const players = [['Sam', '#f2c86b', 'look', 'dm-p0'], ['Ana', '#9be37a', 'hand', 'dm-p1'], ['Kit', '#7ac8f2', 'talk', 'dm-p2'], ['Jo', '#e98ad6', 'move', 'dm-p3']] as const;
  return (
    <div className="dm-root" data-play={play ? '' : undefined} style={{ position: 'absolute', inset: 0, overflow: 'hidden', backgroundImage: `url(${t.poster})`, backgroundSize: 'cover', backgroundPosition: 'center' }}>
      {players.map(([name, color, verb, cls], i) => (
        <div key={name} className={cls} style={{ position: 'absolute', left: 0, top: 0, opacity: i === 0 ? 1 : 0.8 }}>
          <img src={VERB_ICONS[verb]} alt="" style={{ width: 'clamp(16px, 6cqw, 34px)', imageRendering: 'pixelated', filter: `drop-shadow(0 0 3px ${color})` }} />
          <span style={{ fontFamily: UI, fontSize: 'clamp(9px, 2.6cqw, 14px)', fontWeight: 700, color: '#1a1208', background: color, borderRadius: 999, padding: '0.05em 0.5em', marginLeft: 2 }}>{name}</span>
        </div>
      ))}
    </div>
  );
}

/** A tile's diagram, filling a 16:9 box. */
export function Demo({ tile, play }: { tile: Clip; play: boolean }) {
  const box: CSSProperties = { position: 'relative', width: '100%', aspectRatio: '16 / 9', borderRadius: 4, overflow: 'hidden', containerType: 'inline-size',
    background: 'radial-gradient(120% 90% at 30% 20%, rgba(60,46,28,0.9), rgba(12,10,7,0.95))' } as CSSProperties;
  if (tile.demo === 'cues' || tile.demo === 'coop') return <div data-demo={tile.demo} style={box}><OverPicture t={tile} play={play} /></div>;
  const draw = DEMOS[tile.demo ?? ''];
  return (
    <div data-demo={tile.demo} style={box}>
      <svg className="dm-root" data-play={play ? '' : undefined} viewBox="0 0 480 270" width="100%" height="100%" role="img" aria-label={tile.title} style={{ display: 'block' }}>
        <defs><pattern id="dm-grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="rgba(255,240,210,0.04)" /></pattern></defs>
        <rect width={480} height={270} fill="url(#dm-grid)" />
        {draw ? draw(tile.data ?? {}, tile) : null}
      </svg>
    </div>
  );
}

/** The diagrams' animations, rendered once by the gallery. Every animation pauses unless its root is playing. */
export const DEMO_CSS = `
.dm-root * { transform-box: fill-box; }
.dm-root:not([data-play]) *, .dm-root:not([data-play]) { animation-play-state: paused !important; }
@keyframes dm-s2 { 0%, 18% { opacity: 0; } 26%, 94% { opacity: 1; } 100% { opacity: 0; } }
@keyframes dm-s3 { 0%, 42% { opacity: 0; } 52%, 94% { opacity: 1; } 100% { opacity: 0; } }
.dm-s2 { animation: dm-s2 6.5s ease infinite; } .dm-s3 { animation: dm-s3 6.5s ease infinite; }
@keyframes dm-lit { 0% { opacity: 0.35; } 6%, 40% { opacity: 1; } 52%, 100% { opacity: 0.35; } }
.dm-lit { animation: dm-lit 7s ease infinite backwards; }
/* at rest (off screen, or a still) a diagram shows all of itself */
.dm-root:not([data-play]) .dm-s2, .dm-root:not([data-play]) .dm-s3, .dm-root:not([data-play]) .dm-lit { animation: none; opacity: 1; }
@keyframes dm-walk { 0%, 8% { transform: translateX(0); } 45%, 100% { transform: translateX(250px); } }
.dm-walk { animation: dm-walk 6s ease-in-out infinite; transform-box: view-box !important; }
@keyframes dm-blink { 0%, 4% { opacity: 1; } 8%, 100% { opacity: 0; } }
.dm-blink { animation: dm-blink 6s linear infinite; }
@keyframes dm-late { 0%, 48% { opacity: 0; } 55%, 92% { opacity: 1; } 100% { opacity: 0; } }
.dm-late { animation: dm-late 6s ease infinite; }
@keyframes dm-playhead { 0% { transform: translateX(0); } 90%, 100% { transform: translateX(330px); } }
.dm-playhead { animation: dm-playhead 7s linear infinite; transform-box: view-box !important; }
@keyframes dm-step { 0% { opacity: 0; transform: translateY(6px); } 6%, 80% { opacity: 1; transform: none; } 90%, 100% { opacity: 0; } }
.dm-step { opacity: 0; animation: dm-step 7.2s ease infinite both; }
@keyframes dm-a { 0%, 46% { opacity: 1; } 52%, 96% { opacity: 0.18; } 100% { opacity: 1; } }
@keyframes dm-b { 0%, 46% { opacity: 0.18; } 52%, 96% { opacity: 1; } 100% { opacity: 0.18; } }
.dm-a { animation: dm-a 7s ease infinite; } .dm-b { animation: dm-b 7s ease infinite; }
@keyframes dm-in-l { 0%, 10% { transform: none; opacity: 1; } 40% { transform: translateX(120px); opacity: 1; } 44%, 100% { transform: translateX(120px); opacity: 0; } }
@keyframes dm-in-r { 0%, 10% { transform: none; opacity: 1; } 40% { transform: translateX(-130px); opacity: 1; } 44%, 100% { transform: translateX(-130px); opacity: 0; } }
@keyframes dm-out { 0%, 14% { opacity: 1; } 24%, 100% { opacity: 0; } }
.dm-out { animation: dm-out 6s ease infinite; }
.dm-in-l { animation: dm-in-l 6s ease-in infinite; transform-box: view-box !important; } .dm-in-r { animation: dm-in-r 6s ease-in infinite; transform-box: view-box !important; }
@keyframes dm-flash { 0%, 38% { opacity: 0; transform: scale(0.3); } 44% { opacity: 1; transform: scale(1.3); } 56%, 100% { opacity: 0; transform: scale(1.6); } }
.dm-flash { animation: dm-flash 6s ease-out infinite; transform-origin: center; }
@keyframes dm-pop { 0%, 42% { opacity: 0; transform: scale(0.6); } 50%, 94% { opacity: 1; transform: none; } 100% { opacity: 0; } }
.dm-pop { animation: dm-pop 6s ease-out infinite; transform-origin: center; }
@keyframes dm-drop { 0% { opacity: 0; transform: translateY(-60px); } 8%, 92% { opacity: 1; transform: none; } 100% { opacity: 0; } }
.dm-drop { opacity: 0; animation: dm-drop 7s cubic-bezier(.3,1.4,.6,1) infinite both; }
@keyframes dm-carry { 0%, 40% { opacity: 0; transform: none; } 44% { opacity: 1; transform: none; } 62%, 88% { opacity: 1; transform: translate(250px, -150px); } 94%, 100% { opacity: 0; transform: translate(250px, -150px); } }
.dm-carry { animation: dm-carry 7s ease-in-out infinite; transform-box: view-box !important; }
@keyframes dm-fill { 0% { transform: scaleX(0.05); } 20% { transform: scaleX(0.15); } 45% { transform: scaleX(0.45); } 70% { transform: scaleX(0.7); } 85%, 100% { transform: scaleX(1); } }
.dm-fill { animation: dm-fill 6s ease infinite; transform-origin: left; }
@keyframes dm-step4 { 0% { opacity: 0; } 3%, 24% { opacity: 1; } 27%, 100% { opacity: 0; } }
.dm-step4 { opacity: 0; animation: dm-step4 6s ease infinite both; }
@keyframes dm-step3 { 0% { opacity: 0; } 4%, 31% { opacity: 1; } 35%, 100% { opacity: 0; } }
.dm-step3 { opacity: 0; animation: dm-step3 6s ease infinite both; }
@keyframes dm-chip { 0% { opacity: 0.3; } 4%, 30% { opacity: 1; } 34%, 100% { opacity: 0.3; } }
.dm-chip { opacity: 0.3; animation: dm-chip 7.2s ease infinite backwards; }
.dm-root:not([data-play]) .dm-chip0 { animation: none; opacity: 1; }
@keyframes dm-door { 0%, 62% { transform: none; } 72%, 95% { transform: scaleX(0.25); } 100% { transform: none; } }
.dm-door { animation: dm-door 6s ease infinite; transform-origin: left; }
@keyframes dm-spin { to { transform: rotate(360deg); } }
.dm-hand { animation: dm-spin 7.2s linear infinite; transform-box: view-box !important; transform-origin: 120px 120px; }
.dm-spin { animation: dm-spin 8s linear infinite; transform-box: view-box !important; transform-origin: 130px 130px; }
@keyframes dm-seg { 0% { opacity: 1; } 2%, 88% { opacity: 0.12; } 92%, 100% { opacity: 1; } }
.dm-seg { animation: dm-seg 6s steps(1, end) infinite; }
@keyframes dm-warn { 0% { opacity: 0; } 3%, 30% { opacity: 1; } 40%, 100% { opacity: 0.35; } }
.dm-warn { opacity: 0; animation: dm-warn 6s ease infinite both; }
@keyframes dm-ping { 0% { transform: scale(1); opacity: 0.9; } 100% { transform: scale(4); opacity: 0; } }
.dm-ping { animation: dm-ping 1.6s ease-out infinite; transform-origin: center; }
@keyframes dm-hunt { 0% { transform: translate(399px, 54px); } 20% { transform: translate(333px, 54px); } 40% { transform: translate(267px, 110px); } 60% { transform: translate(201px, 110px); } 80% { transform: translate(135px, 166px); } 90% { transform: translate(135px, 166px); } 100% { transform: translate(399px, 54px); } }
.dm-hunt { animation: dm-hunt 8s steps(1, end) infinite; transform-box: view-box !important; }
@keyframes dm-run { 0% { transform: translate(66px, 118px); } 60% { transform: translate(418px, 118px); } 70% { transform: translate(418px, 118px); opacity: 1; } 72% { opacity: 0; } 80% { transform: translate(242px, 118px); opacity: 0; } 84%, 100% { transform: translate(242px, 118px); opacity: 1; } }
.dm-run { animation: dm-run 7s ease-in-out infinite; transform-box: view-box !important; }
@keyframes dm-x { 0%, 58% { opacity: 0; } 62%, 96% { opacity: 1; } 100% { opacity: 0; } }
.dm-x { opacity: 0; animation: dm-x 7s ease infinite; }
@keyframes dm-bar { 0%, 100% { transform: scaleY(0.3); } 50% { transform: scaleY(1); } }
.dm-bar { animation: dm-bar 1.1s ease-in-out infinite; transform-box: view-box !important; }
@keyframes dm-pick { 0%, 50% { stroke: rgba(255,240,210,0.18); fill: rgba(255,255,255,0.04); } 56%, 94% { stroke: ${GOLD}; fill: rgba(242,200,107,0.16); } }
.dm-pick { animation: dm-pick 6s ease infinite; }
@keyframes dm-scanup { 0% { transform: translate(0, 197px); } 45%, 100% { transform: translate(0, 197px); } }
.dm-scanup { animation: dm-scanup 6s ease infinite; transform-box: view-box !important; }
@keyframes dm-scandown { 0% { transform: translate(0, 42px); } 20% { transform: translate(0, 90px); } 40% { transform: translate(0, 138px); } 60%, 100% { transform: translate(0, 186px); } }
.dm-scandown { animation: dm-scandown 6s steps(1, end) infinite; transform-box: view-box !important; }
@keyframes dm-row { 0%, 100% { stroke: rgba(255,240,210,0.18); } }
@keyframes dm-row-no { 0% { stroke: ${CLAY}; } 18%, 100% { stroke: rgba(255,240,210,0.18); } }
@keyframes dm-row-yes { 0%, 59% { stroke: rgba(255,240,210,0.18); fill: rgba(255,255,255,0.04); } 62%, 96% { stroke: ${SAGE}; fill: rgba(179,196,142,0.18); } }
.dm-row3 { animation: dm-row-yes 6s ease infinite; }
@keyframes dm-click { 0%, 70% { opacity: 0.15; } 75%, 85% { opacity: 1; } 100% { opacity: 0.15; } }
.dm-click { animation: dm-click 1.5s ease infinite; }
@keyframes dm-shake { 0%, 1% { transform: none; } 2% { transform: translate(-2%, 1%); } 4% { transform: translate(2%, -1%); } 6% { transform: translate(-1.5%, 0.5%); } 8% { transform: translate(1%, -1%); } 10%, 100% { transform: none; } }
.dm-shake { animation: dm-shake 8s linear infinite; }
@keyframes dm-red { 0%, 20% { opacity: 0; } 25% { opacity: 1; } 30% { opacity: 0.2; } 35% { opacity: 0.9; } 40%, 100% { opacity: 0; } }
.dm-red { opacity: 0; animation: dm-red 8s ease infinite; }
@keyframes dm-white { 0%, 40% { opacity: 0; } 42% { opacity: 0.95; } 52%, 100% { opacity: 0; } }
.dm-white { opacity: 0; animation: dm-white 8s ease-out infinite; }
@keyframes dm-dim { 0%, 60% { opacity: 0; } 64%, 76% { opacity: 0.55; } 80%, 100% { opacity: 0; } }
.dm-dim { opacity: 0; animation: dm-dim 8s ease infinite; }
@keyframes dm-black { 0%, 80% { opacity: 0; } 88%, 93% { opacity: 1; } 100% { opacity: 0; } }
.dm-black { opacity: 0; animation: dm-black 8s ease infinite; }
@keyframes dm-label5 { 0% { opacity: 0; } 2%, 18% { opacity: 1; } 20%, 100% { opacity: 0; } }
.dm-label5 { opacity: 0; animation: dm-label5 8s linear infinite both; }
@keyframes dm-p0 { 0% { transform: translate(20cqw, 30cqw); } 33% { transform: translate(55cqw, 18cqw); } 66% { transform: translate(70cqw, 38cqw); } 100% { transform: translate(20cqw, 30cqw); } }
@keyframes dm-p1 { 0% { transform: translate(70cqw, 12cqw); } 50% { transform: translate(35cqw, 40cqw); } 100% { transform: translate(70cqw, 12cqw); } }
@keyframes dm-p2 { 0% { transform: translate(10cqw, 10cqw); } 40% { transform: translate(30cqw, 22cqw); } 70% { transform: translate(15cqw, 42cqw); } 100% { transform: translate(10cqw, 10cqw); } }
@keyframes dm-p3 { 0% { transform: translate(80cqw, 44cqw); } 50% { transform: translate(52cqw, 46cqw); } 100% { transform: translate(80cqw, 44cqw); } }
.dm-p0 { animation: dm-p0 9s ease-in-out infinite; } .dm-p1 { animation: dm-p1 7s ease-in-out infinite; }
.dm-p2 { animation: dm-p2 8s ease-in-out infinite; } .dm-p3 { animation: dm-p3 6.5s ease-in-out infinite; }
@media (prefers-reduced-motion: reduce) {
  .dm-root *, .dm-root { animation: none !important; }
  .dm-s2, .dm-s3, .dm-lit, .dm-chip, .dm-step, .dm-step3, .dm-step4, .dm-label5, .dm-drop, .dm-warn, .dm-x, .dm-late, .dm-pop { opacity: 1; }
  .dm-step3 ~ .dm-step3, .dm-step4 ~ .dm-step4, .dm-label5 ~ .dm-label5 { opacity: 0; }
  .dm-red, .dm-white, .dm-dim, .dm-black, .dm-flash, .dm-in-l, .dm-in-r { opacity: 0; }
}
`;
