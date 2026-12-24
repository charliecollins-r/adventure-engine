import { useRef, useState, type CSSProperties, type FocusEvent, type MouseEvent } from 'react';
import { ClipVideo, clipFor, useClips, type Clip } from './BuildClips';

/**
 * The Build page's capability map ("What you can make"): twenty kinds of game, the building blocks each one is made
 * from, and the whole toolbox (every effect, condition and design pattern in docs/ADVENTURE_SCHEMA.md). Pick a kind
 * of game and everything it uses lights up, in the colour of its group; hover anything for a short popover.
 * Kinds of game are described generically: no titles, studios or characters.
 */

type Genre = { id: string; name: string; short: string; line: string; example?: string };
const GENRES: Genre[] = [
  // the three kinds we ship first, each naming its game (round 8: opening on a genre with no example oversold)
  { id: 'E', name: 'Escape room', short: 'Escape', line: 'One room, one door, and everything you need is already here.', example: 'Like Tilly and the Attic Door.' },
  { id: 'T', name: 'Stealth infiltration', short: 'Stealth', line: 'Guards on a clock, cameras to plan by, places to hide.', example: 'Like Blackmarsh Supermax.' },
  { id: 'H', name: 'Survival horror', short: 'Horror', line: 'Light running out, something hunting you, nowhere safe for long.', example: 'Like The Harvest.' },
  { id: 'F', name: 'Fairy-tale quest', short: 'Fairy tale', line: 'A hero crosses a painted kingdom, collects odd things and dies in a dozen inventive ways.' },
  { id: 'S', name: 'Space comedy', short: 'Space', line: 'A hapless hero, a deadpan narrator, and deaths that land as punchlines.' },
  { id: 'P', name: 'Swashbuckling comedy', short: 'Pirates', line: 'Duels of wit, a cursed treasure, and puzzles that run on jokes.' },
  { id: 'G', name: 'Gothic mystery', short: 'Gothic', line: 'A manor that remembers, something in the walls, and a choice at the very end.' },
  { id: 'N', name: 'Noir detective', short: 'Noir', line: 'Clues you carry in your head, suspects who lie, more than one ending.' },
  { id: 'W', name: 'Country-house whodunit', short: 'Whodunit', line: 'A body in the library, and every guest has a secret.' },
  { id: 'V', name: 'Cosy village mystery', short: 'Cosy', line: 'Tea, gossip and a missing cat. Nobody gets hurt.' },
  { id: 'L', name: 'Time-loop mystery', short: 'Time loop', line: 'The same hour, again and again, until you learn what changes it.' },
  { id: 'C', name: 'Cosmic horror', short: 'Cosmic', line: 'Old books, older things, and a mind that slowly frays.' },
  { id: 'X', name: 'Heist', short: 'Heist', line: 'A vault, a plan, and timing that has to be perfect.' },
  { id: 'D', name: 'Dungeon delve', short: 'Dungeon', line: 'Torches, traps, and a dragon who might just want to talk.' },
  { id: 'A', name: 'Wasteland survival', short: 'Wasteland', line: 'Scavenge, ration and patch things up in a broken world.' },
  { id: 'Z', name: 'Space station repair', short: 'Station', line: 'A dying station, a power grid to reroute, and air running low.' },
  { id: 'M', name: 'Island of machines', short: 'Machines', line: 'A lonely place full of strange devices, and nobody to explain them.' },
  { id: 'O', name: 'Frontier western', short: 'Western', line: 'A dusty town, a stranger, and a showdown at noon.' },
  { id: 'I', name: 'Interactive story', short: 'Story', line: 'Mostly words and choices: a tale that branches and remembers.' },
  { id: 'K', name: 'Gentle storybook', short: 'Gentle', line: 'Gentle puzzles, friendly voices, and nothing that can hurt you.' },
];
const ALL = GENRES.map((g) => g.id).join('');

