import { readFileSync } from 'node:fs';
import { expect, test } from 'vitest';

const yml = readFileSync('.github/workflows/site.yml', 'utf8').replace(/\r/g, '');
const top = yml.slice(0, yml.indexOf('\njobs:'));
const build = yml.slice(yml.indexOf('\n  build:'), yml.indexOf('\n  deploy:'));
const deploy = yml.slice(yml.indexOf('\n  deploy:'));

test('runs queue one after another, so an hourly run can never redeploy older content over a newer push', () => {
  // Workflow-level, not just on the deploy job: a whole run (build and deploy) waits for the one before it
  expect(top).toMatch(/^concurrency:\n {2}group: site-\$\{\{ github\.ref \}\}\n {2}cancel-in-progress: false$/m);
});

test('only the deploy job can publish to Pages; builds on any branch cannot', () => {
  for (const part of [top, build]) expect(part).not.toMatch(/pages: write|id-token: write/);
  expect(deploy).toMatch(/pages: write/);
  expect(deploy).toMatch(/id-token: write/);
});
