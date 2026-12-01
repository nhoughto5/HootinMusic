# Hootin Website Refresh Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the stale Gatsby site with an Astro site in the "Record sleeve" look. Its videos come from YouTube playlists and its releases from one data file. GitHub Actions builds and deploys it hourly, and it's ready to launch on the campaign's kickoff day.

**Architecture:**
- **Static site:** Astro, output to `dist/`. Pages read two JSON data files (`releases.json`, `playlists.json`) and a small `site.json`.
- **Logic in plain TypeScript:** dates, release states and YouTube fetching live in `src/lib/` and are unit-tested with Vitest. The `.astro` components only render.
- **YouTube is read at build time** through the official Data API v3. The key comes from `YOUTUBE_API_KEY`. Local builds without a key use the playlist feed instead. Tests use JSON fixtures.
- **Build tests:** two fixture builds pin the "launch" and "release day" states.
- **Deploy:** GitHub Actions builds every branch, and deploys `master` to Pages every hour.

**Tech Stack:**
- Astro 7.4.x, Node ≥ 22.23.4 (CI: Node 24), TypeScript.
- Vitest 5.
- `@astrojs/sitemap`.
- `@fontsource/fraunces`, `@fontsource/work-sans`, `@fontsource/courier-prime`.
- `sharp`, `satori` and `@resvg/resvg-js` (for the preview image).
- GitHub Actions: `actions/deploy-pages`.

**Spec:** `docs/superpowers/specs/2026-11-30-website-refresh-design.md`. Read it first. Like this plan, it lives uncommitted in the main folder `e:\Hootin_EP_Marketing`.

## Global Constraints

- **The daughter.** Never use her name or any image of her (that includes partial shots, silhouettes and ultrasounds), in any file. The repo is public. The only story text allowed is, verbatim: "Before my daughter was born, I was finishing four songs. The plan was to put them out when she arrived. She showed up six weeks early, and the songs waited. They're finally done."
- **YouTube:** only the official Data API v3 and the official playlist feed (`https://www.youtube.com/feeds/videos.xml?playlist_id=`). No scraping.
- **Free only.** No paid services.
- **No analytics or trackers.**
  - Fonts are self-hosted with `@fontsource`. No `fonts.googleapis.com`.
  - Video players are `https://www.youtube-nocookie.com/embed/<id>`, loaded only after a tap.
- **Site URL:** `https://www.hootinmusic.com`. The paths stay the same: `/`, `/music`, `/videos`, `/streams`, `/30MinuteJams`, plus a 404 page.
- **Time zone for every release-date decision:** `America/Vancouver`.
- **Colours:**
  - cream `#f2ead9`
  - ink `#2b2520`
  - muted `#6b5f52`
  - rust `#b64223`
  - print border `#ffffff`
- **Fonts:**
  - Fraunces 600, normal and italic: headings, track names, press names.
  - Work Sans 400 and 500: body.
  - Courier Prime 400: labels, nav, dates, section titles, uppercase and letter-spaced.
- **Fixed copy:**
  - Where to listen: "Spotify, Apple Music, YouTube Music, Amazon Music and more".
  - 30 Minute Jams intro: "30 Minute Jams is a series where I give myself 30 minutes to write and record a quick track".
  - Buttons: "Pre-save" before release, "Listen" after.
- **YouTube channel ID:** `UClRvVkAi9QhJU2Y2-bpo3jQ`.
- **Don't touch `campaign/`.** Never commit `campaign/videos/`, `campaign/GoogleDriveSync/`, `.env`, `node_modules/`, `dist/` or `dist-test/`.
- **Work happens on the branch `site-refresh`,** in the worktree `e:\Hootin_EP_Marketing\.worktrees\site-refresh`.
  - Commit there as you go.
  - Push only when the plan says to, after the artist agrees.
  - Never commit on or push `master` until launch day.

## Review Focus

1. **A visitor east of Vancouver on the eve of release.** The UTC date is already the release date, but the site must still say "Pre-save" until midnight in Vancouver. *Test: Task 2, `isOnOrAfter flips at Vancouver midnight`.*
2. **A deleted or private video left inside a public playlist.** It's skipped, never shown as "Private video" or "Deleted video". *Test: Task 3, `drops private, deleted and upcoming videos`.*
3. **A video title containing `&`, quotes or `< >`.** It's shown correctly, escaped exactly once. *Tests: Task 3, `rss titles are decoded`, and Task 5, `titles are escaped once`.*
4. **A playlist that grows past 50 videos** (Mister Creant will). Every video is shown. *Test: Task 3, `follows nextPageToken`.*
5. **The Muffin Music playlist holds only scheduled videos,** or doesn't exist yet. There's no empty heading on `/videos`, and nothing from it on the home page. *Tests: Task 3, `drops private, deleted and upcoming videos`, and Task 5, `empty or missing playlists hide their section`.*

---

### Task 1: Scaffold Astro and remove Gatsby

**Files:**
- **Create:** `package.json` (replaces the old one), `astro.config.mjs`, `tsconfig.json`, `vitest.config.ts`, `src/pages/index.astro` (a stub), `README.md` (rewritten).
- **Modify:** `.gitignore`. Add `node_modules/`, `dist/`, `dist-test/`, `.astro/`, `.env`.
- **Move:**
  - `src/images/hootinowl2_icon.png` to `src/assets/owl.png`.
  - `src/images/ExitConditions_Art.jpeg` to `src/assets/covers/exit-conditions.jpg`.
- **Delete:**
  - `gatsby-browser.js`, `gatsby-config.js`, `gatsby-node.js`, `gatsby-ssr.js`, `package-lock.json`.
  - `src/components/`, `src/content/`, `src/pages/*.js`, `src/styles/`, `src/svg/`, `src/CNAME`.
  - Everything else left in `src/images/`.
