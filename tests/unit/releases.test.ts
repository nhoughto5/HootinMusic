import { readdirSync, readFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { featuringLine, heroText, moreMusic, trackLine, trackListFor, validateReleases, visibleReleases, type Release } from '../../src/lib/releases';

test('the real releases.json is valid, and Muffin Music stays a draft until kickoff', () => {
  const data = JSON.parse(readFileSync('src/data/releases.json', 'utf8'));
  const releases = validateReleases(data, readdirSync('src/assets/covers'));
  expect(releases.find(r => r.slug === 'muffin-music')?.tracks.map(trackLine)).toEqual(['Faster Than Slow', 'Old Glitch', 'Stay Deranged', 'Seasons (ft. Nicole Smith)']);
  // The singles came out on The Animal Farm and were re-added through DistroKid on 2026-10-01;
  // each keeps its original release date
  expect(visibleReleases(releases).map(r => `${r.slug} ${r.date}`)).toEqual([
    'aptitude 2023-09-22', 'good-catastrophe 2023-03-24', 'small 2022-12-09', 'the-new-queen 2022-05-06',
    'wake-up-call 2022-01-14', 'exit-conditions 2021-05-07', 'the-sinclair-session 2016-01-10',
  ]);
  // Every release that's out has its own HyperFollow page, which lists every streaming service
  for (const r of visibleReleases(releases)) expect(r.mainLink).toMatch(/^https:\/\/distrokid\.com\/hyperfollow\/hootin\/[a-z-]+$/);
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
