import { daysBetween, longDate, monthYear, vancouverDate } from './dates';

export type ReleaseType = 'album' | 'EP' | 'single';
export type Track = { title: string; featuring?: string };
export type Credits = { intro: string; names: string[] };
export type LinkName = 'spotify' | 'apple' | 'youtubeMusic' | 'amazon' | 'tidal';
export type Release = {
  slug: string;
  title: string;
  type: ReleaseType;
  /** YYYY-MM-DD, or null for a draft that doesn't show yet. */
  date: string | null;
  /** A file name in src/assets/covers/. */
  cover: string;
  tracks: Track[];
  story?: string;
  blurb?: string;
  /** The button's link: the release's HyperFollow page where there is one, otherwise Spotify. */
  mainLink: string;
  links: Partial<Record<LinkName, string>>;
  /** A YouTube playlist ID, for an album or EP. */
  playlist?: string;
  credits?: Credits;
};
export type HeroText = { label: string; meta: string; stamp: string | null; button: 'Pre-save' | 'Listen' };

const TYPES: ReleaseType[] = ['album', 'EP', 'single'];
const LINK_NAMES: LinkName[] = ['spotify', 'apple', 'youtubeMusic', 'amazon', 'tidal'];
const NUMBER_WORDS = ['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];
/** A release reads as "new" for this many days, counting from its release date (and before it). */
const NEW_FOR_DAYS = 90;

const isString = (v: unknown): v is string => typeof v === 'string';
const isUrl = (v: unknown) => isString(v) && /^https:\/\/\S+$/.test(v);

/** Checks releases.json, so a mistake fails the build with a message naming the release and the field. */
export function validateReleases(data: unknown, coverFiles: string[]): Release[] {
  if (!Array.isArray(data)) throw new Error('releases.json: expected a list of releases');
  const seen = new Set<string>();
  return data.map((raw, i) => {
    const r = raw as Record<string, unknown>;
    const name = isString(r?.slug) && r.slug ? r.slug : `release #${i + 1}`;
    const fail = (field: string, problem: string): never => {
      throw new Error(`releases.json: ${name}: ${field} ${problem}`);
    };
    if (!isString(r.slug) || !/^[a-z0-9-]+$/.test(r.slug)) fail('slug', 'must be lowercase letters, digits and dashes');
    if (seen.has(r.slug as string)) fail('slug', 'is used twice');
    seen.add(r.slug as string);
    if (!isString(r.title) || !r.title.trim()) fail('title', 'is missing');
    if (!TYPES.includes(r.type as ReleaseType)) fail('type', `must be one of ${TYPES.join(', ')}`);
    if (r.date !== null && !(isString(r.date) && /^\d{4}-\d{2}-\d{2}$/.test(r.date))) fail('date', 'must be YYYY-MM-DD, or null for a draft');
    if (!isString(r.cover) || !coverFiles.includes(r.cover)) fail('cover', `must be a file in src/assets/covers/ (got ${String(r.cover)})`);
    if (r.date !== null && (r.cover as string).includes('placeholder')) fail('cover', 'is still the placeholder; a release with a date needs its real cover');
    if (!Array.isArray(r.tracks) || r.tracks.length === 0) fail('tracks', 'must list at least one track');
    (r.tracks as unknown[]).forEach((t, n) => {
      const track = t as Record<string, unknown>;
      if (!isString(track?.title) || !track.title.trim()) fail(`tracks[${n}].title`, 'is missing');
      if (track.featuring !== undefined && !isString(track.featuring)) fail(`tracks[${n}].featuring`, 'must be text');
    });
    if (!isString(r.mainLink)) fail('mainLink', 'is missing');
    if (r.date !== null && !isUrl(r.mainLink)) fail('mainLink', 'must be an https link once the release has a date');
    if (r.mainLink && !isUrl(r.mainLink)) fail('mainLink', 'must be an https link');
    if (typeof r.links !== 'object' || r.links === null || Array.isArray(r.links)) fail('links', 'must be an object');
    for (const [key, value] of Object.entries(r.links as object)) {
      if (!LINK_NAMES.includes(key as LinkName)) fail(`links.${key}`, `is not one of ${LINK_NAMES.join(', ')}`);
      if (!isUrl(value)) fail(`links.${key}`, 'must be an https link');
    }
    for (const field of ['story', 'blurb', 'playlist'] as const) {
      if (r[field] !== undefined && !isString(r[field])) fail(field, 'must be text');
    }
    if (r.credits !== undefined) {
      const c = r.credits as Record<string, unknown>;
      if (!isString(c?.intro) || !Array.isArray(c.names) || !c.names.every(isString)) fail('credits', 'must have an intro and a list of names');
    }
    return r as unknown as Release;
  });
}

/** The releases that show, newest first. Drafts are left out, or given the preview date when previewing. */
export function visibleReleases(releases: Release[], previewDraftDate?: string): Release[] {
  return releases
    .flatMap(r => (r.date ? [r] : previewDraftDate ? [{ ...r, date: previewDraftDate }] : []))
    .sort((a, b) => (b.date as string).localeCompare(a.date as string));
}

export function latestRelease(visible: Release[]): Release {
  if (visible.length === 0) throw new Error('releases.json: no release has a date yet');
  return visible[0];
}

/**
 * The home page's "More music": every album (and EP), and the newest singles, each newest first.
 * The latest release is already at the top of the page, so it's left out of both.
 */
export function moreMusic(visible: Release[], latest: Release, singlesShown = 4): { albums: Release[]; singles: Release[] } {
  const rest = visible.filter(r => r.slug !== latest.slug);
  return {
    albums: rest.filter(r => r.type !== 'single'),
    singles: rest.filter(r => r.type === 'single').slice(0, singlesShown),
  };
}

/** The words around a release: its label, its meta line, the stamp on its cover, and its button. */
export function heroText(release: Release, now: Date): HeroText {
  const date = release.date;
  if (!date) throw new Error(`${release.slug} has no date`);
  const today = vancouverDate(now);
  const out = today >= date;
  const isNew = daysBetween(date, today) < NEW_FOR_DAYS;
  const count = release.tracks.length;
  const what = count > 1
    ? `${NUMBER_WORDS[count - 1] ?? count} ${isNew ? 'new ' : ''}songs`
    : release.type === 'EP' ? 'EP' : release.type[0].toUpperCase() + release.type.slice(1);
  const when = !out ? `Out ${longDate(date)}` : isNew ? 'Out now' : monthYear(date);
  return {
    label: isNew ? `New ${release.type}` : 'Latest release',
    meta: `${what} · ${when}`,
    stamp: !out ? `Coming ${longDate(date)}` : isNew ? 'Out now' : null,
    button: out ? 'Listen' : 'Pre-save',
  };
}

/** The line on the link preview image: "Out Friday, January 15", "Out now", or "September 2023". */
export function ogLine(release: Release, now: Date): string {
  return heroText(release, now).meta.split(' · ').pop() as string;
}

/**
 * A version for the preview image's address, made from its words, so the address changes whenever the
 * image does. Facebook caches images by address and would otherwise keep showing the first one it saw.
 */
export function ogVersion(release: Release, now: Date): string {
  return `${release.slug}-${ogLine(release, now)}`.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

/** A single's one song is its title, so it gets no track list. */
export function trackListFor(release: Release): Track[] {
  return release.type === 'single' ? [] : release.tracks;
}

/** A single's featured artist, "ft. Sandy Beach", shown under its title since it has no track list. */
export function featuringLine(release: Release): string | null {
  const featuring = release.type === 'single' ? release.tracks[0]?.featuring : undefined;
  return featuring ? `ft. ${featuring}` : null;
}

/** "Seasons (ft. Nicole Smith)" */
export function trackLine(track: Track): string {
  return track.featuring ? `${track.title} (ft. ${track.featuring})` : track.title;
}
