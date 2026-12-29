export interface Metadata {
  id: string;
  title: string;
  description: string;
  author: string;
  difficulty: string;
  estimated_minutes: number;
  /** "young" for a gentle game with no danger ("all", the default, otherwise). The validator holds it to the gentle
   *  rules (no deaths); the player keeps a reached password's banner up a little longer. */
  audience?: 'young' | 'all';
  /** Short tags that say what makes this adventure distinct, shown as small chips on its adventure card (the first
   *  few; all of them in its About panel) and, later, as its Steam Workshop tags (docs/STEAM.md). A tag is a
   *  few words, with an optional family prefix that picks the chip's colour: "theme: prison break", "feature: day loop",
   *  "style: VGA pixel art"; a plain tag ("cozy") is fine. At most 10, each 24 characters or fewer after the prefix (tools/lint/tags.mjs). */
  tags?: string[];
  version: string;
  patterns_used?: string[];
  /** A short credits line shown on the adventure's main-menu card, e.g. "Voices by ElevenLabs (elevenlabs.io)". */
  credits?: string;
  /** A painting (path in the adventure folder) for the title screen behind the menu. Default: the first view's background. */
  cover?: string;
  /** The cover come alive: a short, muted, seamless loop (path, or paths in the order to try, e.g. a .webm then an
   *  .mp4) the card plays over `cover` while the pointer is on it or it has focus. Same framing as the cover; made by
   *  tools/cover-video.mjs. Never downloaded before a hover; never played for players who prefer reduced motion. */
  cover_video?: string | string[];
  /** Where the card holds a cover it has to crop (a tall cover on a wide phone card): the cover's subject, as a
   *  percentage of its height from the top (0-100; default 50, the middle). The cover video is cropped the same way. */
  cover_focus?: number;
  /** A one-line, spoiler-free teaser for the title-screen menu. Default: the description. */
  tagline?: string;
  /** A line on how this adventure was made. Not shown on the card since Dec 20 2026 (no maker line or "how it was made"
   *  there; the Build page says how the shipped ones were made): kept for the record, and a new adventure leaves it out. */
  made_note?: string;
  /** Who made it, kept for the record only (not shown on the card since Dec 20 2026; credit people in `credits`). */
  made_by?: string;
  /** Honest numbers about how it was made, kept for the record (not shown on the card since Dec 20 2026), e.g. [{"n": "118 s", "label": "to build"}]. */
  made_stats?: { n: string; label: string }[];
  /** The heading of that block. Default "How it was made". */
  made_stats_title?: string;
  /** Marks one of the Showcase adventures that ship with the engine (Tilly, Blackmarsh). No card shows a badge for it
   *  (since Dec 17 2026); the card is the same as any other. */
  showcase?: boolean;
  /** A short badge on the card in the Showcase badge's place, e.g. "First community adventure" (32 characters at most).
   *  Read only for the adventures that ship in adventures/manifest.json; a package's or Workshop item's is ignored. */
  highlight?: string;
  /** How big it is, shown under "At a glance" on its Community card, e.g. "One room" or "Act 1 of 5 · 200 screens". */
  size?: string;
  /** The prompt the adventure's foundation started from. Not on the card since Dec 20 2026; the Build page quotes one shipped
   *  adventure's as a real starting prompt. A new adventure keeps its builder's ask in design.md instead. */
  made_prompt?: string;
  /** How hard it is, 1 (anyone can do it) to 10 (Sierra at its cruellest), shown as stars out of 10 on its menu card. */
  difficulty_rating?: number;
  /** How long a first play takes, as shown on its menu card, with a plain hyphen, e.g. "15-25 min" or "1-2 hours" (else "about <estimated_minutes> min"). */
  play_time?: string;
  /** A looping ambience (path in the adventure folder) for the title screen. It starts with the first click or key if the
   *  browser blocks autoplay, and stops when the game starts. */
  menu_audio?: string;
  /** Its volume, 0..1. Default 0.7. */
  menu_audio_volume?: number;
  /** Where the adventure stands. "under_construction": its card, About panel and a short notice before Play (Play
   *  anyway / Back) say "Still being built", nothing more. Omit it for a finished adventure. */
  status?: 'under_construction';
  /** A builder's note on what is playable so far. Not shown to players (owner, Dec 21 2026: the menu gives no
   *  detail, only "Still being built"). */
  status_note?: string;
  /** Settings for the validator's lint checks (tools/lint/); the engine ignores them. `reveals`: a name the hero can't
   *  know yet → the flag that must be true before any line may use it, e.g. {"Curator": "curator_glimpsed"}.
   *  `pose_fit`: a play_pose sprite id → why its size or anchor is right as it is (tools/lint/pose-fit.mjs skips it).
   *  `clues`: a keypad widget id → the "flag=value" that means its clue has been seen, e.g. {"color_lock":
   *  "drawing_seen=true"}: the soft-lock search's fair keypads and hint trail (and the validator's route checks) enter
   *  the code only after it, the way a player must. */
  lint?: {
    reveals?: Record<string, string>; pose_fit?: Record<string, string>; clues?: Record<string, string>;
    /** Speakers who talk with no portrait by design (the hero, a tannoy): tools/lint/speaker-portraits.mjs skips them. */
    no_portrait?: string[];
    /** A character → phrases its lines must never use (tools/lint/characters.mjs): a line is about it when it names
     *  it (the key or one of `names`), sits on one of its `objects`, or is spoken by it. */
    characters?: Record<string, { names?: string[]; objects?: string[]; forbid: string[] }>;
    /** An object id → why its Hand/use stand spot is right as it is (tools/lint/stand-spot.mjs skips it). */
    stand_spot?: Record<string, string>;
    /** Opt in to the stand-spot check (d): a Hand/use spot that puts his figure in front of a person or a changing
     *  sprite farther back (a far ship in a window). Off by default so existing strict checks don't move; accept one
     *  with "hide:<id>" in `stand_spot`. */
    stand_spot_hides?: boolean;
    /** A meter id → why its on_empty may move him to another room (tools/lint/meter-empty-view.mjs warns otherwise). */
    meter_set_view?: Record<string, string>;
    /** An animated sprite object id → why a click may hide it with nothing to carry it off (tools/lint/vanish.mjs). */
    vanish?: Record<string, string>;
    /** The words the --showcase words-vs-picture check looks for in Look and entry lines gated on a flag ("dark",
     *  "open", "gone"…), replacing its default list; false turns the check off (tools/lint/words-picture.mjs). */
    change_words?: string[] | false;
    /** The hero's deeds on a visible thing the same check looks for in Hand, use and Move lines ("I close his eyes",
     *  "I set it upright"), replacing its default list; false turns the deed half off (tools/lint/words-picture.mjs). */
    deed_words?: string[] | false;
    /** The spelling the game is written in, "en-GB" (colour, grey, centre; -ize is fine, Oxford style) or "en-US"
     *  (color, gray, center): tools/lint/locale.mjs warns on a word spelt the other way. */
    locale?: 'en-GB' | 'en-US';
    /** A flag → why such a line may name it with nothing in the room's picture reading it (tools/lint/words-picture.mjs). */
    words_picture?: Record<string, string>;
    /** An item id → the object ids it should answer with its own use_item, not the generic fallback
     *  (tools/lint/item-coverage.mjs warns on a pair with none), e.g. {"magnet": ["lantern"]}. */
    item_affinity?: Record<string, string[]>;
    /** Object ids that are people for the item-coverage lint's person check (over those found from Talk: a dialogue
     *  or a line with someone else's `speaker`): each should answer half the items tried on him (tools/lint/item-coverage.mjs). */
    people?: string[];
  };
}

export interface RoomStyle {
  background_color: string;
  wall_color: string;
  floor_color: string;
}

export interface SoundEffects {
  room_transition?: string;
  item_pickup?: string;
  intro_voice?: string;
  discovery?: string;
  /** Played whenever an action raises the noise level by 3 or more (a clang, an alarm). */
  noise?: string;
  /** Played when two items are combined successfully. Default: item_pickup. */
  combine?: string;
  /** Played when the game ends in a death (game_over result "lose"); the music fades out under it. */
  death?: string;
  /** Played when the game ends in a win (game_over result "win" or a win condition). */
  win?: string;
  /** setting.secrets: the chime as a secret is found (a secret's own `sound` first). Default: a soft harp run. */
  secret?: string;
  [key: string]: string | undefined;
}

export interface LightSource {
  x: number;
  y: number;
  radius: number;
  color: [number, number, number];
  pulse_speed: number;
  pulse_amount: number;
  alpha: number;
  phase?: number;
  /** "hero": the light goes where the hero goes (a lamp she carries). `x` and `y` are then an offset from his feet,
   *  in fractions of the viewport (e.g. `y: -0.12` centres it on his chest). See ADVENTURE_SCHEMA → ambient_lighting. */
  follow?: 'hero';
}

export interface AmbientLighting {
  lights: LightSource[];
  flicker?: boolean;
  /** How the lights mix with the painting: "normal" (default: a coloured haze over it) or "screen" (they lighten
   *  it as light does, never washing a dark room grey): a lamp in a dark hold. */
  blend?: 'normal' | 'screen';
}

/** setting.pixel_art: the game is low-resolution pixel art (a VGA-style picture drawn big). See ADVENTURE_SCHEMA → Pixel Art. */
export interface PixelArtSetting {
  /** The picture's size in game pixels (e.g. 384 x 216; 320 x 180). One game pixel is 960 / width CSS px at stage scale 1. */
  width: number;
  height: number;
  /** "auto" (default): the full-screen picture snaps to a whole number of screen pixels per game pixel when that keeps
   *  it at least 85% as big as the window allows, else it fills the window (nearest-neighbour either way).
   *  "always": always a whole number (smaller, black bars). "never": always fill the window. */
  integer_scale?: 'auto' | 'always' | 'never';
}