- **Keep:** `LICENSE`, `CLAUDE.md`, `campaign/`.

**Interfaces:**
- **npm scripts:**
  - `dev`: `astro dev`
  - `build`: `astro build`
  - `preview`: `astro preview`
  - `test`: `vitest run tests/unit`
  - `test:build`: `vitest run tests/build`
  - `playlists`: `node scripts/list-playlists.mjs`
  - `preview:launch` and `preview:release`: `node scripts/preview-state.mjs launch|release`
- **`astro.config.mjs`:**
  - `site: 'https://www.hootinmusic.com'`
  - `outDir: process.env.ASTRO_OUT_DIR ?? 'dist'`
  - `build.format: 'directory'`
  - `integrations: [sitemap()]`
- **`vitest.config.ts`:** `test.globalSetup` applies only to `tests/build/**`. Use a Vitest project or a separate config, whichever Vitest 5 supports cleanly.

- [ ] **Step 1: Prerequisites**
  1. Check `node --version`. If it's below 22.23.4, ask the artist before installing anything, then run `winget install OpenJS.NodeJS.LTS` and confirm the version.
  2. Add `.worktrees/` to `.git/info/exclude`.
  3. Create the worktree: `git worktree add .worktrees/site-refresh -b site-refresh master`.
- [ ] **Step 2: Remove and move files, and write the config files**
  - Write the config files listed above.
  - Dependencies: `astro@^7.4.13`, `@astrojs/sitemap@^3.7.6`, `sharp`, `satori`, `@resvg/resvg-js`, and `@fontsource/fraunces`, `@fontsource/work-sans`, `@fontsource/courier-prime`.
  - Dev dependency: `vitest@^5.1.2`.
  - Make `src/pages/index.astro` print just "Hootin".
  - Make `README.md` a short note: how to run `dev`, `test` and `build`, where the data files are, and that the site deploys from GitHub Actions.
- [ ] **Step 3: Install and build.** Run `npm install`, then `npm run build`. Expected: exit 0, and `dist/index.html` contains "Hootin".
- [ ] **Step 4: Check nothing stale is left.** `git grep -i gatsby -- ':!campaign' ':!docs' ':!CLAUDE.md'` should print nothing.
- [ ] **Step 5: Commit.** `git add -A` then `git commit -m "Replace Gatsby with an Astro skeleton"`.

---

### Task 2: Dates, release logic and the releases data

**Files:**
- **Create:**
  - `src/lib/dates.ts` and `src/lib/releases.ts`.
  - `src/data/releases.json`.
  - `src/assets/covers/muffin-music-placeholder.jpg`: a copy of `.superpowers/brainstorm/1503-1796103986/content/muffin.jpg` from the main folder.
  - `src/assets/covers/aptitude.jpg`: the square cover cropped from the old `src/images/AptitudeNow.png`. Get it from `git show master:src/images/AptitudeNow.png`.
  - `src/assets/covers/the-sinclair-session.jpg`: from `https://i.ytimg.com/vi/N22FOAcynv8/maxresdefault.jpg`, centre-cropped square.
- **Test:** `tests/unit/dates.test.ts`, `tests/unit/releases.test.ts`.

**Interfaces (produces):**
- **`dates.ts`:**
  - `vancouverDate(now: Date): string` returns `YYYY-MM-DD` in America/Vancouver.
  - `isOnOrAfter(date: string, now: Date): boolean`
  - `longDate(date: string): string`, e.g. "Friday, January 15".
  - `monthYear(date: string): string`, e.g. "May 2021".
  - `daysBetween(from: string, to: string): number`
  - `releaseDayNoon(date: string): Date`
  - `longDate` and `monthYear` must not depend on the machine's time zone. Build a UTC date from the parts and format it with `timeZone: 'UTC'`.
- **`releases.ts`, types:**
  - `ReleaseType = 'album' | 'EP' | 'single'`
  - `Track = { title: string; featuring?: string }`
  - `Credits = { intro: string; names: string[] }`
  - `Release = { slug; title; type: ReleaseType; date: string | null; cover: string; tracks: Track[]; story?: string; blurb?: string; mainLink: string; links: Partial<Record<'spotify' | 'apple' | 'youtubeMusic' | 'amazon' | 'tidal', string>>; playlist?: string; credits?: Credits }`
  - `HeroText = { label: string; meta: string; stamp: string | null; button: 'Pre-save' | 'Listen' }`
- **`releases.ts`, functions:**
  - `validateReleases(data: unknown, coverFiles: string[]): Release[]`. Throws `Error` with a message naming the release slug and the field.
  - `visibleReleases(releases: Release[], previewDraftDate?: string): Release[]`. Drafts are dropped, or given the preview date. Sorted newest first.
  - `latestRelease(visible: Release[]): Release`
  - `moreMusic(visible: Release[], latest: Release, n = 4): Release[]`
  - `heroText(release: Release, now: Date): HeroText`
  - `trackLine(track: Track): string`
- **Rules:**
  - A release counts as **"new"** while `daysBetween(date, vancouverDate(now)) < 90`, upcoming included.
  - **Count words** run one to twelve, then numerals. The count shows only when there's more than one track.
  - **Labels:** "New album", "New EP", "New single", or "Latest release".

- [ ] **Step 1: Write the failing tests**

