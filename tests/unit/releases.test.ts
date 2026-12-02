import { readdirSync, readFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { featuringLine, heroText, moreMusic, ogLine, ogVersion, trackLine, trackListFor, validateReleases, visibleReleases, type Release } from '../../src/lib/releases';

// The real releases.json changes by hand (on kickoff day, and with every future release), so this
// checks only what must always hold, never what it happens to say today
test('the real releases.json is valid, and every release that is out has its own HyperFollow page', () => {
  const data = JSON.parse(readFileSync('src/data/releases.json', 'utf8'));
  const releases = validateReleases(data, readdirSync('src/assets/covers'));
  expect(visibleReleases(releases).length).toBeGreaterThan(0);
  for (const r of visibleReleases(releases)) expect(r.mainLink).toMatch(/^https:\/\/distrokid\.com\/hyperfollow\/hootin\/[a-z0-9-]+$/);
});

test('the build tests\' copy of the release data is valid and keeps Muffin Music as a draft', () => {
  const data = JSON.parse(readFileSync('tests/fixtures/releases.json', 'utf8'));
  const releases = validateReleases(data, readdirSync('src/assets/covers'));
  const muffin = releases.find(r => r.slug === 'muffin-music');
  expect(muffin?.date).toBeNull();
  expect(muffin?.tracks.map(trackLine)).toEqual(['Faster Than Slow', 'Old Glitch', 'Stay Deranged', 'Seasons (ft. Nicole Smith)']);
});

const COVERS = ['muffin-music.jpg', 'muffin-music-placeholder.jpg', 'aptitude.jpg', 'exit-conditions.jpg', 'the-sinclair-session.jpg'];

const MUFFIN: Release = {
  slug: 'muffin-music', title: 'Muffin Music', type: 'EP', date: '2027-01-15', cover: 'muffin-music.jpg',
  tracks: [{ title: 'Faster Than Slow' }, { title: 'Old Glitch' }, { title: 'Stay Deranged' }, { title: 'Seasons', featuring: 'Nicole Smith' }],
  mainLink: 'https://distrokid.com/hyperfollow/hootin/muffin-music', links: {},
};
const APTITUDE: Release = {
  slug: 'aptitude', title: 'Aptitude', type: 'single', date: '2023-09-01', cover: 'aptitude.jpg',
  tracks: [{ title: 'Aptitude', featuring: 'Sandy Beach' }], mainLink: 'https://open.spotify.com/artist/x', links: {},
};
const EXIT: Release = {
  slug: 'exit-conditions', title: 'Exit Conditions', type: 'album', date: '2021-05-07', cover: 'exit-conditions.jpg',
  tracks: [{ title: 'Wisdom', featuring: 'Martha Goddard' }, { title: 'Gentle Break' }], mainLink: 'https://open.spotify.com/artist/x', links: {},
};
const SINCLAIR: Release = {
  slug: 'the-sinclair-session', title: 'The Sinclair Session', type: 'album', date: '2019-06-01', cover: 'the-sinclair-session.jpg',
  tracks: [{ title: 'Clockwise' }, { title: 'Myself Over' }], mainLink: 'https://tidal.com/album/162054979', links: {},
};

test('validation names the release and field', () => {
  expect(() => validateReleases([{ ...MUFFIN, mainLink: '' }], COVERS)).toThrow(/muffin-music.*mainLink/);
  expect(() => validateReleases([{ ...MUFFIN, date: '2027-1-15' }], COVERS)).toThrow(/muffin-music.*date/);
  expect(() => validateReleases([{ ...MUFFIN, type: 'mixtape' }], COVERS)).toThrow(/type/);
  expect(() => validateReleases([{ ...MUFFIN, cover: 'missing.jpg' }], COVERS)).toThrow(/cover/);
});

test('a dated release cannot use a placeholder cover, a draft can', () => {
  expect(() => validateReleases([{ ...MUFFIN, cover: 'muffin-music-placeholder.jpg' }], COVERS)).toThrow(/placeholder/);
  expect(validateReleases([{ ...MUFFIN, date: null, mainLink: '', cover: 'muffin-music-placeholder.jpg' }], COVERS)).toHaveLength(1);
});

test('drafts are hidden unless previewed, newest first', () => {
  const all = [APTITUDE, { ...MUFFIN, date: null }, EXIT];
  expect(visibleReleases(all).map(r => r.slug)).toEqual(['aptitude', 'exit-conditions']);
  expect(visibleReleases(all, '2027-01-15').map(r => r.slug)).toEqual(['muffin-music', 'aptitude', 'exit-conditions']);
});

test('heroText before, on, and long after release day', () => {
  expect(heroText(MUFFIN, new Date('2027-01-10T20:00:00Z'))).toEqual({ label: 'New EP', meta: 'Four new songs · Out Friday, January 15', stamp: 'Coming Friday, January 15', button: 'Pre-save' });
  expect(heroText(MUFFIN, new Date('2027-01-15T09:00:00Z'))).toEqual({ label: 'New EP', meta: 'Four new songs · Out now', stamp: 'Out now', button: 'Listen' });
  expect(heroText(MUFFIN, new Date('2027-04-20T20:00:00Z'))).toEqual({ label: 'Latest release', meta: 'Four songs · January 2027', stamp: null, button: 'Listen' });
  expect(heroText({ ...APTITUDE, date: '2023-09-01' }, new Date('2026-12-01T20:00:00Z'))).toEqual({ label: 'Latest release', meta: 'Single · September 2023', stamp: null, button: 'Listen' });
});

const single = (slug: string, date: string): Release => ({ ...APTITUDE, slug, title: slug, date });
const SINGLES = [single('good-catastrophe', '2023-03-24'), single('small', '2022-12-09'), single('the-new-queen', '2022-05-06'), single('wake-up-call', '2022-01-14')];
const slugs = (g: { albums: Release[]; singles: Release[] }) => ({ albums: g.albums.map(r => r.slug), singles: g.singles.map(r => r.slug) });

test('moreMusic shows every album and the four newest singles, never the latest release', () => {
  const visible = visibleReleases([MUFFIN, APTITUDE, EXIT, SINCLAIR, ...SINGLES]);
  expect(slugs(moreMusic(visible, visible[0]))).toEqual({
    albums: ['exit-conditions', 'the-sinclair-session'],
    singles: ['aptitude', 'good-catastrophe', 'small', 'the-new-queen'],
  });
  // Before kickoff the latest release is a single, and it isn't repeated below
  const beforeKickoff = visibleReleases([{ ...MUFFIN, date: null }, APTITUDE, EXIT, SINCLAIR, ...SINGLES]);
  expect(slugs(moreMusic(beforeKickoff, beforeKickoff[0]))).toEqual({
    albums: ['exit-conditions', 'the-sinclair-session'],
    singles: ['good-catastrophe', 'small', 'the-new-queen', 'wake-up-call'],
  });
});

test('the preview image line, and an address version that changes whenever the line does', () => {
  const before = new Date('2027-01-10T20:00:00Z');
  const releaseDay = new Date('2027-01-15T09:00:00Z');
  expect(ogLine(MUFFIN, before)).toBe('Out Friday, January 15');
  expect(ogLine(MUFFIN, releaseDay)).toBe('Out now');
  expect(ogVersion(MUFFIN, before)).toBe('muffin-music-out-friday-january-15');
  expect(ogVersion(MUFFIN, releaseDay)).toBe('muffin-music-out-now');
  expect(ogVersion({ ...APTITUDE, date: '2023-09-01' }, new Date('2026-12-01T20:00:00Z'))).toBe('aptitude-september-2023');
});

test('trackLine credits features', () => {
  expect(trackLine({ title: 'Seasons', featuring: 'Nicole Smith' })).toBe('Seasons (ft. Nicole Smith)');
});

test('a single gets no track list; its featured artist goes under the title instead', () => {
  expect(trackListFor(APTITUDE)).toEqual([]);
  expect(trackListFor(MUFFIN).map(t => t.title)).toEqual(['Faster Than Slow', 'Old Glitch', 'Stay Deranged', 'Seasons']);
  expect(featuringLine(APTITUDE)).toBe('ft. Sandy Beach');
  expect(featuringLine({ ...APTITUDE, tracks: [{ title: 'Aptitude' }] })).toBeNull();
  expect(featuringLine(MUFFIN)).toBeNull(); // an EP credits features in its track list
});
