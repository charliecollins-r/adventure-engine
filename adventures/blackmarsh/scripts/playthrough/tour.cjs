// Blackmarsh's tour: the shared tool (tools/playthrough/tour.cjs) with this adventure's tour.json.
//   node adventures/blackmarsh/scripts/playthrough/tour.cjs <out-dir> [tour.json]
const path = require('path');
const { main } = require('../../../../tools/playthrough/tour.cjs');
main(['blackmarsh', process.argv[2] || 'tour-out', process.argv[3] || path.join(__dirname, 'tour.json'), ...process.argv.slice(4)])
  .then((r) => { process.exitCode = r.pageErrors || r.stepErrors ? 1 : 0; });