```ts
// tests/unit/dates.test.ts
test('vancouverDate uses Pacific time, not UTC', () => {
  expect(vancouverDate(new Date('2027-01-15T07:30:00Z'))).toBe('2027-01-14');
  expect(vancouverDate(new Date('2027-01-15T08:30:00Z'))).toBe('2027-01-15');
  expect(vancouverDate(new Date('2027-07-15T06:59:00Z'))).toBe('2027-07-14'); // daylight time
});
test('isOnOrAfter flips at Vancouver midnight', () => {
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T07:59:00Z'))).toBe(false); // already the 15th in London
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T08:00:00Z'))).toBe(true);
});
test('dates format the same in any machine time zone', () => {
  expect(longDate('2027-01-15')).toBe('Friday, January 15');
  expect(monthYear('2021-05-07')).toBe('May 2021');
  expect(vancouverDate(releaseDayNoon('2027-01-15'))).toBe('2027-01-15');
  expect(daysBetween('2027-01-15', '2027-04-15')).toBe(90);
});
```

```ts
// tests/unit/releases.test.ts — MUFFIN is the real entry with date '2027-01-15' and
// mainLink 'https://distrokid.com/hyperfollow/hootin/muffin-music'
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
test('moreMusic skips the latest; trackLine credits features', () => {
  const visible = visibleReleases([MUFFIN, APTITUDE, EXIT, SINCLAIR]);
  expect(moreMusic(visible, visible[0]).map(r => r.slug)).toEqual(['aptitude', 'exit-conditions', 'the-sinclair-session']);
  expect(trackLine({ title: 'Seasons', featuring: 'Nicole Smith' })).toBe('Seasons (ft. Nicole Smith)');
});
```

- [ ] **Step 2: Run them and confirm they fail.** `npm test`. Expected: FAIL, because the modules don't exist yet.
- [ ] **Step 3: Implement `dates.ts` and `releases.ts`** to the interfaces above. Use `Intl.DateTimeFormat` with `timeZone: 'America/Vancouver'`. Don't add a date library.
- [ ] **Step 4: Write `src/data/releases.json`.** Leave out anything you'd have to guess. The artist fills in the rest in Task 10.
  - **`muffin-music`:**
    - type `EP`, `date: null`, `mainLink: ""`, cover `muffin-music-placeholder.jpg`.
    - Tracks: Faster Than Slow, Old Glitch, Stay Deranged, Seasons (featuring "Nicole Smith").
    - `story`: the verbatim text from Global Constraints.
  - **`aptitude`:**
    - type `single`, date `2023-09-01` (to be confirmed by the artist), cover `aptitude.jpg`.
    - Track: Aptitude, featuring "Sandy Beach".
    - `blurb`: "This one features my really good friend Sandy Beach, who is an incredible rapper. Aptitude is about two toxic people in a relationship, each accusing the other of being toxic."
    - `mainLink` and `links.spotify`: `https://open.spotify.com/artist/0ncw0A7qZrFgdErqI7c1SU`. `links.apple`: `https://music.apple.com/us/artist/hootin/1540209406`.
  - **`exit-conditions`:**
    - type `album`, date `2021-05-07` (to be confirmed), cover `exit-conditions.jpg`.
    - `playlist`: `PLLNoaX2PYOknl5siWo4Vu5K8m9JlX5f4x`.
    - `credits`: intro "Recorded at home in Vancouver, B.C., with the help of a lot of friends, without whom I would be lost:", names Brin Porter, Kevin Brown, Martha Goddard, Ian Crowe.
    - Tracks: the 12 titles from the spec's Exit Conditions playlist, in that order.
    - The same artist-page links as Aptitude.
  - **`the-sinclair-session`:**
    - type `album`, `date` from the artist, cover `the-sinclair-session.jpg`.
    - `playlist`: `PLJzkwQ6ijj6k`.
    - `links.tidal`: `https://tidal.com/album/162054979`.
    - Tracks: the 10 titles from the playlist.
- [ ] **Step 5: Run the tests and confirm they pass.** `npm test`. Expected: PASS.
- [ ] **Step 6: Commit.** `git commit -am "Add release logic and data"`, adding the new files.

---

### Task 3: Reading YouTube

**Files:**
- **Create:**
  - `src/lib/youtube.ts`
  - `scripts/list-playlists.mjs`
  - `src/data/playlists.json`
  - `tests/fixtures/youtube/<playlistId>.json`, one for each playlist ID in `playlists.json` and `releases.json`.
- **Test:** `tests/unit/youtube.test.ts`

**Interfaces (produces):**
- **Types:**
  - `Video = { id: string; title: string; published: string; thumbnail: string }`. `title` has already been through `displayTitle`. `thumbnail` is `https://i.ytimg.com/vi/<id>/hqdefault.jpg`.
  - `FetchOptions = { apiKey?: string; ci?: boolean; fixturesDir?: string; fetch?: typeof fetch; warn?: (m: string) => void; readFile?: (p: string) => Promise<string> }`
  - `class YouTubeError extends Error`
- **Functions:**
  - `fetchPlaylist(playlistId: string, opts: FetchOptions): Promise<Video[]>`. The order of precedence is:
    1. `fixturesDir`: read `<dir>/<id>.json`. A missing file means `[]`.
    2. `apiKey`: the API path below.
    3. `ci`: throw `YouTubeError('YOUTUBE_API_KEY is not set')`.
    4. Otherwise: the playlist feed.
  - `displayTitle(raw: string): string`
  - `newestVideos(lists: Video[][], n: number): Video[]`
- **The API path:**
  1. `GET https://www.googleapis.com/youtube/v3/playlistItems?part=snippet,status,contentDetails&maxResults=50&playlistId=…&key=…`, following `nextPageToken`. Keep items with `status.privacyStatus === 'public'`. `published` comes from `contentDetails.videoPublishedAt`.
  2. `GET …/youtube/v3/videos?part=snippet&id=<up to 50 ids>&key=…`. Keep only IDs that come back with `snippet.liveBroadcastContent === 'none'`.
  3. Keep the playlist's order.
