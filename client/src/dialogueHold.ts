/** A conversation's menu waits while a line is still being said.
 *
 * A show_dialogue that opens right after a line (a sequence beat `after_voice`, or a beat a short gap after another
 * speaker's line) comes up while that line's caption is still on screen: the menu box would sit over the caption, two
 * portraits could share the screen (the menu's and the line's), and choices such as "Thank you, Don Tito." would show
 * before he has said his name. So the menu is held back while any line is on screen, whoever says it (the menu's own
 * speaker, another person, the narrator or the hero); it shows as soon as that caption goes (full screen: its voice and
 * reading time, captionTime.ts). Presentation only: the dialogue is open in the engine all the while, so co-op and the
 * soft-lock search see nothing new. Round 29 of the Blackmarsh panel caught the old rule (only the menu's own speaker
 * held it): Tank's question came up over Dunleavy's tip with both portraits on screen. */
export interface HoldLine { portrait?: { image?: string; name?: string } | null; speaker?: string | null; text?: string }

export function menuWaits(lines: HoldLine[]): boolean {
  return lines.some((l) => l.text === undefined || l.text.trim() !== '');
}
