// Every release-date decision is made in the artist's time zone, so a visitor in London
// on release eve still sees "Pre-save" until it's midnight in Vancouver.
const ZONE = 'America/Vancouver';
const DAY_MS = 86_400_000;

const vancouverParts = new Intl.DateTimeFormat('en-US', {
  timeZone: ZONE, year: 'numeric', month: '2-digit', day: '2-digit',
});
const longFormat = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', weekday: 'long', month: 'long', day: 'numeric' });
const monthYearFormat = new Intl.DateTimeFormat('en-US', { timeZone: 'UTC', month: 'long', year: 'numeric' });

/** A YYYY-MM-DD date as midnight UTC, so formatting never depends on the machine's time zone. */
function utc(date: string): Date {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
  if (!match) throw new Error(`Not a YYYY-MM-DD date: ${date}`);
  const [, y, m, d] = match;
  return new Date(Date.UTC(Number(y), Number(m) - 1, Number(d)));
}

/** Today's date in Vancouver, as YYYY-MM-DD. */
export function vancouverDate(now: Date): string {
  const part = (type: string) => vancouverParts.formatToParts(now).find(p => p.type === type)!.value;
  return `${part('year')}-${part('month')}-${part('day')}`;
}

/** Whether it is the given date, or later, in Vancouver. */
export function isOnOrAfter(date: string, now: Date): boolean {
  return vancouverDate(now) >= date;
}

/** "Friday, January 15" */
export function longDate(date: string): string {
  return longFormat.format(utc(date));
}

/** "May 2021" */
export function monthYear(date: string): string {
  return monthYearFormat.format(utc(date));
}

/** Whole days from one date to another. */
export function daysBetween(from: string, to: string): number {
  return Math.round((utc(to).getTime() - utc(from).getTime()) / DAY_MS);
}

/** A moment that is on the given date in Vancouver, whatever its offset (20:00 UTC is early afternoon there). */
export function releaseDayNoon(date: string): Date {
  return new Date(utc(date).getTime() + 20 * 3_600_000);
}