- **Errors:**
  - HTTP 404, or a reason of `playlistNotFound`, means `[]`, plus `warn("<id>: playlist not found or private")`.
  - Any other non-OK status, or a rejected fetch, throws `YouTubeError`, with the API's `reason` in the message.
- **The feed path:** parse `<entry>` blocks with regexes: `yt:videoId`, `title`, `published`. Decode `&amp; &lt; &gt; &quot; &#39;`. A 404 means `[]`.
- **`playlists.json`:**
  ```json
  { "videos": [{ "title": "Muffin Music", "playlist": null },
               { "title": "Loops", "playlist": "PLLNoaX2PYOklLxZmD4HshnNlcttupcX3v" },
               { "title": "Mister Creant", "playlist": "PLLNoaX2PYOkmQz9cxU8Ng8J7A8Sj5Oa-Z" }],
    "singles": "PLLNoaX2PYOkm_V2pzduYJ8dcno8MfTN72",
    "streams": "PLJQ1LPoYx84A",
    "jams": "PLLNoaX2PYOkm_KwKF7qRt2_tGXQZDH2oe" }
  ```
- **`list-playlists.mjs`:**
  - Loads `.env` with `process.loadEnvFile` if the file exists.
  - Calls `GET …/youtube/v3/playlists?part=snippet,status&channelId=UClRvVkAi9QhJU2Y2-bpo3jQ&maxResults=50&key=…`.
  - Prints `title | id | privacy`, one line each.
- **Fixtures:** 2 to 4 realistic `Video`s each, with dates spread over 2020–2026. The Mister Creant fixture includes the title `Rock & Roll <Live> "Take 2"`. Singles includes "Sign Here".

- [ ] **Step 1: Write the failing tests.** The fake fetch returns JSON keyed by URL substring and records the URLs it's called with.

```ts
test('follows nextPageToken', async () => { /* page 1: v1 (public), nextPageToken 'p2'; page 2: v3 */
  const got = await fetchPlaylist('PLx', { apiKey: 'k', fetch: fake });
  expect(fake.calls.some(u => u.includes('pageToken=p2'))).toBe(true);
  expect(got.map(v => v.id)).toEqual(['v1', 'v3']);
});
test('drops private, deleted and upcoming videos', async () => {
  // playlist: v1 public, v2 'private', v5 'privacyStatusUnspecified' (deleted), v3 public, v4 public;
  // videos.list returns v1 none, v3 none, v4 'upcoming' (v5 absent)
  expect((await fetchPlaylist('PLx', { apiKey: 'k', fetch: fake })).map(v => v.id)).toEqual(['v1', 'v3']);
  // a playlist whose only items are upcoming:
  expect(await fetchPlaylist('PLupcoming', { apiKey: 'k', fetch: fake })).toEqual([]);
});
test('maps fields', async () => {
  const [v] = await fetchPlaylist('PLone', { apiKey: 'k', fetch: fake }); // 'Hootin - Wisdom (feat. Martha Goddard)', videoPublishedAt '2021-05-07T00:00:00Z'
  expect(v).toEqual({ id: 'v1', title: 'Wisdom (feat. Martha Goddard)', published: '2021-05-07T00:00:00Z', thumbnail: 'https://i.ytimg.com/vi/v1/hqdefault.jpg' });
});
test('missing or private playlist is empty, other failures throw', async () => {
  const warn = vi.fn();
  expect(await fetchPlaylist('PL404', { apiKey: 'k', fetch: fake, warn })).toEqual([]);
  expect(warn).toHaveBeenCalledWith(expect.stringContaining('PL404'));
  await expect(fetchPlaylist('PLquota', { apiKey: 'k', fetch: fake })).rejects.toThrow(/quotaExceeded/);
  await expect(fetchPlaylist('PLbadkey', { apiKey: 'k', fetch: fake })).rejects.toThrow(/keyInvalid/);
  await expect(fetchPlaylist('PLx', { apiKey: 'k', fetch: () => Promise.reject(new Error('offline')) })).rejects.toBeInstanceOf(YouTubeError);
});
test('without a key: CI fails, local uses the feed', async () => {
  await expect(fetchPlaylist('PLx', { ci: true, fetch: fake })).rejects.toThrow(/YOUTUBE_API_KEY/);
  const got = await fetchPlaylist('PLfeed', { fetch: fake }); // feed entry title 'Tom &amp; Jerry - Hootin'
  expect(got[0]).toMatchObject({ id: 'f1', title: 'Tom & Jerry', published: '2024-02-01T10:00:00+00:00' });
});
test('rss titles are decoded', async () => { // feed entry title '&quot;Hi&quot; &lt;3 &#39;em'
  expect((await fetchPlaylist('PLfeed2', { fetch: fake }))[0].title).toBe(`"Hi" <3 'em`);
});
test('fixtures win over everything; a missing fixture is empty', async () => {
  const readFile = async (p: string) => { if (p.endsWith('PLfix.json')) return JSON.stringify([V('x', '2024')]); throw Object.assign(new Error('nope'), { code: 'ENOENT' }); };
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
```

- [ ] **Step 2: Run them and confirm they fail.** `npm test`. Expected: FAIL.
- [ ] **Step 3: Implement `youtube.ts`, `playlists.json`, the fixtures and `list-playlists.mjs`** to the interfaces above.
- [ ] **Step 4: Run the tests and confirm they pass.** `npm test`. Expected: PASS, including Task 2.
- [ ] **Step 5: Commit.** `git commit -m "Read playlists from YouTube"`, adding the new files.

---

### Task 4: The look, the shared layout and the build-test harness

**Files:**
- **Create:**
  - `src/styles/global.css`
  - `src/layouts/Base.astro`
  - `src/components/Nav.astro`, `src/components/Footer.astro`, `src/components/CoverPrint.astro`
  - `src/pages/404.astro`
  - `src/data/site.json`
  - `src/lib/site-data.ts`, `src/lib/covers.ts`, `src/lib/videos.ts`
- **Test:** `tests/build/setup.ts`, `tests/build/helpers.ts`, `tests/build/layout.test.ts`

**Interfaces:**
- **Consumes:** Task 2 (`validateReleases`, `visibleReleases`, `latestRelease`) and Task 3 (`fetchPlaylist`).
- **`site.json`:**
  - `socials`: Instagram `https://www.instagram.com/hootinmusic/`, Facebook `https://www.facebook.com/hootinMusic`, TikTok `https://www.tiktok.com/@nhoughton`, YouTube `https://www.youtube.com/@hootinmusic`.
  - `press`: the seven `{ name, url }` pairs from `git show master:src/pages/index.js`, lines 173–216, in that order.
- **`covers.ts`:** `coverFor(name: string): ImageMetadata` and `coverFiles: string[]`, built with `import.meta.glob('../assets/covers/*', { eager: true })`.
- **`site-data.ts`** exports `now: Date` and `releases: Release[]` (visible, newest first), plus `latest: Release`.
  - `now` is `new Date(process.env.SITE_NOW ?? Date.now())`.
  - `releases` uses the preview date `process.env.PREVIEW_DRAFTS`.
- **`videos.ts`:** `getPlaylist(id: string | null | undefined): Promise<Video[]>`.
  - Memoised per ID. `null` means `[]`.
  - Options:
    - `apiKey`: `import.meta.env.YOUTUBE_API_KEY ?? process.env.YOUTUBE_API_KEY`
    - `ci`: `process.env.CI === 'true'`
    - `fixturesDir`: `process.env.YOUTUBE_FIXTURES`
    - `warn`: `console.warn`
- **Components:**
  - `Base.astro` props: `{ title?: string; description: string; path: string }`. The document title is `"<title> | Hootin"`, or just "Hootin" when there's no `title`.
  - `CoverPrint.astro` props: `{ release: Release; size: 'hero' | 'entry' | 'thumb'; stamp?: string | null }`.
- **Page descriptions:**
  - Home: "Music by Hootin, recorded at home in Vancouver."
  - Music: "Every Hootin release, and where to listen."
  - Videos: "Loops, odd tracks and videos from Hootin."
  - Streams: "Recorded live streams from the studio."
  - 30 Minute Jams: the intro line.
- **Build harness:**
  - `setup.ts` runs `npx astro build` twice, with `YOUTUBE_FIXTURES=tests/fixtures/youtube` and `PREVIEW_DRAFTS=2027-01-15`:
    - `ASTRO_OUT_DIR=dist-test/launch`, `SITE_NOW=2027-01-10T20:00:00Z`
    - `ASTRO_OUT_DIR=dist-test/release`, `SITE_NOW=2027-01-15T09:00:00Z`
  - It throws if either build fails.
  - `helpers.ts` exports `page(state: 'launch' | 'release', path: string): string`, which reads `dist-test/<state>/<path>/index.html`, or `404.html`.

- [ ] **Step 1: Write the failing build tests.** Each test loops over the pages that exist by the end of the plan. Until a page exists, skip it with `it.skipIf(!exists)`.

```ts
const PAGES = ['', 'music', 'videos', 'streams', '30MinuteJams'];
test('nav and footer on every page', () => { for (const p of PAGES) { const h = page('launch', p);
  for (const href of ['/music', '/videos', '/streams', '/30MinuteJams']) expect(h).toContain(`href="${href}`);
  for (const s of ['instagram.com/hootinmusic', 'facebook.com/hootinMusic', 'tiktok.com/@nhoughton', 'youtube.com/@hootinmusic']) expect(h).toContain(s);
  expect(h).not.toMatch(/twitter\.com|fonts\.googleapis|Lorizzle|gatsby/i); } });
