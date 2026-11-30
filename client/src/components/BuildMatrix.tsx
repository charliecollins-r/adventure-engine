import { useState, type CSSProperties } from 'react';

/**
 * The Build page's capability map: every building block a scenario.json offers, the kinds of 90s adventure each
 * one helps make, and the whole toolbox (every effect, condition and design pattern in docs/SCENARIO_SCHEMA.md).
 * Pick a kind of game and everything it is built from lights up; hover a block to see the JSON behind it.
 * Kinds of game are described generically: no titles, studios or characters.
 */

type Genre = { id: string; name: string; short: string; line: string };
const GENRES: Genre[] = [
  { id: 'F', name: 'Fairy-tale quest', short: 'Fairy tale', line: 'A hero crosses a painted kingdom, collects odd things and dies in a dozen inventive ways.' },
  { id: 'S', name: 'Space comedy', short: 'Space', line: 'A hapless hero, a deadpan narrator, and deaths that land as punchlines.' },
  { id: 'P', name: 'Swashbuckling comedy', short: 'Pirates', line: 'Duels of wit, a cursed treasure, and puzzles that run on jokes.' },
  { id: 'G', name: 'Gothic mystery', short: 'Gothic', line: 'A manor that remembers, something in the walls, and a choice at the very end.' },
  { id: 'N', name: 'Noir detective', short: 'Noir', line: 'Clues you carry in your head, suspects who lie, more than one ending.' },
  { id: 'H', name: 'Survival horror', short: 'Horror', line: 'Light running out, something hunting you, nowhere safe for long.' },
  { id: 'T', name: 'Stealth infiltration', short: 'Stealth', line: 'Guards on a clock, cameras to plan by, places to hide.' },
  { id: 'M', name: 'Island of machines', short: 'Machines', line: 'A lonely place full of strange devices, and nobody to explain them.' },
  { id: 'E', name: 'Escape room', short: 'Escape', line: 'One room, one door, and everything you need is already here.' },
  { id: 'K', name: "Kids' storybook", short: 'Kids', line: 'Gentle puzzles, friendly voices, and nothing that can hurt you.' },
];

