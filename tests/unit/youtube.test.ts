import { beforeEach, expect, test, vi } from 'vitest';
import { displayTitle, fetchPlaylist, newestVideos, YouTubeError, type Video } from '../../src/lib/youtube';

const V = (id: string, year: string): Video => ({
  id, title: id, published: `${year}-01-01T00:00:00Z`, thumbnail: `https://i.ytimg.com/vi/${id}/hqdefault.jpg`,
});

const item = (id: string, title: string, privacyStatus: string, videoPublishedAt?: string) => ({
  snippet: { title, resourceId: { kind: 'youtube#video', videoId: id } },
  status: { privacyStatus },
  contentDetails: videoPublishedAt ? { videoId: id, videoPublishedAt } : { videoId: id },
});
const apiError = (code: number, reason: string) => ({ status: code, body: { error: { code, message: reason, errors: [{ reason }] } } });

// playlistItems pages, keyed by "<playlistId>:<pageToken>"
const PAGES: Record<string, { status?: number; body: unknown }> = {
  'PLx:': { body: {
    items: [item('v1', 'One', 'public', '2020-01-01T00:00:00Z'), item('v2', 'Private video', 'private'), item('v5', 'Deleted video', 'privacyStatusUnspecified')],
    nextPageToken: 'p2' } },
  'PLx:p2': { body: { items: [item('v3', 'Three', 'public', '2021-01-01T00:00:00Z'), item('v4', 'Premiere', 'public', '2027-01-15T00:00:00Z')] } },
  'PLupcoming:': { body: { items: [item('u1', 'Soon', 'public', '2027-01-15T00:00:00Z')] } },
  'PLone:': { body: { items: [item('v1', 'Hootin - Wisdom (feat. Martha Goddard)', 'public', '2021-05-07T00:00:00Z')] } },
  'PL404:': apiError(404, 'playlistNotFound'),
  'PLprivate:': apiError(403, 'playlistItemsNotAccessible'),
  'PLquota:': apiError(403, 'quotaExceeded'),
  'PLbadkey:': apiError(400, 'keyInvalid'),
};
// videos.list answers; v5 is absent, as a deleted video would be
const BROADCAST: Record<string, string> = { v1: 'none', v3: 'none', v4: 'upcoming', u1: 'upcoming' };
const feed = (entries: string) => `<?xml version="1.0"?><feed><title>The playlist</title><published>2015-01-01T00:00:00+00:00</published>${entries}</feed>`;
const FEEDS: Record<string, string> = {
  PLfeed: feed('<entry><yt:videoId>f1</yt:videoId><title>Tom &amp; Jerry - Hootin</title><published>2024-02-01T10:00:00+00:00</published></entry>'),
  PLfeed2: feed('<entry><yt:videoId>f2</yt:videoId><title>&quot;Hi&quot; &lt;3 &#39;em</title><published>2024-03-01T10:00:00+00:00</published></entry>'),
};

function makeFake() {
  const calls: string[] = [];
  const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
  const fn = async (input: string | URL | Request) => {
    const url = new URL(String(input));
    calls.push(url.toString());
    const p = url.searchParams;
    if (url.pathname.endsWith('/youtube/v3/playlistItems')) {
      const page = PAGES[`${p.get('playlistId')}:${p.get('pageToken') ?? ''}`];
      return page ? json(page.body, page.status) : json(apiError(404, 'playlistNotFound').body, 404);
    }
    if (url.pathname.endsWith('/youtube/v3/videos')) {
      const ids = (p.get('id') ?? '').split(',');
      return json({ items: ids.filter(id => BROADCAST[id]).map(id => ({ id, snippet: { liveBroadcastContent: BROADCAST[id] } })) });
    }
    if (url.pathname === '/feeds/videos.xml') {
      const body = FEEDS[p.get('playlist_id') ?? ''];
      return body ? new Response(body, { status: 200 }) : new Response('', { status: 404 });
    }
    return new Response('', { status: 404 });
  };
  return Object.assign(fn as typeof fetch, { calls });
}

let fake: ReturnType<typeof makeFake>;
beforeEach(() => { fake = makeFake(); });