test('link preview tags', () => { const h = page('launch', '');
  expect(h).toContain('<meta property="og:image" content="https://www.hootinmusic.com/og.png"');
  expect(h).toContain('name="twitter:card" content="summary_large_image"');
  expect(page('launch', 'music')).toContain('<title>Music | Hootin</title>'); });
test('404 page exists', () => expect(page('launch', '404')).toContain('href="/"'));
```

- [ ] **Step 2: Run and confirm they fail.** `npm run test:build`. Expected: FAIL, with no nav or footer yet.
- [ ] **Step 3: Implement the files above, in the Record sleeve look.**
  - Take the CSS values from the spec's "Look" section and the mockup's `.b` rules. The mockup is `.superpowers/brainstorm/1503-1796103986/content/visual-style.html` in the main folder.
  - Load the fonts by importing `@fontsource/fraunces/600.css`, `@fontsource/fraunces/600-italic.css`, `@fontsource/work-sans/400.css` and `500.css`, and `@fontsource/courier-prime/400.css` in `Base.astro`.
  - `CoverPrint` uses Astro's `<Image>`:
    - widths: 236 (hero), 160 (entry), 120 (thumb), at 2× density;
    - a white border and a shadow;
    - a −1.2° tilt for `hero` only;
    - the stamp as a rust ink overlay in Courier Prime.
  - Use the owl from `src/assets/owl.png` in the nav.
  - Desktop: a centred column, `max-width: 720px`.
- [ ] **Step 4: Run and confirm they pass.** `npm run test:build`. Expected: PASS. Also run `npm test`. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Add the Record sleeve layout"`, adding the new files.

---

### Task 5: Video grids, and the Videos, Streams and 30 Minute Jams pages

**Files:**
- **Create:**
  - `src/components/VideoGrid.astro`
  - `src/scripts/video-player.ts`
  - `src/pages/videos.astro`, `src/pages/streams.astro`, `src/pages/30MinuteJams.astro`
