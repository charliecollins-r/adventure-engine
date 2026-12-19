// Tilly and the Attic Door's tour: the shared tool (tools/playthrough/tour.cjs) with this adventure's tour.json.
//   node adventures/tilly-and-the-attic-door/scripts/playthrough/tour.cjs <out-dir> [tour.json]
// Tilly's opening is three voiced lines on timers (about 19 s): each stop lets them finish first (--settle 20000),
// so they don't land on the stop's picture; a stop's own "settle" (0 catches the opening) overrides it.
const path = require('path');
const { main } = require('../../../../tools/playthrough/tour.cjs');
main(['tilly-and-the-attic-door', process.argv[2] || 'tour-out', process.argv[3] || path.join(__dirname, 'tour.json'), '--settle', '20000', ...process.argv.slice(4)])
  .then((r) => { process.exitCode = r.pageErrors || r.stepErrors ? 1 : 0; });