type Block = { name: string; eg: string; effects?: string[]; conditions?: string[]; patterns?: number[]; json?: string[]; genres: string };
const ALL = 'FSPGNHTMEK';
const GROUPS: { title: string; blocks: Block[] }[] = [
  { title: 'Story and choice', blocks: [
    { name: 'Branching dialogue', eg: 'A prisoner who remembers whether you kept your promise.', effects: ['show_dialogue', 'set_flag'], conditions: ['flag_is', 'flag_not'], patterns: [26], genres: 'FSPGNK' },
    { name: 'Choices that matter', eg: 'Spare the creature, or take its key. The last act remembers.', effects: ['conditional_effect'], patterns: [12, 25, 27], genres: 'FGNT' },
    { name: 'Cutscenes and a playable prologue', eg: 'The stars go out one by one while you can still move.', effects: ['play_cutscene'], json: ['setting.cutscenes', 'setting.prologue'], genres: 'FSGHT' },
    { name: 'Endings and a score', eg: 'Seven endings, and points for being curious.', effects: ['game_over', 'add_score'], json: ['win_conditions'], genres: 'FSPGN' },
    { name: 'Voiced lines with moving lips', eg: 'A dispatcher crackling in over a helmet radio.', effects: ['message'], json: ['voice', 'style: radio', 'spoken'], genres: ALL },
  ] },
  { title: 'Puzzles', blocks: [
    { name: 'Puzzle chains', eg: 'An easy first win, then each answer opens the next question.', patterns: [1, 2, 3], genres: 'FEKM' },
    { name: 'Items and inventory', eg: 'A glass shard that cuts a strap, and later a wire.', effects: ['add_item', 'remove_item', 'transform_item', 'equip_item'], conditions: ['has_item', 'not_has_item', 'item_count'], patterns: [6, 9], genres: 'FSPGNHEK' },
    { name: 'Combining things', eg: 'A strap and a hook become a grappling line.', json: ['combinations'], patterns: [19], genres: 'FSPEK' },
    { name: 'Keypads and rhythm locks', eg: 'A code painted on a wall, entered three rooms away.', effects: ['open_widget'], conditions: ['widget_solved'], json: ['puzzle_widgets'], genres: 'MENT' },
    { name: 'Knowledge you carry', eg: 'Nothing in your pockets: the answer is in your head.', patterns: [8, 10], genres: 'NMEG' },
    { name: 'Machines and power', eg: 'Route the power, then the door has something to open with.', effects: ['set_state'], conditions: ['object_state'], patterns: [22, 23], genres: 'MES' },
    { name: 'Looking closer', eg: 'Lean in on a desk and find the drawer behind the drawer.', effects: ['show_closeup', 'set_view'], json: ['back_label'], patterns: [7, 24], genres: 'NMEG' },
    { name: 'Misdirection and many answers', eg: 'Three ways past the guard, and one shiny thing that leads nowhere.', patterns: [18, 20, 21], genres: 'PNSF' },
  ] },
  { title: 'Danger', blocks: [
    { name: 'Deaths with a warning', eg: 'Look first: the hum was the warning. Undo, and try again.', effects: ['game_over'], patterns: [15], json: ['allow_undo'], genres: 'FSHG' },
    { name: 'Checkpoints', eg: 'Die deep in the maze and start at its door, not the beginning.', effects: ['set_checkpoint', 'clear_checkpoint'], conditions: ['checkpoint_is'], genres: 'FSHT' },
    { name: 'Running out', eg: 'Nine breaths to cross the dark. A cold draught means air.', effects: ['meter_add', 'meter_set', 'meter_transfer'], conditions: ['meter_below', 'time_after', 'time_before'], patterns: [14, 30], json: ['meters'], genres: 'HET' },
    { name: 'Patrols and cameras', eg: 'Watch the feed, learn the sweep, cross on the gap.', conditions: ['patrol_near', 'patrol_active', 'killer_is'], patterns: [13], json: ['patrols', 'cctv', 'screen_feed'], genres: 'TH' },
    { name: 'Hunters behind the walls', eg: 'It hums when it is one room away.', effects: ['pursuer_divert', 'pursuer_reset', 'sense'], conditions: ['pursuer_near'], json: ['pursuers'], genres: 'HG' },
    { name: 'Hiding and noise', eg: 'Into the drawer before the footsteps reach the door.', effects: ['start_hiding', 'stop_hiding', 'add_noise', 'set_noise'], conditions: ['is_hiding', 'not_hiding', 'noise_above', 'noise_below'], patterns: [11, 16, 28], genres: 'TH' },
    { name: 'Traps and distractions', eg: 'Drop the tray, and the guard goes to look.', patterns: [13, 17], genres: 'TPH' },
  ] },
  { title: 'A living world', blocks: [
    { name: 'Rooms, exits and walking', eg: 'Click the floor and he walks there, round the table.', effects: ['set_view', 'traverse', 'set_character'], conditions: ['view_is', 'not_in_view'], json: ['walk_area'], genres: ALL },
    { name: 'A world that changes', eg: 'After the alarm, every light in the ship turns red.', effects: ['advance_phase', 'show_object', 'hide_object', 'set_animation', 'play_animation', 'trigger_event', 'visual_cue'], conditions: ['phase_is'], patterns: [4, 5, 29], json: ['events', 'lighting_variants'], genres: 'GMHF' },
    { name: 'Rhythms and cycles', eg: 'Leave on the in-breath, or the duct blows you back.', conditions: ['cycle_is'], json: ['cycles'], genres: 'MH' },
    { name: 'Sound, music and light', eg: 'Footsteps on metal, a hum that fades from room to room.', effects: ['play_sound', 'random_message', 'delay_then'], json: ['ambient_audio', 'ambient_lighting'], genres: ALL },
  ] },
  { title: 'Help, built in', blocks: [
    { name: 'Hints that sharpen', eg: 'A nudge first; the answer only if you ask again.', json: ['view.hints'], genres: ALL },
    { name: 'Teaching by doing', eg: 'The opening scene is the tutorial.', json: ['setting.tutorial'], genres: 'FSEK' },
  ] },
];

