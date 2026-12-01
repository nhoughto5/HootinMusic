import { expect, test } from 'vitest';
import { page } from './helpers';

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

test('an upcoming release shows its date and pre-save on the Music page too', () => {
  const muffin = page('launch', 'music').split('id="aptitude"')[0];
  expect(muffin).toContain('Coming Friday, January 15');
  expect(muffin).toContain('>Pre-save<');
});
