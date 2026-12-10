// Runs every browser suite one after another (they share the dev server, so never in parallel).
// Usage: node run-all.cjs [--package]   (dev server on :5173, or PLAYTHROUGH_BASE=http://localhost:PORT)
//   --package also packs the adventure (tools/pack-scenario.mjs, to a temp dir) and opens the package in the browser
//   the way a player does (tools/check-package-in-browser.cjs): about 45 s more.
const { spawnSync } = require('child_process');
const path = require('path'), os = require('os'), fs = require('fs');
const suites = ['regression', 'intro', 'alarm', 'rope', 'prisoner', 'features', 'guard', 'patrol', 'walk', 'vents', 'full'];
const results = [];
for (const s of suites) {
  const t0 = Date.now();
  const r = spawnSync('node', [`${s}.cjs`], { cwd: __dirname, encoding: 'utf8', timeout: 20 * 60 * 1000 });
  const out = (r.stdout || '') + (r.stderr || '');
  const passed = r.status === 0;
  results.push(`${passed ? 'PASS' : 'FAIL'}  ${s.padEnd(11)} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  if (!passed) console.log(`--- ${s} ---\n${out.split('\n').filter((l) => /FAIL|ERR|Error/.test(l)).slice(0, 15).join('\n')}`);
}
if (process.argv.includes('--package')) {
  const t0 = Date.now();
  const root = path.resolve(__dirname, '../../../..');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'harvest-pkg-'));
  const zip = path.join(dir, 'the-harvest.zip');
  const pack = spawnSync('node', ['tools/pack-scenario.mjs', 'scenarios/the-harvest', '--views', 'act1', '--out', zip], { cwd: root, encoding: 'utf8' });
  const r = pack.status === 0
    ? spawnSync('node', ['tools/check-package-in-browser.cjs', zip, '--shot', path.join(dir, 'package.png')], { cwd: root, encoding: 'utf8', timeout: 10 * 60 * 1000 })
    : pack;
  const passed = r.status === 0;
  results.push(`${passed ? 'PASS' : 'FAIL'}  ${'package'.padEnd(11)} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  if (!passed) console.log(`--- package ---\n${((r.stdout || '') + (r.stderr || '')).split('\n').filter((l) => /FAIL|rror|Not packed/.test(l)).slice(0, 15).join('\n')}`);
  fs.rmSync(dir, { recursive: true, force: true });
}
console.log('\n' + results.join('\n'));
process.exit(results.some((r) => r.startsWith('FAIL')) ? 1 : 0);