// The whole toolbox, as docs/SCENARIO_SCHEMA.md lists it. Planned ones are in the schema but not yet working.
const EFFECTS = ['message', 'random_message', 'set_flag', 'set_state', 'add_item', 'remove_item', 'transform_item', 'equip_item', 'show_object', 'hide_object',
  'set_animation', 'play_animation', 'set_view', 'show_closeup', 'show_dialogue', 'open_widget', 'game_over', 'add_score', 'advance_phase', 'conditional_effect',
  'delay_then', 'play_sound', 'play_cutscene', 'set_character', 'traverse', 'add_noise', 'set_noise', 'start_hiding', 'stop_hiding', 'meter_add', 'meter_set',
  'meter_transfer', 'set_checkpoint', 'clear_checkpoint', 'pursuer_divert', 'pursuer_reset', 'sense', 'trigger_event', 'visual_cue'];
const CONDITIONS = ['flag_is', 'flag_not', 'object_state', 'has_item', 'not_has_item', 'item_count', 'view_is', 'not_in_view', 'phase_is', 'widget_solved',
  'noise_above', 'noise_below', 'is_hiding', 'not_hiding', 'patrol_near', 'patrol_active', 'pursuer_near', 'meter_below', 'cycle_is', 'checkpoint_is',
  'time_after', 'time_before', 'killer_is'];
const PLANNED = new Set(['trigger_event', 'visual_cue', 'time_after', 'time_before', 'killer_is']);
const PATTERNS: [number, string][] = [
  [1, 'Gateway puzzle'], [2, 'Dependency chain'], [3, 'The fork'], [4, 'Progressive reveal'], [5, 'False summit'],
  [6, 'Dual-purpose item'], [7, 'Nested secret'], [8, 'Knowledge gate'], [9, 'Revelation tool'], [10, 'Cross-reference'],
  [11, 'Noise tradeoff'], [12, 'Evidence gamble'], [13, 'Distraction window'], [14, 'Ticking clock'], [15, 'Bait and punish'],
  [16, 'Sound masking'], [17, 'Trap setting'], [18, 'Red herring'], [19, 'Emergent combination'], [20, 'Multi-path solution'],
  [21, 'Rule subversion'], [22, 'Machine world'], [23, 'Power routing'], [24, 'Perspective alignment'], [25, 'Moral fork'],
  [26, 'The accomplice'], [27, 'Point of no return'], [28, 'Camouflage'], [29, 'The echo'], [30, 'Decay clock'],
];
const PATTERN_GROUPS: [string, number, number][] = [['Structure', 1, 5], ['Items and knowledge', 6, 10], ['Risk and reward', 11, 17], ['Solution design', 18, 24], ['Story and choice', 25, 27], ['Environment', 28, 30]];