export interface Setting {
  initial_view: string;
  /** Pixel-art rendering: backgrounds, close-ups, sprites and portraits are drawn with hard, square pixels at any window
   *  size (nearest-neighbour, never smoothed), and sprites snap to the game-pixel grid. */
  pixel_art?: PixelArtSetting;
  ambient_text: string;
  room_style: RoomStyle;
  ambient_audio?: string | string[];
  intro_text?: string[];
  /** A voice clip per intro_text page (same order; null for a silent page), played as each page appears. */
  intro_voices?: (string | null)[];
  /** What the paged intro_text shows behind its words: a painting (path), or false for black.
   *  Default: the starting view's painting, dimmed. */
  intro_backdrop?: string | false;
  /** With a painting behind intro_text, the player character stands sharp at the start view's spot, talking through
   *  the pages; at the end the room comes into focus and play starts on that frame. Default on; false hides them. */
  intro_figure?: boolean;
  /** Animated intro cinematic: painted scenes with sprites, lights, particles, narration and sound. Replaces intro_text when present. */
  intro_scenes?: IntroScene[];
  /** Show the adventure's title card before intro_scenes. Default true; false when a scene places it later (title_card). */
  intro_title?: boolean;
  sounds?: SoundEffects;
  /** Death screens offer "Undo last move" (back to just before the fatal action). Default true. */
  allow_undo?: boolean;
  /** Noise points that fade each time the player goes to another room (set_view). Default 0. */
  noise_decay?: number;
  /** Smallest rise in noise that plays setting.sounds.noise. Default 3. */
  noise_sound_min?: number;
  /** Total points available; shows "Score: x of max" in the title bar and on the end screen. */
  max_score?: number;
  /** Background music, on its own channel: it keeps playing across rooms until a view asks for a different track. */
  music?: string;
  /** Music volume, 0..1. Default 0.3. */
  music_volume?: number;
  /** The way out of a returning conversation (show_dialogue.return) when it names none. Default "Goodbye.". */
  dialogue_leave_label?: string;
  /** A returning conversation (show_dialogue.return) shows the choices already picked dimmed with a check, so a list of
   *  questions shows which are asked. Default true; false shows every choice alike. Presentation only. */
  dialogue_mark_asked?: boolean;
  /** `music` plays only while these conditions hold: it fades in (2 s) when they first hold and fades out when they
   *  stop. Absent = always. A view's own `music` still overrides it. */
  music_when?: Condition[];
  /** Music that follows the game's state rather than the room: the first entry whose `when` holds plays instead of
   *  any other track (a view's own `music` included), e.g. an alarm cue while the hunters are out. `music: null` is
   *  silence. None holds: the usual view `music`, then `music`/`music_when`. */
  music_variants?: { when: Condition[]; music: string | null }[];
  /** How the game opens after the intro: the eyes open (fade from black), sounds.intro_voice describes the room,
   *  and the player stands up (the `standup` sprite set) as the voice ends. */
  wake?: {
    /** Seconds of black before the eyes start to open. Default 0.2. */
    hold_seconds?: number;
    /** Seconds the eyes take to open. Default: the whole voice (or 4 s without one). */
    fade_seconds?: number;
    /** Seconds of black and stillness before the voice starts. Default 0. */
    voice_delay?: number;
    /** Seconds after the eyes start opening by which he is up, even if the voice is still talking (it plays on).
     *  Default: he gets up as the voice ends. */
    stand_by?: number;
    /** The earliest moment (seconds from the wake-up's start, the black hold included) he starts getting up, however
     *  short the wake line is, so he never stands before his eyes are open. Default: no floor. */
    stand_from?: number;
    /** The eyes open halfway, flutter shut, then open for real. Default false. */
    blink?: boolean;
  };
  /** Optional first-play tutorial: short tips that advance when the player does the thing. Skippable. */
  tutorial?: Tutorial;
  /** The right-click badge at the top of the picture (a mouse with its right button lit, the verb icon turning
   *  through the four verbs) until the player has changed verbs three times. On by default whenever there is no
   *  tip-box tutorial; `false` turns it off. */
  verb_nudge?: boolean;
  /** "Show me what I can click": holding Tab (or Space, when nothing else is open), or the ☰ menu's entry, marks every
   *  thing in the room the player can click (a dot) and every way out (an arrow) for as long as it's held. Default
   *  true; false turns it off. An object's `reveal: false` keeps a secret out of it. */
  hotspot_reveal?: boolean;
  /** Hovering a thing with the mouse lights the cursor and shows the thing's `name` beside it (mouse only: nothing on
   *  touch). Default true; false turns it off for the whole adventure. Never shown for a hidden thing, a pass-through
   *  sprite, a backdrop over half the picture, or an object with `hover: false` or `reveal: false`. See
   *  ADVENTURE_SCHEMA → Hover names. */
  hover_names?: boolean;
  /** A double-click on a way out leaves at once: the walk to it is skipped and its Move interaction runs from the
   *  spot the walk would have ended on (a gated exit still refuses). Default true; false turns it off. Never while
   *  hiding, with a patrol near, or in a shared game. A view's own `quick_exit: false` turns it off there. See
   *  ADVENTURE_SCHEMA → Quick exits. */
  quick_exit?: boolean;
  /** How fast a pose the player has already watched once plays again (play_pose, start_hiding's way in): its steps
   *  and `at_frame` cues take 1/this of their time and its sprites animate this many times faster. Default 2; 1 turns
   *  it off; at most 4. Presentation only: every step effect, sound and `then` still lands, in order. The first
   *  showing is always at full length; never in a shared game, beside timed effects or inside a `sequence`. See
   *  ADVENTURE_SCHEMA → Poses seen before play faster. */
  pose_replay_speed?: number;
  /** What a click on open floor does. `"walk"` (the default): he walks there whichever verb is up (a click on a thing
   *  still does the verb; a click off the floor, on sky or a wall, still gets the verb's `empty` line). `"verb"`: the
   *  older rule, only Move walks and every other verb says its `empty` line. Presentation only: a walk is the walk
   *  Move makes. See ADVENTURE_SCHEMA → Interaction Verbs. */
  floor_click?: 'walk' | 'verb';
  /** The journal: every line shown this game, newest first, with key lines (message `journal: true`) pinned on top.
   *  Players open it with ☰ → Journal or the J key. Default on; `false` hides it. See ADVENTURE_SCHEMA → Journal. */
  journal?: boolean;
  /** A one-time tip the first time the player gets an item ("Click an item to use it…"). Default on; false hides it;
   *  a string is the adventure's own wording (in its hero's voice); `{text, voice}` also says it out loud (a clip in
   *  the hero's voice). On a touch screen `touch_text` (and its `touch_voice`) is shown instead, a tip that says "tap";
   *  without one, an unvoiced tip has its "click" words read as "tap". It never shows over a puzzle widget. */
  item_tip?: boolean | string | { text: string; voice?: string; touch_text?: string; touch_voice?: string };
  /** Saved games: ☰ → Save game / Restore game (a few slots and an autosave on every room change, in the player's
   *  browser) and Continue on the adventure's card. Default true; false turns them off (a short game, a demo). */
  saves?: boolean;
  /** Full screen: the first time the player gets an item, the Items tab on the right edge glows and pulses for about
   *  3 s, so they see where their items went. Default true; false turns it off; "every" pulses it for every new item
   *  and shows that item's icon on the tab for about 1.5 s. */
  item_tab_pulse?: boolean | 'every';
  /** Paper grain on the hero and every object sprite, so clean, flat sprite art sits in a textured painted room
   *  instead of reading as a sticker on it: a number (0-1, how strong; about 0.35 is a start) or `{amount, scale}`
   *  (`scale`: the grain's size in screen px, default 1.5). A view's `sprite_grain` overrides it; a sprite's
   *  `grain: false` or `filter: "none"` opts out. Never in a pixel-art game (it blurs the pixel grid). Default off. */
  sprite_grain?: SpriteGrain;
  /** Hovering a way out (an object whose Move interaction leads to another room and can run right now) shows a small
   *  pill with the room's name beside the hotspot, e.g. "→ Exercise Yard". Default false. See ADVENTURE_SCHEMA → Exit hints. */
  exit_hints?: boolean;
  /** Full screen: multiplies the subtitle text size (default 1). 1.3 suits beginner readers. Clamped to 0.7–2. */
  subtitle_scale?: number;
  /** Full-screen subtitles: "soft" (default: outlined words centred at the bottom, no box), "band" (light text on a dark
   *  box) or "box" (a Sierra-style talk box: a translucent dark panel with a thin double border, sized to the words,
   *  the speaker's name at its top left). */
  subtitle_style?: 'band' | 'soft' | 'box';
  /** Who speaks, by name (message.speaker, show_dialogue.speaker) → their portrait. A line with a `speaker` and no
   *  `portrait` of its own is framed with its speaker's portrait: the first `variants` entry whose `when` holds, else
   *  `portrait`. The box names the speaker by the portrait's `name` (default: the key). See ADVENTURE_SCHEMA → Portraits. */
  speakers?: Record<string, SpeakerDef>;
  /** Full screen: at most this many lines show in the subtitle band at once; the newest win and older ones drop out
   *  early (the journal keeps every line). Default: no limit. */
  subtitle_max_lines?: number;
  /** Full screen: the subtitle band moves to the top while a figure stands in the bottom of the picture under it.
   *  Unset (the default): play_pose figures only (kneeling, riding, fishing: the moment stays in view). true: also
   *  the player character's feet and patrol units, so a line never covers what is about to catch him. false: the
   *  band never moves (a line's `position` still can). */
  subtitle_avoid?: boolean;
  /** Bonus points on offer (add_score with `bonus: true`): the {max_bonus} in bonus_format. Not part of max_score. */
  max_bonus?: number;
  /** The end screen's bonus line, under the score: {bonus} and {max_bonus} are filled in (e.g. "Secret giggles: {bonus}
   *  of {max_bonus}"). Default "Bonus: {bonus} of {max_bonus}" (or "Bonus: {bonus}"). Shown when max_bonus is set or a
   *  bonus point was earned (with none earned only as bonus_none). */
  bonus_format?: string;
  /** The end screen's bonus line when none was found ({max_bonus} filled in), e.g. "Secret giggles: none yet. There
   *  are six hiding up here." Unset: no bonus line then, never "0 of 6". */
  bonus_none?: string;
  /** Secrets for replay (owner, Dec 21 2026: "the mystery is the point"): named combinations a player can stumble on,
   *  each found once, the first time all its `when` conditions hold (checked where events are, after every action and
   *  clock step). Inconsequential by rule: nothing can read whether a secret was found (no condition type does), so a
   *  secret never changes what can happen, and the soft-lock search leaves them out. A find adds its `points` to its
   *  own tally (never the score or max_score), plays a soft chime and shows a quiet toast; the win card counts them
   *  ("Secrets: 2 of 5"), naming the found ones and leaving the rest "???". */
  secrets?: Secret[];
  /** What the win card tells about secrets: "count" (default): how many of how many, the found ones by title and the
   *  rest as "???"; "titles": the unfound titles too, as hints; "none": no tally at all (pure mystery). */
  secrets_reveal?: 'none' | 'count' | 'titles';
  /** The adventure's own word for its secrets on the toast and the card ("Bush lore"). Default "Secrets". */
  secrets_label?: string;
  /** The end screen's score line in the adventure's own words: {score} and {max} are filled in (e.g. "{score} of {max}
   *  stars!"). Default "Score: {score} of {max}". */
  score_format?: string;
  /** A small chip at the top left of the picture saying where the player is in the adventure's own time (day, time of
   *  day, schedule). The first entry whose `when` holds is shown; `{flag:name}` in its text is that flag's value;
   *  `{secrets}` and `{secrets_total}` are the setting.secrets found this game and how many there are. */
  status_line?: { when: Condition[]; text: string }[];
  /** The game clock: seconds of play (it stops during the intro, dialogue, puzzle widgets, close-ups and death screens).
   *  Patrols run on it. `show: true` puts the elapsed time (m:ss) in the title bar, so players can learn a patrol's rhythm. */
  clock?: {
    show?: boolean;
    /** true: the clock (and so every patrol, cycle and time_after trigger) waits while a voiced line is playing or a
     *  line the player must hear (`lock_input`) holds the picture, so a player who listens is never caught for it. */
    hold_for_voice?: boolean;
    /** true: the clock waits while the player is in a close-up (a view with `back_label`, unless it is a `cctv`
     *  feed, which exists to watch things move): reading a clue up close never gets him caught. */
    hold_in_closeups?: boolean;
  };
  /** TEMPORARY testing aid: a title-bar button that runs these effects (e.g. hand over everything and jump to a later
   *  section). Remove from the adventure before release. */
  dev_skip?: DevSkip | DevSkip[];
  /** Passwords, like an old console game's: a short code the player types (on the adventure's card or in the in-game
   *  ☰ menu) to start a fresh game in a fully realized later state, and that the game shows him when he gets there.
   *  Player-facing and packed (unlike dev_skip). See ADVENTURE_SCHEMA → Passwords. */
  passwords?: Password[];
  /** false: a reached code shows no banner; it goes to the journal and ☰ → Codes quietly (a young or short game where a
   *  card mid-play would interrupt). Default true. */
  passwords_banner?: boolean;
  /** Buttons beside the verbs for things the player does to himself (hold your breath and listen, squeeze the lung-sac).
   *  Each runs its effects like an interaction; shown while `when` holds. See ADVENTURE_SCHEMA → Player actions. */
  actions?: PlayerAction[];
  /** Named cinematics, in the same format as intro_scenes, that the play_cutscene effect plays in the middle of the
   *  game (full screen, skippable). See ADVENTURE_SCHEMA → Cutscenes and a playable prologue. */
  cutscenes?: Record<string, IntroScene[]>;
  /** Who tells the story in the engine's own lines (generic refusals, empty clicks): "second_person" (default: "You can't go
   *  that way.") or "first_person" (the hero's thoughts: "I can't go that way."). Match it to how the adventure's text is written. */
  narration?: 'first_person' | 'second_person';
  /** The adventure's own catch-all lines, in its hero's voice, used instead of the engine's generic ones (one is
   *  picked at random). Per verb for an object with no matching interaction (`{object}` = its name, lower case);
   *  `empty` for a click on nothing; `self` for a click on the player character. Verbs: look, move, hand, talk,
   *  use_item. A verb left out keeps the engine's line. See ADVENTURE_SCHEMA → Fallback lines. */
  fallbacks?: Fallbacks;
  /** One smart click for gentle games: the starting verb is "auto", and a left-click on a thing runs Hand when it
   *  has a Hand interaction, walks through it when it is an exit, and otherwise Looks. Right-click still cycles
   *  look, move, hand and talk (and back to auto). Default false. See ADVENTURE_SCHEMA → Setting. */
  simple_verbs?: boolean;
  /** Walking views: the default look range for every object (game units, 960x720, at the hero's full size). A Look
   *  on a thing farther than this from his feet walks him toward it until he is in range, then the look runs.
   *  Absent or false = off (look from anywhere). A view's `look_range` and an object's own win over it. Exits,
   *  `walk_to: false` objects, non-walking views and a hero in hiding are exempt. See ADVENTURE_SCHEMA → Look range. */
  look_range?: number | false;
  /** Walking views: the default talk range (game units), found and measured like look_range: a Talk on a thing
   *  farther than this walks him up to it first, then the talk runs. Absent or false = off (talk from anywhere).
   *  A view's and an object's own `talk_range` win over it. See ADVENTURE_SCHEMA → Talk range. */
  talk_range?: number | false;
  /** A playable opening before the real start: after the intro cinematic the game begins in `view` (not initial_view),
   *  with no wake-up. The prologue ends with a play_cutscene effect that has `wake: true` (the wake-up staging then plays
   *  in whatever view its `then` effects lead to). While it runs, the clock is stopped and a "Skip intro" button jumps
   *  straight to initial_view and the wake-up. Skipped entirely with ?skipIntro, ?view or ?dev. */
  prologue?: { view: string; skip_label?: string };
}

/** A HUD button that runs effects (setting.actions). */
export interface PlayerAction {
  id: string;
  label: string;
  /** Tooltip. */
  title?: string;
  /** Shown only while these hold. */
  when?: Condition[];
  effects: Effect[];
  /** The game's main action (a diver's boots, a lantern): a large button in the bottom-left corner of the picture
   *  that never fades with the HUD, instead of a small one in the top row. */
  prominent?: boolean;
  /** A key that runs it (one letter or digit, e.g. "B"), shown on the button. Not J, I, F or T (the journal, items,
   *  full screen and chat). */
  key?: string;
}

/** A counter shown on the HUD (breath, a lung-sac, a countdown). See ADVENTURE_SCHEMA → Meters. */
/** A testing shortcut: a button that runs `effects` (e.g. hands over a section's items and moves you there). Remove before release. */
/** A testing shortcut (setting.dev_skip). `menu: true` also shows it in the ☰ menu without ?dev (a temporary testing aid; packages never carry dev_skip). */
export interface DevSkip {
  label: string; effects: Effect[]; menu?: boolean;
  /** The rooms a player has been in by this milestone: seeded as visited, so a shut way out names a room he has seen
   *  (exit_hints) after a start here as after playing there. See ADVENTURE_SCHEMA → Passwords. */
  seen_views?: string[];
}

/** A password (setting.passwords): a code that starts a fresh game in a later state. See ADVENTURE_SCHEMA → Passwords. */
export interface Password {
  /** Unique within the adventure; the reached list (localStorage) and the soft-lock search's --from-password use it. */
  id: string;
  /** What the player sees: where the code takes him, in the game's voice ("Day 3: the kite is read"). */
  title: string;
  /** What he types: 4 to 12 letters (A-Z) and digits (2-9; no 0 or 1, which read as O and I) once spaces and hyphens
   *  are dropped. Matched without case, spaces or hyphens: "kite 47", "KITE-47" and "Kite47" are the same code. */
  code: string;
  /** Start from setting.dev_skip entry N's effects (a milestone the soft-lock search proves), then run `effects`. */
  from_dev_skip?: number;
  /** The effects that build the state from a fresh game (the shape of a dev_skip entry's): items, flags, object
   *  states, shown and hidden objects, the score, a checkpoint, and a set_view last. */
  effects?: Effect[];
  /** When these all hold (checked after every move), the game shows him the code once ("Password: …, write it down"),
   *  pins it in the journal and adds it to the ☰ menu's Codes. Absent: never shown (a code only the builder hands out). */
  reveal_when?: Condition[];
  /** The rooms a player has been in by this code's milestone (advkit.adventure.password_from_route(seen=True) reads them
   *  from the route): seeded as visited, so the exit hints name the rooms he has seen, as after playing there. A code
   *  started from a dev_skip takes that entry's `seen_views` too. */
  seen_views?: string[];
}

export interface Meter {
  id: string;
  label?: string;
  max: number;
  /** Starting value. Default max. */
  initial?: number;
  /** Drawn on the HUD while these hold. Default: while active_when holds. */
  visible_when?: Condition[];
  /** cost_per_move is taken (and on_empty can fire) only while these hold. Default always. */
  active_when?: Condition[];
  /** Taken each time the player goes to another view (set_view), after the move; close-ups (views with a back_label) are free. */
  cost_per_move?: number;
  /** HUD look: "pips" (one dot per point, default) or "bar". */
  style?: 'pips' | 'bar';
  /** With pips: how many points each pip holds (default 1). A pip fills partway as its points go, so a 20-point
   *  meter with `pip_value: 4` is five squares a quarter at a time: a long range the eye still reads at a glance. */
  pip_value?: number;
  color?: string;
  /** The hover popover on the HUD gauge: what the meter tracks and how to keep it up, in a sentence or two
   *  ("Every walk to another place costs a drop. Drink boiled water, or the vine at the fig."). Without it the
   *  popover says only the value and, for a meter with cost_per_move, that travel uses it up. */
  tip?: string;
  /** The HUD gauge glows red and pulses while these hold, as it does when the value is low (a leak draining it,
   *  a fire spreading): the player sees at once that something is using it up. Default never. */
  alert_when?: Condition[];
  /** A message and/or sound when the value drops to `at` or below. */
  warnings?: { at: number; message?: string; sound?: string }[];
  /** Runs once when the value reaches 0 while active (again only after it has been refilled). */
  on_empty?: Effect[];
}

/** A rhythm on the game clock (a lung breathing, vents firing). See ADVENTURE_SCHEMA → Cycles. */
export interface Cycle {
  id: string;
  /** The phases in order; the cycle's period is the sum of their seconds. */
  phases: { id: string; seconds: number; sound?: string; message?: string }[];
  /** Seconds added to the clock before working out the phase (to put cycles out of step). */
  offset?: number;
  /** Runs only while these hold (otherwise cycle_is is false for every phase). */
  when?: Condition[];
  /** A phase's sound and message are given only while the player is in one of these views (default: never). */
  views?: string[];
}

/** Something that hunts the player from behind walls, one step per move, and can only reach him at marked views.
 *  See ADVENTURE_SCHEMA → Pursuers. */
export interface Pursuer {
  id: string;
  name?: string;
  /** It hunts only while these hold. */
  when?: Condition[];
  /** The views it hunts in; leaving them resets it to start_distance. */
  zone: string[];
  /** Views it can reach into (grates). */
  strike_views: string[];
  /** Moves it needs to reach you when you enter the zone. */
  start_distance: number;
  /** Where it falls back to after it reaches into an empty grate or you hold your breath through its hum. Default start_distance. */
  reset_distance?: number;
  /** Seconds between the hum and the strike. Default 4. */
  strike_seconds?: number;
  /** A flag the player sets to move silently (holding his breath): that move doesn't bring it closer, and set during
   *  a hum it loses you. The engine clears it after it is used. */
  silent_flag?: string;
  hum_sound?: string;
  hum_message?: string;
  /** Said when it loses you (you held your breath, or left the grate in time). */
  lost_message?: string;
  on_strike: Effect[];
}

