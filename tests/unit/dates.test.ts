import { expect, test } from 'vitest';
import { daysBetween, isOnOrAfter, longDate, monthYear, releaseDayNoon, vancouverDate } from '../../src/lib/dates';

// British Columbia moved to permanent UTC-7 in 2026 (tz database 2026b), so midnight in Vancouver
// on 2027-01-15 is 07:00 UTC. Machines with older time-zone data still think UTC-8 (08:00 UTC).
// These tests avoid that hour so they hold either way; the next test pins the current rule.
test('vancouverDate uses Vancouver time, not UTC', () => {
  expect(vancouverDate(new Date('2027-01-15T06:30:00Z'))).toBe('2027-01-14');
  expect(vancouverDate(new Date('2027-01-15T08:30:00Z'))).toBe('2027-01-15');
  expect(vancouverDate(new Date('2027-07-15T06:59:00Z'))).toBe('2027-07-14');
});

test('time-zone data knows British Columbia is on permanent UTC-7 (needs tz data 2026b or newer)', () => {
  // If this fails, this machine's Node has stale time-zone data and would switch "Pre-save" an hour late.
  // Update Node (nvm install 24) rather than changing this test.
  expect(vancouverDate(new Date('2027-01-15T07:30:00Z'))).toBe('2027-01-15');
});

test('isOnOrAfter flips at Vancouver midnight', () => {
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T06:30:00Z'))).toBe(false); // already the 15th in London
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T08:30:00Z'))).toBe(true);
});

test('a visitor in London on release eve still sees Pre-save', () => {
  // The browser backup on the home page uses this same rule
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T02:00:00Z'))).toBe(false);
});

test('dates format the same in any machine time zone', () => {
  expect(longDate('2027-01-15')).toBe('Friday, January 15');
  expect(monthYear('2021-05-07')).toBe('May 2021');
  expect(vancouverDate(releaseDayNoon('2027-01-15'))).toBe('2027-01-15');
  expect(daysBetween('2027-01-15', '2027-04-15')).toBe(90);
});
