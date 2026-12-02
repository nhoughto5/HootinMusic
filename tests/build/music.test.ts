import { expect, test } from 'vitest';
import { page } from './helpers';

test('the build tests read their own release data, so editing the real releases.json never breaks them', () => {
  // "Fixture Single" exists only in tests/fixtures/releases.json
  expect(page('launch', 'music')).toContain('id="fixture-single"');
});

test('releases newest first, with credits', () => {
  const h = page('launch', 'music');
  const order = ['id="muffin-music"', 'id="aptitude"', 'id="exit-conditions"'].map(s => h.indexOf(s));
  expect(order.every((v, i) => v > -1 && (i === 0 || v > order[i - 1]))).toBe(true);
  for (const n of ['Brin Porter', 'Kevin Brown', 'Martha Goddard', 'Ian Crowe']) expect(h).toContain(n);
});

test('Sign Here appears only in the Singles section', () => {
  const h = page('launch', 'music');
  const singles = h.slice(h.indexOf('id="singles"'));
  expect(singles).toContain('Sign Here');
  expect(h.indexOf('Sign Here')).toBeGreaterThan(h.indexOf('id="singles"'));
  expect(h).not.toContain('id="sign-here"');
});

test('an album links to its YouTube playlist instead of showing every video', () => {
  const h = page('launch', 'music');
  const exit = h.slice(h.indexOf('id="exit-conditions"'), h.indexOf('id="the-sinclair-session"'));
  expect(exit).toMatch(/<a href="https:\/\/www\.youtube\.com\/playlist\?list=PLLNoaX2PYOknl5siWo4Vu5K8m9JlX5f4x"[^>]*>YouTube<\/a>/);
  expect(exit).not.toContain('class="video"');
  expect(exit).toContain('Groceries (ft. Ian Crowe)'); // so its songs are listed as text instead
});

test('a single has no track list, but keeps its featured artist', () => {
  const h = page('launch', 'music');
  const aptitude = h.slice(h.indexOf('id="aptitude"'), h.indexOf('id="good-catastrophe"'));
  expect(aptitude).not.toContain('class="tracks"');
  expect(aptitude).toContain('ft. Sandy Beach');
  const exit = h.slice(h.indexOf('id="exit-conditions"'), h.indexOf('id="the-sinclair-session"'));
  expect(exit).toContain('class="tracks"');
});

test('an upcoming release shows its date and pre-save on the Music page too', () => {
  const muffin = page('launch', 'music').split('id="aptitude"')[0];
  expect(muffin).toContain('Coming Friday, January 15');
  expect(muffin).toContain('>Pre-save<');
});
