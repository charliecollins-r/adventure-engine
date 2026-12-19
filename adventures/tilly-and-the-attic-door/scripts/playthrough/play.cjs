// Tilly and the Attic Door's playthrough: the shared tool (tools/playthrough/play.cjs) with this adventure's route.json.
//   node adventures/tilly-and-the-attic-door/scripts/playthrough/play.cjs <out-dir> [route.json]
// The route waits through the spoken opening itself ("wait" steps), so the default settle is enough.
const path = require('path');
const { main } = require('../../../../tools/playthrough/play.cjs');
main(['tilly-and-the-attic-door', process.argv[2] || 'playthrough-out', process.argv[3] || path.join(__dirname, 'route.json'), ...process.argv.slice(4)])
  .then((r) => { process.exitCode = r.failures || !r.won ? 1 : 0; });
