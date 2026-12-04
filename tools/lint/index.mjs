// The validator's lint checks (warnings only), one module each. Each exports check(scenario, ctx) -> warnings[],
// where ctx = { prefix } (the validator's --views scope). Tests: node --test tools/test/lint.test.mjs
import * as unknownKeys from './unknown-keys.mjs';
import * as exitVerbs from './exit-verbs.mjs';
import * as fairHunt from './fair-hunt.mjs';
import * as reveals from './reveals.mjs';
import * as poseFit from './pose-fit.mjs';
import * as roamingTalk from './roaming-talk.mjs';
import * as itemIconPath from './item-icon-path.mjs';
import * as speakerPortraits from './speaker-portraits.mjs';

export const CHECKS = { 'unknown-keys': unknownKeys, 'exit-verbs': exitVerbs, 'fair-hunt': fairHunt, reveals, 'pose-fit': poseFit, 'roaming-talk': roamingTalk, 'item-icon-path': itemIconPath, 'speaker-portraits': speakerPortraits };

export function lint(s, ctx = {}) {
  const out = [];
  for (const [name, m] of Object.entries(CHECKS)) {
    try { out.push(...m.check(s, ctx)); }
    catch (err) { out.push(`lint ${name} could not run (${err.message}); report it with the scenario`); }
  }
  return out;
}
