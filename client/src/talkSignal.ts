/**
 * How open the player character's mouth is while his voice plays: null when he isn't speaking, else 0 (closed)
 * to 1 (wide open). ScenarioPlayer sets it from the voice's loudness; CharacterSprite reads it to show his sprite
 * set's `talk` frames. A tiny store, so the mouth can move every animation frame without re-rendering the game.
 */
type Listener = () => void;
let mouth: number | null = null;
const listeners = new Set<Listener>();

export const talkSignal = {
  get: (): number | null => mouth,
  set(value: number | null) {
    if (value === mouth) return;
    mouth = value;
    listeners.forEach((l) => l());
  },
  subscribe(l: Listener) {
    listeners.add(l);
    return () => { listeners.delete(l); };
  },
};
