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
- The release date is **Friday, February 19, 2027** (picked 2026-12-07). It's in `[release]` in `posts.toml`. The first warm-up post goes out Monday, January 4.
- **Clips:** each post's `clip` table in `posts.toml` holds the clip: its parts, its timed on-screen text (`text`) and steps. Claude builds each clip as a Resolve timeline from that table, and the artist reviews and tweaks it. The artist has since edited every timeline, so the timelines, not `text`, now hold each clip's final on-screen text. Finished clips go to Google Drive, and each share link goes in that post's `clip_url`. The Spotify Canvas is done: one loop for all four songs, made by the cover's artist (`videos/canvas/`, see the plan's Phase 1).
- **Preview:** `python campaign/metricool/preview.py` serves a live page of every post, with its clip instructions, a player for each part with the on-screen text drawn over it, each photo post's image from `campaign/images/`, and a ready check. Once a clip is rendered into `GoogleDriveSync/`, the finished clip plays at the top of its card, beside the captions, with the cutting instructions folded under "How it was cut"; the page reloads when a clip is re-rendered. It reloads when `posts.toml` changes, but a change to `preview.py` itself needs a restart. Use Chrome or Edge, because VS Code's built-in browser can't play MP4s.
- **Feed posts:** [campaign/metricool/posts.toml](campaign/metricool/posts.toml) is the only place captions live. `build_csv.py` next to it turns them into Metricool's import CSV. Run it with `--test` for a one-post draft file. Weeks marked `load = "kickoff"` (the R−6 warm-up) are built only with `--kickoff`, on kickoff day, and the normal build leaves them out. Its tests run with `python -m unittest discover -s campaign/metricool`.
- **Photo posts** (`type = "image"`, the three R−6 warm-up posts) have no clip and no Resolve timeline. `build_timelines.py` and `end_cards.py` skip them, and the week folders count only weeks with clips.
- **Everything else:** [campaign/content-calendar.md](campaign/content-calendar.md) holds the weekly by-hand tasks, Story ideas, and the website, profile and YouTube copy.

### Rules that never bend

- **Never use the daughter's name or any image of her.** That includes partial shots, silhouettes and ultrasounds. The repo is public, so her name must never appear in any file here either. The story stays at the conservative level set out in the plan unless the artist loosens it.
- **Official platform tools and APIs only.** No scraping, no auto-like or auto-comment bots, no automated DMs.
- **Nothing in the live campaign may depend on the artist's computer being on.** Local scripts are fine for prep only.
- **The budget is $200 total.** DistroKid's own plan is outside it.

### Tools and accounts

- **Metricool:** schedules every feed post to Instagram, Facebook, TikTok and YouTube.
- **DistroKid:** distribution, plus the HyperFollow link used everywhere.
- **YouTube Studio:** the release-day Premiere.
- **Spotify for Artists:** the song pitch and Canvas loops.
- **Meta Ads Manager:** the R−5 story-post boost (followers only) and release-week boosts.
- **Accounts:** Instagram and YouTube are Hootin accounts, and Facebook is the Hootin Page. The older HootinMusic is a personal profile, which Metricool can't post to; it shares the key posts by hand. TikTok is the artist's personal account.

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
  - `npm run preview:launch` and `npm run preview:release`: *Muffin Music* five days before its February 19 release, and on release day.
  - `npm test` and `npm run test:build`: the unit tests, and the build tests. If every test file fails with "Vitest failed to find the current suite", Vitest's cache has gone stale: delete `node_modules/.vitest-cache` and run them again (happened 2026-12-06).
  - `npm run playlists`: the channel's playlist IDs.
- **Deploy:** GitHub Actions (`.github/workflows/site.yml`) builds every push. On `master` it also deploys to GitHub Pages.
  - It rebuilds every hour, so new playlist videos appear, and "Pre-save" switches to "Listen" on release day by itself. A small script on the page makes the same switch in visitors' browsers in case a build is late.
  - GitHub pauses the hourly schedule after 60 days without a commit. Re-enable it in the Actions tab.
- **The old site** stays on the `gh-pages` branch for a week after launch, as a fallback: set Settings → Pages → Source back to that branch to restore it. After that week, delete `gh-pages` and the old dependabot branches.

## Folder

- `src/`, `public/`, `scripts/`, `tests/`, `.github/`, `astro.config.mjs`, `package.json`: the website (committed).
- `docs/superpowers/`: the website's design and build plan.
- `campaign/marketing-plan.md`: the plan.
- `campaign/content-calendar.md`: by-hand tasks week by week, plus the profile, website and YouTube copy.
- `campaign/youtube-videos.md`: the four music videos' YouTube titles, descriptions (with the lyrics) and settings, ready to paste.
- `campaign/recording-guide.md`: how the artist sets up and records the posts they record themselves (room, lights, camera, sound).
- `campaign/metricool/`:
  - `posts.toml`: the feed posts.
  - `build_csv.py`: builds the import CSV.
  - `preview.py`: the live preview page. It reuses `build_csv.py`'s checks.
  - `template.csv`: the header row of Metricool's import template. If Metricool changes its template, replace this file.
  - The generated `metricool-*.csv` files also go here.
- `campaign/lyrics/`: the lyrics for all four songs, exactly as the artist wrote them.
- `campaign/images/`: the cover art (`Hootin_MuffinMusic_Art.jpg`), plus the cover clips, the Premiere thumbnail and the warm-up image (`coming-soon.jpg`) `resolve/cover_media.py` makes from it, and the Facebook and YouTube banners (`banner-facebook.jpg`, `banner-youtube.jpg`) from `resolve/banners.py`.
  - The cover carries the title "MUFFIN MUSIC", painted on the road; the artist added it on 2026-12-05.
  - `Hootin_MuffinMusic_Art.xcf` is its layered GIMP file. It holds the two words, each with a wear mask, plus hidden flat copies of the words for retyping.
  - `Hootin_MuffinMusic_Art_no-title.jpg` is the Fiverr original, with only "HOOTIN" on it.
- `campaign/gimp/`: the GIMP side of the cover. Claude drives the artist's open GIMP 3 through its Script-Fu server. The artist starts it from Filters → Development → Script-Fu → Start Server…, with IP 127.0.0.1 and port 10008, and it stops when GIMP closes.
  - `sf.py` sends one Script-Fu expression to that server.
  - `title_on_road.py IMAGE_ID` lays the title on the road in that image, tilted with the road's perspective, then wears it.
    - A rerun replaces both title layers, including any hand painting on their masks.
    - The values in it, with seed 7, made the current cover.
    - After changing the cover:
      1. Save the `.xcf`.
      2. Have GIMP export a flattened PNG. Write the JPG from it with Pillow: `quality=97, subsampling=0, dpi=(300, 300)`, plus `icc_profile` taken from the no-title original, which is Display P3. GIMP's PNG export drops the profile, and Pillow's defaults are quality 75 at 4:2:0, which softens the yellow edges.
      3. Run `cover_media.py` again.
      4. In Resolve, use Replace Clip on `cover.mp4` and `cover-background.mp4`.
      5. Overwrite `coming-soon.jpg` in `GoogleDriveSync/` with the new one, under the same name and without deleting it first, so the warm-up posts' share link keeps working.
    - Never work in a GIMP window opened straight from `_no-title.jpg`. Duplicate it first, so it can't be overwritten.
    - Its tests run with `python -m unittest discover -s campaign/gimp`.
- `campaign/resolve/`: the Resolve side of the clips.
  - `build_timelines.py` builds every post's timeline from `posts.toml`, with Resolve open on the campaign project. It never touches a timeline that already exists, unless that post is named with `--rebuild`. The artist may have edited it, so rebuild only when asked.
  - `end_cards.py` puts the date and website at the end of every clip, in the artist's edited timelines. `add` put "Coming soon" and the address there (done 2026-12-03); it now writes www.hootinmusic.com. `www` puts "www." in front of every bare "hootinmusic.com" in the clips, leaving lines that already have it, and backs up only the clips it changes, as "(before www)" (done 2026-12-05: 15 changed, 5 the artist had already fixed). The artist has since lengthened the cover ending in 10 clips (R−5 Mon to R−3 Fri, and R−1 Mon). `cover --dry-run` reports those as "an earlier run stopped part way", but they're deliberate edits: never restore them from "(before cover)", which would throw the edits away. `date` turns every "Coming soon" into the date from `posts.toml` (done 2026-12-07, with R−2 Fri's and R−3 Fri's headline cards then refitted by hand; see the plan's buffer week). Both back up each timeline first; `--dry-run` shows what would change, and `--only LABEL` (like "R-5 Mon", with a plain hyphen) does one clip. `cover` put the cover under the end card's words for the same last 2 seconds (done 2026-12-04). It opens a "cover background" and a "cover" track right above the footage by moving every track above it up two, so a clip's track numbers changed then. It's the same size and place in every clip; Resolve applies Tilt at 1080/1920 on these vertical timelines, which `COVER_TILT` allows for. After a `build_timelines.py --rebuild` of a clip, run `end_cards.py add --only LABEL` again, then `cover --only LABEL`, and `date` too if the date is already in. `cover` refuses a clip that doesn't match its "(before cover)" backup, so first delete or rename that clip's old backup in Backups. If a `cover` run stops part way, it says how to restore the clip from its backup. Its tests run with `python -m unittest discover -s campaign/resolve`.
  - `cover_media.py` makes the two 2-second cover clips, the 16:9 Premiere thumbnail and the 1080×1350 warm-up image `coming-soon.jpg` in `campaign/images/` from the cover art. Run it again only if the cover changes. `--coming-soon` makes only the image, leaving the clips Resolve uses alone. The image needs Windows' Georgia and Bahnschrift fonts, and keeps the art's colour profile.
  - `banners.py` makes the Facebook Page's cover photo (`banner-facebook.jpg`, 1640×624) and the YouTube channel banner (`banner-youtube.jpg`, 2560×1440) in `campaign/images/`: the cover in the middle, over the four songs' stills, blended, blurred and turned the cover's night-sky blue (the artist's pick, 2026-12-07). The stills are the favourite card's moments, taken from the `Horizontal/` videos. Both are converted to sRGB. Run it again only if the cover or the stills change. It needs ffmpeg. Its tests are in `test_banners.py`.
  - `render_clips.py` renders every post's timeline into `GoogleDriveSync/` as "<timeline name>.mp4" (all 20 done 2026-12-07). Resolve renders to `videos/renders/` first, at its own H.264 quality: Resolve 21's scripting refuses every `VideoQuality` value, and can't set the AAC bitrate, which defaults to 320. ffmpeg then copies the picture, re-encodes the sound to AAC at 120k (ffmpeg overshoots, so 128k came out at 131), moves the index to the front and drops Resolve's timecode track. ffprobe checks each file against Meta's limits and the timeline's frame count, and a file that fails stays out of Drive. A file already in `GoogleDriveSync/` is overwritten in place, never deleted first, so its share link survives. Re-render one clip after an edit with `--only LABEL`; `--dry-run` lists what it would render. Its tests are in `test_render_clips.py`.
  - `level_sound.py` levels the self-recorded sound into `videos/SelfRecorded/Levelled/`, which `[sound]` in `posts.toml` points at. Run it again only if a recording changes.
  - `website_media.py` makes `videos/website/Website_Vertical.mp4` from the phone's screen recording of the site: tall, silent, the whole scroll sped up to 6 seconds plus a 2-second hold. Run it again only if the recording changes.
  - `website_tail.py` puts that clip into R+1 Fri's edited timeline, between the thank-you and the ending, once (done 2026-12-05). It backs the timeline up first as "(before website)", moves the ending 8 seconds later untouched, adds the website's text from `posts.toml`, carries the music bed on A2 on under it, and skips a timeline that already has the website. After a `build_timelines.py --rebuild "R+1 Fri"` the website is already part of the build, so don't run it then. R+1 Fri's music bed, `FasterThanSlow_NoVox_mastered_chrorus.wav`, is in `videos/audio/`. The artist has since lengthened R+1 Fri's ending (to 833 frames, then 875 on 2026-12-07), so `--dry-run` reports it as not the way the script left it. That's a deliberate edit: never restore it from "(before website)".
  - `favourite_card.py` is R+1 Tue's opening card: "Which one's your favourite?" over the four songs, by name, in a 2×2 grid of stills on the blurred cover (artist's call, 2026-12-06: no numbers on the card).
    - `make` writes `videos/cards/Favourite_Card.mp4` (2.5 s, silent) and a `.png` with the question drawn on, for checking. Each song's still is 1 second into its section, or as `STILLS` says.
    - `add` put it into the edited timeline (done 2026-12-06):
      - it backs the timeline up first as "(before card)" and moves everything 60 frames later, untouched;
      - it puts the card on V1, with Faster Than Slow's music from 1:13.5 linked on A1, so the music runs straight into the first section at 1:16;
      - the question is a Text+ headline at `y` 0.87, with no fade-in;
      - it skips a timeline that already has the card.
      - The artist has since edited R+1 Tue: Faster Than Slow's sound is now one clip under the card and the first section, and the timeline runs 831 frames. So `add --dry-run` reports it as not the way the script left it. That's deliberate: never restore it from "(before card)".
    - After a `build_timelines.py --rebuild "R+1 Tue"` the card is already part of the build (it's R+1 Tue's first part in `posts.toml`, with its `[sound]`), so don't run `add` then.
  - `text-styles.toml` holds the on-screen text style. A `text` entry in `posts.toml` can set its own `y`.
- `campaign/videos/`: the four finished music videos, in `Horizontal/` (16:9) and `Vertical/` (9:16). They're the same edits, with identical lengths, so clip times work on both. Clips are cut from `Vertical/`. The artist's own footage for the campaign goes in `SelfRecorded/`, and each file is named in `[videos]` in `posts.toml`. `website/` holds the phone's screen recording of the site, and the tall clip `website_media.py` makes from it for R+1 Fri. `cards/` holds R+1 Tue's opening card from `favourite_card.py make`. `canvas/` holds the Spotify Canvas the cover's artist made (`MuffinMusic_Canvas.mp4`, 8.03 s) and the copy trimmed to exactly 8.00 s for upload (`MuffinMusic_Canvas_8s.mp4`). `audio/` holds the Faster Than Slow mixes the clips use: the master, plus the no-vocal verse and chorus beds under R−5 Mon and R+1 Fri. They're unreleased masters, which is one more reason `videos/` is never committed.
- **Every file "Hootin EP clips" uses lives inside this folder** (all 19 since 2026-12-07, when the three WAVs moved here from Downloads and were relinked). Resolve links to files where they were when imported and never copies them, so put new media in `campaign/videos/` before importing it, never import straight from Downloads.
- `campaign/GoogleDriveSync/`: Google Drive for desktop syncs this folder to Drive. Finished clips go here, and each one's share link goes in its post's `clip_url`. Deleting a file here deletes it from Drive too, which breaks any post that links to it.
- **DaVinci Resolve Studio 21** is installed and the artist edits in it. External scripting works from here: set `RESOLVE_SCRIPT_API` and `RESOLVE_SCRIPT_LIB`, add `Modules` to the path, and call `scriptapp("Resolve")` while Resolve is running. The API docs are `DaVinciResolveScript.pyi` and `README.md` in `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\`. Never modify the artist's existing projects (FasterThanSlow, Old_Glitch, Stay_Deranged, Seasons and others). Work only in projects made for the campaign. In the campaign project, "Hootin EP clips", every timeline Claude makes goes in the media pool folder "Campaign timelines": a numbered sub-folder per week, plus "Reference" for "Text style F" and the Stay Deranged session, and "Backups" for the copies `end_cards.py` makes before it changes a timeline. The cover clips are in the media pool bin "images".
- `.superpowers/brainstorm/`: mockups from planning. `roadmap-v2.html` is out of date in places. Where it disagrees with the plan, the plan wins.
