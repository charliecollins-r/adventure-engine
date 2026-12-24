/**
 * Is a staged moment on screen: a pose playing (a deed, a death's catch: play_pose), a locked moment (a sequence that
 * says a `lock_input` line, a climax, an ending) or a death card? The HUD's small helpers stand back for it: the
 * hover name and exit hint beside the cursor, and the first-item tip (the independent panel's Blackmarsh round 25:
 * the tip sat over the Lights Out death, a hover name over a pose). A scripted walk counts too (`scriptedWalk`: a
 * `traverse` under way, the player's locked walk, such as the walk up to a deed's pose: round 26 found a hover name
 * riding beside the cursor while Gus was walked to the ball). Presentation only.
 */
export interface StagedEngine {
  isPosing(): boolean;
  isLockedMoment(): boolean;
  isGameOver(): boolean;
}

export function stagedMoment(e: StagedEngine, scriptedWalk = false): boolean {
  return scriptedWalk || e.isPosing() || e.isLockedMoment() || e.isGameOver();
}
