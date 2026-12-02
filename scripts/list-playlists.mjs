// Lists the Hootin channel's playlists with their IDs and privacy, for src/data/playlists.json.
//   npm run playlists
// Needs YOUTUBE_API_KEY in .env or the environment.
import { existsSync } from 'node:fs';

const CHANNEL = 'UClRvVkAi9QhJU2Y2-bpo3jQ';

if (existsSync('.env')) process.loadEnvFile('.env');
const key = process.env.YOUTUBE_API_KEY;
if (!key) {
  console.error('Set YOUTUBE_API_KEY in .env first.');
  process.exit(1);
}

let pageToken = '';
do {
  const url = new URL('https://www.googleapis.com/youtube/v3/playlists');
  url.search = new URLSearchParams({ part: 'snippet,status', channelId: CHANNEL, maxResults: '50', key }).toString();
  if (pageToken) url.searchParams.set('pageToken', pageToken);
  const response = await fetch(url);
  const body = await response.json();
  if (!response.ok) {
    console.error(`YouTube said ${response.status}: ${body.error?.errors?.[0]?.reason ?? body.error?.message}`);
    process.exit(1);
  }
  for (const p of body.items ?? []) console.log(`${p.snippet.title} | ${p.id} | ${p.status.privacyStatus}`);
  pageToken = body.nextPageToken ?? '';
} while (pageToken);
