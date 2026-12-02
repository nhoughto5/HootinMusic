import { expect, test } from 'vitest';
import { page } from './helpers';

test('empty or missing playlists hide their section', () => {
  const h = page('launch', 'videos');
  expect(h).toMatch(/<h2[^>]*>Loops<\/h2>/);
  expect(h).toMatch(/<h2[^>]*>Mister Creant<\/h2>/);
  expect(h).not.toMatch(/<h2[^>]*>Muffin Music<\/h2>/);
});

test('titles are escaped once', () => {
  const h = page('launch', 'videos');
  expect(h).toContain('Rock &amp; Roll &lt;Live&gt;');
  expect(h).not.toContain('&amp;amp;');
});

test('players load only after a tap', () => {
  const h = page('launch', 'videos');
  expect(h).toMatch(/href="https:\/\/www\.youtube\.com\/watch\?v=/);
  expect(h).not.toContain('<iframe');
});

test('streams and jams pages keep their addresses', () => {
  expect(page('launch', 'streams')).toMatch(/watch\?v=/);
  expect(page('launch', '30MinuteJams')).toContain('30 Minute Jams is a series where I give myself 30 minutes to write and record a quick track');
});
