import { readFile as fsReadFile } from 'node:fs/promises';
import { join } from 'node:path';

export type Video = { id: string; title: string; published: string; thumbnail: string };
export type FetchOptions = {
  apiKey?: string;
  ci?: boolean;
  fixturesDir?: string;
  fetch?: typeof fetch;
  warn?: (message: string) => void;
  readFile?: (path: string) => Promise<string>;
};

export class YouTubeError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'YouTubeError';
  }
}

const API = 'https://www.googleapis.com/youtube/v3';
const FEED = 'https://www.youtube.com/feeds/videos.xml';
const thumbnail = (id: string) => `https://i.ytimg.com/vi/${id}/hqdefault.jpg`;

/** The videos in a playlist, in its order, public and already played only. */
export async function fetchPlaylist(playlistId: string, opts: FetchOptions): Promise<Video[]> {
  if (opts.fixturesDir) return fromFixture(playlistId, opts);
  if (opts.apiKey) return fromApi(playlistId, opts.apiKey, opts);
  if (opts.ci) throw new YouTubeError('YOUTUBE_API_KEY is not set, and builds on GitHub need it to read the playlists.');
  return fromFeed(playlistId, opts);
}

/** "Hootin - The New Queen" and "Leaking Pen - Hootin" read as just the song on a page that's all Hootin. */
export function displayTitle(raw: string): string {
  return raw
    .trim()
    .replace(/^Hootin\s+-\s+/i, '')
    .replace(/\s+-\s+Hootin(?=,|$)/i, '')
    .replace(/^30 Minute Jam:\s*/i, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

/** The newest videos across several playlists, each video once. */
export function newestVideos(lists: Video[][], n: number): Video[] {
  const byId = new Map(lists.flat().map(v => [v.id, v]));
  return [...byId.values()].sort((a, b) => b.published.localeCompare(a.published)).slice(0, n);
}

async function fromFixture(playlistId: string, opts: FetchOptions): Promise<Video[]> {
  const read = opts.readFile ?? ((path: string) => fsReadFile(path, 'utf8'));
  try {
    return JSON.parse(await read(join(opts.fixturesDir as string, `${playlistId}.json`))) as Video[];
  } catch (error) {
    if ((error as { code?: string }).code === 'ENOENT') return [];
    throw error;
  }
}

async function request(url: URL, opts: FetchOptions): Promise<Response> {
  try {
    return await (opts.fetch ?? fetch)(url);
  } catch (error) {
    throw new YouTubeError(`Couldn't reach YouTube: ${(error as Error).message}`);
  }
}

/** The API's own reason for a failure, like "quotaExceeded". */
async function reasonOf(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { error?: { errors?: { reason?: string }[]; message?: string } };
    return body.error?.errors?.[0]?.reason ?? body.error?.message ?? 'unknown';
  } catch {
    return 'unknown';
  }
}

async function fromApi(playlistId: string, key: string, opts: FetchOptions): Promise<Video[]> {
  type Item = {
    snippet: { title: string; resourceId: { videoId: string } };
    status: { privacyStatus: string };
    contentDetails: { videoPublishedAt?: string };
  };
  const items: Item[] = [];
  let pageToken = '';
  do {
    const url = new URL(`${API}/playlistItems`);
    url.search = new URLSearchParams({ part: 'snippet,status,contentDetails', maxResults: '50', playlistId, key }).toString();
    if (pageToken) url.searchParams.set('pageToken', pageToken);
    const response = await request(url, opts);
    if (!response.ok) {
      const reason = await reasonOf(response);
      // A private playlist can come back as "not found" or as "not accessible"; either way, nothing to show
      if (response.status === 404 || reason === 'playlistNotFound' || reason === 'playlistItemsNotAccessible') {
        (opts.warn ?? console.warn)(`${playlistId}: playlist not found or private`);
        return [];
      }
      throw new YouTubeError(`YouTube said ${response.status} ${reason} for playlist ${playlistId}`);
    }
    const page = (await response.json()) as { items?: Item[]; nextPageToken?: string };
    items.push(...(page.items ?? []));
    pageToken = page.nextPageToken ?? '';
  } while (pageToken);

  // Private and deleted videos stay in a playlist; skip them
  const shown = items.filter(i => i.status.privacyStatus === 'public' && i.contentDetails.videoPublishedAt);
  // A scheduled Premiere is "public" as soon as it's set up; only keep videos that have played
  const played = new Set<string>();
  for (let i = 0; i < shown.length; i += 50) {
    const url = new URL(`${API}/videos`);
    const ids = shown.slice(i, i + 50).map(s => s.snippet.resourceId.videoId);
    url.search = new URLSearchParams({ part: 'snippet', id: ids.join(','), key }).toString();
    const response = await request(url, opts);
    if (!response.ok) throw new YouTubeError(`YouTube said ${response.status} ${await reasonOf(response)} looking up videos`);
    const body = (await response.json()) as { items?: { id: string; snippet: { liveBroadcastContent: string } }[] };
    for (const v of body.items ?? []) if (v.snippet.liveBroadcastContent === 'none') played.add(v.id);
  }
  return shown
    .filter(s => played.has(s.snippet.resourceId.videoId))
    .map(s => {
      const id = s.snippet.resourceId.videoId;
      return { id, title: displayTitle(s.snippet.title), published: s.contentDetails.videoPublishedAt as string, thumbnail: thumbnail(id) };
    });
}

const ENTITIES: Record<string, string> = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'" };
const decode = (text: string) => text.replace(/&(amp|lt|gt|quot|#39);/g, m => ENTITIES[m]);

/** The key-free feed: official, but only the newest 15 videos, and it can't tell a Premiere from a video. */
async function fromFeed(playlistId: string, opts: FetchOptions): Promise<Video[]> {
  const url = new URL(FEED);
  url.searchParams.set('playlist_id', playlistId);
  const response = await request(url, opts);
  if (response.status === 404) return [];
  if (!response.ok) throw new YouTubeError(`YouTube's feed said ${response.status} for playlist ${playlistId}`);
  const xml = await response.text();
  return [...xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].flatMap(([, entry]) => {
    const id = /<yt:videoId>([^<]+)<\/yt:videoId>/.exec(entry)?.[1];
    const title = /<title>([^<]*)<\/title>/.exec(entry)?.[1];
    const published = /<published>([^<]+)<\/published>/.exec(entry)?.[1];
    return id && title !== undefined && published ? [{ id, title: displayTitle(decode(title)), published, thumbnail: thumbnail(id) }] : [];
  });
}