/** The rhythm widget (widget_type "rhythm"): call and response in long and short presses. */
export interface RhythmConfig {
  title?: string;
  prompt?: string;
  /** Phrases she breathes, in order: "L" long, "S" short (e.g. "LSL"). */
  phrases: string[];
  /** Extra phrases added while their conditions hold. */
  extra_phrases?: { when: Condition[]; pattern: string }[];
  /** Milliseconds per beat. Default 700. */
  beat_ms?: number;
  /** A press held at least this long counts as long. Default 300. */
  long_ms?: number;
  /** Mistakes allowed per phrase before the attempt fails. Default 3. */
  max_errors?: number;
  /** After this many failed attempts she breathes slower (beat_ms × slow_factor). */
  slow_after?: number;
  slow_factor?: number;
  /** While these hold, the next beat is shown during your answer (a friend humming it). */
  hint_when?: Condition[];
  /** A picture shown above the beats while `when` holds (the player has the clue with them): the code card held up
   *  as they tap, like the keypad's `reference`. Adventure-relative path. */
  reference?: { image: string; when?: Condition[] };
  /** setting.sounds keys or files for her long and short beats. */
  long_sound?: string;
  short_sound?: string;
  /** The widget's own words (each optional; neutral defaults otherwise). See ADVENTURE_SCHEMA → Rhythm widget. */
  lines?: RhythmLines;
}

/** What the rhythm widget says at each moment. Its title and prompt are `RhythmConfig.title`/`prompt`. */
export interface RhythmLines {
  /** The button that starts the first phrase. Default "Listen". */
  start?: string;
  /** While the phrase plays. Default "Listen...". */
  call?: string;
  /** When it is the player's turn. Default "Your turn.". */
  your_turn?: string;
  /** Between phrases, after a phrase answered right. Default "Good.". */
  good?: string;
  /** A short press where a long beat was due. Default "That wanted a long beat.". */
  wanted_long?: string;
  /** A long press where a short beat was due. Default "That wanted a short beat.". */
  wanted_short?: string;
  /** The right length, off the beat. Default "Off the beat.". */
  off_beat?: string;
  /** Shown as the last phrase is answered, before `on_solve`. Default "That's it.". */
  solved?: string;
  /** Shown as the attempt fails, before `on_fail`. Default "Not this time.". */
  failed?: string;
}

/** A point or offset in the 960x720 authoring space. */
export type XY = [number, number];

/** One line of intro narration or dialogue. */
export interface IntroLine {
  text: string;
  /** Spoken audio for the line; the line lasts as long as the clip. Without one it lasts 0.06 s per character (3 s minimum). */
  voice?: string;
  /** "narration" (default, gold), "radio" (a transmission: italic, cool colour; the voice gets a radio filter) or "card" (large, centred). */
  style?: 'narration' | 'radio' | 'card';
  /** Radio voices only: how degraded the signal is, 0 (clean) to 1 (barely there). Default 0.3. */
  static?: number;
  /** Seconds of silence before this line. Default 0.4. */
  pause?: number;
  /** How loud the voice plays, 0 to 1 (default 1): a narrator who sits too far forward over the opening's music
   *  comes down without re-mastering the clip the rest of the game shares. */
  volume?: number;
  /** The player says it out loud: sprites with a `mouth` move it while the voice plays. Default: true when the text
   *  holds a quotation mark. */
  spoken?: boolean;
}

/** Where a sprite's mouth is, so it can open while the player speaks (no extra art needed): one point per column
 *  of the sheet (frame pixels, the middle of the closed mouth), the mouth's width, and how far it opens. */
/**
 * A mouth-only talking overlay: small mouth patches drawn over the sprite's current frame while its voice plays,
 * instead of a whole second sheet per mouth shape. The overlay sheet has one row per shape, from closed (row 0) to
 * wide open (the last row); its columns are 1 (one patch for every frame), the base sheet's columns (a patch per
 * column, when the face turns or rocks), or columns x rows (a patch per frame, row-major). Silent, nothing is drawn:
 * the base frame already has the closed mouth. `tools/advkit/sprites.py` → talk_overlay() cuts one from a full talk
 * sheet. See ADVENTURE_SCHEMA → "Talking overlays".
 */
export interface TalkOverlay {
  file: string;
  /** One patch's size, in the base sheet's frame pixels. */
  frame_width: number;
  frame_height: number;
  /** Mouth shapes (rows of the overlay sheet), closed to wide open. */
  shapes: number;
  /** Top-left of the patch inside the base frame: one [x, y] for every frame, one per base column, or one per
   *  frame (base columns x rows, row-major). */
  anchor: XY[];
  /** Columns of the overlay sheet: 1, the base columns, or base columns x rows. Default 1. */
  columns?: number;
  /** Character sprite sets: the facings it is drawn for. Default every facing but "up" (his back has no mouth). */
  directions?: ('down' | 'left' | 'right' | 'up')[];
}

export interface MouthSpec {
  points: XY[];
  width: number;
  /** Widest opening in frame pixels. Default: half the width. */
  open?: number;
  /** CSS colour of the open mouth. Default a dark red-brown. */
  color?: string;
}

/** An animated sprite placed in an intro scene (bottom-centre anchored, like object sprites). */
export interface IntroSprite {
  file: string;
  frame_width: number;
  frame_height: number;
  columns: number;
  /** Which row of the sheet to play. Default 0. */
  row?: number;
  /** Frame order to play (column indices), e.g. [0,0,0,1,0,0,2]. Default: every column in order. */
  frames?: number[];
  frame_rate: number;
  /** false: play once and hold the last frame. Default true. */
  loop?: boolean;
  scale: number;
  /** Feet (bottom-centre) in 960x720 coordinates. */
  at: XY;
  /** Glide to another spot (and optionally another scale or size) over `seconds`, eased. */
  move?: { to: XY; scale?: number; size?: number; seconds: number; delay?: number };
  /** The figure's size, as a sprite set's `sizes` read it: drawn with the entry of `sizes` nearest to it (in a
   *  pixel-art game exactly as drawn, so a figure walking toward the camera grows through its drawn sizes, never a
   *  resampled one); without `sizes`, a multiplier on `scale`. Default 1. */
  size?: number;
  /** The same sheet at other drawn sizes (SpriteSize, as a character sprite set's `sizes`). */
  sizes?: SpriteSize[];
  /** Gentle floating: bob up and down by `amount` px every `period` seconds. */
  bob?: { amount: number; period: number };
  /** Fixed rotation in degrees (e.g. -90 to lay a figure down). */
  rotate?: number;
  /** Continuous rotation in degrees per second (tumbling). */
  spin?: number;
  flip?: boolean;
  /** When its clock starts: "start" (default), "line:N" (when line N, 1-based, appears) or "end" (when the last line is done).
   *  delay/until/move/spin all count from this moment, so the action stays in step with the voices. */
  cue?: IntroCue;
  /** Hide it (fading out over `fade`) once this cue is reached. */
  until_cue?: IntroCue;
  /** Seconds after its cue before it appears, and when it disappears. */
  delay?: number;
  until?: number;
  /** Fade in/out time in seconds. Default 0.4. */
  fade?: number;
  opacity?: number;
  /** CSS filter applied to the sprite (e.g. "sepia(0.6) brightness(0.9)" to sit it inside amber fluid). */
  filter?: string;
  /** The player's mouth on this sprite: it opens with his spoken lines. */
  mouth?: MouthSpec;
}

/** A moment in an intro scene: "start", "line:N" (line N appears, 1-based) or "end" (all lines done). */
export type IntroCue = string;

/** A sound placed on an intro scene's timeline. */
export interface IntroSound {
  file: string;
  /** When to play it (default "start"), plus `delay` seconds. */
  cue?: IntroCue;
  delay?: number;
  /** 0..1, default 0.9. Loops are ducked under voices; one-shots are not. */
  volume?: number;
  loop?: boolean;
}

/** An intro `particles` effect written as a room emitter: `kind` (and every view.particles field: region, count, angle,
 *  speed, size, color, opacity, period, sway, gravity, layer, shape, grow, seed) instead of `motion`, drawn by the room's
 *  own particle system and drawer, so a smoke column in the opening is the same round puffs, growing as they rise, as in
 *  the room it cuts to. "back" particles draw behind the scene's sprites, "front" in front. A scene has no state, so
 *  `when` and `anchor` (with its `threshold`) are not read: the validator calls them unknown keys here. */
export interface IntroEmitter extends ParticleEmitter {
  type: 'particles';
  /** Seconds into the scene (or after its cue) before the first particle. */
  delay?: number;
  cue?: IntroCue;
}

/** Procedural effects drawn over an intro scene. Areas are [x, y, width, height] in 960x720 coordinates. */
export type IntroEffect = IntroEmitter | { cue?: IntroCue } & (
  | { type: 'particles'; kind?: undefined; motion: 'rise' | 'fall' | 'drift' | 'twinkle'; area: [number, number, number, number];
      count: number; size?: number; color: [number, number, number]; alpha?: number; speed?: number; delay?: number;
      /** Seconds the whole effect fades in over once its delay comes (default 0: at full strength at once). */
      fade_in?: number;
      /** Seconds over which the particles are born one by one, each from the emitter (a rise from the area's bottom, a
       *  fall from its top) instead of already spread over the area: smoke building after a crash. Default 0. */
      grow?: number;
      /** Seconds into the scene (or after its cue) when the effect is gone: spray that stops when the ship has sunk.
       *  Default: it runs to the scene's end. */
      until?: number;
      /** Seconds before `until` over which the whole effect fades out (default 0: it stops at once). */
      fade_out?: number }
  /** Stars that wink out one by one over `seconds`, in a front that crosses the area from `from` ("right" default,
   *  "left", "top"): something vast passing between you and them. */
  | { type: 'stars_out'; area: [number, number, number, number]; count: number; seconds: number; from?: 'right' | 'left' | 'top';
      size?: number; color?: [number, number, number]; delay?: number }
  /** Another painting cross-faded over the background (the same view with the stars gone), under the camera. */
  | { type: 'backdrop'; image: string; from?: number; to?: number; seconds: number; delay?: number }
  | { type: 'shade'; color?: [number, number, number]; from: number; to: number; seconds: number;
      direction?: 'down' | 'up' | 'none'; area?: [number, number, number, number]; delay?: number }
  | { type: 'sweep'; area: [number, number, number, number]; color: [number, number, number]; period: number;
      alpha?: number; delay?: number }
  | { type: 'sparks'; at: XY; color?: [number, number, number]; every: number; delay?: number; until?: number }
  | { type: 'shake'; amount: number; delay?: number; until?: number }
  /** A sagging line (a tether, a cable) from a fixed point to a point or to a sprite (its feet plus `offset`, which
   *  is in sprite pixels, scaled with it), so it follows the sprite as it bobs. Drawn behind the sprites. */
  | { type: 'rope'; from: XY; to?: XY; to_sprite?: number; offset?: XY; sag?: number; color?: [number, number, number];
      width?: number; delay?: number; until?: number });
// every effect also takes `cue` (see IntroCue): its delay/until count from that moment


export interface IntroCamera {
  /** zoom 1 = the whole picture; x/y shift the view (960x720 units). Interpolated (eased) over `seconds`. */
  from?: { zoom?: number; x?: number; y?: number };
  to?: { zoom?: number; x?: number; y?: number };
  seconds?: number;
  /** Seconds the camera holds at `from` before it moves (default 0): a push-in kept for the last moment of a scene. */
  delay?: number;
}

/** One shot of the intro cinematic. */
/** A cutscene scene shown as a security feed: a room of the game, live, through the CCTV look (view.cctv's
 *  picture: its painting, its visible sprites and any patrol in it now, graded). The scene's own sprites (someone
 *  walking through the room) are drawn over it, and its lines, sounds and timing work as in any scene. */
export interface CutsceneFeed {
  /** The room the camera watches (a view id). */
  view: string;
  /** The grade, a CSS filter. Default: the CCTV green (the same as view.cctv). */
  filter?: string;
  /** A camera caption in the corner ("CAM 2 · STASIS HOLD"). */
  label?: string;
  /** false: the painting only, without the room's own sprites and patrols. Default true. */
  sprites?: boolean;
}

export interface IntroScene {
  /** Painted background (any 16:9 size). Omit for black, where lines are shown large and centred. */
  background?: string;
  /** Instead of a painting: a room of the game, live, through the CCTV look (see CutsceneFeed). Lines show as
   *  subtitles, as over a background. */
  feed?: CutsceneFeed;
  camera?: IntroCamera;
  sprites?: IntroSprite[];
  ambient_lighting?: AmbientLighting;
  effects?: IntroEffect[];
  lines?: IntroLine[];
  /** One-shot sound when the scene starts, and a sound looped while it lasts (a loop carries on into the next scene if it uses the same file). */
  sound?: string;
  loop?: string;
  /** The `loop` sound's volume 0..1, default 0.7 (as a looped `sounds` entry's `volume`). Ducked under voices. */
  loop_volume?: number;
  /** More sounds, each on a cue (see IntroSound). */
  sounds?: IntroSound[];
  /** Music: a file switches track (crossfaded; the same file keeps playing across scenes), null fades it out, omitted keeps whatever is playing. */
  music?: string | null;
  /** false: play the track once (a scored cue that builds to an ending). Default true. */
  music_loop?: boolean;
  /** Music volume 0..1, default 0.5. Music is ducked under voices. */
  music_volume?: number;
  /** Minimum seconds on screen (it also lasts until its lines are done). */
  hold?: number;
  /** Seconds to stay after the last line is done, before the transition. Default 1. */
  tail?: number;
  /** A title card shown large in this scene (the adventure's name after a dramatic beat): it fades up, holds and fades
   *  down over 5 s. On a scene with no background it sits on black. Give the scene `hold` 5 or more. */
  /** A deliberate pause on black (no background, no lines): `hold` seconds of nothing. */
  black?: boolean;
  title_card?: string;
  /** Seconds the scene takes to fade in. Default 0.7 (1 after a flash; 3.5 for the first scene, out of black). */
  fade_in?: number;
  /** How this scene hands over to the next: fade through black (default), cut, a white flash, or dissolve (the
   *  next scene cross-fades in over this one's last frame, never through black: a film dissolve). */
  transition?: 'fade' | 'cut' | 'flash' | 'dissolve';
  /** Seconds a `dissolve` takes. Default 1.6. */
  transition_seconds?: number;
}

/** What finishes a tutorial step. `next` shows a button; the rest advance when the player does it. */
export type TutorialTrigger =
  | 'next' | 'verb_changed' | 'walked' | 'looked' | 'handled' | 'talked'
  | 'item_taken' | 'items_opened' | 'item_selected' | 'hint_used';

export interface TutorialStep {
  text: string;
  done_when: TutorialTrigger;
  /** "only": a prologue tip, dropped once the prologue is over (played or skipped). "if_skipped": shown only to a
   *  player who skipped the prologue (it repeats what the prologue taught). Default: always. */
  prologue?: 'only' | 'if_skipped';
  /** A spoken version of the tip, played once when it first shows (after any line already being spoken). */
  voice?: string;
  /** The tip waits (hidden) until these hold, e.g. a view_is, so tips can follow the player from a prologue into the game. */
  when?: Condition[];
}

export interface Tutorial {
  steps: TutorialStep[];
  /** "tips" (default): the steps, one box at a time. "nudge": no boxes; a small badge (a mouse with its right button
   *  lit, next to the verb icon turning through the four verbs) shows until the player has changed verbs three
   *  times. The steps are kept but not shown. */
  style?: 'tips' | 'nudge';
}

