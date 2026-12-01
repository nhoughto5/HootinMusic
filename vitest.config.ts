import { defineConfig } from 'vitest/config';

// Two projects: fast unit tests, and build tests that first build the site twice
// (the launch state and the release-day state) from fixtures.
export default defineConfig({
  test: {
    projects: [
      { test: { name: 'unit', include: ['tests/unit/**/*.test.ts'] } },
      {
        test: {
          name: 'build',
          include: ['tests/build/**/*.test.ts'],
          globalSetup: ['tests/build/setup.ts'],
          testTimeout: 30_000,
        },
      },
    ],
  },
});
