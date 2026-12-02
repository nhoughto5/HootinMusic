import { existsSync, readFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { page } from './helpers';

test('og.png is a 1200x630 PNG', () => {
  const b = readFileSync('dist-test/launch/og.png');
  expect(b.subarray(1, 4).toString()).toBe('PNG');
  expect(b.readUInt32BE(16)).toBe(1200);
  expect(b.readUInt32BE(20)).toBe(630);
});

test('the preview image changes on release day', () => {
  // Before: "Out Friday, January 15". From release day: "Out now".
  expect(readFileSync('dist-test/launch/og.png').equals(readFileSync('dist-test/release/og.png'))).toBe(false);
});

test('the preview image address changes with it, because Facebook caches images by address', () => {
  const image = (state: 'launch' | 'release', name: string) =>
    new RegExp(`<meta (?:property|name)="${name}" content="([^"]+)"`).exec(page(state, ''))?.[1];
  expect(image('launch', 'og:image')).toBe('https://www.hootinmusic.com/og.png?v=muffin-music-out-friday-january-15');
  expect(image('release', 'og:image')).toBe('https://www.hootinmusic.com/og.png?v=muffin-music-out-now');
  expect(image('release', 'twitter:image')).toBe(image('release', 'og:image'));
});

test('sitemap, robots, favicon', () => {
  expect(existsSync('dist-test/launch/sitemap-index.xml')).toBe(true);
  expect(readFileSync('dist-test/launch/robots.txt', 'utf8')).toContain('sitemap-index.xml');
  expect(page('launch', '')).toContain('rel="icon"');
  expect(existsSync('dist-test/launch/favicon.png')).toBe(true);
});