export interface View {
  id: string;
  name?: string;
  background_key: string;
  background_file?: string;
  background_fit?: 'cover' | 'contain';
  /** This view's own catch-all lines, the same shape as setting.fallbacks (verb pools, `empty`, `self`, `combine`).
   *  Each pool here wins over the adventure's for clicks in this view. A view with `self` lines also answers a click
   *  on the player character there, even when a hotspot sits behind him (and during a prologue). */
  fallbacks?: Fallbacks;
  /** This view's default look range (game units), over setting.look_range; false = look from anywhere here. */
  look_range?: number | false;
  /** This view's default talk range (game units), over setting.talk_range; false = talk from anywhere here. */
  talk_range?: number | false;
  /** `false`: no double-click exits in this view (setting.quick_exit): a corridor where the walk is the tension. */
  quick_exit?: boolean;
  /** Full screen: the corner the room's name sits in, `"right"` (default, beside the hint button) or `"left"` (the
   *  bottom-left corner): for a room whose bottom-right corner holds a thing to click (the Marguerite's launch: the
   *  name sat on the line sack). Presentation only. */
  name_corner?: 'left' | 'right';
  /** Full screen: `"folded"` folds the item tray to its tab while the player is in this view, and pins it open again
   *  on the way out if it was pinned (as a staged moment does, trayFold.ts): a room whose right edge holds what must
   *  be seen (the Marguerite's stern: the moray's hole and the hawksbill). Presentation only. */
  items_tray?: 'folded';
  /** Boxes [x, y, w, h] (960x720) the mouse's hover name keeps off where it can, as it keeps off sprites: a painted
   *  detail that is part of a bigger thing's hotspot and is what the player reads (Tilly's colour buttons beside the
   *  round door: "Round Door" sat on the bottom row). Presentation only. */
  hover_clear?: [number, number, number, number][];
  /** Seconds this view takes to fade up from black when you arrive (default 0.9); 0 cuts straight in. A short fade
   *  lets an animation that starts on arrival (a door swinging open) be seen. */
  enter_fade?: number;
  /** Full screen: where this view's subtitle band sits: "top" keeps every line at the top of the picture here (a room
   *  whose floor holds what the player reads, like a pickup at the foot of the frame); "bottom" keeps it at the foot
   *  even while setting.subtitle_avoid would lift it for the hero, a line's portrait too (a room whose top holds
   *  what the player watches: Blackmarsh's yard camera); only a line's own message.position moves it; unset: as usual. */
  subtitle_position?: 'top' | 'bottom';
  /** The idle line under the picture in this view (shown when there is no message), instead of setting.ambient_text; "" for none. */
  /** A camera move the first time the player enters this view: the picture starts zoomed in on `focus` (960x720) and
   *  eases out to the whole room over `seconds`, playable all the while (any click finishes it). `fade_in`: seconds of
   *  fade up from black at the start of a prologue view. Use it instead of a separate opening cinematic. */
  enter_camera?: { focus: [number, number]; zoom: number; seconds: number; fade_in?: number; every_time?: boolean;
    /** Seconds of black before the fade and the move begin (the room's sound already playing). Default 0. */
    hold?: number;
    /** Seconds from arrival during which the view's ambience and music stay silent (a quiet opening shot). A click that
     *  finishes the move ends the quiet too. Timed on_enter lines should start after it. */
    quiet_seconds?: number };
  /** The whole picture breathes: a slow zoom to `zoom` (default 1.04) and back over `seconds` (default 18), panning by
   *  `pan` ([x, y] picture px, clamped so no edge shows) at the peak. Runs after any enter_camera move. */
  camera_drift?: { zoom?: number; seconds?: number; pan?: [number, number] };
  /** A security feed: the picture shows another room live, as a camera sees it. It draws that room's painting, its
   *  visible sprite objects and any patrol walking through it right now (on the game clock), graded like CCTV.
   *  The player switches cameras with arrows on the picture (or the arrow keys). Leave by the view's back button. */
  cctv?: CctvFeed;
  ambient_text?: string;
  objects: string[];
  back_label?: string;
  room_animation?: string;
  hints?: ViewHint[];
  /** A CSS filter applied to the player character and every object sprite in this view, so they are lit like the
   *  room (moonlight, a dark tunnel). An object sprite's own `sprite.filter` overrides it ("none" opts out). */
  sprite_filter?: string;
  /** This view's paper grain on sprites, overriding setting.sprite_grain (0 = none here). */
  sprite_grain?: SpriteGrain;
  character?: CharacterPlacement;
  ambient_lighting?: AmbientLighting;
  /** Lighting that replaces ambient_lighting while its conditions hold (the first match wins), e.g. red alarm strobes.
   *  A variant's own `sprite_filter` replaces the view's while it holds, so the hero and the sprites are lit like the
   *  room as it now is (a lamp lit: warmer and brighter); without one the view's sprite_filter stays. */
  lighting_variants?: { when: Condition[]; lighting: AmbientLighting; sprite_filter?: string }[];
  /** Parts of the painting drawn again in front of sprites and the hero (a rail a hook hangs behind). */
  foreground?: ForegroundMask[];
  /** Ambient particles drawn over the painting: shooting stars, twinkling stars, drifting dust or snow, sparks.
   *  Several emitters per view; each follows the camera with the picture. See ParticleEmitter. */
  particles?: ParticleEmitter[];
  ambient_audio?: string | string[];
  /** Music for this view (overrides setting.music; null = no music here). The same track carries on across rooms. */
  music?: string | null;
  /** Sound played on entering this view: a path or sounds key, or null/"" for silence. Default: setting.sounds.room_transition. */
  enter_sound?: string | null;
  /** Turns on click-to-walk for this view. See docs/WALKABLE_AREAS.md. */
  walk_area?: WalkArea;
  /** Other floors for this view, chosen by state: the first whose `when` matches replaces walk_area
   *  (e.g. a ledge reached by climbing across a line). */
  walk_area_variants?: { when: Condition[]; walk_area: WalkArea }[];
  /** Effects run each time the player enters this view with set_view (after any meter cost): refills, a draught's line. */
  on_enter?: Effect[];
  /** This view's square on a grid map ([column, row], row 0 at the top = north). The sense effect uses it to name directions. */
  map_xy?: XY;
}

/** An [x, y] point in 960x720 authoring space. */
export type PointXY = [number, number];

export type Facing = 'down' | 'left' | 'right' | 'up';

export interface WalkArea {
  /** Outline of the floor the character can walk on, in order around the edge. At least 3 points. */
  floor: PointXY[];
  /** Areas inside the floor the character must walk around. */
  blocked?: PointXY[][];
  /** Draw the character at `far` x scale when his feet are at far_y and `near` x at near_y; blend between. Or, with
   *  far_at/near_at ([x, y] points) instead of far_y/near_y, along the line between those points: depth in any direction. */
  depth_scale?: { far: number; near: number; far_y?: number; near_y?: number; far_at?: [number, number]; near_at?: [number, number] };
  /** Footsteps for this view (e.g. a carpet), or false for silent walking. Default: character.footsteps. */
  footsteps?: Footsteps | false;
  /** Draw the character at this size here (multiplies depth_scale): a tiny figure crossing a vast place. Default 1. */
  scale?: number;
  /** Parts of the floor that set a flag while the hero stands in them (ADVENTURE_SCHEMA → Size and perspective): where
   *  his feet come to rest, each flag named here becomes the value of the first zone holding him, else "false".
   *  Conditions read it like any flag: a letterbox in reach only from the front of the porch, where he is big. */
  zones?: FloorZone[];
  /** How the character moves on this floor, overriding character.walk_motion ("smooth" for drifting in space). */
  motion?: 'paced' | 'stepped' | 'smooth';
  /** Walking speed multiplier on this floor (on top of the scale, which already slows a small figure). Default 1. */
  speed?: number;
  /** Shadows on the floor: standing still inside one hides you from sensing patrols. */
  shadows?: PointXY[][];
}

/** walk_area.zones: a part of the floor and the flag it sets while the hero stands in it. */
export interface FloorZone {
  /** The flag to set (one flag can have several zones, each with its own value). */
  flag: string;
  /** Its value while he stands here. Default "true". */
  value?: string;
  /** The zone's outline in 960x720 units (at least 3 points). */
  region: PointXY[];
}

/** sprite_set.sizes / sprite.sizes: the same frames drawn at another size (ADVENTURE_SCHEMA → Size and perspective). */
export interface SpriteSize {
  /** How tall this sheet draws the figure, as a share of the set itself (0.25: a quarter as tall; 2: twice). */
  size: number;
  /** The sheet: the same columns, rows, directions and frame order as the set, drawn at this size. Without it: the
   *  set's own sheet drawn `size` times as big (in a pixel-art game a whole number: each pixel a 2x2, 3x3 block). */
  file?: string;
  frame_width?: number;
  frame_height?: number;
  /** The sheet's drawing scale. Default: the set's scale (with `file`: one sheet pixel per game pixel, like the set),
   *  or the set's scale x `size` (without it). */
  scale?: number;
}

/** Where the character stands (feet, bottom-center) and which way he faces. */
/** play_pose (and start_hiding's way in): one pose in a sequence: a hidden pass_through sprite object and how long it shows. */
export interface PoseStep {
  /** The pose: a hidden pass_through sprite object shown at its own spot (start_hiding steps always name one). */
  object?: string;
  /** play_pose only, instead of `object`: one of the hero's own sprite sets (character.sprite_sets), played on him
   *  where he stands: his spot, facing row, depth scale, `sizes`, shadow and room light, as he is drawn walking. A set
   *  with `loop: false` plays once and holds its last frame (a collapse, a fall). See ADVENTURE_SCHEMA → A pose on the hero where he stands. */
  sprite_set?: string;
  seconds: number;
  /** A sound as this step shows (a setting.sounds key or a file): the creak as the lid lifts, on the step itself
   *  instead of a delay_then timed beside the pose. */
  sound?: string;
  /** Effects run as this step shows: the magnet leaves the shelf as the reach shows, on the step itself instead of a
   *  delay_then tuned to the sheet. With `at_frame`, that many frames into the step's sprite (its frame_rate), at the
   *  latest when the step ends. They are deeds as well as words: if the pose is cut short (he walked off), the effects
   *  of steps not reached yet still run before the pose's `then`. */
  effects?: Effect[];
  /** With `effects`: the frame of this step's sprite (0 = as it shows) at which they run. */
  at_frame?: number;
}

/** sequence: one beat of a staged moment. It runs after the previous beat: first, when `after_voice` is true, once the
 *  previous beat's line has finished (its clip, or the time it takes to read it when it has none or the clip can't
 *  play), then after `wait` more seconds. */
export interface SequenceStep {
  /** Seconds to wait before this beat (after the previous beat, or after its voice when `after_voice`). Default 0. */
  wait?: number;
  /** true = wait for the previous beat's line to finish first (its clip, or its reading time if it has none), so
   *  re-recording a line never breaks the timing and an unvoiced build is paced the same way. */
  after_voice?: boolean;
  /** A point inside the previous beat's voiced line: run this beat that many seconds after its clip STARTS playing
   *  (the CLINK in "wiggle, wiggle... CLINK!"), and at the latest when the clip ends, whichever comes first. Without a
   *  voice clip it counts from when the line is said. The number is a mark in the recording (keep it next to the clip,
   *  e.g. audio/voice/marks.json), never a guess at the clip's length. Not with `after_voice` or `wait`. */
  at_voice?: number;
  /** What this beat does. */
  effects: Effect[];
}

export interface StandPoint {
  x: number;
  y: number;
  facing?: Facing;
}

export interface Position {
  x: number;
  y: number;
}

export interface Size {
  width: number;
  height: number;
}

/** setting.secrets: one secret a player can stumble on (a combination of things done), found once. */
export interface Secret {
  /** Unique among the secrets; remembered across plays in the browser (`ae.secrets.<adventure id>`). */
  id: string;
  /** Its name on the toast and the win card once found ("Ate everything she could"). Never says how. */
  title: string;
  /** Found the first time all of these hold. Read them as a player would: things done, never things merely seen. */
  when: Condition[];
  /** Points for finding it, on the secrets tally only (never the score or max_score). */
  points?: number;
  /** A line said as it is found (the hero's aside, in its words), with its voice when recorded. */
  line?: { text: string; voice?: string };
  /** The chime: a file or a setting.sounds name. Default setting.sounds.secret, else a soft harp run. */
  sound?: string;
}

export interface Visual {
  color: string;
  label: string;
  animation?: string;
}

export interface Condition {
  type: string;
  flag?: string;
  value?: string;
  /** object_state: the object whose state is compared. object_visible / object_hidden: the object that is (not) shown
   *  now: not hidden by hide_object (or initially_visible false), and its visible_with leader and visible_when hold. */
  object?: string;
  state?: string;
  item?: string;
  view?: string;
  phase?: string;
  threshold?: number;
  count?: number;
  conditions?: Condition[];
  widget?: string;
  /** patrol_near: the patrol's id. True while it is about to come into, or is in, the room the player is in. */
  patrol?: string;
  /** meter_below / meter_above: the meter's id (compared with `threshold`). */
  meter?: string;
  /** cycle_is: the cycle's id (with `phase`). */
  cycle?: string;
  /** pursuer_near: the pursuer's id; true while it is `threshold` moves or fewer from reaching you. */
  pursuer?: string;
  /** time_after / time_before: seconds of play on the game clock (setting.clock). */
  seconds?: number;
}

/** A talking head (Sierra style) beside a line or a conversation: a picture of who is speaking. */
/** setting.speakers: one character's talking head. */
export interface SpeakerDef {
  /** The name shown for them: the portrait's caption (unless the portrait names itself) and the talk box's name.
   *  Default: the speaker id. */
  name?: string;
  portrait?: string | Portrait;
  /** Other faces for this speaker, by condition (a night face): the first whose `when` holds wins. */
  variants?: { when?: Condition[]; portrait: string | Portrait }[];
}

export interface Portrait {
  /** The picture (relative to the adventure folder). */
  image: string;
  /** Which side of the subtitle or dialogue box it sits on. Default "left". Given, a line's portrait keeps to it
   *  whenever that side is clear of the hero (a face kept off another person in the room); unset, it goes to the side
   *  away from him. */
  side?: 'left' | 'right';
  /** Who it is, shown under the picture (optional). */
  name?: string;
}

export interface DialogueChoice {
  label: string;
  when?: Condition[];
  then: Effect[];
  /** In a returning conversation (show_dialogue.return): this answer closes it instead of bringing it back ("I'm going down."). */
  ends?: boolean;
  /** This choice is the dialogue's way out ("Goodbye for now.", with a parting line): Esc picks it, in a one-time menu
   *  too; in a returning conversation it also ends it, and no generic "Goodbye." is added while it shows. */
  leave?: boolean;
}

export interface Effect {
  type: string;
  /** set_view: where the character appears in the new view (walking views). start_hiding: where he stands while
   *  hidden, so he gets up from there (lying in a bunk: the spot beside it). */
  at?: StandPoint;
  /** show_object: true puts the object at the hero's feet as it shows (a sprite's bottom-centre feet; a plain hotspot's
   *  box centred on them, its foot there): the boots she unclips left on the sand where she stood. Where he stands is
   *  presentation (the soft-lock search and co-op's state check don't read object positions), so it never changes
   *  what a player can do; with no position yet (he hasn't walked) the view's own character spot. */
  at_hero?: boolean;
  /** show_object with at_hero: [dx, dy] added to his feet, in 960x720 (the boots a step behind him). */
  hero_offset?: [number, number];
  /** set_view: false = he appears standing at `at` even when character.walk_in is on (a ladder, a fall, a cutscene). */
  walk_in?: boolean;
  /** traverse: the route the character is carried along (960x720 feet positions), ignoring the floor. move_object: the
   *  points a sprite object runs through (its bottom-centre feet, 960x720), starting from where it stands now. */
  path?: PointXY[];
  /** move_object: 960x720 units a second, instead of `seconds` (default: character.walk_speed, else 150). */
  speed?: number;
  /** move_object: seconds the object fades out over at the end of its run (default: its sprite's `fade_out` when
   *  `hide_at_end` is set, else none). traverse: seconds the hero fades out over at the end of the route, drawn on top
   *  of the room the whole way (out through a doorway, with `hide_at_end`); presentation only. */
  fade_out?: number;