type Block = { name: string; eg: string; effects?: string[]; conditions?: string[]; patterns?: number[]; json?: string[]; genres: string };
type Group = { title: string; color: string; glyph: string; blocks: Block[] };
const GROUPS: Group[] = [
  { title: 'Story and choice', color: '#c3a8d6', glyph: '❦', blocks: [
    { name: 'Branching dialogue', eg: 'A prisoner who remembers whether you kept your promise.', effects: ['show_dialogue', 'set_flag'], conditions: ['flag_is', 'flag_not'], patterns: [26], genres: 'FSPGNWVLCDOIKX' },
    { name: 'Choices that matter', eg: 'Spare the creature, or take its key. The last act remembers.', effects: ['conditional_effect'], patterns: [12, 25, 27], genres: 'FGNTWLOICA' },
    { name: 'Cutscenes and a playable prologue', eg: 'The stars go out one by one while you can still move.', effects: ['play_cutscene', 'camera_zoom', 'play_pose'], json: ['setting.cutscenes', 'setting.prologue'], genres: 'FSGHTXLCZO' },
    { name: 'Endings and a score', eg: 'Seven endings, and points for being curious.', effects: ['game_over', 'add_score'], json: ['win_conditions'], genres: 'FSPGNWLIOX' },
    { name: 'Voiced lines with moving lips', eg: 'A dispatcher crackling in over a helmet radio.', effects: ['message'], json: ['voice', 'style', 'spoken'], genres: ALL },
  ] },
  { title: 'Puzzles', color: '#d9c79c', glyph: '✦', blocks: [
    { name: 'Puzzle chains', eg: 'An easy first win, then each answer opens the next question.', patterns: [1, 2, 3], genres: 'FEKMVZD' },
    { name: 'Items and inventory', eg: 'A glass shard that cuts a strap, and later a wire.', effects: ['add_item', 'remove_item', 'transform_item', 'equip_item'], conditions: ['has_item', 'not_has_item', 'item_count'], patterns: [6, 9], genres: 'FSPGNHEKWXADVZ' },
    { name: 'Combining things', eg: 'A strap and a hook become a grappling line.', json: ['combinations'], patterns: [19], genres: 'FSPEKADZ' },
    { name: 'Keypads and rhythm locks', eg: 'A code painted on a wall, entered three rooms away.', effects: ['open_widget'], conditions: ['widget_solved'], json: ['puzzle_widgets'], genres: 'MENTXZC' },
    { name: 'Knowledge you carry', eg: 'Nothing in your pockets: the answer is in your head.', patterns: [8, 10], genres: 'NMEGWLCV' },
    { name: 'Machines and power', eg: 'Route the power, then the door has something to open with.', effects: ['set_state'], conditions: ['object_state'], patterns: [22, 23], genres: 'MESZXA' },
    { name: 'Looking closer', eg: 'Lean in on a desk and find the drawer behind the drawer.', effects: ['show_closeup', 'set_view'], json: ['back_label'], patterns: [7, 24], genres: 'NMEGWVIC' },
    { name: 'Misdirection and many answers', eg: 'Three ways past the guard, and one shiny thing that leads nowhere.', patterns: [18, 20, 21], genres: 'PNSFWXV' },
  ] },
  { title: 'Danger', color: '#e0907a', glyph: '✸', blocks: [
    { name: 'Deaths with a warning', eg: 'Look first: the hum was the warning. Undo, and try again.', effects: ['game_over'], patterns: [15], json: ['allow_undo'], genres: 'FSHGDACO' },
    { name: 'Checkpoints', eg: 'Die deep in the maze and start at its door, not the beginning.', effects: ['set_checkpoint', 'clear_checkpoint'], conditions: ['checkpoint_is'], genres: 'FSHTDAZL' },
    { name: 'Running out', eg: 'Nine breaths to cross the dark. A cold draught means air.', effects: ['meter_add', 'meter_set', 'meter_transfer'], conditions: ['meter_below', 'time_after', 'time_before'], patterns: [14, 30], json: ['meters'], genres: 'HETACZX' },
    { name: 'Patrols and cameras', eg: 'Watch the feed, learn the sweep, cross on the gap.', conditions: ['patrol_near', 'patrol_active', 'killer_is'], patterns: [13], json: ['patrols', 'cctv', 'screen_feed'], genres: 'THXD' },
    { name: 'Hunters behind the walls', eg: 'It hums when it is one room away.', effects: ['pursuer_divert', 'pursuer_reset', 'sense'], conditions: ['pursuer_near'], json: ['pursuers'], genres: 'HGCD' },
    { name: 'Hiding and noise', eg: 'Into the drawer before the footsteps reach the door.', effects: ['start_hiding', 'stop_hiding', 'add_noise', 'set_noise'], conditions: ['is_hiding', 'not_hiding', 'noise_above', 'noise_below'], patterns: [11, 16, 28], genres: 'THXA' },
    { name: 'Traps and distractions', eg: 'Drop the tray, and the guard goes to look.', patterns: [13, 17], genres: 'TPHXD' },
  ] },
  { title: 'A living world', color: '#b3c48e', glyph: '❀', blocks: [
    { name: 'Rooms, exits and walking', eg: 'Click the floor and he walks there, round the table.', effects: ['set_view', 'traverse', 'set_character'], conditions: ['view_is', 'not_in_view'], json: ['walk_area', 'sizes', 'line', 'foreground'], genres: ALL },
    { name: 'A world that changes', eg: 'After the alarm, every light in the ship turns red.', effects: ['advance_phase', 'show_object', 'hide_object', 'move_object', 'set_animation', 'play_animation', 'trigger_event', 'visual_cue'], conditions: ['phase_is', 'object_visible', 'object_hidden'], patterns: [4, 5, 29], json: ['events', 'lighting_variants'], genres: 'GMHFLZCA' },
    { name: 'Rhythms and cycles', eg: 'Leave on the in-breath, or the duct blows you back.', conditions: ['cycle_is'], json: ['cycles'], genres: 'MHLZ' },
    { name: 'Sound, music and light', eg: 'Footsteps on metal, a hum that fades from room to room, a shooting star.', effects: ['play_sound', 'random_message', 'delay_then', 'sequence'], json: ['ambient_audio', 'ambient_lighting', 'glow', 'particles'], genres: ALL },
  ] },
  { title: 'Help, built in', color: '#f0c95a', glyph: '✧', blocks: [
    { name: 'Hints that sharpen', eg: 'A nudge first; the answer only if you ask again.', json: ['view.hints'], genres: ALL },
    { name: 'Teaching by doing', eg: 'The opening scene is the tutorial.', json: ['setting.tutorial'], genres: 'FSEKV' },
    { name: 'Passwords', eg: 'Reach the drop day and the game hands you YARD BIRD: type it on the card next time.', json: ['setting.passwords'], genres: ALL },
    { name: 'Secrets for replay', eg: 'Live through three close shaves and the win card counts a secret: "1 of 3", the rest ???.', json: ['setting.secrets'], genres: ALL },
  ] },
];
const groupOf = new Map<Block, Group>(GROUPS.flatMap((g) => g.blocks.map((b) => [b, g] as [Block, Group])));

