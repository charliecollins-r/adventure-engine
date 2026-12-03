# Archive

Early work kept for reference. **Nothing here is maintained.**

## `scenarios/`: the first scenario designs

Fourteen scenario designs written in the project's first weeks, before the engine grew walking, voices, cutscenes, patrols, meters, the journal, packages and the rest. None of them is in `scenarios/manifest.json`, so the game's menus never show them. They were moved here in December 2026 so `scenarios/` holds only the adventures that are played and kept up to date: The Harvest, Tilly and the Attic Door and Isolation.

| Folder | Title | Setting | Views | What's there |
|---|---|---|---|---|
| `the-wizards-apprentice/` | The Wizard's Apprentice | Kids, cozy magic | 8 | scenario.json, design.md |
| `the-lighthouse-keeper/` | The Lighthouse Keeper | Maritime suspense | 3 | scenario.json, design.md |
| `the-last-signal/` | The Last Signal | Space-station survival | 3 | scenario.json, design.md |
| `pressure-point/` | Pressure Point | Deep-sea research station | 4 | scenario.json, design.md |
| `the-seance-room/` | The Séance Room | Victorian occult | 3 | scenario.json, design.md |
| `the-memory-dealer/` | The Memory Dealer | Cyberpunk noir | 3 | scenario.json, design.md |
| `the-abandoned-ward/` | The Abandoned Ward | Psychiatric horror | 5 | scenario.json, design.md |
| `the-defectors-gambit/` | The Defector's Gambit | Cold War Berlin | 4 | scenario.json, design.md |
| `the-taxidermist/` | The Taxidermist | Appalachian horror | 4 | scenario.json, design.md |
| `the-butchers-debt/` | The Butcher's Debt | 1970s Chicago crime | 4 | scenario.json, design.md |
| `the-dollmakers-workshop/` | The Dollmaker's Workshop | Horror | 5 | scenario.json, design.md |
| `the-pharaohs-architect/` | The Pharaoh's Architect | Egyptian tomb | 24 | scenario.json, design.md |
| `blackwood-manor/` | Blackwood Manor | Gothic mystery | none | design.md only |
| `the-clockmakers-secret/` | The Clockmaker's Secret | Steampunk workshop | none | design.md and one background painting |

### What to expect

- **They may not validate.** None of them has art, so `tools/validate-scenario.mjs` reports missing background files for every one (3 to 24 errors each). Some also use fields from older versions of the schema.
- **They were never proven winnable** with `tools/softlock-search.mjs`, and they predate the house style (first-person lines, `setting.fallbacks`, room sound, a landed ending).
- Many of them describe a "killer" antagonist; the killer AI was never built (`killer_is` is always false).
- Their design docs use the old image-prompt formula and the old "goblin-sized hero" premise.

### Bringing one back

1. Move it back: `git mv archive/scenarios/<id> scenarios/<id>`.
2. Add `<id>` to `scenarios/manifest.json` so the Community page lists it.
3. Run `node tools/validate-scenario.mjs scenarios/<id>/scenario.json` and fix what it reports. Until there is art, remove each view's `background_file`: a view without one draws its objects as labelled boxes, so the game is playable at once.
4. Prove it can be finished: `node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win`.
5. Bring it up to today's standard with the agent guide (`.claude/skills/scenario-builder/SKILL.md`): Ground Rules, The Showcase Recipe, the review panel. [ADVENTURE_BUILDER.md](../ADVENTURE_BUILDER.md) and [docs/SCENARIO_SCHEMA.md](../docs/SCENARIO_SCHEMA.md) describe everything the engine can do now.

For a fresh start, `node tools/new-scenario.mjs <id>` scaffolds a one-room adventure that already validates and can be won; an old design.md can then serve as the story.
