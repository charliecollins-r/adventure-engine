// An item whose `icon` is a file path. `icon` is a key into the engine's built-in icons (vial, card, chip, …); a
// picture goes in `icon_file`, which the validator checks exists. A path in `icon` is never loaded and never checked
// (The Harvest's choir_access_chip pointed at a file that did not exist, and the validator said nothing).
const PATHLIKE = /[\\/]|\.(png|webp|jpe?g|gif|svg)$/i;

export function check(s) {
  const bad = (s.items || []).filter((it) => typeof it.icon === 'string' && PATHLIKE.test(it.icon));
  return bad.map((it) => `item ${it.id}: "icon" holds a file path ("${it.icon}"), which is never loaded or checked; put the picture in "icon_file" and keep "icon" for a built-in key (e.g. "chip")`);
}