test('follows nextPageToken', async () => {
  const got = await fetchPlaylist('PLx', { apiKey: 'k', fetch: fake });
  expect(fake.calls.some(u => u.includes('pageToken=p2'))).toBe(true);
  expect(got.map(v => v.id)).toEqual(['v1', 'v3']);
});

test('drops private, deleted and upcoming videos', async () => {
  expect((await fetchPlaylist('PLx', { apiKey: 'k', fetch: fake })).map(v => v.id)).toEqual(['v1', 'v3']);
  expect(await fetchPlaylist('PLupcoming', { apiKey: 'k', fetch: fake })).toEqual([]);
});

test('maps fields', async () => {
  const [v] = await fetchPlaylist('PLone', { apiKey: 'k', fetch: fake });
  expect(v).toEqual({ id: 'v1', title: 'Wisdom (feat. Martha Goddard)', published: '2021-05-07T00:00:00Z', thumbnail: 'https://i.ytimg.com/vi/v1/hqdefault.jpg' });
});

test('missing or private playlist is empty, other failures throw', async () => {
  const warn = vi.fn();
  expect(await fetchPlaylist('PL404', { apiKey: 'k', fetch: fake, warn })).toEqual([]);
  expect(warn).toHaveBeenCalledWith(expect.stringContaining('PL404'));
  // A private playlist may come back as "not accessible" rather than "not found": still empty, not a failed build
  expect(await fetchPlaylist('PLprivate', { apiKey: 'k', fetch: fake, warn })).toEqual([]);
  expect(warn).toHaveBeenCalledWith(expect.stringContaining('PLprivate'));
  await expect(fetchPlaylist('PLquota', { apiKey: 'k', fetch: fake })).rejects.toThrow(/quotaExceeded/);
  await expect(fetchPlaylist('PLbadkey', { apiKey: 'k', fetch: fake })).rejects.toThrow(/keyInvalid/);
  await expect(fetchPlaylist('PLx', { apiKey: 'k', fetch: () => Promise.reject(new Error('offline')) })).rejects.toBeInstanceOf(YouTubeError);
});

test('without a key: CI fails, local uses the feed', async () => {
  await expect(fetchPlaylist('PLx', { ci: true, fetch: fake })).rejects.toThrow(/YOUTUBE_API_KEY/);
  const got = await fetchPlaylist('PLfeed', { fetch: fake });
  expect(got).toHaveLength(1);
  expect(got[0]).toMatchObject({ id: 'f1', title: 'Tom & Jerry', published: '2024-02-01T10:00:00+00:00' });
  expect(await fetchPlaylist('PLnofeed', { fetch: fake })).toEqual([]);
});

test('rss titles are decoded', async () => {
  expect((await fetchPlaylist('PLfeed2', { fetch: fake }))[0].title).toBe(`"Hi" <3 'em`);
});

test('fixtures win over everything; a missing fixture is empty', async () => {
  const readFile = async (p: string) => {
    if (p.endsWith('PLfix.json')) return JSON.stringify([V('x', '2024')]);
    throw Object.assign(new Error('nope'), { code: 'ENOENT' });
  };
  expect((await fetchPlaylist('PLfix', { fixturesDir: 'fx', apiKey: 'k', ci: true, fetch: fake, readFile })).map(v => v.id)).toEqual(['x']);
  expect(await fetchPlaylist('PLnone', { fixturesDir: 'fx', ci: true, readFile })).toEqual([]);
  expect(fake.calls).toHaveLength(0);
});

test('displayTitle', () => {
  expect(displayTitle('Hootin - The New Queen')).toBe('The New Queen');
  expect(displayTitle('Leaking Pen  - Hootin')).toBe('Leaking Pen');
  expect(displayTitle('Oh No - Hootin, ft Heavy Kevvy')).toBe('Oh No, ft Heavy Kevvy');
  expect(displayTitle('30 Minute Jam: High Life')).toBe('High Life');
});

test('newestVideos merges by published date', () => {
  expect(newestVideos([[V('a', '2020')], [V('b', '2022'), V('c', '2021')]], 2).map(v => v.id)).toEqual(['b', 'c']);
});
