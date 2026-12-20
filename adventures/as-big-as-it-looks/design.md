# As Big as It Looks: design

A four-screen pixel-art adventure (10-20 minutes on a first play) about perspective, a wry fairy tale for grown-up adventure players
(King's Quest V's tone and danger, never its cruelty). In the valley of
Further you are exactly as big as you look: walk away down the lane and you shrink, come back toward us and you
grow. Dot, the valley's new postwoman, has one letter to deliver on her first morning, and every puzzle is about her
size: too small to reach, big enough to pinch, small enough to fit, too small to be heard.

Built on the owner's brief (Dec 16 2026): "a zoomed-out world with this tiny little character, and then one room has
them really big, or some kind of play on the extremes of that mechanism", in Follow the Water's 480x270 pixel art.

## The story

The village children have written to Mr. Little, the shy giant who lives alone at the Very Far House (the tiny white
cottage on the farthest hill): an invitation to the fair. On the way to the post their kite blew into the big elm at
the front of the lane, out of everyone's reach. Dot, on her first day, has the letter and a pencil. The footbridge
over the brook is broken. By the end Mr. Little comes down the lane, growing with every step, and plucks the kite out
of the elm like a cherry.

## The rule, and how the engine shows it

- `walk_area.depth_scale` on every walking floor, and Dot's sprite sets carry `sizes` (ADVENTURE_SCHEMA → Size and
  perspective): in pixel art she changes size in crisp steps (1, ½, ¼, and 2 in the mouse village), never resampled.