// The whole toolbox, as docs/ADVENTURE_SCHEMA.md lists it, with a one-line meaning for each.
const EFFECTS: [string, string][] = [
  ['message', 'Show a line, optionally with a recorded voice.'], ['random_message', 'Say one of several lines, picked at random.'],
  ['set_flag', 'Remember something: a named fact for later.'], ['set_state', 'Change an object: open, broken, lit, empty.'],
  ['add_item', 'Put something in the inventory.'], ['remove_item', 'Take an item away: used up, or given.'],
  ['transform_item', 'Turn one item into another.'], ['equip_item', 'Wear an item, drawn on the hero.'],
  ['show_object', 'Make something appear in a room.'], ['hide_object', 'Make something disappear.'],
  ['move_object', 'Send something running along a path: a cat off through a door.'],
  ['set_animation', 'Make an object glimmer, pulse, or stop.'], ['play_animation', 'Play a one-shot animation on a sprite.'],
  ['set_view', 'Go to another room or close-up.'], ['show_closeup', 'Show a detail picture in a frame.'],
  ['show_dialogue', 'Open a conversation with choices.'], ['open_widget', 'Open a keypad or rhythm lock.'],
  ['game_over', 'End the game: a win, or a death with a hint.'], ['add_score', 'Award points, once.'],
  ['advance_phase', 'Move the story on to its next stage.'], ['conditional_effect', 'Do one thing or another, depending.'],
  ['delay_then', 'Wait a few seconds, then do something.'], ['sequence', 'Stage a moment beat by beat, each line waiting for the last.'], ['play_sound', 'Play a sound effect.'],
  ['play_cutscene', 'Play a short cinematic.'], ['camera_zoom', 'Push the camera in on a point.'], ['play_pose', 'Play a pose in the hero\'s place, then bring her back.'], ['set_character', "Change the hero's pose or look."],
  ['traverse', 'Move the hero along a path: climb, leap, fall.'], ['add_noise', 'Make noise something might hear.'],
  ['set_noise', 'Set the noise level outright.'], ['start_hiding', 'Hide: in a locker, under a bed.'],
  ['stop_hiding', 'Come out of hiding.'], ['meter_add', 'Raise or drain a meter: air, light, sanity.'],
  ['meter_set', 'Set a meter, e.g. refill it.'], ['meter_transfer', 'Move some of one meter into another.'],
  ['set_checkpoint', 'Save a place to restart from.'], ['clear_checkpoint', 'Forget the save point.'],
  ['pursuer_divert', 'Lure the hunter somewhere else.'], ['pursuer_reset', 'Send the hunter back to the start.'],
  ['sense', 'Tell the player what is close by, and where.'], ['trigger_event', 'Fire a named event. Planned.'],
  ['visual_cue', 'Shake the picture, or pulse it red.'],
];
const CONDITIONS: [string, string][] = [
  ['flag_is', 'A remembered fact is true.'], ['flag_not', 'A remembered fact is not true.'],
  ['object_state', 'An object is in a given state.'], ['has_item', 'The player carries an item.'],
  ['not_has_item', "The player doesn't carry it."], ['item_count', 'The player carries at least this many things.'],
  ['view_is', 'The player is in this room.'], ['not_in_view', 'The player is anywhere but this room.'],
  ['phase_is', 'The story is at this stage.'], ['widget_solved', 'A lock has been solved.'],
  ['object_visible', 'A thing or person is there to see.'], ['object_hidden', 'A thing or person is gone or hidden.'],
  ['noise_above', "It's louder than this."], ['noise_below', "It's quieter than this."],
  ['is_hiding', 'The player is hidden.'], ['not_hiding', 'The player is out in the open.'],
  ['patrol_near', 'A patrol is about to walk in.'], ['patrol_active', 'A patrol is sweeping somewhere.'],
  ['pursuer_near', 'The hunter is close.'], ['meter_below', 'A meter is running low.'],
  ['cycle_is', 'A rhythm is at this beat: a breath, a tide, a gust.'], ['checkpoint_is', 'The last save point is this one.'],
  ['time_after', 'Once the clock passes a moment.'], ['time_before', 'While the clock is still short of a moment.'],
  ['killer_is', "The killer's mood. Planned."],
];
// specified but not working yet: trigger_event is a no-op, killer_is always false (drawn dashed)
const PLANNED = new Set(['trigger_event', 'killer_is']);
const PATTERNS: [number, string, string][] = [
  [1, 'Gateway puzzle', 'An easy first win, with no prerequisites.'], [2, 'Dependency chain', 'Each answer opens the next question.'],
  [3, 'The fork', 'Two puzzles at once; solve either first.'], [4, 'Progressive reveal', 'The room tells you more each time you return.'],
  [5, 'False summit', 'The exit opens onto one more problem.'], [6, 'Dual-purpose item', 'One thing, two very different uses.'],
  [7, 'Nested secret', 'A box inside a box inside a drawer.'], [8, 'Knowledge gate', 'The key is something you know, not something you hold.'],
  [9, 'Revelation tool', 'A lens or light that shows what was hidden.'], [10, 'Cross-reference', 'Two clues from two places make the answer.'],
  [11, 'Noise tradeoff', 'Faster, but louder.'], [12, 'Evidence gamble', 'Take a risk to learn more.'],
  [13, 'Distraction window', 'Lure the guard away, then move.'], [14, 'Ticking clock', 'Decide before time runs out.'],
  [15, 'Bait and punish', 'The obvious move is a trap, fairly warned.'], [16, 'Sound masking', 'Move while something louder covers you.'],
  [17, 'Trap setting', "Prepare the room for what's coming."], [18, 'Red herring', 'A shiny thing that leads nowhere.'],
  [19, 'Emergent combination', 'Two odd things make a useful third.'], [20, 'Multi-path solution', 'More than one way through.'],
  [21, 'Rule subversion', 'Break the rule the game taught you.'], [22, 'Machine world', 'Devices with no instructions to figure out.'],
  [23, 'Power routing', 'Send the power where it is needed.'], [24, 'Perspective alignment', 'See it from the right spot.'],
  [25, 'Moral fork', 'A choice that costs something either way.'], [26, 'The accomplice', 'Someone who helps if you help them.'],
  [27, 'Point of no return', 'A door that closes behind you.'], [28, 'Camouflage', 'Hide by blending in.'],
  [29, 'The echo', 'What you do here changes something there.'], [30, 'Decay clock', 'The world gets worse while you wait.'],
];
/** The toolbox's counts, the one source for every number the menu shows (the Build door and page header read it):
 *  rows as ADVENTURE_SCHEMA's tables list them (equip/unequip_item and meter_below/above are one row each; the
 *  composites all_of/any_of are not counted), and how many of those work today. tools/check-docs.mjs checks EFFECTS,
 *  CONDITIONS and PLANNED against tools/schema-keys.json. */
