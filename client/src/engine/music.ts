/** Which music track should be playing now (pure; ScenarioPlayer fades between tracks). */
import type { ScenarioEngine } from './ScenarioEngine';

/** `setting.music_variants` first (the first whose `when` holds). Then the view's own `music` wins (null = silence). Otherwise `setting.music`, but only while `setting.music_when` holds
 *  (absent = always): the track fades in when the conditions first hold and fades out when they stop. */
export function currentMusic(engine: ScenarioEngine): string | null {
  // setting.music_variants: the game's state over the room (the first whose conditions hold)
  for (const mv of engine.getScenario().setting.music_variants ?? []) {
    if (engine.conditionsHold(mv.when)) return mv.music;
  }
  const v = engine.getCurrentView();
  if (v.music !== undefined) return v.music;
  const st = engine.getScenario().setting;
  if (!st.music) return null;
  if (st.music_when?.length && !engine.conditionsHold(st.music_when)) return null;
  return st.music;
}