  /** show_dialogue: a conversation, not a one-off question. After an answer's words are said the menu comes back (in the
   *  same room, while a choice still shows), until the player leaves with its way out (`leave_label`, shown last; Esc
   *  too) or picks a choice with `ends`. An answer that leaves the room, opens something else or ends the game closes it. */
  return?: boolean;
  /** show_dialogue with `return`: the way out's label (default setting.dialogue_leave_label, else "Goodbye."). */
  leave_label?: string;
  text?: string;
  flag?: string;
  value?: string;
  /** set_flag: a number added to the flag's numeric value (absent or not a number counts as 0) instead of `value`:
   *  a counter (the day number in a status line). See ADVENTURE_SCHEMA → Effect Types. */
  add?: number;
  /** show_object/hide_object/...: the object. start_hiding: a hidden pass_through sprite object to show in his place
   *  while he hides (lying in a bunk); it is put away by itself whenever hiding ends (walking, a physical action, stop_hiding). */
  object?: string;
  state?: string;
  item?: string;
  into?: string;
  view?: string;
  phase?: string;
  amount?: number;
  result?: string;
  reason?: string;
  /** game_over: heading for the end screen. */
  title?: string;
  /** game_over: parts added after `reason` on the end card, each where its `when` holds (in order, joined with a space):
   *  an ending that remembers what the player did, in one effect instead of a tree of endings. A part's `voice` is the
   *  card's voice when that part shows and the game_over has no `voice` of its own: a take that reads the reason with
   *  this part (the first shown part with one wins), so each variant of an ending can have its own recording.
   *  `narrator: true`: the narrator's closing line, never joined into the hero's words: shown on its own line under
   *  them, set apart in italics, and its `voice` said last, after every other voice on the card. */
  epilogue?: { when?: Condition[]; text: string; voice?: string; narrator?: boolean }[];
  /** game_over: say the card in turn instead of as one take: the game_over's own `voice` reads `reason` alone, then
   *  each shown epilogue part's `voice` reads that part alone, one after another (a part with no voice is read on
   *  screen only). Each variant of an ending then needs no joined recording. Default false. */
  voice_parts?: boolean;
  seconds?: number;
  effects?: Effect[];
  /** delay_then: a chained line. `true` cancels this delay if the room changes (any `set_view`) before it is due, or
   *  if a newer chained delay is scheduled, so a conversation's later lines never turn up in another room. Default false. */
  chain?: boolean;
  /** delay_then: an ambient wait (a nudge, a sound that comes along later; not part of any action): `true` keeps
   *  nothing busy while it waits, so an autosave, ☰ Save game, a reached code's banner and automated tests
   *  (isBusy, canSave) don't wait out its seconds. A save taken meanwhile doesn't hold it, so a restore drops it:
   *  use it only for words or sounds the game can do without. Ignored with `chain`. Default false. */
  ambient?: boolean;
  /** delay_then: once its seconds are up, wait until the game is at rest (no line said or queued, no pose, walk,
   *  cutscene, puzzle widget or conversation open) before its effects run: a nudge that never talks over a puzzle.
   *  Single player only (in co-op the host's timing decides, as ever). Ignored with `chain`. Default false. */
  at_rest?: boolean;
  /** play_pose: the poses played one after another (each `{object, seconds}`: a hidden pass_through sprite object shown
   *  in the hero's place, then put away as the next one shows). Instead of `object` + `seconds` for a single pose.
   *  start_hiding: the way into the hiding pose, the same shape (sit on the edge, swing the legs up): each shown in his
   *  place in turn, as a hiding pose itself (a click to walk gets him up from it with its own exit_steps), then the
   *  pose `object` and `then`. The hiding and `at` start at once. See ADVENTURE_SCHEMA → Getting into and out of a
   *  hiding pose. */
  steps?: PoseStep[];
  /** sequence: the beats, in order (see SequenceStep). */
  beats?: SequenceStep[];
  /** sequence: stop the remaining beats if the player is no longer in this view when one is due. `true` = the view the
   *  sequence started in. Default: the beats always run. */
  in_view?: string | boolean;
  /** traverse: once his feet first pass `from_y` on the route (going up the screen: a doorway's rim), show `object`, an
   *  occluder drawn in front of him (a sprite object with layer "front"), so he steps through, not over, the door. */
  front?: { object: string; from_y: number };
  /** traverse: instead of `path`, carry him along a line object (object.line) from its nearer end to the other, the
   *  line sinking under him as he goes. */
  along?: string;
  /** traverse with `along`: the route runs this many 960x720 pixels above the line (a hanging pose's frame top above
   *  its fists). Default 0. */
  grip?: number;
  /** traverse with `along`: points before getting on and after getting off the line (climbing up to it, stepping
   *  onto the far ledge). */
  get_on?: PointXY[];
  get_off?: PointXY[];
  /** traverse: he walks from wherever he stands to the route's last point, by the floor's own shortest path (the
   *  rest of `path` is not used), at the walk speed unless `seconds` is given: a scripted walk to a door that looks
   *  right from any spot. Already there (under 4 units): no walk frames, he turns to `facing` and `then` comes at once. */
  from_here?: boolean;
  /** traverse: instead of `path`, he goes straight up or down from where he stands to the floor in force now (the
   *  floor point on the vertical line through him; the nearest floor point if that line misses it), at `seconds` or the
   *  walk speed; on the floor already, no move and `then` comes at once. A diver settling when her boots go back on,
   *  anywhere in the room (the Marguerite). */
  to_floor?: boolean;
  /** traverse: the way he faces for the whole route, whatever way it runs (backing down a bank facing it, on a rope:
   *  "left" while the route goes down to the right). Default: each leg faces the way it runs. His facing at the end is
   *  still `facing` (or `at.facing`). */
  route_facing?: Facing;
  /** traverse: hide the hero when the route ends (he has gone out through a door); the next set_view to another room
   *  (even with walk_in false) or walk brings him back, and a room change before the route ends cancels the hide.
   *  move_object: the object is hidden (hide_object) as it arrives: it ran off. Default false. */
  hide_at_end?: boolean;
  /** move_object: the size the run is drawn at, [start, end], going evenly by ratio along it (a boat coming up a river
   *  from far off grows as it nears); each frame drawn with the nearest of the sprite's `sizes` (in a pixel-art game
   *  exactly as drawn, never in between). Presentation only: after the run the object is drawn at its own size. */
  size?: [number, number];
  /** play_pose: objects shown for the whole pose and hidden when it ends (the empty floor under a rocking horse). */
  also?: string[];
  /** play_animation: these frames of the object's sheet (column indexes), played once at `fps`, then back to its own
   *  loop (`sprite.sequence`, or every column) from its first step: a reaction drawn on the idle sheet (a crab's claws
   *  up for a Hand, one claw for a Talk). Presentation only. Without it, the sprite restarts from its first frame. */
  frames?: number[];
  /** play_animation with `frames`: frames a second for the one-shot (default the sprite's `frame_rate`). */
  fps?: number;
  /** play_pose, start_hiding with `steps`: this pose's own replay speed (setting.pose_replay_speed); 1 = always at
   *  full length (a climax worth watching every time). */
  replay_speed?: number;
  /** play_pose: the pose is held only to cover the line said beside it (its `seconds` padded from that line's clip),
   *  so it ends early when the player skips that line or a line of the same action (a click, Esc, Space or Enter) or
   *  starts a new one, whatever started the pose (an event or a timer too); begun after its line was skipped, it ends
   *  as it begins: the current step is put away, every step's deeds not yet run and `then` run in order, as at its end. In co-op
   *  the host's skip decides, like a hurried sequence pause. Presentation only (the soft-lock search runs poses at
   *  once). Default false. */
  ends_with_line?: boolean;
  /** play_pose: false = the hero stays drawn (a sequence of sheets played by another character). Default true. */
  hide_player?: boolean;
  /** play_pose: objects the pose stands in for (the sleeping cat while her peek plays): hidden as it starts and shown
   *  again as it ends, before `then`. Only those showing at the start; presentation for the length of the pose. */
  instead_of?: string[];
  /** visual_cue: "shake" (the picture jiggles), "red_pulse" (a red glow pulses at the edges), "flash", "flicker",
   *  "dim" (a short pulse in `color`); with `shake` (px), `color` ([r, g, b]) and `seconds` to tune it.
   *  "fade_to_black": the whole picture fades to black over `seconds` (default 1.5), stays black for `hold`
   *  (default 0.8) and fades back up over `fade_back` (default 1.2): falling asleep, a passing of time. */
  cue?: string;
  /** visual_cue "fade_to_black": seconds held at black, and seconds to fade back up. */
  hold?: number;
  fade_back?: number;
  shake?: number;
  color?: [number, number, number];
  /** show_closeup: the picture. game_over: the ending's picture (framed on a win's card; a death's backdrop instead of the dimmed room). */
  image?: string;
  /** game_over: how `image` fills the end screen: "cover" (default, crops to fill) or "contain" (whole picture, dark bars). */
  image_fit?: 'cover' | 'contain';
  /** game_over: a burst of confetti as the end screen appears. Default true for a win, false for a loss; false turns it off. */
  celebrate?: boolean;
  /** random_message: the lines to pick from (one at random, said as a `message` is). */
  messages?: string[];
  /** random_message: a voice clip per line of `messages`, same order (null or a missing entry: that line is silent). */
  voices?: (string | null)[];
  when?: Condition[];
  /** conditional_effect: effects when `when` holds. play_pose: effects once the pose ends. traverse and move_object:
   *  effects when the route ends (after its `seconds`). start_hiding: effects once he is in the pose (after its
   *  `steps`; at once without them), and only if he is still hiding in it then (a walk or a newer hiding drops them). */
  then?: Effect[];
  else?: Effect[];
  /** set_character, traverse: the hero's sprite set. play_pose: instead of `object`, one of his own sprite sets played
   *  on him where he stands for `seconds` (a collapse, a fall: ADVENTURE_SCHEMA → A pose on the hero where he
   *  stands); he is drawn in it at his spot, depth and facing, then back in his own look, unless `then` ends the game
   *  (the death card shows him on its last frame). */
  sprite_set?: string;
  /** set_character, traverse: the hero's facing. play_pose with `sprite_set`: he turns this way as it starts. move_object: "left" or "right", the way the running sprite faces
   *  (its sheet is drawn facing right, as sprite.flip assumes; "left" mirrors it). It keeps that facing afterwards. */
  facing?: 'down' | 'left' | 'right' | 'up';
  x?: number;
  y?: number;
  frame?: number;
  flip_h?: boolean;
  prompt?: string;
  choices?: DialogueChoice[];
  /** play_sound: a setting.sounds key or path. set_view: the transition sound for this move (null = silent).
   *  game_over: this death's own sound (a key or path), instead of setting.sounds.death. */
  sound?: string | null;
  /** add_score: points to add; with `id`, awarded only once per id. */
  points?: number;
  id?: string;
  /** message: the line's recorded clip. show_dialogue: the prompt said aloud as the box opens (stopped when a choice is
   *  clicked; lip-sync and speaker as for a message). game_over: the end card's voice. */
  voice?: string;
  widget?: string;
  /** meter_add / meter_set / meter_transfer: the meter. */
  meter?: string;
  /** meter_transfer: the meter to fill. */
  to?: string;
  /** pursuer_divert / pursuer_reset: the pursuer. */
  pursuer?: string;
  /** show_closeup: images drawn over the close-up while their conditions hold (map layers). */
  layers?: { image: string; when?: Condition[] }[];
  /** set_checkpoint: the death screen offers no "Undo last move" while this checkpoint is set (restart from it instead). */
  no_undo?: boolean;
  /** play_cutscene: the setting.cutscenes entry to play. */
  cutscene?: string;
  /** camera_zoom: push the room's camera in on `focus` ([x, y], 960x720) to `zoom` times over `seconds` (default 1.2).
   *  It holds there until the room changes or a cutscene ends; `zoom: 1` eases back out. Use it to lead the eye
   *  into a cutscene (looking closer at a monitor before its feed fills the screen). */
  focus?: [number, number];
  zoom?: number;
  /** play_cutscene: after it, play the wake-up staging (setting.wake) in the view its `then` effects lead to,
   *  and end the prologue. */
  wake?: boolean;
  /** message: how the line is delivered. "radio": a transmission (RADIO tag, cool italic text; the voice gets a
   *  band-pass radio filter). "comms": the player talking over his suit radio (a light helmet-mic filter on the voice).
   *  "telepathic": a voice heard inside the head (violet italic text; the voice is doubled, shimmering, with a long
   *  soft echo; nobody's mouth moves). */
  style?: 'radio' | 'comms' | 'telepathic';
  /** message: the player says this line out loud (his mouth moves while its voice plays: sprite set `talk`, or a
   *  sprite's `mouth`). Default: true when the text holds a quotation mark, false for his unspoken thoughts. */
  spoken?: boolean;
  /** message with style "radio": how degraded the signal is, 0 (clean) to 1. Default 0.3. */
  static?: number;
  /** message with a voice: the player must hear it. While its clip plays (and 1.2 s after, so a back-and-forth of
   *  locked lines stays locked between them), clicks in the picture are ignored and the cursor waits. Skip intro and
   *  the menu still work. On a `sequence`: the sequence is a staged moment (clicks held, its poses part of it) even
   *  when none of its lines is locked (a climax in pictures alone). */
  lock_input?: boolean;
  /** message and show_dialogue: a talking-head portrait of who speaks, framed beside the subtitle or the dialogue
   *  box (Sierra KQ5/KQ6 style). A string is the picture's path. See ADVENTURE_SCHEMA → Portraits. */
  portrait?: string | Portrait;
  /** message: a line fired by a timer (delay_then, an event, a sequence beat, a pose's `then`) normally waits until
   *  the line being said has finished (its voice, or its reading time). `interrupt: true` says it at once instead,
   *  cutting off the line being said: an urgent warning. Lines the player's click brings always say at once.
   *  See ADVENTURE_SCHEMA → Timed lines wait their turn. */
  interrupt?: boolean;
  /** message and show_dialogue: who says the line (or asks the question). With no `portrait` of its own, the line is
   *  framed with the speaker's `setting.speakers` portrait. The "box" subtitle style names them at the top left of the talk box (a portrait's
   *  `name` is used when this is unset). A line with a `speaker` (or a `portrait`) other than `character.name` is
   *  someone else's: the player's mouth stays still on it. */
  speaker?: string;
  /** message with a voice: whether the player's mouth moves while it plays, overriding the rule (true: it moves;
   *  false: it stays still, e.g. a clip where he narrates and someone else speaks). Default: it moves when the line is
   *  his (no `speaker` or `portrait` naming someone else) and said out loud (`spoken`, or `character.lip_sync: "always"`). */
  lip_sync?: boolean;
  /** message: a key line (a plan, a code, a clue spoken once). It is pinned at the top of the player's journal, so it
   *  can be read again after its subtitle fades. See ADVENTURE_SCHEMA → Journal. */
  journal?: boolean;
  /** message: where the line's full-screen subtitle sits: "bottom" (default) or "top" of the picture, for a moment
   *  whose action happens in the bottom third (kneeling at a crack, a pickup under the subtitle band). Written out,
   *  "bottom" holds the line at the foot even while setting.subtitle_avoid would lift it off the hero (a line about
   *  something high in the room, which a top box would cover on a phone). */
  position?: 'top' | 'bottom';
  /** message: the object (or objects) the line is about, by id: full screen, its subtitle keeps off what it describes
   *  as it keeps off the hero (setting.subtitle_avoid), going to the other edge when that one is clear of both, else
   *  sliding aside of the thing; the secret toast keeps off it too. For a small thing the line names that a box at its
   *  usual edge would cover on a phone (the Marguerite's tobacco tin in the wheelhouse window). Presentation only. */
  about?: string | string[];
  /** sense: how many screens away it reaches, plus a bigger reach while conditions hold. */
  radius?: number;
  /** add_score: `true` makes these bonus points (extras off the main path): counted apart from the score, never part of
   *  setting.max_score, shown on the end card as their own line (setting.bonus_format).
   *  sense: a bigger reach while conditions hold. */
  bonus?: boolean | { when: Condition[]; radius: number };
  /** sense: what can be sensed: views where something is, or a patrol (where it is right now). */
  kinds?: { label: string; views?: string[]; patrol?: string }[];
}

export interface Interaction {
  verb: string;
  item?: string;
  when: Condition[];
  then: Effect[];
  response?: string;
  noise?: number;
  /** Done where he is: the hero neither walks to the thing nor gets up for it; it is answered from the spot he stands
   *  on (a letterbox posted from the front of the porch, where he is big enough: walk_area.zones) or, while he hides
   *  (lying in a bunk), in his pose (a choice that should get him up says so with its own effects). */
  in_place?: boolean;
}

