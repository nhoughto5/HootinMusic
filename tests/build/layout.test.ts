import { describe, expect, test } from 'vitest';
import { exists, page } from './helpers';

const PAGES = ['', 'music', 'videos', 'streams', '30MinuteJams'];

describe('nav and footer on every page', () => {
  for (const p of PAGES) {
    test.skipIf(!exists('launch', p))(`/${p}`, () => {
      const h = page('launch', p);
      for (const href of ['/music', '/videos', '/streams', '/30MinuteJams']) expect(h).toContain(`href="${href}`);
      for (const s of ['instagram.com/hootinmusic', 'facebook.com/profile.php?id=61597317000107', 'tiktok.com/@nhoughton', 'youtube.com/@hootinmusic']) expect(h).toContain(s);
      expect(h).not.toMatch(/twitter\.com|fonts\.googleapis|Lorizzle|gatsby/i);
    });
  }
});

test('link preview tags', () => {
  const h = page('launch', '');
  expect(h).toContain('<meta property="og:image" content="https://www.hootinmusic.com/og.png?v=');
  expect(h).toContain('name="twitter:card" content="summary_large_image"');
});

test.skipIf(!exists('launch', 'music'))('page titles', () => {
  expect(page('launch', 'music')).toContain('<title>Music | Hootin</title>');
});

test('404 page exists', () => expect(page('launch', '404')).toContain('href="/"'));
