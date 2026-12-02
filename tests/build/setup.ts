import { spawnSync } from 'node:child_process';
import { rmSync } from 'node:fs';

// Two builds from the test fixtures, with Muffin Music previewed as out on 2027-01-15:
// "launch" is five days before release, "release" is the small hours of release day in Vancouver
// (2 a.m. on BC's permanent UTC-7; 1 a.m. on machines with older time-zone data).
export const STATES = {
  launch: '2027-01-10T20:00:00Z',
  release: '2027-01-15T09:00:00Z',
} as const;

export default function setup() {
  rmSync('dist-test', { recursive: true, force: true });
  for (const [state, now] of Object.entries(STATES)) {
    const result = spawnSync(process.execPath, ['node_modules/astro/bin/astro.mjs', 'build'], {
      encoding: 'utf8',
      env: {
        ...process.env,
        ASTRO_OUT_DIR: `dist-test/${state}`,
        SITE_NOW: now,
        PREVIEW_DRAFTS: '2027-01-15',
        RELEASES_FILE: 'tests/fixtures/releases.json',
        YOUTUBE_FIXTURES: 'tests/fixtures/youtube',
        YOUTUBE_API_KEY: '',
      },
    });
    if (result.status !== 0) {
      throw new Error(`The ${state} build failed:\n${result.stdout}\n${result.stderr}`);
    }
  }
}
