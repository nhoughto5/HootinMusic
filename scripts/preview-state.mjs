// A live preview of the site as it will look around Muffin Music's release on 2027-02-19, before the date goes
// into releases.json on kickoff day.
//   npm run preview:launch    five days before release: "Coming", "Pre-save"
//   npm run preview:release   release day: "Out now", "Listen"
// Extra arguments go to `astro dev`, e.g. `npm run preview:launch -- --host` to open it on a phone.
import { spawn } from 'node:child_process';

const STATES = { launch: '2027-02-14T20:00:00Z', release: '2027-02-19T09:00:00Z' };
const state = process.argv[2];
if (!STATES[state]) {
  console.error('Usage: node scripts/preview-state.mjs launch|release');
  process.exit(1);
}

const child = spawn(process.execPath, ['node_modules/astro/bin/astro.mjs', 'dev', ...process.argv.slice(3)], {
  stdio: 'inherit',
  env: { ...process.env, PREVIEW_DRAFTS: '2027-02-19', SITE_NOW: STATES[state] },
});
child.on('exit', code => process.exit(code ?? 0));
