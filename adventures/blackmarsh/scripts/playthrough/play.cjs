// Blackmarsh's playthrough: the shared tool (tools/playthrough/play.cjs) with this adventure's route.json.
//   node adventures/blackmarsh/scripts/playthrough/play.cjs <out-dir> [route.json]
const path = require('path');
const { main } = require('../../../../tools/playthrough/play.cjs');
main(['blackmarsh', process.argv[2] || 'playthrough-out', process.argv[3] || path.join(__dirname, 'route.json'), ...process.argv.slice(4)])
  .then((r) => { process.exitCode = r.failures || !r.won ? 1 : 0; });