- `walk_area.zones` set `dot_size` to `big` where she stands at the front of the lane and of the doorstep. Two
  interactions are `in_place` with `dot_size = big`: from the front she can pinch something far away ("if it looks
  within reach, it is"), without walking up to it and shrinking.
- Mr. Little's sprite has `sizes` too and `scale_with_depth`: his walk down the lane is a `move_object` run, and he
  grows in steps as he comes.

## Screens

1. **The lane** (`lane`, the hub). One-point perspective: Dot is 96 game pixels tall at the front and about 24 at the
   brook. The mouse door in the hedge (front left), the elm with the kite (front right), the apple tree (middle), the
   broken footbridge over the brook (back), the Very Far House on the horizon.
2. **The mouse village** (`village`). Through the hedge: a whole village of mice in teapots and boots, and Dot is a
   giant (size 2, 192 game pixels). The post office's chimney is blocked by an acorn; Mrs. Quill, the postmistress,
   is coughing in the smoke.
3. **The far side** (`valley`). Across the brook in a walnut-shell boat: the hillside path to the Very Far House, the
   whole valley spread out below and Dot tiny on it. A sheep is asleep across the narrow path.
4. **The doorstep** (`doorstep`). The giant's round blue door; the letterbox is far above her. From the front of the
   path it looks right by her hand.

## The puzzle chain (each step's clue comes before its need)

1. The apple (reach, forced perspective). Up close the apple tree is far too high. Its Look from the front: "From
   back here it looks small enough to pinch." Gran's rule is in the opening card and on the elm. Hand on the apple
   while standing at the front (`dot_size = big`, `in_place`): she squints along her arm and pinches it. → `apple`.
2. The mouse village (be big). The red door in the hedge: Move → the village. Mrs. Quill can't open the post office
   for the smoke. Hand on the chimney: Dot plucks the acorn out like a cork. → `acorn`; Mrs. Quill thanks her with the
   mice's parcel boat, half a walnut shell (`walnut_shell`), and her granny's rule again, in her own words.
3. The boat (be small). Walnut shell + pencil → `walnut_boat` (a pencil for an oar). Up close the brook is a river
   for someone her size, and the walnut boat is just her size there: use it on the brook → the far side.
4. The sheep (be heard). The sheep sleeps across the only path. Talk: her voice is a beetle's here. The acorn's cap
   whistles: Hand on the acorn (or Look) twists the cap off (`acorn` → `acorn_cap`). Use the cap on the sheep: a
   shriek, the sheep leaps up and stands there, glaring. Use the apple on it: it follows the apple off the path.
5. The letterbox (forced perspective, the payoff). Knocking: the door doesn't notice. At the door the letterbox is
   ten Dots high. Arriving, she walks up the giant's path (huge at the front, small at the door) and notices a chalk
   cross on the flagstones with an arrow pointing up at the door: the mice's posting spot. From the cross (the front
   of the path, `dot_size = big`): use the letter on the letterbox, in place: she pinches it, the letter slides into
   the slot. A first try from anywhere else says where the cross is; every later try walks her onto the cross and
   posts it, so nobody can get stuck here (the owner's first play, Dec 17 2026: the letterbox was too hard to find,
   and its hotspot sat under the door's, so a click on it never reached it). The apple works the same way: a first
   try under the tree says it looked like a cherry from the front of the lane; the next walks her there and pinches it.
6. The climax, on screen in the lane: Mr. Little comes down the lane from the brook, small, then bigger, then huge,
   reaches into the elm, plucks the kite down and holds it up. The win card.

Score: 10 points (apple 1, village 1, acorn 1, boat 1, crossing 1, whistle 1, sheep 1, letter 2, kite 1).

## Getting about (every room change is played on screen)

- Into the mouse village: she can't fit the door, so she crawls under the hedge beside it on hands and knees, and
  crawls out on the mice's side, a giant (the `crawl` set from `sprites/raw/dot_poses2.png`). The same back.
- Over the brook: in the lane, where she is a speck at the far end, she rows the walnut boat across (the `row` set),
  then the far bank; back the same way.
- Through the gate: a creak, then she walks up the giant's path from the bottom of the picture, shrinking from twice
  her size to a doll at the door: the size rule, shown, on the way to the puzzle that uses it.
- After the letter: a dip to black and she is back in the lane, ahead of Mr. Little.

## Danger (King's Quest V style: fair, comic, never cruel)

Seven deaths, each a natural consequence of being the wrong size for something, and each warned once first (the first
careless try only warns and sets a `*_warned` flag; the second does it; the card's last sentence says what to do
instead). Undo is one click on the card.

| Where | The warning | The death |
|---|---|---|
| The lane, the brook (Move, no boat) | "Up close it's a river at my size." | Swept Away |
| The lane, the elm (Hand) | "nobody's climbed down it either" | Further Down |
| The village, the washing line (Hand) | a very small bell starts ringing | Pinned (the Home Guard run in from the teapot, the boot and the flowerpot, pins up: `GUARD_RUNS`) |
| The far side, the awake sheep (Hand) | a hoof the size of a tea tray | Trodden On |
| The far side, the awake sheep (the whistle again) | she paws the turf | Butted |
| The far side, off the path (Move on the valley) | "a hundred of me deep" | As Deep as It Looks |
| The doorstep, the geraniums (Hand) | the bee turns round with a buzz | Stung |

## Characters

- **Dot**: cheerful, precise, a little proud of her new cap. Talks to things. First person, short sentences.
- **Mrs. Quill**: a field-mouse postmistress, brisk and kind, says "my duck".
- **Mr. Little**: a shy giant, few words, very polite.
- **The sheep**: unimpressed.

## Art and sound

- Pictures: Gemini 3.1 Flash through `tools/advkit/imagegen.py` (cap $3.00), listed in
  `scripts/prompts/pictures.json`; read on their own 2.865-pixel grid into 480x270 (`scripts/build_rooms.py`,
  `scripts/build_sprites.py`).
- Sound: stand-in music (`tools/chiptune.py`) and effects (`tools/sfx.py`), `scripts/make_audio.py`. No voices yet
  (the owner's call: nothing spent on ElevenLabs); every line is subtitled and the dashboard shows the cost to voice it.
