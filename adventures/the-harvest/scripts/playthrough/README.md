# Act 1 playthrough harness

Plays The Harvest's first floor in a real browser (Playwright) against the dev server, in the order a human would:
every room, every LOOK, the side content and the close-ups, to the maze's Junction. The maze and the ending are
`route.json`, played in the browser by `tools/playthrough/play.cjs` and replayed in CI by `tools/playthrough/route-check.mjs`. It writes
every in-game response to `full_log.json` and screenshots to `shots/`.

```bash
cd client && npm run dev                      # in another terminal (http://localhost:5173)
cd adventures/the-harvest/scripts/playthrough
node full.cjs                                 # main playthrough -> shots/01_*.png ... and full_log.json
node extras.cjs                               # the intro and a shot of the maze's main rooms
node walk.cjs                                 # click-to-walk in every walking view
node prisoner.cjs                             # the caged prisoner's story
node noise.cjs                                # brute-force guard, noise thresholds, hiding, caught
node features.cjs                             # toys, score, the override set piece
```

`lib.cjs` drives the UI: right-click cycles verbs, `A(g, verb, objectId)` clicks the rendered hotspot via its
`data-object-id`, `U(g, itemName, objectId)` uses an inventory item on an object, `combine` crafts. Rooms are
entered through their doors (not the dev panel), so on-enter effects such as the cat's second-visit
appearance fire as they do for a player. A `null` response for a MOVE means the move worked silently.

`shots/` and `full_log.json` are outputs; they are git-ignored.
