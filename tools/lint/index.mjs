// The validator's lint checks (warnings only), one module each. Each exports check(adventure, ctx) -> warnings[],
// where ctx = { prefix, file, showcase } (the validator's --views scope, the adventure's path for checks that read
// pictures, and --showcase for the checks only the showcase bar runs). Tests: node --test tools/test/lint.test.mjs
import * as unknownKeys from './unknown-keys.mjs';
import * as exitVerbs from './exit-verbs.mjs';
import * as fairHunt from './fair-hunt.mjs';
import * as reveals from './reveals.mjs';
import * as poseFit from './pose-fit.mjs';
import * as roamingTalk from './roaming-talk.mjs';
import * as itemIconPath from './item-icon-path.mjs';
import * as speakerPortraits from './speaker-portraits.mjs';
import * as spriteLight from './sprite-light.mjs';
import * as wearableAnchor from './wearable-anchor.mjs';
import * as lookRange from './look-range.mjs';
import * as characters from './characters.mjs';
import * as faceSize from './face-size.mjs';
import * as standSpot from './stand-spot.mjs';
import * as wordsPicture from './words-picture.mjs';
import * as vanish from './vanish.mjs';
import * as popIn from './pop-in.mjs';
import * as choiceVoice from './choice-voice.mjs';
import * as delayAfterPose from './delay-after-pose.mjs';
import * as deedBeforePose from './deed-before-pose.mjs';
import * as deedBeforeWords from './deed-before-words.mjs';
import * as cctvCount from './cctv-count.mjs';
import * as readFoley from './read-foley.mjs';
import * as walkSlide from './walk-slide.mjs';
import * as passwords from './passwords.mjs';
import * as shadowed from './shadowed.mjs';
import * as tags from './tags.mjs';
import * as repetition from './repetition.mjs';
import * as locale from './locale.mjs';
import * as reactions from './reactions.mjs';
import * as itemBlurbs from './item-blurbs.mjs';
import * as presence from './presence.mjs';
import * as widgetVerb from './widget-verb.mjs';
import * as dayWords from './day-words.mjs';
import * as saidTwice from './said-twice.mjs';
import * as nearMiss from './near-miss.mjs';
import * as meterEmptyView from './meter-empty-view.mjs';
import * as itemExamineVerb from './item-examine-verb.mjs';
import * as coveredHotspot from './covered-hotspot.mjs';
import * as standOver from './stand-over.mjs';
import * as whenList from './when-list.mjs';
import * as actionKeys from './action-keys.mjs';
import * as meterThreshold from './meter-threshold.mjs';
import * as npcMouth from './npc-mouth.mjs';
import * as traverseFloor from './traverse-floor.mjs';
import * as walkThrough from './walk-through.mjs';
import * as pathSolid from './path-solid.mjs';
import * as particleCount from './particle-count.mjs';
import * as hudWords from './hud-words.mjs';
import * as walkShuffle from './walk-shuffle.mjs';
import * as earlyHint from './early-hint.mjs';
import * as poseOutlastsLine from './pose-outlasts-line.mjs';
import * as toldDeed from './told-deed.mjs';
import * as silentSound from './silent-sound.mjs';
import * as poseShortOfLine from './pose-short-of-line.mjs';
import * as poseBeforeCue from './pose-before-cue.mjs';
import * as pickups from './pickups.mjs';
import * as designOpening from './design-opening.mjs';
import * as endCards from './end-cards.mjs';
import * as deathStaging from './death-staging.mjs';
import * as invisibleSwap from './invisible-swap.mjs';
import * as poseHands from './pose-hands.mjs';
import * as deathZonePath from './death-zone-path.mjs';
import * as secrets from './secrets.mjs';
import * as stageSprites from './stage-sprites.mjs';
import * as moveNear from './move-near.mjs';
import * as deedFacing from './deed-facing.mjs';
import * as strayRow from './stray-row.mjs';
import * as keyBlue from './key-blue.mjs';
import * as poseMouth from './pose-mouth.mjs';
import * as climaxHold from './climax-hold.mjs';
import * as stateLine from './state-line.mjs';
import * as itemPromise from './item-promise.mjs';
import * as poseEnd from './pose-end.mjs';

export const CHECKS = { 'unknown-keys': unknownKeys, 'exit-verbs': exitVerbs, 'fair-hunt': fairHunt, reveals, 'pose-fit': poseFit, 'roaming-talk': roamingTalk, 'item-icon-path': itemIconPath, 'speaker-portraits': speakerPortraits, 'sprite-light': spriteLight, 'look-range': lookRange, characters, 'face-size': faceSize, 'choice-voice': choiceVoice, 'stand-spot': standSpot, 'words-picture': wordsPicture, vanish, 'pop-in': popIn, 'delay-after-pose': delayAfterPose, 'deed-before-pose': deedBeforePose, 'deed-before-words': deedBeforeWords, 'cctv-count': cctvCount, 'read-foley': readFoley, 'walk-slide': walkSlide, passwords, shadowed, tags, repetition, locale, reactions, 'item-blurbs': itemBlurbs, presence, 'widget-verb': widgetVerb, 'day-words': dayWords, 'said-twice': saidTwice, 'near-miss': nearMiss, 'meter-empty-view': meterEmptyView, 'item-examine-verb': itemExamineVerb, 'covered-hotspot': coveredHotspot, 'stand-over': standOver, 'when-list': whenList, 'action-keys': actionKeys, 'meter-threshold': meterThreshold, 'npc-mouth': npcMouth, 'traverse-floor': traverseFloor, 'walk-through': walkThrough, 'path-solid': pathSolid, 'particle-count': particleCount, 'hud-words': hudWords, 'early-hint': earlyHint, 'pose-outlasts-line': poseOutlastsLine, 'pose-short-of-line': poseShortOfLine, 'pose-before-cue': poseBeforeCue, 'told-deed': toldDeed, 'silent-sound': silentSound, pickups, 'wearable-anchor': wearableAnchor, 'design-opening': designOpening, 'end-cards': endCards, 'death-staging': deathStaging, 'invisible-swap': invisibleSwap, 'death-zone-path': deathZonePath, secrets, 'stage-sprites': stageSprites, 'move-near': moveNear, 'pose-hands': poseHands, 'deed-facing': deedFacing, 'stray-row': strayRow, 'key-blue': keyBlue, 'pose-mouth': poseMouth, 'climax-hold': climaxHold, 'walk-shuffle': walkShuffle, 'state-line': stateLine, 'item-promise': itemPromise, 'pose-end': poseEnd };

export function lint(s, ctx = {}) {
  const out = [];
  for (const [name, m] of Object.entries(CHECKS)) {
    try { out.push(...m.check(s, ctx)); }
    catch (err) { out.push(`lint ${name} could not run (${err.message}); report it with the adventure`); }
  }
  return out;
}
