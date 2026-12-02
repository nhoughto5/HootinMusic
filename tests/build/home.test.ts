import { expect, test } from 'vitest';
import { page } from './helpers';

test('launch state', () => {
  const h = page('launch', '');
  for (const s of [
    'Muffin Music', 'New EP', 'Four new songs · Out Friday, January 15', 'Coming Friday, January 15', '>Pre-save<',
    'She showed up six weeks early, and the songs waited.', 'Seasons (ft. Nicole Smith)',
    'Spotify, Apple Music, YouTube Music, Amazon Music and more', 'data-release-date="2027-01-15"', 'data-out-button="Listen"',
  ]) expect(h).toContain(s);
});

test('release-day state', () => {
  const h = page('release', '');
  expect(h).toContain('Four new songs · Out now');
  expect(h).toContain('>Listen<');
  expect(h).not.toContain('>Pre-save<');
});

test('a release that is already out carries nothing for the browser to switch', () => {
  // Otherwise an old latest release would be relabelled "Out now" by the browser backup
  // (the inlined script's own selector mentions the attribute, so look for it on an element)
  expect(page('release', '')).not.toMatch(/<section[^>]*\sdata-release-date=/);
  expect(page('launch', '')).toMatch(/<section[^>]*\sdata-release-date="2027-01-15"/);
});

test('more music, videos and press', () => {
  const h = page('launch', '');
  expect(h).toContain('href="/music#aptitude"');
  expect((h.match(/class="video"/g) ?? []).length).toBe(2);
  // Evolution 1079, Volatile Weekly and The Musical Hype no longer lead to anything
  expect((h.match(/class="press-link"/g) ?? []).length).toBe(4);
  expect(h).not.toMatch(/Evolution 1079|Volatile Weekly|Musical Hype/);
});

test('more music keeps albums and singles apart', () => {
  const h = page('launch', '');
  const albums = h.slice(h.indexOf('>Albums<'), h.indexOf('>Singles<'));
  const singles = h.slice(h.indexOf('>Singles<'), h.indexOf('All the music'));
  expect(albums).toContain('href="/music#exit-conditions"');
  expect(albums).toContain('href="/music#the-sinclair-session"');
  expect(albums).not.toContain('href="/music#aptitude"');
  expect(singles).toContain('href="/music#aptitude"');
  expect(singles).not.toContain('href="/music#exit-conditions"');
  expect(albums).toContain('2021'); // each cover's caption has its year
});