- **Test:** `tests/build/videos.test.ts`

**Interfaces:**
- **Consumes:** `getPlaylist` (Task 4) and `playlists.json` (Task 3).
- **Produces:** `VideoGrid.astro`, with props `{ videos: Video[] }`.
  - Each video is an `<a class="video" href="https://www.youtube.com/watch?v=<id>">` holding a lazy thumbnail `<img loading="lazy">`, a play mark, and the title.
  - `video-player.ts` intercepts clicks and swaps in `<iframe src="https://www.youtube-nocookie.com/embed/<id>?autoplay=1&rel=0" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen>`.
  - Without JavaScript, the link still opens YouTube.
- **Page layouts:**
  - `/videos`: one `<section>` per `playlists.videos` entry, with an `<h2>` of its title. A section whose playlist returns `[]` isn't rendered.
  - `/streams`: one grid.
  - `/30MinuteJams`: the intro line in a `<p>`, then one grid.

- [ ] **Step 1: Write the failing tests**

```ts
test('empty or missing playlists hide their section', () => { const h = page('launch', 'videos');
  expect(h).toMatch(/<h2[^>]*>Loops<\/h2>/); expect(h).toMatch(/<h2[^>]*>Mister Creant<\/h2>/);
  expect(h).not.toMatch(/<h2[^>]*>Muffin Music<\/h2>/); });
test('titles are escaped once', () => { const h = page('launch', 'videos');
  expect(h).toContain('Rock &amp; Roll &lt;Live&gt;'); expect(h).not.toContain('&amp;amp;'); });
test('players load only after a tap', () => { const h = page('launch', 'videos');
  expect(h).toMatch(/href="https:\/\/www\.youtube\.com\/watch\?v=/); expect(h).not.toContain('<iframe'); });
test('streams and jams pages keep their addresses', () => {
  expect(page('launch', 'streams')).toMatch(/watch\?v=/);
  expect(page('launch', '30MinuteJams')).toContain('30 Minute Jams is a series where I give myself 30 minutes to write and record a quick track'); });
```

- [ ] **Step 2: Run and confirm they fail.** `npm run test:build`. Expected: FAIL.
- [ ] **Step 3: Implement** the component, the script and the three pages.
- [ ] **Step 4: Run and confirm they pass.** `npm run test:build` and `npm test`. Expected: PASS.
- [ ] **Step 5: Check the player by hand.** Run `npm run dev`, open `/videos` in Edge at 390px wide, and tap a thumbnail. The player should replace it and start playing.
- [ ] **Step 6: Commit.** `git commit -m "Add video grids and pages"`, adding the new files.

---

### Task 6: The home page

**Files:**
- **Create:**
  - `src/components/ReleaseHero.astro`
  - `src/scripts/release-switch.ts`
  - `src/pages/index.astro` (replacing the stub)
  - `scripts/preview-state.mjs`
- **Test:** `tests/build/home.test.ts`, plus one unit test in `tests/unit/dates.test.ts`.

**Interfaces:**
- **Consumes:**
  - From Task 2: `heroText`, `trackLine`, `moreMusic`, `releaseDayNoon`, `isOnOrAfter`.
  - From Task 4: `latest`, `releases`, `now`, `CoverPrint`.
  - From Task 3: `newestVideos`.
  - From Task 5: `getPlaylist`, `VideoGrid`.
- **The hero block** is `<section class="hero" data-release-date="<date>">`.
  - It renders `heroText(latest, now)`, plus the story or blurb, then the button `<a class="btn" href="<mainLink>">`, the where-to-listen line, and the track list.
  - It carries the "out" strings in `data-out-meta`, `data-out-stamp` and `data-out-button`. These are computed with `heroText(latest, releaseDayNoon(date))`.
  - `release-switch.ts` swaps those strings in when `isOnOrAfter(date, new Date())` is true.
- **"More music"** shows `moreMusic(releases, latest)`. Each cover uses `CoverPrint size="thumb"` and links to `/music#<slug>`.
- **"Videos"** shows `newestVideos(<the Videos-page playlists>, 2)` in a `VideoGrid`, then a link to `/videos`.
- **"Press"** shows the links from `site.json`, in Fraunces italic.
- **`preview-state.mjs launch|release`** runs `astro dev` with `PREVIEW_DRAFTS=2027-01-15` and a `SITE_NOW` of `2027-01-10T20:00:00Z` (launch) or `2027-01-15T09:00:00Z` (release).

- [ ] **Step 1: Write the failing tests**

```ts
test('launch state', () => { const h = page('launch', '');
  for (const s of ['Muffin Music', 'New EP', 'Four new songs · Out Friday, January 15', 'Coming Friday, January 15', '>Pre-save<',
    'She showed up six weeks early, and the songs waited.', 'Seasons (ft. Nicole Smith)',
    'Spotify, Apple Music, YouTube Music, Amazon Music and more', 'data-release-date="2027-01-15"', 'data-out-button="Listen"'])
    expect(h).toContain(s); });
test('release-day state', () => { const h = page('release', '');
  expect(h).toContain('Four new songs · Out now'); expect(h).toContain('>Listen<'); expect(h).not.toContain('>Pre-save<'); });
test('more music, videos and press', () => { const h = page('launch', '');
  expect(h).toContain('href="/music#aptitude"');
  expect((h.match(/class="video"/g) ?? []).length).toBe(2);
  expect((h.match(/class="press-link"/g) ?? []).length).toBe(7); });
```

```ts
// tests/unit/dates.test.ts: the browser backup uses the same rule
test('a visitor in London on release eve still sees Pre-save', () => {
  expect(isOnOrAfter('2027-01-15', new Date('2027-01-15T02:00:00Z'))).toBe(false);
});
```

