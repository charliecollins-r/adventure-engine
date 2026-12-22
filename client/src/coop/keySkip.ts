/**
 * Esc, Space or Enter skips the line being said. Alone, the player's own game skips it at once. In co-op the key is a
 * `skip` request to the host, as a click on the floor or the subtitle already is: the host orders it, and every screen
 * skips the line (and ends a pose held for it, `play_pose.ends_with_line`) together. A skip run on one screen alone
 * cleared that screen's words while the others went on, and the host's own key skipped for everyone even when another
 * player was driving. Returns whether the key was taken (something was being said).
 */
export function keySkip(talking: boolean, coopSkip: (() => void) | null, localSkip: () => boolean): boolean {
  if (!coopSkip) return localSkip();
  if (!talking) return false;
  coopSkip();
  return true;
}