export const TOOLBOX = {
  effects: { listed: EFFECTS.length, working: EFFECTS.filter(([e]) => !PLANNED.has(e)).length },
  conditions: { listed: CONDITIONS.length, working: CONDITIONS.filter(([c]) => !PLANNED.has(c)).length },
  patterns: PATTERNS.length,
};
const PATTERN_GROUPS: [string, number, number][] = [['Structure', 1, 5], ['Items and knowledge', 6, 10], ['Risk and reward', 11, 17], ['Solution design', 18, 24], ['Story and choice', 25, 27], ['Environment', 28, 30]];

type Tip = { title: string; text: string; color: string; x: number; y: number; right: boolean; clip?: Clip };

/** A genre's recipe as a little stacked bar: how many blocks it uses from each group, in the group colours. */
function RecipeBar({ id, width = 64 }: { id: string; width?: number }) {
  const parts = GROUPS.map((g) => ({ c: g.color, n: g.blocks.filter((b) => b.genres.includes(id)).length }));
  const total = parts.reduce((a, p) => a + p.n, 0) || 1;
  return (
    <span style={{ display: 'inline-flex', width, height: 4, borderRadius: 2, overflow: 'hidden', background: 'rgba(255,255,255,0.08)' }}>
      {parts.map((p, i) => <span key={i} style={{ width: `${(p.n / total) * 100}%`, background: p.c }} />)}
    </span>
  );
}

