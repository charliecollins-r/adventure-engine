# Adventure Engine desktop app

Milestone 1 of [the Steam plan](../docs/STEAM.md): the browser game as an Electron window, with no change to the game.

`main.cjs` loads the client build (`client/dist`) from a privileged `app://game` origin and answers
`/scenarios/...` itself:

| Request | Served from |
| --- | --- |
| `app://game/<file>` | `client/dist/<file>` |
| `app://game/scenarios/manifest.json` | made on the spot: the showcases' `scenarios/manifest.json`, then every local adventure folder |
| `app://game/scenarios/<id>/<path>` | the showcase `scenarios/<id>/`, else the local adventure folder `<id>/` |

A local adventure is a folder holding a `scenario.json` (a package zip, unzipped). They live in `ADVENTURE_DIR`, else
the app's user-data folder under `adventures/`. Paths that climb out of a folder are refused. Steam (Workshop folders,
lobbies, co-op) comes in later milestones.

```bash
cd client && npm run build
```

```bash
cd desktop && npm install && npm start
```

```bash
cd desktop && xvfb-run -a npm run smoke
```

The smoke test launches the real app and checks the menu, a showcase (Tilly) and a local adventure folder, with no
failed requests and localStorage kept across a restart. Environment: `ADVENTURE_DIR`, `ADVENTURE_QUERY` (e.g.
`play=tilly-and-the-attic-door`), `ADVENTURE_CLIENT_DIST`, `ADVENTURE_SHOWCASES`.