- [ ] **Step 2: Run and confirm they fail.** `npm run test:build`. Expected: FAIL.
- [ ] **Step 3: Implement** `ReleaseHero`, `release-switch.ts`, `index.astro` and `preview-state.mjs`. The button's `href` falls back to `#` only when a draft is being previewed.
- [ ] **Step 4: Run and confirm they pass.** `npm test` and `npm run test:build`. Expected: PASS.
- [ ] **Step 5: Check the layout by hand.** Run `npm run preview:launch` and take a 390px-wide screenshot of `/` with headless Edge. Compare it with mockup B. Do the same with `preview:release`.
- [ ] **Step 6: Commit.** `git commit -m "Add the home page"`, adding the new files.

---

### Task 7: The Music page

**Files:**
- **Create:** `src/components/ReleaseEntry.astro`, `src/pages/music.astro`
- **Test:** `tests/build/music.test.ts`

**Interfaces:**
- **Consumes:** `releases`, `now`, `heroText`, `trackLine`, `monthYear`, `CoverPrint`, `getPlaylist`, `VideoGrid`.
- **Each release** is `<article id="<slug>">`. It holds:
  - the cover, an `<h2>` of the title, and "type · year";
  - for an upcoming release, the meta and stamp from `heroText`;
  - the main-link button;
  - a links row in a fixed order: Spotify, Apple Music, YouTube Music, Amazon Music, Tidal, showing only those present;
  - the credits intro and names;
  - a `VideoGrid` of its playlist, if it has one.
- **After all releases** comes `<section id="singles"><h2>Singles</h2>`, a `VideoGrid` of `playlists.singles`.

- [ ] **Step 1: Write the failing tests**

```ts
test('releases newest first, with credits', () => { const h = page('launch', 'music');
  const order = ['id="muffin-music"', 'id="aptitude"', 'id="exit-conditions"'].map(s => h.indexOf(s));
  expect(order.every((v, i) => v > -1 && (i === 0 || v > order[i - 1]))).toBe(true);
  for (const n of ['Brin Porter', 'Kevin Brown', 'Martha Goddard', 'Ian Crowe']) expect(h).toContain(n); });
test('Sign Here appears only in the Singles section', () => { const h = page('launch', 'music');
  const singles = h.slice(h.indexOf('id="singles"'));
  expect(singles).toContain('Sign Here'); expect(h.indexOf('Sign Here')).toBeGreaterThan(h.indexOf('id="singles"'));
  expect(h).not.toContain('id="sign-here"'); });
```

- [ ] **Step 2: Run and confirm they fail.** `npm run test:build`. Expected: FAIL.
- [ ] **Step 3: Implement** `ReleaseEntry` and `music.astro`.
- [ ] **Step 4: Run and confirm they pass.** `npm run test:build`. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Add the Music page"`, adding the new files.

---

### Task 8: The link preview image, favicon, robots and sitemap

**Files:**
- **Create:** `src/lib/og.ts`, `src/pages/og.png.ts`, `public/robots.txt`, `public/favicon.png` (the owl at 256px)
- **Modify:** `src/layouts/Base.astro`, to add the favicon and `apple-touch-icon` links.
- **Test:** `tests/build/meta.test.ts`

**Interfaces:**
- **`og.ts`:** `renderOgImage(input: { title: string; line: string; coverPath: string }): Promise<Buffer>`.
  - It makes a 1200 × 630 PNG with `satori` and `@resvg/resvg-js`.
  - Background: cream. On the left, the cover as a tilted print. On the right, the title in Fraunces 600 and the line in Courier Prime, in rust.
  - Fonts: the `.woff` files from `@fontsource`'s `files/` folders. Satori can't read `woff2`.
- **`og.png.ts`** is a static `GET` endpoint. It calls `renderOgImage` with the latest release's title, a line of "Out <longDate>" when upcoming or "Out now", and its cover file path.
- **`robots.txt`:** `User-agent: *`, `Allow: /`, `Sitemap: https://www.hootinmusic.com/sitemap-index.xml`.

- [ ] **Step 1: Write the failing tests**

```ts
test('og.png is a 1200x630 PNG', () => { const b = readFileSync('dist-test/launch/og.png');
  expect(b.subarray(1, 4).toString()).toBe('PNG'); expect(b.readUInt32BE(16)).toBe(1200); expect(b.readUInt32BE(20)).toBe(630); });
test('sitemap, robots, favicon', () => {
  expect(existsSync('dist-test/launch/sitemap-index.xml')).toBe(true);
  expect(readFileSync('dist-test/launch/robots.txt', 'utf8')).toContain('sitemap-index.xml');
  expect(page('launch', '')).toContain('rel="icon"'); });
```

- [ ] **Step 2: Run and confirm they fail.** `npm run test:build`. Expected: FAIL.
- [ ] **Step 3: Implement** the files above.
- [ ] **Step 4: Run and confirm they pass,** then open `dist-test/launch/og.png` and look at it. Expected: PASS, and the image shows the placeholder cover and "Out Friday, January 15".
- [ ] **Step 5: Commit.** `git commit -m "Add link previews, favicon and sitemap"`, adding the new files.

---

### Task 9: CI, the API key, and proving the branch on GitHub

**Files:**
- **Create:** `.github/workflows/site.yml`

**Interfaces:** the workflow below. The schedule and the deploy job only take effect once the file is on `master`, after launch.