export function BuildMatrix() {
  const [genre, setGenre] = useState<string>('E');
  const [hover, setHover] = useState<Block | null>(null);
  const [tip, setTip] = useState<Tip | null>(null);
  // the effect and condition chips: only the lit ones (this kind of game, or the hovered block) until "Show all"
  const [showAll, setShowAll] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  // a chip or block with a filmed example shows it (tools/make-build-clips.mjs; the owner, Dec 12 2026: "discovery of
  // new stuff more visual for a human")
  const clips = useClips();
  const g = GENRES.find((x) => x.id === genre)!;
  const blocks = GROUPS.flatMap((gr) => gr.blocks);
  const inGenre = blocks.filter((b) => b.genres.includes(genre));
  // what is lit, and in which group's colour (the first block that uses it)
  const litMap = <K extends string | number>(pick: (b: Block) => K[] | undefined) => {
    const m = new Map<K, string>();
    for (const b of hover ? [hover] : inGenre) for (const k of pick(b) ?? []) if (!m.has(k)) m.set(k, groupOf.get(b)!.color);
    return m;
  };
  const litE = litMap((b) => b.effects), litC = litMap((b) => b.conditions), litP = litMap((b) => b.patterns);
  const usedP = new Set(inGenre.flatMap((b) => b.patterns ?? [])).size;

  /** A popover under the hovered element, in the root's own (unscaled) coordinates: the page may be scaled to fit. */
  const showTip = (el: HTMLElement, title: string, text: string, color: string, clip?: Clip) => {
    const root = rootRef.current; if (!root) return;
    const r = el.getBoundingClientRect(), rr = root.getBoundingClientRect();
    const k = rr.width / root.offsetWidth || 1;
    const x = (r.left - rr.left) / k, y = (r.bottom - rr.top) / k + 6;
    const right = x > root.offsetWidth * 0.62;
    setTip({ title, text, color, x: right ? (r.right - rr.left) / k : x, y, right, clip });
  };
  const tipProps = (title: string, text: string, color = '#d9b54a', clip?: Clip) => ({
    onMouseEnter: (e: MouseEvent<HTMLElement>) => showTip(e.currentTarget, title, text, color, clip),
    onMouseLeave: () => setTip(null),
    // keyboard too: a chip with a clip is focusable, and shows the same card on focus
    ...(clip ? { tabIndex: 0, 'data-has-clip': clip.key, onFocus: (e: FocusEvent<HTMLElement>) => showTip(e.currentTarget, title, text, color, clip), onBlur: () => setTip(null) } : null),
  });
  const chipStyle = (on: string | undefined, planned: boolean): CSSProperties => ({
    ...st.chip,
    // a planned one stays dashed even when its block lights it, as the legend says (round 8: trigger_event lit among
    // the working effects): drawn in the block's colour, but outlined, not filled
    ...(on && !planned ? { color: '#0d0b08', background: on, borderColor: on, boxShadow: `0 0 12px ${on}66` } : null),
    ...(planned ? { ...st.chipPlanned, ...(on ? { color: on, borderColor: on } : null) } : null),
  });

  return (
    <div ref={rootRef} data-build-matrix style={st.outer}>
      <style>{CSS}</style>
      <div data-genres-head style={st.genresHead}>
        <span style={st.genresStep}>Explore</span>
        <span style={st.genresTitle}>Pick a kind of game</span>
        <span style={st.genresSub}>Each one lights up the building blocks it's made of. Try one, then make it yours.</span>
      </div>
      <div data-genres style={st.genres} role="tablist">
        {GENRES.map((x) => (
          <button key={x.id} role="tab" aria-selected={x.id === genre} data-genre={x.id} onClick={() => setGenre(x.id)} onMouseEnter={() => setGenre(x.id)}
            style={{ ...st.genre, ...(x.id === genre ? st.genreOn : null) }}>
            <span>{x.name}</span><RecipeBar id={x.id} width={x.id === genre ? 96 : 80} />
          </button>
        ))}
      </div>

      <div style={st.root}>
        <div style={st.left}>
          <div data-genre-card style={st.genreCard}>
            <div style={st.genreName}>{g.name}</div>
            <div style={st.genreLine}>{g.line}</div>
            {g.example && <div data-genre-example style={{ ...st.genreLine, color: '#d9b54a', fontStyle: 'italic' }}>{g.example}</div>}
            <div style={st.legendRow}>
              {GROUPS.map((gr) => {
                const n = gr.blocks.filter((b) => b.genres.includes(genre)).length;
                return <span key={gr.title} style={{ ...st.legendItem, color: gr.color, opacity: n ? 1 : 0.35 }}>{gr.glyph} {n}</span>;
              })}
              <span style={st.recipe}>{inGenre.length} blocks · {usedP} patterns</span>
            </div>
          </div>
          <div data-matrix style={st.matrix}>
            {/* one column: the chosen kind of game (round 3: twenty columns of dots were a wall; the genre buttons above switch it) */}
            <div style={st.headRow}>
              <div style={st.cornerCell}>Building blocks</div>
              <div style={st.colOneHead}>{g.short}</div>
            </div>
            {GROUPS.map((gr) => (
              <div key={gr.title} style={st.groupBlock}>
                <div style={{ ...st.groupTitle, color: gr.color }}><span style={{ ...st.groupBar, background: gr.color }} />{gr.glyph} {gr.title}</div>
                {gr.blocks.map((b) => {
                  const on = b.genres.includes(genre);
                  return (
                    <div key={b.name} data-block={b.name} onMouseEnter={() => setHover(b)} onMouseLeave={() => setHover(null)}
                      style={{ ...st.row, opacity: on || hover === b ? 1 : 0.38, ...(hover === b ? { background: `${gr.color}1f` } : null) }}>
                      <div style={{ ...st.blockName, color: on ? '#f4e6c0' : '#a89878' }}>{b.name}</div>
                      <div style={{ ...st.cellOne }} {...(on ? tipProps(g.name, `${b.name}: ${b.eg}`, gr.color) : {})}>
                        {on && <span data-dot style={{ ...st.dot, background: gr.color, boxShadow: `0 0 10px ${gr.color}`, transform: 'scale(1.45)' }} />}
                      </div>
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>

        <div style={st.right}>
          <div data-block-detail style={{ ...st.detail, borderColor: hover ? groupOf.get(hover)!.color : 'rgba(120,100,60,0.5)', boxShadow: hover ? `0 0 24px ${groupOf.get(hover)!.color}33` : 'none' }}>
            {(() => {
              // a block is always shown: the hovered one, else the first one this kind of game uses ("For example"), so
              // the panel is never an empty instruction (round 2)
              const b = hover ?? inGenre[0];
              if (!b) return <div style={st.detailEg}>Hover a block to see the JSON behind it.</div>;
              const gr = groupOf.get(b)!;
              return (
                <>
                  <div style={{ ...st.detailKicker, color: gr.color }}>{hover ? `${gr.glyph} ${gr.title}` : `For example · hover any block for its JSON`}</div>
                  {(() => {
                    // the block's filmed example beside its words, small, so the map stays one screen
                    const c = clipFor(clips, [...(b.effects ?? []), ...(b.json ?? []), ...(b.conditions ?? [])]);
                    return (
                      <div style={st.detailRow}>
                        <div style={{ display: 'grid', gap: '4px', flex: 1, minWidth: 0 }}>
                          <div style={st.detailTitle}>{b.name}</div>
                          <div style={st.detailEg}>{b.eg}</div>
                        </div>
                        {c && (
                          <div data-block-clip={c.key} style={st.blockClip}>
                            <ClipVideo clip={c} play />
                            <div style={st.clipWhere}>{c.showcase}, {c.room}</div>
                          </div>
                        )}
                      </div>
                    );
                  })()}
                  <div style={st.detailJson}>
                    {[...(b.effects ?? []), ...(b.conditions ?? []), ...(b.json ?? [])].map((k) => <code key={k} style={st.code}>{k}</code>)}
                    {(b.patterns ?? []).map((n) => <span key={n} style={{ ...st.patTag, background: gr.color }}>#{n} {PATTERNS[n - 1][1]}</span>)}
                  </div>
                </>
              );
            })()}
          </div>
          <div style={st.toolRow}>
            <div style={st.box}>
              <div style={st.boxHead}><span style={st.boxN}>{TOOLBOX.effects.working}</span> working effects <span style={st.boxSub}>what happens{TOOLBOX.effects.listed > TOOLBOX.effects.working ? ` · ${TOOLBOX.effects.listed - TOOLBOX.effects.working} more planned` : ''}</span>
                <button data-chips-all aria-pressed={showAll} style={st.showAll} onClick={() => setShowAll((v) => !v)}>{showAll ? 'Only the lit ones' : `Show all ${EFFECTS.length + CONDITIONS.length}`}</button></div>
              <div style={st.chips}>{EFFECTS.filter(([e]) => showAll || litE.has(e)).map(([e, d]) => <code key={e} data-chip={e} {...tipProps(e, d, litE.get(e), clipFor(clips, [e]))} style={chipStyle(litE.get(e), PLANNED.has(e))}>{e}</code>)}</div>
            </div>
            <div style={st.box}>
              <div style={st.boxHead}><span style={st.boxN}>{TOOLBOX.conditions.working}</span> working conditions <span style={st.boxSub}>when it happens{TOOLBOX.conditions.listed > TOOLBOX.conditions.working ? ` · ${TOOLBOX.conditions.listed - TOOLBOX.conditions.working} more planned` : ''}</span></div>
              <div style={st.chips}>{CONDITIONS.filter(([c]) => showAll || litC.has(c)).map(([c, d]) => <code key={c} data-chip={c} {...tipProps(c, d, litC.get(c), clipFor(clips, [c]))} style={chipStyle(litC.get(c), PLANNED.has(c))}>{c}</code>)}</div>
            </div>
          </div>
          <div style={{ ...st.box, flex: 1 }}>
            <div style={st.boxHead}><span style={st.boxN}>{PATTERNS.length}</span> puzzle patterns <span style={st.boxSub}>proven shapes, each plain JSON</span></div>
            <div style={st.patGroups}>
              {PATTERN_GROUPS.map(([name, a, b]) => (
                <div key={name} style={st.patGroup}>
                  <div style={st.patGroupName}>{name}</div>
                  {PATTERNS.slice(a - 1, b).map(([n, label, d]) => {
                    const on = litP.get(n);
                    return (
                      <div key={n} data-pattern={n} {...tipProps(`${n}. ${label}`, d, on, clipFor(clips, [`pattern ${n}`]))}
                        style={{ ...st.pat, ...(on ? { color: '#f4ecd8', background: `${on}24`, borderColor: `${on}99` } : null) }}>
                        <span style={{ ...st.patN, ...(on ? { background: on, color: '#0d0b08' } : null) }}>{n}</span>{label}
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
            <div style={st.legend}>Lit in the colour of the block that uses it · <span style={{ ...st.chip, ...st.chipPlanned }}>dashed</span> in the schema, not working yet</div>
          </div>
        </div>
      </div>

      {tip && (
        <div data-tip style={{ ...st.tip, borderColor: tip.color, top: tip.y, ...(tip.right ? { right: rootRef.current ? rootRef.current.offsetWidth - tip.x : 0 } : { left: tip.x }) }}>
          {tip.clip && <div data-tip-clip={tip.clip.key} style={st.tipClip}><ClipVideo clip={tip.clip} play /><div style={st.clipWhere}>{tip.clip.title} · {tip.clip.showcase}, {tip.clip.room}</div></div>}
          <div style={{ ...st.tipTitle, color: tip.color }}>{tip.title}</div>
          <div>{tip.text}</div>
        </div>
      )}
    </div>
  );
}

const MONO = 'ui-monospace, Menlo, monospace';
const CSS = `
[data-genre] { transition: background 0.25s ease, border-color 0.25s ease, color 0.25s ease, transform 0.2s ease; }
[data-genre]:hover { transform: translateY(-1px); border-color: #f0d27a !important; }
[data-block] { transition: background 0.2s ease, opacity 0.25s ease; }
[data-chip], [data-pattern] { cursor: help; transition: background 0.3s ease, color 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease, transform 0.15s ease; }
[data-chip]:hover, [data-pattern]:hover { transform: translateY(-1px); border-color: #fff0c0 !important; }
[data-dot] { transition: transform 0.25s ease, background 0.25s ease, box-shadow 0.25s ease; }
[data-block] > div:hover [data-dot] { transform: scale(1.8) !important; }
[data-tip] { animation: kq-tip-in 0.16s ease-out; }
@keyframes kq-tip-in { from { opacity: 0; transform: translateY(-3px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { [data-genre], [data-chip], [data-pattern], [data-dot], [data-block], [data-tip] { transition: none !important; animation: none !important; } }
`;
const PANEL = 'linear-gradient(160deg, rgba(28,22,12,0.9), rgba(8,7,5,0.88))';
const st: Record<string, CSSProperties> = {
  outer: { position: 'relative', display: 'flex', flexDirection: 'column', gap: '12px', minWidth: 0 },
  genresHead: { display: 'flex', flexWrap: 'wrap', alignItems: 'baseline', gap: '6px 14px' },
  genresStep: { fontFamily: MONO, fontSize: '14px', letterSpacing: '2px', textTransform: 'uppercase', color: '#1a1408', background: '#f0d27a', borderRadius: '999px', padding: '3px 10px', alignSelf: 'center' },
  genresTitle: { fontSize: '30px', color: '#f0d27a', letterSpacing: '0.5px', textShadow: '0 0 18px rgba(240,210,122,0.35)' },
  genresSub: { fontSize: '16px', color: '#e2d6b8' },
  genres: { display: 'flex', flexWrap: 'wrap', gap: '7px', padding: '10px', borderRadius: '14px', border: '1px solid rgba(240,210,122,0.4)', background: 'linear-gradient(160deg, rgba(240,210,122,0.10), rgba(240,210,122,0.02))', boxShadow: '0 0 24px rgba(240,210,122,0.12) inset' },
  genre: { display: 'inline-flex', flexDirection: 'column', alignItems: 'flex-start', gap: '5px', fontFamily: MONO, fontSize: '16px', letterSpacing: '0.2px', color: '#eadfc2', background: 'rgba(10,9,7,0.75)', border: '1px solid rgba(160,130,70,0.6)', borderRadius: '12px', padding: '8px 11px 9px', cursor: 'pointer' },
  genreOn: { color: '#fff0c0', background: 'linear-gradient(160deg, rgba(240,210,122,0.34), rgba(240,210,122,0.1))', borderColor: '#f0d27a', boxShadow: '0 0 22px rgba(240,210,122,0.45)', transform: 'scale(1.04)' },
  root: { display: 'flex', flexWrap: 'wrap', gap: '18px', minWidth: 0, alignItems: 'stretch' },
  left: { flex: '0 0 auto', maxWidth: '100%', display: 'flex', flexDirection: 'column', gap: '10px' },
  right: { flex: '1 1 420px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: '10px' },
  genreCard: { background: PANEL, border: '1px solid rgba(240,210,122,0.35)', borderRadius: '14px', padding: '12px 16px', display: 'grid', gap: '5px' },
  genreName: { fontSize: '22px', color: '#f0d27a', letterSpacing: '1px' },
  genreLine: { fontSize: '14.5px', color: '#e2d6b8', lineHeight: 1.45, maxWidth: '64ch' },
  legendRow: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '12px', marginTop: '2px' },
  legendItem: { fontFamily: MONO, fontSize: '12px' },
  recipe: { fontFamily: MONO, fontSize: '11.5px', color: '#9a8a68', marginLeft: 'auto' },
  // the blocks flow in two columns (one column was ~30 rows tall and pushed the page past one screen)
  matrix: { flex: 1, background: PANEL, border: '1px solid rgba(120,100,60,0.4)', borderRadius: '14px', padding: '6px 8px 10px', columns: '340px 2', columnGap: '14px' },
  headRow: { display: 'flex', alignItems: 'flex-end', columnSpan: 'all' },
  cornerCell: { width: '238px', flex: '0 0 238px', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#9a8a68', padding: '6px 8px 4px 16px' },
  colOneHead: { width: '96px', flex: '0 0 96px', fontFamily: MONO, fontSize: '12px', letterSpacing: '1px', textAlign: 'center', color: '#fff0c0', background: 'rgba(240,210,122,0.14)', borderRadius: '6px 6px 0 0', padding: '6px 4px 4px' },
  cellOne: { width: '96px', flex: '0 0 96px', height: '24px', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'help', background: 'rgba(240,210,122,0.12)' },
  showAll: { marginLeft: 'auto', fontFamily: MONO, fontSize: '12px', letterSpacing: '1px', color: '#f0d27a', background: 'transparent', border: '1px solid rgba(240,210,122,0.5)', borderRadius: '6px', padding: '3px 9px', cursor: 'pointer' },
  groupBlock: { marginTop: '6px', breakInside: 'avoid' },
  groupTitle: { display: 'flex', alignItems: 'center', gap: '7px', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', padding: '4px 6px 3px' },
  groupBar: { width: '3px', height: '11px', borderRadius: '2px' },
  row: { display: 'flex', alignItems: 'center', borderRadius: '7px', cursor: 'default' },
  blockName: { width: '238px', flex: '0 0 238px', fontSize: '15px', padding: '2px 8px 2px 16px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
  dot: { display: 'inline-block', width: '7px', height: '7px', borderRadius: '50%' },
  detail: { minHeight: '124px', background: PANEL, border: '1px solid', borderRadius: '14px', padding: '12px 16px', display: 'grid', gap: '6px', alignContent: 'start', transition: 'border-color 0.25s ease, box-shadow 0.25s ease' },
  detailKicker: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#9a8a68' },
  detailTitle: { fontSize: '19px', color: '#f4e6c0' },
  detailEg: { fontSize: '14px', color: '#c9b78a', fontStyle: 'italic', lineHeight: 1.45 },
  detailJson: { display: 'flex', flexWrap: 'wrap', gap: '5px', marginTop: '2px' },
  code: { fontFamily: MONO, fontSize: '11.5px', color: '#f0e2b8', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(217,181,74,0.35)', borderRadius: '6px', padding: '2px 7px' },
  patTag: { fontFamily: MONO, fontSize: '12.5px', color: '#0d0b08', borderRadius: '6px', padding: '2px 7px' },
  toolRow: { display: 'grid', gridTemplateColumns: 'minmax(0, 1.25fr) minmax(0, 1fr)', gap: '10px' },
  box: { background: PANEL, border: '1px solid rgba(120,100,60,0.4)', borderRadius: '14px', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: '9px' },
  boxHead: { fontSize: '15px', color: '#e2d6b8', display: 'flex', alignItems: 'baseline', gap: '8px', flexWrap: 'wrap' },
  boxN: { fontSize: '26px', color: '#f0d27a', lineHeight: 1 },
  boxSub: { fontFamily: MONO, fontSize: '12.5px', color: '#9a8a68', letterSpacing: '1px' },
  chips: { display: 'flex', flexWrap: 'wrap', gap: '4px' },
  chip: { fontFamily: MONO, fontSize: '12.5px', color: '#8a7c60', background: 'rgba(0,0,0,0.35)', border: '1px solid rgba(120,100,60,0.3)', borderRadius: '6px', padding: '2px 7px' },
  chipPlanned: { borderStyle: 'dashed', opacity: 0.7 },
  patGroups: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(135px, 1fr))', gap: '10px 12px', flex: 1, alignContent: 'start' },
  patGroup: { display: 'grid', gap: '4px', alignContent: 'start' },
  patGroupName: { fontFamily: MONO, fontSize: '11.5px', letterSpacing: '2px', textTransform: 'uppercase', color: '#c9a95a' },
  pat: { fontSize: '13px', color: '#8a7c60', display: 'flex', gap: '8px', alignItems: 'center', padding: '2px 6px 2px 3px', borderRadius: '8px', border: '1px solid transparent' },
  patN: { fontFamily: MONO, fontSize: '12px', color: '#c9a95a', minWidth: '20px', height: '18px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', borderRadius: '5px', background: 'rgba(255,255,255,0.05)' },
  legend: { fontFamily: MONO, fontSize: '12.5px', color: '#9a8a68', display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' },
  tip: { position: 'absolute', zIndex: 50, maxWidth: '300px', pointerEvents: 'none', background: 'rgba(16,12,6,0.97)', border: '1px solid', borderRadius: '10px', padding: '9px 12px', fontSize: '13.5px', lineHeight: 1.45, color: '#efe3c4', boxShadow: '0 10px 30px rgba(0,0,0,0.6)' },
  tipClip: { width: '276px', display: 'flex', flexDirection: 'column', gap: '4px', marginBottom: '7px' },
  blockClip: { display: 'flex', flexDirection: 'column', gap: '3px', width: '176px', flex: '0 0 176px' },
  detailRow: { display: 'flex', gap: '12px', alignItems: 'flex-start' },
  clipWhere: { fontFamily: MONO, fontSize: '11px', letterSpacing: '0.5px', color: '#9a8a68' },
  tipTitle: { fontFamily: MONO, fontSize: '12px', marginBottom: '3px' },
};
