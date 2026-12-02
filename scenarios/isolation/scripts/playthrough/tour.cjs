// Isolation's tour: the shared tool (tools/playthrough/tour.cjs) with this scenario's tour.json.
//   node scenarios/isolation/scripts/playthrough/tour.cjs <out-dir> [tour.json]
const path = require('path');
const { main } = require('../../../../tools/playthrough/tour.cjs');
main(['isolation', process.argv[2] || 'tour-out', process.argv[3] || path.join(__dirname, 'tour.json'), ...process.argv.slice(4)])
  .then((r) => { process.exitCode = r.pageErrors || r.stepErrors ? 1 : 0; });
