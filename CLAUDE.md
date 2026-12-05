# Hootin: website + EP release campaign

This folder holds two things:

1. **The Hootin website repo** (`nhoughto5/HootinMusic`, **public** on GitHub). It's an Astro site, rebuilt from the old Gatsby one in 2026-12, with its source on `master`. GitHub Actions deploys it.
2. **The marketing campaign** for Hootin's four-song EP, *Muffin Music* (*Stay Deranged*, *Faster Than Slow*, *Old Glitch*, *Seasons*). Everything for it lives in `campaign/`.

## Git

**Never run any git command in this project unless the artist explicitly says to.** That includes read-only ones like `git status`, `git log` and `git diff`, as well as commit, push, checkout, merge, reset and revert. Ask first, every time (rule set 2026-12-01).

## What gets committed

The repo is **public**, and the artist chose (2026-11-01) to commit the campaign anyway. Treat everything committed as readable by anyone.
- **Committed:** the website's source, `campaign/`, `docs/` and this file.
- **Never committed:**
  - `campaign/videos/`: each video is over GitHub's 100 MB file limit.
  - `campaign/GoogleDriveSync/`: the finished clips, which live on Google Drive.
  - The generated `metricool-*.csv` files.
  - `__pycache__/`.
  - `.env`: it holds the YouTube API key.
  - The site's build output and packages: `dist/`, `dist-test/`, `.astro/` and `node_modules/`.
  - All of these are in `.gitignore`.
- **Local only:** `.superpowers/` and `.claude/`, which hold tool state. They're listed in `.git/info/exclude`.
- Keep campaign files inside `campaign/`. Only put something into `src/` if it's meant to appear on the website.

## Campaign

**Source of truth: [campaign/marketing-plan.md](campaign/marketing-plan.md).** Read it before doing campaign work. When a decision changes, update the plan; don't repeat it here.

- The plan was approved on 2026-10-18.
- The release date is deliberately unpicked. It gets chosen on kickoff day, once every Phase 1 asset is ready.
- **Clips:** each post's `clip` table in `posts.toml` holds the clip: its parts, its timed on-screen text (`text`) and steps. Claude builds each clip as a Resolve timeline from that table, and the artist reviews and tweaks it. The artist has since edited every timeline, so the timelines, not `text`, now hold each clip's final on-screen text. Finished clips go to Google Drive, and each share link goes in that post's `clip_url`. Canvas loops stay the artist's call.
- **Preview:** `python campaign/metricool/preview.py` serves a live page of every post, with its clip instructions, a player for each part with the on-screen text drawn over it, and a ready check. Use Chrome or Edge, because VS Code's built-in browser can't play MP4s.
- **Feed posts:** [campaign/metricool/posts.toml](campaign/metricool/posts.toml) is the only place captions live. `build_csv.py` next to it turns them into Metricool's import CSV. Run it with `--test` for a one-post draft file.
- **Everything else:** [campaign/content-calendar.md](campaign/content-calendar.md) holds the weekly by-hand tasks, the DM drafts, Story ideas, and the website and YouTube copy.

### Rules that never bend

- **Never use the daughter's name or any image of her.** That includes partial shots, silhouettes and ultrasounds. The repo is public, so her name must never appear in any file here either. The story stays at the conservative level set out in the plan unless the artist loosens it.
- **Official platform tools and APIs only.** No scraping, no auto-like or auto-comment bots, no automated DMs.
- **Nothing in the live campaign may depend on the artist's computer being on.** Local scripts are fine for prep only.
- **The budget is $200 total.**

### Tools and accounts

- **Metricool:** schedules every feed post to Instagram, Facebook, TikTok and YouTube.
- **DistroKid:** distribution, plus the HyperFollow link used everywhere.
- **YouTube Studio:** the release-day Premiere.
- **Spotify for Artists:** the song pitch and Canvas loops.
- **Meta Ads Manager:** release-week boosts.
- **DMs, sent by hand** on Messenger, Instagram and TikTok.
- **Accounts:** Instagram, Facebook and YouTube are Hootin accounts. TikTok is the artist's personal account.

## Website

The design and build plan are in `docs/superpowers/`: [the design](docs/superpowers/specs/2026-11-30-website-refresh-design.md) and [the plan](docs/superpowers/plans/2026-11-30-website-refresh.md).

- **Stack:** Astro 7, in the "Record sleeve" look.
  - It needs Node 22.23.4 or newer. The artist uses nvm-windows with Node 24.23.0.
  - Node's time-zone data must be current: British Columbia moved to permanent UTC−7 in 2026. A unit test fails on stale data.
- **Where things are:**
  - **Pages:** `src/pages/`: index, music, videos, streams, 30MinuteJams, 404, and `og.png`, the link preview image.
  - **The rest of the code:**
    - components in `src/components/`;
    - logic in `src/lib/`, which is unit-tested;
    - the look in `src/styles/global.css`.
  - **Releases:** `src/data/releases.json`. A release with `"date": null` is a draft and doesn't show: that's *Muffin Music* until kickoff. Covers are in `src/assets/covers/`.
  - **Playlists:** `src/data/playlists.json` says which YouTube playlists appear where. The social links and the press list are in `src/data/site.json`.
- **Videos come from the YouTube playlists.**
  - The build reads them through the YouTube Data API, using `YOUTUBE_API_KEY`. That key is in `.env` locally, and is a GitHub secret.
  - Scheduled Premieres stay hidden until they've played.
  - The site shows each playlist as it is. If something looks wrong, fix the playlist on YouTube, not the site's code.