/** A safety tether: a loose line from a fixed point (960x720) to the figure, following it as it moves and floats. */
export interface Tether {
  /** The fixed end, in 960x720 coordinates (a hardpoint on a hull, a post). */
  from: [number, number];
  /** Where it clips onto the figure, as fractions of the frame from its top-left. Default [0.5, 0.55] (the waist). */
  attach?: [number, number];
  /** The hero only: follow the body. The name of a point a sprite set gives per frame (sprite set `anchors`, the
   *  shape a wearable's `anchor` reads, e.g. "air_hose"); on a frame of a set that has the point the line clips on
   *  there (so it stays on a helmet through a fall), elsewhere at `attach`. */
  anchor?: string;
  /** The hero only: the point (sprite set `anchors`, like `anchor`) the line clips on while he faces toward where it
   *  comes from (the last fixed point it passes, or `from`) on a side-on frame. A line clipped to the back of a prone
   *  diver's helmet ran, swimming toward its source, behind her outstretched arm and seemed to end at her glove: give
   *  such a set a point on its underside (the waist) and name it here. A set without the point uses `anchor`. */
  front_anchor?: string;
  /** Drawn only on frames of a set that gives the `anchor` point, hidden otherwise: a hand line from a tree to her fists
   *  while she lowers herself down a bank on it (the sets she walks in have no such point). Default false. */
  only_with_anchor?: boolean;
  /** How loosely it curves, in 960x720 pixels (the middle hangs this far below the lower end). Default 30. With `via`
   *  or `rest` it is the first stretch's sag (from `from` to the next point); the stretches after it run straight. */
  sag?: number;
  /** Fixed points the line passes through after `from`, in order (960x720): laid along a floor round a crate, up a
   *  ladder. A point `{at, when}` is used only while its conditions hold (the hose up the ladder while she is on the
   *  ledge). Presentation only. */
  via?: Array<[number, number] | { at: [number, number]; when?: Condition[] }>;
  /** true: the line's last stretch lies on the ground: it comes down to his feet line, under where it clips on, and
   *  rises to him from there (a diver's hose dragged along the floor), instead of hanging in a curve to him. */
  rest?: boolean;
  /** With `rest`, on a side-on frame: how far behind him (960x720 units, away from the way he faces) the line comes down
   *  to the floor, so it rises up his back where it can be seen instead of behind his legs (the Marguerite, round 13:
   *  standing side-on in the hold the hose seemed to end at her boot). Default 0: straight under the clip. */
  rest_behind?: number;
  /** With `rest`, on a front or back frame: how far to the side (960x720 units, toward where the line comes from: its
   *  last `via` point, or `from`) the line comes down to the floor, so it rises behind his shoulder instead of dropping
   *  out between his legs (the Marguerite, round 14: facing us on the boiler ledge her hose hung from her crotch).
   *  Default 0: straight under the clip. */
  rest_side?: number;
  /** With `rest`: the floor line (960x720 y) the line comes down to when his feet are above it: a swimmer floating
   *  high in a room trails her hose down to the boards under her, not to her feet line in mid-water (the Marguerite,
   *  polish round 4: strung like a clothesline over a banister and a piano). Lower feet win (he stands in front of
   *  it). `{y, when}` uses it only while the conditions hold (afloat); presentation only. */
  rest_floor?: number | { y: number; when?: Condition[] };
  /** With `via` or `rest`: how slack the line lies between its points. Every run 160 units or more across (not the
   *  first stretch, which has `sag`) bows down through its middle by this fraction of its width, so a hose laid a long
   *  way over the floor isn't ruled straight (the Marguerite: 0.05). Default 0. Presentation only. */
  slack?: number;
  /** Under `setting.pixel_art`: the line's first this many 960x720 units from `from` are drawn in its dark outline
   *  colour alone, with no body or lit edge, so a line that comes out of a dark doorway shows no cut end there (the
   *  Marguerite's cabin 14, polish round 12: a round tip at the door's foot over the hatbox). Default 0. */
  from_dark?: number;
  /** The colour `from_dark`'s stretch is drawn in: the doorway's own dark (cabin 14's navy door, [23, 30, 46]).
   *  Default the outline's near-black. */
  from_dark_color?: [number, number, number];
  /** [r, g, b]. Default a pale webbing [225, 205, 150]. */
  color?: [number, number, number];
  /** Line width in 960x720 pixels. Default 2. */
  width?: number;
  dashed?: boolean;
}

export interface ObjectSprite {
  file: string;
  frame_width: number;
  frame_height: number;
  columns: number;
  rows: number;
  frame_rate: number;
  scale: number;
  /** false: play the frames once and hold the last one (restart it with the play_animation effect). Default true. */
  loop?: boolean;
  /** true: draw the sheet mirrored left-to-right (a figure drawn facing right then faces left). Default false. */
  flip?: boolean;
  /** true: a figure seen side-on, drawn facing right (`flip` faces it left): its `tether`'s `rest_behind` lays the line
   *  down behind it, on the side its back is, as the hero's side-on frames do. A pose prop standing in for a hero with a
   *  hose (the Marguerite's kneel to the conger, facing left, had the line run into her faceplate). Default false. */
  side_on?: boolean;
  /** true: a figure standing on the floor: in a room with walk_area.depth_scale it is drawn smaller farther back,
   *  like the hero. `scale` is its size at its authored `position`; anywhere else (a move_object run, a moved spot)
   *  it is multiplied by the floor's depth there over the depth at that position. Default false (a fixed size). */
  scale_with_depth?: boolean;
  /** The same frames drawn at other sizes (see SpriteSet.sizes): with scale_with_depth, the nearest size to the
   *  depth there is drawn (a giant walking toward the camera, a cart rolling off to the horizon). */
  sizes?: SpriteSize[];
  /** Frames follow a cycle instead of frame_rate: the first row's frames are spread over the cycle's period. */
  sync_cycle?: string;
  /** A still frame chosen by state: the first entry whose conditions hold (overrides animation). */
  frame_when?: { when: Condition[]; frame: number }[];
  /** The frames the animation plays, in order, instead of every column (`[0, 1, 2]`: a pacing loop that leaves frame 3
   *  for a `frame_when`; `[0, 1, 2, 1]`: a ping-pong). Indices count along the row from 0. Default: every column. */
  sequence?: number[];
  /** Sounds on frames: {"3": "mrrp"} plays that sound (a setting.sounds key or a file) each time frame 3 shows, in
   *  step with the sheet whatever its frame_rate (a purr on the peek's frame, a clunk as the lid lands). Frames count
   *  along the row from 0. Presentation only: nothing in the game state waits for it. */
  frame_sounds?: Record<string, string>;
  /** true: clicks go through the picture to whatever is behind it (a figure in the foreground of a close-up). */
  /** A small pickup's click pad: at least this many 960x720 units wide and tall, centred on the sprite. */
  hit_min?: number;
  pass_through?: boolean;
  /** A safety tether from a fixed point to this figure (drawn behind it). */
  tether?: Tether;
  /** The player's mouth on this sprite (e.g. a close-up of him): it opens with his spoken lines. */
  mouth?: MouthSpec;
  /** Talking frames for a sprite that shows the player (sitting, riding): a sheet with the same columns and frame
   *  size, one row per mouth shape from closed to wide open. While a spoken line plays, the sprite keeps its current
   *  column and shows the row that matches how loud the voice is. */
  talk?: { file: string; rows: number };
  /** Mouth patches over the current frame while a spoken line plays (wins over `talk`; far smaller files). */
  talk_overlay?: TalkOverlay;
  /** Who this sprite is, for lip movement: the speaker names (as `message.speaker`, `show_dialogue.speaker`, a
   *  portrait's `name` or a `setting.speakers` id; any name a `setting.speakers` entry shows counts as that entry)
   *  whose voiced lines move its `talk_overlay`, `talk` or `mouth`. Without it those follow the hero's own lines
   *  (a sprite that shows him). See ADVENTURE_SCHEMA → "Lip movement for other people". */
  speaker?: string | string[];
  /** Seconds to fade in when the object appears (show_object): a door easing open, a lid lifting. Default 0 (pops in). */
  fade_in?: number;
  /** Seconds to fade out when the object is hidden (hide_object) while the player is in the room: a figure that
   *  slips away instead of popping out. Takes no clicks while it fades. Default 0 (vanishes at once). */
  fade_out?: number;
  /** A CSS filter for this sprite, overriding its view's sprite_filter ("none" = drawn as painted). */
  filter?: string;
  /** false: no paper grain on this sprite (setting.sprite_grain), e.g. a glowing screen. A `filter` of "none" also opts out. */
  grain?: boolean;
  /** A light that swells and fades around the sprite (an armed button, a charged crystal), drawn by the engine. */
  glow?: SpriteGlow;
}

/** sprite.glow: a pulsing halo and brightening around the sprite's own pixels. */
export interface SpriteGlow {
  /** [r, g, b] of the halo. Default [255, 60, 40] (warning red). */
  color?: [number, number, number];
  /** The halo's reach at its brightest, in 960x720 pixels. Default 12. */
  radius?: number;
  /** Seconds for one swell and fade. Default 1.2. */
  period?: number;
  /** How bright the sprite itself gets at the peak (1 = as drawn). Default 1.5. */
  brightness?: number;
  /** How much of the glow stays at its dimmest, 0-1. Default 0.35. */
  low?: number;
  /** Only while these hold (e.g. once it is armed). Default: always. */
  when?: Condition[];
}

/** object.line: a rope, cable or strap drawn by the engine between two points, sagging, and dipping under the hero
 *  while a traverse carries him along it (traverse.along). */
export interface ObjectLine {
  /** The two ends, in 960x720 coordinates. */
  from: [number, number];
  to: [number, number];
  /** How far the middle hangs below a straight line, in 960x720 pixels. Default 20. */
  sag?: number;
  /** Line width in 960x720 pixels. Default 3. */
  width?: number;
  /** [r, g, b]. Default a leather strap [134, 62, 42]. */
  color?: [number, number, number];
  /** A second colour in short bands along the line (a twisted strap, a striped cable). Default none. */
  twist?: [number, number, number];
  /** Length of each twist band, in 960x720 pixels. Default 6. */
  twist_length?: number;
  /** [r, g, b] of a 1-pixel outline, or null for none. Default a dark brown [22, 14, 10]. */
  outline?: [number, number, number] | null;
  /** How far the middle sinks under the hero's weight while he is on it, in 960x720 pixels. Default 18. */
  dip?: number;
}

/** view.foreground: part of the painting that stands in front of sprites and the hero (a rail, a pillar, a table
 *  edge). The background's own pixels inside the polygon are drawn again on top. */
export interface ForegroundMask {
  /** The outline, in 960x720 coordinates: [[x, y], ...] (3 or more points). */
  polygon: [number, number][];
  /** Walking views: only sprites and the hero whose base (feet) is above this y (farther from the camera) go behind
   *  it; nearer ones stay in front. Default: in front of everything except objects with layer "front". */
  baseline?: number;
  /** Only while these hold (a door that swings shut). Default: always. */
  when?: Condition[];
}

/** A box in 960x720 coordinates (top-left corner, like a hotspot). */
export interface RegionBox { x: number; y: number; width: number; height: number }

/** view.particles: one emitter of ambient particles. All lengths are in 960x720 units, angles in screen degrees
 *  (0 = right, 90 = down), times in seconds. Defaults depend on `kind` (ADVENTURE_SCHEMA → Particles). */
export interface ParticleEmitter {
  /** shooting_star: an occasional streak with a fading tail; twinkle: stars brightening and dimming in place;
   *  drift: dust, motes, embers, snow or bubbles drifting; sparks: little bursts that fly out and fall;
   *  flash: a soft glow that flickers up and dies away now and then (lightning inside a cloud, a distant blast). */
  kind: 'shooting_star' | 'twinkle' | 'drift' | 'sparks' | 'flash';
  /** Where the particles live: a box, or a polygon [[x, y], ...] (3+ points). Default: the whole picture.
   *  A shooting star starts and ends inside it. */
  region?: RegionBox | [number, number][];
  /** twinkle, drift: how many at once; sparks: how many per burst. */
  count?: number;
  /** shooting_star, sparks, flash: seconds between one and the next, [min, max]. */
  every?: [number, number];
  /** shooting_star, sparks, flash: seconds after the view appears (or `when` turns true) for the first one. Default: one `every` gap.
   *  drift: set, it starts empty and its particles are born one by one from `first` seconds on, over one lifetime
   *  (smoke building up as the fire catches); unset, it is already full. */
  first?: number;
  /** Direction of travel in degrees (0 = right, 90 = down, 180 = left, -90 = up). */
  angle?: number;
  /** Random variation of `angle`, ± degrees. */
  spread?: number;
  /** 960x720 units per second. */
  speed?: number;
  /** shooting_star: the tail's length. */
  length?: number;
  /** Diameter (a dot), the streak's head width, or a flash's radius; [min, max] picks one per particle. */
  size?: number | [number, number];
  /** [r, g, b]. */
  color?: [number, number, number];
  /** Peak opacity 0-1. */
  opacity?: number;
  /** twinkle, flash: "bright" places them only on the painting's own bright pixels inside the region (painted stars,
   *  city lights, lit windows), so the painting itself seems to twinkle. Default: anywhere in the region. */
  anchor?: 'bright';
  /** anchor "bright": how bright a pixel must be, 0-255 luminance (default 150). */
  threshold?: number;
  /** twinkle: seconds per brighten-and-dim cycle; drift, sparks: a particle's lifetime; flash: how long one lasts. [min, max]. */
  period?: [number, number];
  /** drift: side-to-side sway in 960x720 units (snow, bubbles). */
  sway?: number;
  /** sparks: downward pull in units per second². */
  gravity?: number;
  /** "back" (default): over the painting, behind sprites and the hero; "front": in front of everything, like
   *  view.foreground (dust near the camera). */
  layer?: 'back' | 'front';
  /** drift: "puff" draws each particle as a round puff, solid in the middle and thinning to its edge (smoke, steam,
   *  spray), on the game grid in a pixel-art game; default "dot" (dust, motes, embers).
   *  flash: "fill" lights the whole `region` (a sky, a window's glass) instead of a round glow: lightning. `size` is
   *  then how far its light fades in from the region's edges inside the frame (an edge on the frame's border stays lit
   *  to it); whole game pixels, stepped, in a pixel-art game. */
  shape?: 'dot' | 'puff' | 'fill';
  /** drift: how big a particle grows by the end of its life, as a multiple of its starting size (smoke spreading as
   *  it rises: 2.6 takes a 10-unit puff to 26). A growing drift is born at its source (the region's edge it travels
   *  away from), so its size follows the distance travelled: small at the fire, big up top. Default 1 (no growth). */
  grow?: number;
  /** drift: each particle drawn at full `opacity` for its whole life, out to its rim (a puff's outer ring included),
   *  with no fade in or out and none at the region's edges: it is there or it isn't. Flames in whole game pixels,
   *  stepped by stacking emitters of different colours (rim, body, core) rather than see-through puffs that blur into
   *  each other. Default false. */
  solid?: boolean;
  /** Only while these hold. Default: always. */
  when?: Condition[];
  /** A number that fixes this emitter's randomness (default: from the view id and the emitter's place in the list). */
  seed?: number;
}

