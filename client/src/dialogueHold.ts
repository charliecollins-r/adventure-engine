/** A conversation's menu waits while its own speaker is still talking.
 *
 * A show_dialogue that opens right after the speaker's line (a sequence beat `after_voice`) comes up while that line's
 * caption is still on screen: the menu box would sit over the caption with the speaker's portrait twice (the menu's and
 * the line's), and choices such as "Thank you, Don Tito." would show before he has said his name. So the menu is held
 * back while a line on screen is the menu's own speaker's (the same portrait picture, or the same name); it shows as
 * soon as that caption goes (full screen: its voice and reading time, captionTime.ts). Presentation only: the dialogue
 * is open in the engine all the while, so co-op and the soft-lock search see nothing new. */
export interface HoldLine { portrait?: { image?: string; name?: string } | null; speaker?: string | null }

export function menuWaits(menuPortrait: { image?: string; name?: string } | null | undefined, lines: HoldLine[]): boolean {
  if (!menuPortrait || (!menuPortrait.image && !menuPortrait.name)) return false;
  const name = menuPortrait.name?.trim().toLowerCase();
  return lines.some((l) => (!!menuPortrait.image && l.portrait?.image === menuPortrait.image)
    || (!!name && (l.portrait?.name?.trim().toLowerCase() === name || l.speaker?.trim().toLowerCase() === name)));
}