- **Commands:**
  - `npm run dev`: the site as it is today.
  - `npm run preview:launch` and `npm run preview:release`: *Muffin Music* before release and from release day.
  - `npm test` and `npm run test:build`: the unit tests, and the build tests.
  - `npm run playlists`: the channel's playlist IDs.
- **Deploy:** GitHub Actions (`.github/workflows/site.yml`) builds every push. On `master` it also deploys to GitHub Pages.
  - It rebuilds every hour, so new playlist videos appear, and "Pre-save" switches to "Listen" on release day by itself. A small script on the page makes the same switch in visitors' browsers in case a build is late.
  - GitHub pauses the hourly schedule after 60 days without a commit. Re-enable it in the Actions tab.
- **The old site** stays on the `gh-pages` branch for a week after launch, as a fallback: set Settings → Pages → Source back to that branch to restore it. After that week, delete `gh-pages` and the old dependabot branches.

## Folder

- `src/`, `public/`, `scripts/`, `tests/`, `.github/`, `astro.config.mjs`, `package.json`: the website (committed).
- `docs/superpowers/`: the website's design and build plan.
- `campaign/marketing-plan.md`: the plan.
- `campaign/content-calendar.md`: by-hand tasks week by week, plus the DMs and other copy.
- `campaign/recording-guide.md`: how the artist sets up and records the posts they record themselves (room, lights, camera, sound).
- `campaign/metricool/`:
  - `posts.toml`: the feed posts.
  - `build_csv.py`: builds the import CSV.
  - `preview.py`: the live preview page. It reuses `build_csv.py`'s checks.
  - `template.csv`: the header row of Metricool's import template. If Metricool changes its template, replace this file.
  - The generated `metricool-*.csv` files also go here.
- `campaign/lyrics/`: the lyrics for all four songs, exactly as the artist wrote them.
- `campaign/images/`: the cover art (`Hootin_MuffinMusic_Art.jpg`), plus the cover clips and Premiere thumbnail `resolve/cover_media.py` makes from it.
- `campaign/resolve/`: the Resolve side of the clips.
  - `build_timelines.py` builds every post's timeline from `posts.toml`, with Resolve open on the campaign project. It never touches a timeline that already exists, unless that post is named with `--rebuild`. The artist may have edited it, so rebuild only when asked.
  - `end_cards.py` puts the date and website at the end of every clip, in the artist's edited timelines. `add` put "Coming soon" and hootinmusic.com there (done 2026-12-03). `date`, in the buffer week, turns every "Coming soon" into the date from `posts.toml`. Both back up each timeline first; `--dry-run` shows what would change, and `--only LABEL` (like "R-5 Mon", with a plain hyphen) does one clip. `cover` put the cover under the end card's words for the same last 2 seconds (done 2026-12-04). It opens a "cover background" and a "cover" track right above the footage by moving every track above it up two, so a clip's track numbers changed then. It's the same size and place in every clip; Resolve applies Tilt at 1080/1920 on these vertical timelines, which `COVER_TILT` allows for. After a `build_timelines.py --rebuild` of a clip, run `end_cards.py add --only LABEL` again, then `cover --only LABEL`, and `date` too if the date is already in. `cover` refuses a clip that doesn't match its "(before cover)" backup, so first delete or rename that clip's old backup in Backups. If a `cover` run stops part way, it says how to restore the clip from its backup. Its tests run with `python -m unittest discover -s campaign/resolve`.
  - `cover_media.py` makes the two 2-second cover clips and the 16:9 Premiere thumbnail in `campaign/images/` from the cover art. Run it again only if the cover changes.
  - `level_sound.py` levels the self-recorded sound into `videos/SelfRecorded/Levelled/`, which `[sound]` in `posts.toml` points at. Run it again only if a recording changes.
  - `text-styles.toml` holds the on-screen text style.
- `campaign/videos/`: the four finished music videos, in `Horizontal/` (16:9) and `Vertical/` (9:16). They're the same edits, with identical lengths, so clip times work on both. Clips are cut from `Vertical/`. The artist's own footage for the campaign goes in `SelfRecorded/`, and each file is named in `[videos]` in `posts.toml`.
- `campaign/GoogleDriveSync/`: Google Drive for desktop syncs this folder to Drive. Finished clips go here, and each one's share link goes in its post's `clip_url`. Deleting a file here deletes it from Drive too, which breaks any post that links to it.
- **DaVinci Resolve Studio 21** is installed and the artist edits in it. External scripting works from here: set `RESOLVE_SCRIPT_API` and `RESOLVE_SCRIPT_LIB`, add `Modules` to the path, and call `scriptapp("Resolve")` while Resolve is running. The API docs are `DaVinciResolveScript.pyi` and `README.md` in `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\`. Never modify the artist's existing projects (FasterThanSlow, Old_Glitch, Stay_Deranged, Seasons and others). Work only in projects made for the campaign. In the campaign project, "Hootin EP clips", every timeline Claude makes goes in the media pool folder "Campaign timelines": a numbered sub-folder per week, plus "Reference" for "Text style F" and the Stay Deranged session, and "Backups" for the copies `end_cards.py` makes before it changes a timeline. The cover clips are in the media pool bin "images".
- `.superpowers/brainstorm/`: mockups from planning. `roadmap-v2.html` is out of date in places. Where it disagrees with the plan, the plan wins.