export function BuildMatrix() {
  const [genre, setGenre] = useState<string>('F');
  const [hover, setHover] = useState<Block | null>(null);
  const g = GENRES.find((x) => x.id === genre)!;
  const blocks = GROUPS.flatMap((gr) => gr.blocks);
  const inGenre = blocks.filter((b) => b.genres.includes(genre));
  const lit = (pick: (b: Block) => (string | number)[] | undefined) => new Set((hover ? [hover] : inGenre).flatMap((b) => pick(b) ?? []));
  const litE = lit((b) => b.effects), litC = lit((b) => b.conditions), litP = lit((b) => b.patterns);
  const counts = { e: inGenre.flatMap((b) => b.effects ?? []).length, p: new Set(inGenre.flatMap((b) => b.patterns ?? [])).size };

  return (
    <div data-build-matrix style={st.outer}>
      <style>{CSS}</style>
      <div style={st.top}>
        <div style={st.lead}>Pick a kind of game: everything it is built from lights up. Every block is plain JSON, and they mix freely.</div>
        <div data-genres style={st.genres} role="tablist">
          {GENRES.map((x) => (
            <button key={x.id} role="tab" aria-selected={x.id === genre} data-genre={x.id} onClick={() => setGenre(x.id)} onMouseEnter={() => setGenre(x.id)}
              style={{ ...st.genre, ...(x.id === genre ? st.genreOn : null) }}>{x.name}</button>
          ))}
        </div>
        <div data-genre-line style={st.genreLine}>
          <b style={{ color: '#f0d27a' }}>{g.name}.</b> {g.line} <span style={st.recipe}>{inGenre.length} blocks, {counts.p} patterns.</span>
        </div>
      </div>
      <div style={st.root}>
      <div style={st.left}>
        <table data-matrix style={st.table}>
          <thead>
            <tr>
              <th style={st.th} />
              {GENRES.map((x) => (
                <th key={x.id} style={{ ...st.colHead, ...(x.id === genre ? st.colOn : null) }} onMouseEnter={() => setGenre(x.id)} title={x.name}>
                  <span style={st.colText}>{x.short}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {GROUPS.map((gr) => [
              <tr key={gr.title}><td colSpan={GENRES.length + 1} style={st.group}>{gr.title}</td></tr>,
              ...gr.blocks.map((b) => {
                const on = b.genres.includes(genre);
                return (
                  <tr key={b.name} data-block={b.name} onMouseEnter={() => setHover(b)} onMouseLeave={() => setHover(null)}
                    style={{ ...st.row, opacity: on || hover === b ? 1 : 0.42, ...(hover === b ? st.rowHover : null) }}>
                    <td style={{ ...st.blockName, color: on ? '#f4e6c0' : '#b8a888' }}>{b.name}</td>
                    {GENRES.map((x) => {
                      const has = b.genres.includes(x.id);
                      return (
                        <td key={x.id} style={{ ...st.cell, ...(x.id === genre ? st.cellCol : null) }}>
                          {has && <span data-dot style={{ ...st.dot, ...(x.id === genre ? st.dotOn : null) }} />}
                        </td>
                      );
                    })}
                  </tr>
                );
              }),
            ])}
          </tbody>
        </table>
      </div>

      <div style={st.right}>
        <div data-block-detail style={st.detail}>
          {hover ? (
            <>
              <div style={st.detailTitle}>{hover.name}</div>
              <div style={st.detailEg}>e.g. {hover.eg}</div>
              <div style={st.detailJson}>
                {[...(hover.effects ?? []), ...(hover.conditions ?? []), ...(hover.json ?? [])].map((k) => <code key={k} style={st.code}>{k}</code>)}
                {(hover.patterns ?? []).map((n) => <span key={n} style={st.patTag}>pattern {n}: {PATTERNS[n - 1][1]}</span>)}
              </div>
            </>
          ) : (
            <>
              <div style={st.detailTitle}>{g.name}</div>
              <div style={st.detailHint}>Lit below: the effects, conditions and patterns a {g.name.toLowerCase()} is made of. Hover a block on the left to see the JSON behind it.</div>
            </>
          )}
        </div>
        <div style={st.box}>
          <div style={st.boxHead}><span style={st.boxN}>{EFFECTS.length}</span> effects <span style={st.boxSub}>what happens</span></div>
          <div style={st.chips}>{EFFECTS.map((e) => <code key={e} data-chip={e} style={{ ...st.chip, ...(litE.has(e) ? st.chipOn : null), ...(PLANNED.has(e) ? st.chipPlanned : null) }}>{e}</code>)}</div>
        </div>
        <div style={st.box}>
          <div style={st.boxHead}><span style={st.boxN}>{CONDITIONS.length}</span> conditions <span style={st.boxSub}>when it happens</span></div>
          <div style={st.chips}>{CONDITIONS.map((c) => <code key={c} data-chip={c} style={{ ...st.chip, ...(litC.has(c) ? st.chipOn : null), ...(PLANNED.has(c) ? st.chipPlanned : null) }}>{c}</code>)}</div>
        </div>
        <div style={st.box}>
          <div style={st.boxHead}><span style={st.boxN}>{PATTERNS.length}</span> puzzle patterns <span style={st.boxSub}>proven shapes, each plain JSON</span></div>
          <div style={st.patGroups}>
            {PATTERN_GROUPS.map(([name, a, b]) => (
              <div key={name} style={st.patGroup}>
                <div style={st.patGroupName}>{name}</div>
                {PATTERNS.slice(a - 1, b).map(([n, label]) => (
                  <div key={n} data-pattern={n} style={{ ...st.pat, ...(litP.has(n) ? st.patOn : null) }}><span style={st.patN}>{n}</span>{label}</div>
                ))}
              </div>
            ))}
          </div>
        </div>
        <div style={st.legend}><span style={{ ...st.chip, ...st.chipOn }}>lit</span> used by {hover ? hover.name.toLowerCase() : `a ${g.name.toLowerCase()}`} <span style={{ ...st.chip, ...st.chipPlanned, marginLeft: 12 }}>dashed</span> in the schema, not working yet</div>
      </div>
      </div>
    </div>
  );
}

const MONO = 'ui-monospace, Menlo, monospace';
const CSS = `
[data-genre]:hover { border-color: #f0d27a !important; color: #f0d27a !important; }
[data-block] td { transition: background 0.2s ease; }
[data-chip], [data-pattern] { transition: background 0.3s ease, color 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease; }
[data-dot] { transition: transform 0.25s ease, background 0.25s ease; }
@media (prefers-reduced-motion: reduce) { [data-chip], [data-pattern], [data-dot], [data-block] td { transition: none !important; } }
`;
const st: Record<string, CSSProperties> = {
  outer: { display: 'grid', gap: '12px', minWidth: 0 },
  top: { display: 'grid', gap: '8px' },
  root: { display: 'flex', flexWrap: 'wrap', gap: '22px', minWidth: 0, alignItems: 'flex-start' },
  left: { flex: '0 0 auto', maxWidth: '100%', display: 'grid', gap: '10px', alignContent: 'start' },
  right: { flex: '1 1 380px', minWidth: 0, display: 'grid', gap: '10px', alignContent: 'start' },
  head: { display: 'grid', gap: '6px' },
  title: { fontSize: 'clamp(22px, 2.2vw, 30px)', color: '#f0d27a', letterSpacing: '2px', textTransform: 'uppercase' },
  lead: { fontSize: '15px', color: '#d8ccae', lineHeight: 1.5, maxWidth: '62ch' },
  genres: { display: 'flex', flexWrap: 'wrap', gap: '6px' },
  genre: { fontFamily: MONO, fontSize: '12px', letterSpacing: '0.5px', color: '#d8ccae', background: 'rgba(10,9,7,0.7)', border: '1px solid rgba(120,100,60,0.6)', borderRadius: '999px', padding: '6px 12px', cursor: 'pointer' },
  genreOn: { color: '#120e06', background: '#f0d27a', borderColor: '#f0d27a', boxShadow: '0 0 16px rgba(240,210,122,0.4)' },
  genreLine: { fontSize: '15px', color: '#e2d6b8', lineHeight: 1.5 },
  recipe: { fontFamily: MONO, fontSize: '12px', color: '#b8a472', marginLeft: '6px' },
  scroll: { display: 'flex', flexWrap: 'wrap', gap: '16px', alignItems: 'flex-start' },
  tableWrap: { flex: '0 1 auto', maxWidth: '100%', overflowX: 'auto', borderRadius: '10px' },
  table: { borderCollapse: 'separate', borderSpacing: 0, background: 'rgba(8,7,5,0.82)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '10px', overflow: 'hidden' },
  th: { padding: '8px 10px' },
  colHead: { padding: '10px 2px 6px', verticalAlign: 'bottom', cursor: 'pointer', borderBottom: '1px solid rgba(120,100,60,0.35)' },
  colOn: { background: 'rgba(240,210,122,0.12)' },
  colText: { display: 'inline-block', writingMode: 'vertical-rl', transform: 'rotate(180deg)', fontFamily: MONO, fontSize: '11px', letterSpacing: '1px', color: '#d8c89a', whiteSpace: 'nowrap' },
  group: { fontFamily: MONO, fontSize: '10.5px', letterSpacing: '2.5px', textTransform: 'uppercase', color: '#c9a95a', padding: '7px 12px 3px', borderTop: '1px solid rgba(120,100,60,0.25)' },
  row: { cursor: 'default', transition: 'opacity 0.25s ease' },
  rowHover: { background: 'rgba(240,210,122,0.08)' },
  blockName: { fontSize: '14px', padding: '2px 14px 2px 12px', whiteSpace: 'nowrap' },
  cell: { width: '30px', height: '21px', textAlign: 'center', padding: 0 },
  cellCol: { background: 'rgba(240,210,122,0.1)' },
  dot: { display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', background: 'rgba(217,181,74,0.55)' },
  dotOn: { background: '#fff0c0', boxShadow: '0 0 8px rgba(240,210,122,0.9)', transform: 'scale(1.35)' },
  detail: { minHeight: '118px', background: 'rgba(8,7,5,0.82)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '10px', padding: '14px 16px', display: 'grid', gap: '8px', alignContent: 'start' },
  detailTitle: { fontSize: '18px', color: '#f0d27a' },
  detailEg: { fontSize: '14px', color: '#c9a95a', fontStyle: 'italic', lineHeight: 1.45 },
  detailJson: { display: 'flex', flexWrap: 'wrap', gap: '5px' },
  detailHint: { fontSize: '14px', color: '#9a8a68', lineHeight: 1.5 },
  code: { fontFamily: MONO, fontSize: '11.5px', color: '#f0e2b8', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(217,181,74,0.4)', borderRadius: '4px', padding: '2px 6px' },
  patTag: { fontFamily: MONO, fontSize: '11px', color: '#120e06', background: '#d9b54a', borderRadius: '4px', padding: '2px 6px' },
  toolbox: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(380px, 100%), 1fr))', gap: '14px' },
  box: { background: 'rgba(8,7,5,0.82)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '10px', padding: '12px 14px', display: 'grid', gap: '10px', alignContent: 'start' },
  boxHead: { fontSize: '15px', color: '#e2d6b8', display: 'flex', alignItems: 'baseline', gap: '8px', flexWrap: 'wrap' },
  boxN: { fontSize: '26px', color: '#f0d27a', lineHeight: 1 },
  boxSub: { fontFamily: MONO, fontSize: '11px', color: '#9a8a68', letterSpacing: '1px' },
  chips: { display: 'flex', flexWrap: 'wrap', gap: '4px' },
  chip: { fontFamily: MONO, fontSize: '11px', color: '#8a7c60', background: 'rgba(0,0,0,0.35)', border: '1px solid rgba(120,100,60,0.35)', borderRadius: '4px', padding: '2px 6px' },
  chipOn: { color: '#120e06', background: '#f0d27a', borderColor: '#f0d27a', boxShadow: '0 0 10px rgba(240,210,122,0.35)' },
  chipPlanned: { borderStyle: 'dashed', opacity: 0.7 },
  patGroups: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(135px, 1fr))', gap: '10px 12px' },
  patGroup: { display: 'grid', gap: '4px', alignContent: 'start' },
  patGroupName: { fontFamily: MONO, fontSize: '10px', letterSpacing: '2px', textTransform: 'uppercase', color: '#c9a95a' },
  pat: { fontSize: '13px', color: '#8a7c60', display: 'flex', gap: '8px', alignItems: 'baseline', padding: '2px 6px', borderRadius: '4px', border: '1px solid transparent' },
  patOn: { color: '#f4e6c0', background: 'rgba(240,210,122,0.14)', borderColor: 'rgba(240,210,122,0.5)' },
  patN: { fontFamily: MONO, fontSize: '11px', color: '#c9a95a', minWidth: '16px', textAlign: 'right' },
  legend: { fontFamily: MONO, fontSize: '11px', color: '#9a8a68', display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' },
};
