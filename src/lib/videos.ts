import { fetchPlaylist, type Video } from './youtube';

const cache = new Map<string, Promise<Video[]>>();

/** A playlist's videos, read once per build however many pages show it. No playlist means no videos. */
export function getPlaylist(id: string | null | undefined): Promise<Video[]> {
  if (!id) return Promise.resolve([]);
  if (!cache.has(id)) {
    cache.set(id, fetchPlaylist(id, {
      apiKey: import.meta.env.YOUTUBE_API_KEY || process.env.YOUTUBE_API_KEY || undefined,
      ci: process.env.CI === 'true',
      fixturesDir: process.env.YOUTUBE_FIXTURES || undefined,
      warn: message => console.warn(message),
    }));
  }
  return cache.get(id) as Promise<Video[]>;
}
