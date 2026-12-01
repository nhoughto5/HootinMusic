import { expect, test } from 'vitest';
import { daysBetween, isOnOrAfter, longDate, monthYear, releaseDayNoon, vancouverDate } from '../../src/lib/dates';

test('vancouverDate uses Pacific time, not UTC', () => {
  expect(vancouverDate(new Date('2027-01-15T07:30:00Z'))).toBe('2027-01-14');
  expect(vancouverDate(new Date('2027-01-15T08:30:00Z'))).toBe('2027-01-15');
  expect(vancouverDate(new Date('2027-07-15T06:59:00Z'))).toBe('2027-07-14'); // daylight time
});

test('isOnOrAfter flips at Vancouver midnight', () => {
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T07:59:00Z'))).toBe(false); // already the 15th in London
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T08:00:00Z'))).toBe(true);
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