export interface AdventureObject {
  id: string;
  name: string;
  /** How the name reads mid-sentence in a templated line (`{object}`): "Preacher", "the door to C-Block". Default:
   *  the name in lower case, keeping a possessive ("Dunleavy's") or an all-capitals word ("PVC") as written. */
  name_in_line?: string;
  description: string;
  position: Position;
  size: Size;
  visual: Visual;
  initial_state: string;
  initially_visible: boolean;
  hiding_spot?: boolean;
  /** Derived visibility: the object is shown exactly while the object with this id is shown (and `visible_when`
   *  holds). show_object/hide_object on it do nothing; it follows its leader (a body that goes with a face, the open
   *  slot that goes with the tray). */
  visible_with?: string;
  /** With `visible_with`: shown only while these conditions hold too. Without it: shown while the object itself is
   *  shown (show_object/hide_object) and these hold. */
  visible_when?: Condition[];
  sprite?: ObjectSprite;
  shadow?: CharacterShadow;
  interactions: Interaction[];
  /** This object's own catch-all lines for a verb (or an item) it has no interaction for, in the voice of whoever
   *  answers: a guard who answers any item offered in his own words instead of the adventure-wide generic. Verb pools
   *  only (look, move, hand, talk, use_item; no `empty`/`self`/`combine`). Each pool wins over the view's and the
   *  adventure's `fallbacks`. `{object}` = this object's name, `{item}` = the held item's name (mid-sentence case:
   *  `name_in_line`; `{Object}`/`{Item}` as named; a line with `{item}` is only used with an item in hand). A Look with no interaction still says the `description`.
   *  See ADVENTURE_SCHEMA → Fallback lines. */
  fallbacks?: FallbackPools;
  /** setting.exit_hints: which way the way-out label's arrow points ("left", "right", "up", "down"). Unset, it
   *  follows the box: the stage edge it lies on, or ↑/↓ for a way on through the picture (exitHint.ts). See
   *  ADVENTURE_SCHEMA → Exit hints. */
  exit_arrow?: 'left' | 'right' | 'up' | 'down';
  /** setting.exit_hints: true = a way out the player can already see leads somewhere (daylight down a lane blocked by
   *  fallen trees) names its later room while it is shut, before the player has been there. Unset, a shut way out
   *  names its room only once visited (exitHint: no spoiler for a bolted grille). See ADVENTURE_SCHEMA → Exit hints. */
  exit_known?: boolean;
  /** Where the character stands to Hand/Use/Move this object in a walking view; false = interact from where he is. */
  walk_to?: StandPoint | false;
  /** Other stand spots by state, `[{ when, walk_to }]`: the first whose `when` holds replaces `walk_to` (a diver
   *  floating up to a shelf and the same diver in lead boots at its foot). See ADVENTURE_SCHEMA → Objects. */
  walk_to_variants?: { when: Condition[]; walk_to: StandPoint }[];
  /** Walking views: how close (game units, from his feet to this object's stand point) the hero must be to Look at
   *  it; farther away, a Look walks him into range first. false = lookable from anywhere (a window, the sky). Wins
   *  over view.look_range and setting.look_range. See ADVENTURE_SCHEMA → Look range. */
  look_range?: number | false;
  /** Walking views: how close the hero must be to Talk to it (like look_range); farther away, a Talk walks him up
   *  first. false = talk from anywhere (a voice through a wall, a radio). Wins over view.talk_range and
   *  setting.talk_range. See ADVENTURE_SCHEMA → Talk range. */
  talk_range?: number | false;
  /** Walking views, sprite objects: "floor" = always under the character (rugs, grates), "front" = always over him, default sorted by base. */
  layer?: 'floor' | 'sorted' | 'front';
  /** A live camera picture of another room, drawn inside this object's hotspot box (a monitor painted on the wall). */
  screen_feed?: ScreenFeed;
  /** A rope, cable or strap the engine draws (with or without a sprite): see ObjectLine. */
  line?: ObjectLine;
  /** setting.hotspot_reveal: false keeps this thing out of the "show me what I can click" markers (a secret the player
   *  should find by looking). Default true. */
  reveal?: boolean;
  /** setting.hover_names: false keeps this thing's name and the lit cursor off when the mouse is over it (a deliberate
   *  secret, or a name that would give something away). Default true; `reveal: false` implies it. */
  hover?: boolean;
  /** A hiding pose (a start_hiding `object`): how he gets out of it when the player clicks to walk away. The player
   *  shows each step's pose in his place in turn, then he walks from start_hiding's `at`. Presentation only: the
   *  hiding ends at once, as without it; clicks during it change where he walks; reduced motion skips it. See
   *  ADVENTURE_SCHEMA → Getting into and out of a hiding pose. */
  exit_steps?: ExitStep[];
  /** A sprite object walks, hops or flies in to its spot each time the player comes into its room (a creature
   *  arriving). Presentation only: nothing in the game's state changes. See ADVENTURE_SCHEMA → Coming and going. */
  enter?: ObjectEnter;
  /** A sprite object runs, hops or flies off when the player reaches for it (by default a Hand), and stays gone until
   *  the player next comes into its room. Presentation only: no flag, no hidden state, nothing for the soft-lock
   *  search. See ADVENTURE_SCHEMA → Coming and going. */
  leave?: ObjectLeave;
}

/** object.enter: the way a sprite object comes in to its spot as the player enters its room. */
export interface ObjectEnter {
  /** Where it comes from, in order (960x720, its sprite's bottom-centre feet); its spot (its position now) is the end.
   *  Points may lie a little off the canvas (it comes in from off screen). */
  path: [number, number][];
  /** Seconds for the whole run, or `speed` in units a second (default character.walk_speed, else 150). */
  seconds?: number;
  speed?: number;
  /** "left" or "right": the way it faces on the way in (default its sprite's own `flip`). */
  facing?: 'left' | 'right';
  /** Another sprite block drawn on the way in (a flying or running sheet); default its own sprite. */
  sprite?: ObjectSprite;
  /** Only while these hold as the player comes in. Default: every time. */
  when?: Condition[];
}

/** object.leave: the way a sprite object goes off when the player reaches for it. */
export interface ObjectLeave {
  /** Where it goes, in order (960x720 feet), from its spot. The last point may lie off the canvas (it runs off). */
  path: [number, number][];
  seconds?: number;
  speed?: number;
  facing?: 'left' | 'right';
  /** Another sprite block drawn on the way out (a flying or running sheet); default its own sprite. */
  sprite?: ObjectSprite;
  /** Seconds it fades over at the end of the run (default 0). */
  fade_out?: number;
  /** The verbs whose answer sends it off: "look", "hand", "talk", "move", "use_item". Default ["hand"]. It goes after
   *  the interaction's own effects, only when an interaction of this object answered the click. */
  verbs?: string[];
  /** Objects in the same room that go off with it (a pair or a herd), each along its own `leave` path, all back
   *  together the next visit. Those without a `leave` stay put. At most 8 ids. */
  with?: string[];
}

/** object.exit_steps: one pose on the way out of a hiding pose (sitting up, standing). */
export interface ExitStep {
  /** A hidden pass_through sprite object in the same room, shown in his place. */
  object: string;
  /** How long it shows. */
  seconds: number;
  /** A sound as it shows (a setting.sounds key or a file path). */
  sound?: string;
}

/** object.screen_feed: a small live feed of another room, fitted into a painted screen. */
export interface ScreenFeed {
  /** The room the camera watches (a view id): its painting, visible sprites and any patrol passing through, live. */
  view: string;
  /** What part of the room to centre on, as fractions of the picture (default 0.5, 0.5). */
  focus?: { x: number; y: number };
  /** CSS filter for the picture. Default: the same green grade as view.cctv. */
  filter?: string;
  /** CSS border-radius of the screen's glass, e.g. "18%". Default "14%". */
  radius?: string;
  /** How strongly the feed covers the painting (0-1). Default 0.92. */
  opacity?: number;
  /** Only while these hold (e.g. once the cameras are powered). Default: always. */
  when?: Condition[];
  /** How the screen comes on when `when` starts to hold while the player is in the room: a bright line opens into
   *  static, then the picture fades in. A screen already on when he walks in just shows. Default: it simply appears. */
  power_on?: ScreenPowerOn;
}

/** screen_feed.power_on: a dark screen warming up, like an old CRT. */
export interface ScreenPowerOn {
  /** The whole warm-up, line to picture, in seconds. Default 1.4. */
  seconds?: number;
  /** A sprite sheet of static (frames across one row), e.g. the cctv `static`. Default: a plain grey snow. */
  static?: { file: string; columns?: number };
}

export interface ItemExamine {
  verb: string;
  when: Condition[];
  then: Effect[];
}

export interface WearableOverlay {
  slot: string;
  sprite_file: string;
  frame_width: number;
  frame_height: number;
  /** Fixed offset of the overlay's top-left from the character frame's top-left (frame pixels). Used when the current
   *  sprite set has no `anchors` entry named by `anchor`. */
  offset_x?: number;
  offset_y?: number;
  scale?: number;
  auto_equip?: boolean;
  /** Follow the body: the name of a point every sprite set can give per frame (sprite set `anchors`, e.g. "head").
   *  In a set that has it, `pivot` is drawn on that frame's point, so the overlay moves with the walk and the breath.
   *  In a set without it, the fixed offset is used, or (with no offset) the overlay is not drawn. */
  anchor?: string;
  /** The overlay picture's own point (its pixels) that sits on the anchor. Default its centre. */
  pivot?: [number, number];
  /** Drawn instead in rows facing "up" (seen from behind): its own picture, pivot and scale. */
  back?: { sprite_file: string; frame_width: number; frame_height: number; pivot?: [number, number]; scale?: number };
  /** Drawn instead in rows facing "left" or "right" (side-on), drawn for facing right (mirrored for left): its own
   *  picture, pivot and scale. A torch held out from her side faces front; side-on it leans forward. `behind: true`
   *  draws it under the hero instead of over her: a thing on the far side of the body, of which only what pokes out
   *  past her shows, frame by frame (Follow the Water's scabbard on her far hip: its tip behind her seat and the
   *  swinging arm, where an empty side picture had it vanish whenever she turned side-on). */
  side?: { sprite_file: string; frame_width: number; frame_height: number; pivot?: [number, number]; scale?: number; behind?: boolean };
  /** While it is worn, the hero is drawn from these sprite sets instead (set name → carry set: `{"idle":
   *  "idle_torch", "walk": "walk_torch"}`): a body that holds the thing (an arm up with a torch). Presentation only;
   *  each carry set has the same columns and timing as the set it stands in for, its own `anchors`, and is used only
   *  for the facings in its `directions` (left read as right), so it may hold the side row alone. */
  sprite_sets?: Record<string, string>;
  /** Pictures for poses no facing's picture fits, by name (`{"kneel": {sprite_file, frame_width, frame_height,
   *  pivot?, scale?}}`): a sprite set whose `wear_pose` names one draws it on its `anchors` point, drawn for facing
   *  right and mirrored for left (Follow the Water's scabbard on her side-on kneel and half crouch, where the side-on
   *  picture is empty: polish round 9). A set naming a pose this wearable has no picture for falls back as usual. */
  poses?: Record<string, { sprite_file: string; frame_width: number; frame_height: number; pivot?: [number, number]; scale?: number }>;
}

export interface Item {
  id: string;
  name: string;
  /** How the name reads mid-sentence in a templated line (`{item}`, a combine's `{a}`/`{b}`): "the letter to Danny".
   *  Default: the name in lower case, keeping a possessive ("Dunleavy's marker") or an all-capitals word as written. */
  name_in_line?: string;
  /** This item's own catch-all lines when it is used on a thing with no answer for it (and no object `fallbacks`
   *  of its own for `use_item`): before the view's and the adventure's `use_item` pools. `{object}` = the thing. One
   *  line per item ("The scalpel's too fine for {object}.") instead of one generic line for every item. */
  fallback?: FallbackLine[];
  /** This item's own lines when it is tried on the hero himself (a click on his figure with it in hand, in a view
   *  with `fallbacks.self`): before the view's and the adventure's `self.use_item` pools, so each item gets its own
   *  answer in his voice ("Not on me. A match is for the lamp, not the keeper."), not one line for every item. */
  on_self?: FallbackLine[];
  description: string;
  icon: string;
  icon_file?: string;
  examine: ItemExamine[];
  wearable?: WearableOverlay;
}

export interface Combination {
  items: string[];
  result: string;
  consumes: boolean;
  message: string;
  /** Optional voice clip for `message`. */
  voice?: string;
  /** Optional effects run after the combination (score, flags, more lines). */
  then?: Effect[];
  noise?: number;
  conditions?: Condition[];
}

/** A fallback line: plain words, or `{text, voice}` with a recorded take (a voiced entry should not use `{object}` or
 *  `{item}`: the take says fixed words). `react`: frames of a sprite played once as the line is said (presentation
 *  only, as `play_animation` with `frames`): a person who "glances at what I'm holding" does, on his own sheet. */
export interface FallbackReact { object?: string; frames: number[]; fps?: number }
export type FallbackLine = string | { text: string; voice?: string; react?: FallbackReact };
export type FallbackPools = Partial<Record<'look' | 'move' | 'hand' | 'talk' | 'use_item', FallbackLine[]>>;
export interface Fallbacks extends FallbackPools {
  empty?: FallbackPools;
  self?: FallbackPools;
  /** Two items that don't combine (no matching `combinations` entry): `{a}` and `{b}` = their names mid-sentence
   *  (`name_in_line`; `{A}`/`{B}` as named). */
  combine?: FallbackLine[];
}

export interface KeypadKey {
  value: string;
  label?: string;
  image?: string;
  /** A colour key: a round button filled with this colour (CSS colour), no text; entered keys show as dots of it.
   *  Two keys may share a value (two yellows that both count as yellow). */
  color?: string;
  /** A sound played when this key is pressed (a setting.sounds key or a file path), e.g. a different note per colour. */
  sound?: string;
}

export interface PuzzleWidgetConfig {
  positions?: string[];
  solution?: string | string[] | number[] | boolean[] | null;
  initial_position?: string;
  keys?: (string | KeypadKey)[];
  code_length?: number;
  columns?: number;
  title?: string;
  prompt?: string;
  /** Other prompts by condition, the first whose `when` holds replacing `prompt` (Tilly's lock: "Four colours, in the
   *  right order." until she has seen Grandpa's drawing, then "Copy Grandpa's balloons!"). Presentation only. */
  prompt_variants?: { when: Condition[]; prompt: string }[];
  fail_text?: string[];
  /** The keypad's panel: "console" (default, dark machine) or "wood" (a warm wooden panel for storybook rooms). */
  look?: 'console' | 'wood';
  /** A sound for every key press without its own `sound` (a setting.sounds key or a file path). */
  press_sound?: string;
  /** A sound when a wrong code is entered (the buttons blink and start over). */
  fail_sound?: string;
  /** A picture shown above the keys while `when` holds, e.g. the clue once the player carries it, so the code is
   *  read off the picture rather than remembered from another screen. `marks`: pulsing rings over spots of it while
   *  their own `when` holds (`at` in fractions of the picture, `radius` a fraction of its width, default 0.08):
   *  presentation only, pointing at what a line names ("The first one is..."). */
  reference?: { image: string; when?: Condition[]; marks?: { at: [number, number]; radius?: number; when?: Condition[] }[] };
  [key: string]: unknown;
}

export interface PuzzleWidget {
  id: string;
  widget_type: string;
  presentation?: 'overlay' | 'inline';
  position?: Position;
  size?: Size;
  view?: string;
  initially_visible?: boolean;
  config: PuzzleWidgetConfig;
  on_solve: Effect[];
  on_fail?: Effect[];
  max_attempts?: number;
  on_max_fail?: Effect[];
  noise_per_interaction?: number;
}

export interface WidgetSubmitResult {
  solved: boolean;
  feedback: string | null;
  messages: string[];
}

export interface KillerOverrides {
  check_interval_seconds?: number;
  interval_variance_seconds?: number;
  noise_threshold_curious?: number;
  noise_threshold_investigate?: number;
  noise_threshold_immediate?: number;
  [key: string]: unknown;
}

export interface Phase {
  id: string;
  name: string;
  starts_when: Condition[];
  on_enter: Effect[];
  ambient_text?: string;
  killer_overrides?: KillerOverrides;
}

export interface AdventureEvent {
  id: string;
  trigger: {
    type: string;
    seconds?: number;
    [key: string]: unknown;
  };
  one_shot: boolean;
  effects: Effect[];
}

export interface KillerBaseBehavior {
  check_interval_seconds: number;
  interval_variance_seconds: number;
  noise_threshold_curious: number;
  noise_threshold_investigate: number;
  noise_threshold_immediate: number;
  noise_decay_per_second: number;
  warning_duration_seconds: number;
  search_duration_seconds: number;
}

export interface KillerSearchBehavior {
  thoroughness: number;
  evidence_flags: string[];
  thoroughness_on_evidence: number;
  search_order: string;
}

export interface Killer {
  name: string;
  description: string;
  base_behavior: KillerBaseBehavior;
  search_behavior: KillerSearchBehavior;
  personality: Record<string, unknown>;
  on_visit_effects?: Effect[];
  special_behaviors?: Record<string, unknown>[];
}

export interface WinCondition {
  id: string;
  description: string;
  conditions?: Condition[];
}

export interface LoseCondition {
  id: string;
  description: string;
  conditions?: Condition[];
}

export interface ViewHint {
  text: string;
  when: Condition[];
  /** A gentler first answer: the first time this hint is asked for, the nudge is shown; asked again (while the hint
   *  still matches), the full text. */
  nudge?: string;
  /** A recorded clip of `text` (and of `nudge`), played when the hint is shown: a pre-reader hears the help. */
  voice?: string;
  nudge_voice?: string;
}