```yaml
name: Site
on:
  push: { paths-ignore: ['campaign/**', 'docs/**', 'CLAUDE.md'] }
  schedule: [{ cron: '7 * * * *' }]   # hourly; GitHub runs schedules on master only
  workflow_dispatch:
permissions: { contents: read, pages: write, id-token: write }
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npm test
      - run: npm run test:build
      - run: npm run build
        env: { YOUTUBE_API_KEY: '${{ secrets.YOUTUBE_API_KEY }}' }
      - if: github.ref == 'refs/heads/master'
        uses: actions/upload-pages-artifact@v4
        with: { path: dist }
  deploy:
    if: github.ref == 'refs/heads/master'
    needs: build
    runs-on: ubuntu-latest
    concurrency: { group: pages, cancel-in-progress: false }
    environment: { name: github-pages, url: '${{ steps.d.outputs.page_url }}' }
    steps:
      - id: d
        uses: actions/deploy-pages@v4
```

Before writing it, check that each action's major version is still the current one.

- [ ] **Step 1: The artist creates the API key.** Walk them through it:
  1. In Google Cloud console, create a project called "Hootin site".
  2. Enable "YouTube Data API v3".
  3. Create an API key and restrict it to that API.
  4. Put it in `.env` as `YOUTUBE_API_KEY=…`, in the worktree.
  5. Add it to GitHub with `gh secret set YOUTUBE_API_KEY`. The artist runs this command and pastes the key at its prompt, so the key never goes into the chat.
- [ ] **Step 2: Check the playlist IDs.** Run `npm run playlists`. Expected: 8 playlists, all public.
  - Compare the IDs with `playlists.json` and `releases.json`. If the API gives a long form for The Sinclair Session, Live or Shorts, update the data files and the fixture file names to match.
  - Then run `npm run build` with the key. Expected: exit 0, and no warnings except for the Muffin Music playlist, which is `null` until it's made.
- [ ] **Step 3: Commit, then push the branch after the artist agrees.** `git commit -m "Add the site workflow"`, then `git push -u origin site-refresh`.
- [ ] **Step 4: Check the build on GitHub.** `gh run watch`. Expected: `build` passes and `deploy` is skipped, because this isn't `master`.

---

### Task 10: Real content, and the artist's review

**Files:**
- **Modify:** `src/data/releases.json`, `src/assets/covers/*`, `src/data/site.json` (only if a press link has died).

- [ ] **Step 1: Get the release list from the artist.** For each release: title, type, exact date, the store links they have (a HyperFollow link is best as the main link), and the original cover file.
  - Add or replace entries in `releases.json` and covers in `src/assets/covers/`. Keep `muffin-music` as a draft.
  - Run `npm test` and `npm run test:build`. Expected: PASS.
- [ ] **Step 2: Check the press links.** `curl -sIL -o /dev/null -w "%{http_code} %{url_effective}\n"` on each of the seven URLs.
  - Report any that don't end in 200 to the artist. Remove or keep each one as they decide.
- [ ] **Step 3: The artist reviews the site.**
  - Run `npm run preview:launch`, then `npm run preview:release`.
  - The artist checks every page on their phone, over the LAN with `astro dev --host`, and on desktop.
  - Make their changes, re-running both test suites after each one.
- [ ] **Step 4: Commit and push** after the artist agrees. `git commit -am "Real release data and covers"`, then `git push`. Then `gh run watch`. Expected: `build` passes.

---

### Task 11: Update the docs on `master`

**Files** (in the main folder, on `master`, so they don't conflict with the branch):
- `CLAUDE.md`, the Website section.
- `campaign/marketing-plan.md`: the website row in the Tools table, the Phase 1 checklist, and the kickoff steps.
- `campaign/content-calendar.md`: the "News post" item and the "On release day (optional)" step.

- [ ] **Step 1: Make the edits.**
  - **`CLAUDE.md`, Website section.** Describe the new site:
    - Astro, on the branch `site-refresh` until launch day.
    - Releases in `src/data/releases.json`, playlists in `src/data/playlists.json`.
    - Deploys from GitHub Actions, rebuilding hourly from `master`.
    - `npm run preview:launch` and `npm run preview:release`.
    - GitHub pauses the hourly schedule after 60 days without a commit. Re-enable it in the Actions tab.
    - Drop "Untested here" and `npm run deploy`.
  - **Marketing plan:**
    - The Tools row: the site rebuilds hourly and switches itself on release day.
    - Phase 1 gets "the new site is finished and its branch builds on GitHub".
    - The kickoff steps get the launch checklist below, replacing "deploy the release page".
  - **Content calendar:**
    - "News post" becomes the home page's release block.
    - "Add the four YouTube videos and redeploy" becomes "make a public Muffin Music playlist with the four videos once they're uploaded, and send Claude its ID".
- [ ] **Step 2: Show the artist the diff.** Don't commit unless they ask.

---

## Launch checklist (kickoff day: not part of the build)

Do this first in the kickoff sitting, before loading the Metricool posts:

1. **Check the cover.** The real *Muffin Music* cover replaces `muffin-music-placeholder.jpg`, and the `cover` field points at it.
2. **Fill in the release.** In `releases.json`, set `muffin-music`'s `date` and its HyperFollow link as `mainLink`. Run `npm test` and `npm run test:build`, then commit on `site-refresh`.
3. **Merge.** Merge `site-refresh` into `master` and push, with the artist's go-ahead.
4. **Switch hosting.** Settings → Pages → Source: **GitHub Actions**. Check that the custom domain is `www.hootinmusic.com`, with "Enforce HTTPS" on.
5. **Deploy and check.** `gh workflow run Site`, then `gh run watch`. Open www.hootinmusic.com on a phone: it should show "Coming <date>" and "Pre-save".
6. **If anything is wrong,** set the Pages source back to the `gh-pages` branch, and the old site returns.
7. **Later:**
   - After the YouTube uploads, add the Muffin Music playlist ID to `playlists.json` (the Videos section) and to `releases.json` (`muffin-music.playlist`), then push.
   - Once the new site has been live for a week, delete the `gh-pages` branch and the old dependabot branches.