export interface SpriteSet {
  file: string;
  columns: number;
  rows: number;
  frame_rate?: number;
  directions?: ('down' | 'left' | 'right' | 'up')[];
  loop?: boolean;
  /** Sprite set to use while walking when this set is current. Default: a set named "walk". */
  walk?: string;
  /** Sprite set to show while the player character's own voice line plays (lip movement). Its frames go from the
   *  mouth closed (column 0) to wide open (last column), one row per direction like this set; the player picks a
   *  column from how loud the voice is at that moment. Lines in the "radio" style never move his mouth. */
  talk?: string;
  /** Instead of (or without) talk frames: where the mouth is on each column, opened over the art while he speaks. */
  mouth?: MouthSpec;
  /** Mouth patches drawn over this set's current frame while he speaks (wins over `talk` and `mouth`); the set keeps
   *  animating underneath. */
  talk_overlay?: TalkOverlay;
  /** "top": the character's point is the top-centre of the frame (hands on a rope he hangs from), not the feet.
   *  For hanging and climbing poses used with the traverse effect. No shadow is drawn. Default "feet". */
  anchor?: 'feet' | 'top';
  /** This sheet's own frame size and scale, when it differs from character.frame_width/frame_height/scale
   *  (a spacesuit sheet drawn at another size). */
  frame_width?: number;
  frame_height?: number;
  scale?: number;
  /** Bob gently up and down while this set is shown (floating in space, treading water): pixels and seconds per bob. */
  bob?: { amount: number; period: number };
  /** Named points on the body, per frame (frame pixels): `{ "head": [[ [x, y] per column ] per row] }`. A wearable
   *  with `anchor: "head"` is drawn on this frame's point, and a tether with `anchor: "head"` clips on there. One row
   *  is enough for a set whose rows share points. */
  /** The facing a worn thing (`wearable`) reads this set's rows as, whatever the facing they are drawn for: a pose
   *  drawn three-quarter on to us in a side-on set (Follow the Water's drink, eat and hand-out) gives `"down"`, so
   *  the front picture is drawn on its `anchors` point and the scabbard stays on her hip through the pose instead of
   *  the empty side-on picture. Presentation only. */
  wear_facing?: 'down' | 'right' | 'up';
  /** The pose picture a worn thing draws on this set (its `poses` entry of that name) instead of a facing's picture:
   *  a side-on kneel where the side-on picture is empty but the thing still shows (Follow the Water's scabbard,
   *  `"kneel"`). Presentation only. */
  wear_pose?: string;
  anchors?: Record<string, [number, number][][]>;
  /** The same frames drawn at other sizes, for a hero who grows and shrinks (depth_scale, walk_area.scale): the
   *  nearest size is drawn. In a pixel-art game he is only ever drawn at one of them, never in between, so every
   *  pixel stays a whole game pixel (ADVENTURE_SCHEMA → Size and perspective). */
  sizes?: SpriteSize[];
  /** The hero's click box while this set is drawn, in this set's frame pixels: one box for every row, or one per
   *  drawn row's direction (`{ "right": {...}, "down": {...} }`). A prone swim or a crouch drawn high or low in a
   *  wide frame says where the body really is, so a click on him (`fallbacks.self`), a clickable hero and the
   *  portrait's keep-off box all use it, and a click beside the body reaches what is behind him. Mirrored with the
   *  frame. Unset: the whole-frame figure as before. */
  hitbox?: HitBox | Partial<Record<'down' | 'left' | 'right' | 'up', HitBox>>;
  /** His shadow while this set is drawn (the character's `shadow` shape), or false for none (open water). Wins over
   *  the placement's and the character's shadow; its `offset_x` is mirrored with the frame. */
  shadow?: CharacterShadow | false;
  /** true: on this set's frames his tether (a placement's `tether`) is drawn in front of the figure, clipped on at its
   *  `anchor` point (never `front_anchor`). A prone swimmer's hose rising from the floor to the back of her helmet
   *  ran behind her body and seemed to clip on at her belt (the Marguerite, polish round 4). Default false (behind). */
  tether_front?: boolean;
  /** Where his tether runs on this set's side-on frames before it clips on: points relative to the clip point, in
   *  960x720 units, `[dx, dy]` with dx toward his back (mirrored with the frame) and dy down, nearest first; drawn
   *  just behind him. With the tether's `rest`, the line comes down to the floor under the farthest point (not
   *  `rest_behind`), unless the last fixed point (its last `via`, or `from`) is itself behind him: then it runs
   *  straight from there to the trail, with no floor corner. A prone swimmer's hose rose ruler-straight from the deck
   *  to the crown of her helmet, in front of her body; the Marguerite's float sets lay it back over her shoulders and
   *  off past her boots (`[[40, -6], [150, 20]]`). Also: the clip is always `anchor` (never `front_anchor`). Front and
   *  back frames ignore it. */
  tether_trail?: [number, number][];
}

/** A click box in a sprite set's frame pixels: top-left `x`, `y` (default 0) and its size. */
export interface HitBox {
  x?: number;
  y?: number;
  width: number;
  height: number;
}

export interface CharacterShadow {
  offset_x?: number;
  offset_y?: number;
  width?: number;
  height?: number;
  opacity?: number;
  color?: string;
  skew_x?: number;
}

export interface CharacterConfig {
  sprite_sets: Record<string, SpriteSet>;
  /** The player character's name, as `message.speaker` (or a portrait's `name`) gives it on his own lines. Lines
   *  whose speaker is anyone else never move his mouth. */
  name?: string;
  frame_width: number;
  frame_height: number;
  scale?: number;
  shadow?: CharacterShadow;
  /** Walking speed in 960x720 pixels per second at normal scale. Default 150. */
  walk_speed?: number;
  /** Walking views: "sorted" (default) draws him in front of or behind sprite objects by where his feet are; "front" always draws him on top. */
  draw_order?: 'sorted' | 'front';
  /** Sounds played while he walks. A view's walk_area.footsteps overrides this (false = silent there). */
  footsteps?: Footsteps;
  /**
   * How he moves while the walk cycle plays.
   * "paced" (default): continuous movement that slows as each foot plants and speeds up mid-stride, on the
   * same clock as the walk frames and footsteps, so it reads as steps without jumping.
   * "stepped": classic Sierra, the position jumps one stride each time the walk frame changes.
   * "smooth": constant speed, frames and footsteps on their own timers.
   */
  walk_motion?: 'paced' | 'stepped' | 'smooth';
  /**
   * Walk in through doors: when a set_view with `at` puts him in a walking view, he starts at `at` (by the door he
   * came through) and walks a few steps into the room, toward the middle of the floor, instead of
   * popping in standing still. true = 140 px, or a number of 960x720 px; the distance shrinks with the floor's
   * depth_scale, so far doors give short steps. A set_view can opt out with `walk_in: false`. Default off.
   */
  walk_in?: boolean | number;
  /** "paced" only: how strongly speed swells and dips within a stride, 0 (constant) to 0.95. Default 0.6. */
  walk_pulse?: number;
  /** Size and perspective: when the size the floor asks for jumps while he stands where he was (a placement's
   *  `scale`, a `walk_area_variants` floor with another depth_scale), his drawn size travels to it over `seconds`
   *  through every drawn size between (`sizes`), instead of popping. Walking a deep floor is never eased (it follows
   *  at once); a new room or a move of more than 40 units snaps; reduced motion snaps. Default: no easing. */
  size_change?: { seconds: number };
  /** When the character's mouth moves (a sprite set's `mouth` or `talk`): "spoken" (default) only for lines said out
   *  loud (a message's `spoken`, or a quotation mark in its text); "always" for every voiced line, thoughts too, and
   *  the intro voice: right for a hero who narrates out loud, like a child telling you about her room. Either way a
   *  line someone else says (a `speaker` or `portrait` that isn't `name`) never moves it; `message.lip_sync` overrides. */
  lip_sync?: 'spoken' | 'always';
  /** Which way he turns to say his own line while he stands with his back to us (facing up, after walking to a
   *  thing): "side" (toward the middle of the room), "camera" (down), or "as_is" (default: he stays as he stands).
   *  "camera" also turns him to the camera from a side his sprite set has no talking frames for (a talk set drawn
   *  facing down only), so his mouth moves on every line of his. A pose, hiding or a set_character facing in the
   *  same click win. */
  talk_facing?: 'side' | 'camera' | 'as_is';
}

export interface Footsteps {
  /** Step sounds, picked in random order (never the same one twice in a row). */
  sounds: string[];
  /** Seconds between steps in "smooth" walk_motion. With "paced" or "stepped" motion a step plays on the first frame of each half of the walk cycle. Default: 2 / frame_rate. */
  interval?: number;
  /** 0..1, default 0.4. */
  volume?: number;
}

export interface CharacterPlacement {
  x: number;
  y: number;
  facing?: 'down' | 'left' | 'right' | 'up';
  sprite_set: string;
  frame?: number;
  flip_h?: boolean;
  object_id?: string;
  shadow?: CharacterShadow;
  /** This view's own shadow for some of his sprite sets, by set name (a shape, or false for none): wins over the set's
   *  own `shadow`. The Marguerite's prone swim casts a shadow on the sand outside; inside, where the water column takes
   *  in the painted wall, that shadow hung on the wall, so the rooms turn it off (`{"float": false}`). Presentation
   *  only. */
  set_shadows?: Record<string, CharacterShadow | false>;
  /** Draw him bigger or smaller in this view (a close-up where he is near the camera). Multiplies the set's scale. */
  scale?: number;
  /** A safety tether from a fixed point in this view to him; it follows him as he walks or drifts (a spacewalk). */
  tether?: Tether;
  /** Player only: how opaque he is drawn (a traverse's `fade_out`), 0-1; default 1. Never set by the engine. */
  opacity?: number;
}

export interface Hint {
  id: string;
  after_seconds: number;
  condition: Condition;
  text: string;
}

export interface SolutionPath {
  id: string;
  name: string;
  description: string;
  steps: string[];
}

export interface Adventure {
  schema_version: string;
  metadata: Metadata;
  setting: Setting;
  views: View[];
  flags: Record<string, string>;
  items: Item[];
  combinations?: Combination[];
  objects: AdventureObject[];
  puzzle_widgets?: PuzzleWidget[];
  phases?: Phase[];
  events?: AdventureEvent[];
  killer?: Killer;
  win_conditions?: WinCondition[];
  lose_conditions?: LoseCondition[];
  hints?: Hint[];
  solution_paths?: SolutionPath[];
  character?: CharacterConfig;
  /** Patrolling units on the game clock (setting.clock): each sweeps a fixed route of rooms on a fixed cycle. */
  patrols?: Patrol[];
  /** HUD counters (breath). */
  meters?: Meter[];
  /** Rhythms on the game clock. */
  cycles?: Cycle[];
  /** Hunters behind walls. */
  pursuers?: Pursuer[];
}

/** view.cctv: the cameras a security feed can show, and how it looks. */
export interface CctvFeed {
  /** The rooms, in switching order: each a view id, with an optional short label shown on the feed. */
  cameras: { view: string; label?: string }[];
  /** CSS filter for the camera picture. Default: a green monochrome grade. */
  filter?: string;
  /** An image drawn over the whole feed, ungraded (scanlines, screen edge, a recording dot), 16:9. */
  overlay?: string;
  /** A sprite sheet of static, shown for a moment when the camera switches (frames across one row). */
  static?: { file: string; columns: number };
  /** A flag holding the view id of the camera to open on (set it just before set_view, e.g. from a screen's Look). */
  camera_flag?: string;
}

/** One leg of a patrol: the room it sweeps and when. */
export interface PatrolStop {
  /** The room (and any close-ups that belong to it): being in any of these views counts as being in its way. */
  views: string[];
  /** Seconds into the sweep it comes in and leaves. */
  enter: number;
  leave: number;
  /** Its route across the room (960x720 feet positions), walked at an even pace from enter to leave. */
  path?: PointXY[];
  /** Draw it mirrored on this leg (a sheet drawn facing right then walks left). */
  flip?: boolean;
  /** Fade it out over the last second of the leg (it ends its sweep here). */
  fade_out?: boolean;
  /** Overrides the patrol's warn_message for this room. */
  warn_message?: string;
  /** A voice clip for this room's warn_message (setting.sounds key or file). Overrides the patrol's warn_voice. */
  warn_voice?: string;
  /** Shown to a player next door while it walks through this room (with the patrol's nearby_sound). */
  nearby_message?: string;
  /** A voice clip for nearby_message, played after the nearby_sound. */
  nearby_voice?: string;
  /** Sensing: instead of noticing anyone in the room, it notices the player only within `radius` (960x720 units) of
   *  where it is drawn, only while he walks (if only_while_moving), not while masked_when holds (the wind), and not
   *  while he stands in one of the floor's shadows. */
  sense?: { radius: number; only_while_moving?: boolean; masked_when?: Condition[] };
  /** Besides hiding: while these hold you are safe from it in this room (you are up on a ledge it passes under). */
  safe_when?: Condition[];
}

export interface Patrol {
  id: string;
  name?: string;
  /** It patrols only while these hold. */
  when?: Condition[];
  /** Seconds between the starts of two sweeps. */
  period: number;
  /** Game-clock time of the first sweep. Default: one period in. */
  first_at?: number;
  /** Instead of first_at: the first sweep starts this many seconds after `when` first holds (a search that begins
   *  when something happens in the story), then every `period`. Remembered once started, even if `when` lapses. */
  first_after?: number;
  stops: PatrolStop[];
  /** Seconds of warning before it comes into the room you are in. Default 5. */
  warn_seconds?: number;
  /** Played (setting.sounds key or file) when it is about to come into your room. */
  warn_sound?: string;
  warn_message?: string;
  /** A voice clip read with warn_message (setting.sounds key or file); a stop's warn_voice overrides it. */
  warn_voice?: string;
  /** A visual cue with the warning: the picture jiggles by `shake` px and pulses faintly in `color` for `seconds`
   *  (default: until it comes in, warn_seconds). Lets players who can't hear it see it coming. */
  warn_cue?: { shake?: number; color?: [number, number, number]; seconds?: number };
  /** Played when it comes into your room. */
  enter_sound?: string;
  /** Played when it comes into a room next door to yours (any room with an exit into yours): you hear it pass.
   *  Usually a quieter, muffled version of enter_sound. */
  nearby_sound?: string;
  /** Seconds it takes to notice you once you are in its room and not hidden. Default 1.5. */
  notice_seconds?: number;
  /** How it looks while it walks through your room. */
  sprite?: ObjectSprite;
  shadow?: CharacterShadow;
  /** What happens when it notices you (usually a game_over). */
  on_caught: Effect[];
}

export interface GameOverResult {
  won: boolean;
  conditionId: string;
  text: string;
  /** Heading for the end screen (game_over effect `title`); default "Game Over" / "You Escaped". */
  title?: string;
  /** This ending's own sound (game_over effect `sound`), played instead of setting.sounds.death / win. */
  sound?: string;
  /** The end screen's line said out loud (game_over effect `voice`); the player plays it when the end screen appears. */
  voice?: string;
  /** game_over `voice_parts`: the clips said after `voice`, one after another (each shown epilogue part's own voice),
   *  then a narrator part's voice. */
  voicesAfter?: string[];
  /** The narrator's closing line (epilogue parts with `narrator: true`), shown on its own line under `text`. */
  closing?: string;
  /** The ending's picture (game_over effect `image`), adventure-relative: framed on a win's card, the backdrop of a death. */
  image?: string;
  /** How `image` fills the screen: "cover" (default) or "contain". */
  imageFit?: 'cover' | 'contain';
  /** game_over `celebrate`: confetti on the end screen (unset: wins yes, losses no). */
  celebrate?: boolean;
}

export interface InteractionResult {
  success: boolean;
  messages: string[];
  noiseGenerated: number;
}

/** setting.sprite_grain / view.sprite_grain: a number (0-1, how strong) or `{amount, scale}` (scale: grain size in screen px). */
export type SpriteGrain = number | { amount: number; scale?: number };
