# Hootin website refresh: design

Date: 2026-11-30. Status: draft for the artist's approval. A builder check has been done, and its questions are answered below.

## Why

www.hootinmusic.com is Hootin's home base, and it has gone stale:

- **Content.** It was last deployed in October 2023. The home page still leads with the single *Aptitude* (2023), and `/music` is a live page of placeholder "Lorizzle ipsum" text.
- **Tooling.** It's Gatsby 2 with node-sass 4, from 2020, and neither runs on the Node 20 installed here. Even a one-line change would mean fixing the tooling first.
- **Weight.** The home page banner is a 12 MB PNG, and the images total about 60 MB. Most visitors arrive on a phone, from Instagram or Facebook.
- **The campaign needs it.** The *Muffin Music* EP campaign (`campaign/marketing-plan.md`) puts a release page on the site on kickoff day. The artist chose to launch the new site that same day (see "Launch"), so the refresh has to be finished and proven before then.

The artist wants it kept simple and given a holistic cleanup: the home base for the Hootin music persona, with the press section and the Streams and 30 Minute Jams pages kept.

## Goals

- **One home base:** the latest release, every release, videos, streams, 30 Minute Jams, and press.
- **Videos come from YouTube playlists.** Putting a video in a playlist on YouTube is how it gets on the site. Nobody edits code to add a video.
- **Releases come from one small data file.**
- **Fast on a phone.**
- **It serves the campaign:**
  - A release block with the DistroKid HyperFollow button.
  - "Pre-save" switches to "Listen" on release day by itself.
  - Shared links show the cover.
- **Hands-off.** GitHub builds and deploys the site, on every push and on a daily schedule. Nothing depends on the artist's computer being on, which is a standing campaign rule.

## Non-goals

- A blog or news section. The release block on the home page serves as the announcement the campaign calls for.
- A mailing list, a shop or merch, comments, analytics, or tracking.
- Keeping any of the Gatsby, React or Bootstrap code.

## Anti-goals (a failure even if it works)

- **The artist's daughter.** Her name, or any image of her (including partial shots, silhouettes and ultrasounds), appears anywhere on the site or in the repo. The repo is public. The site carries only the story already approved for the campaign, word for word.
- **Unofficial access.** YouTube is read any way other than its official API or feeds: no scraping.
- **Fragility.** The site breaks because of the local machine's toolchain, or needs a redeploy by hand on release day.
- **Broken links.** Old links stop working: `/videos`, `/streams` and `/30MinuteJams`.

## Constraints

- **Repo:** `nhoughto5/HootinMusic`, public. The site lives at the repo root, beside `campaign/`, which it must not touch. The commit rules are in `CLAUDE.md`. In particular, `campaign/videos/` and `campaign/GoogleDriveSync/` are never committed.
- **Hosting:** GitHub Pages, with the custom domain www.hootinmusic.com (currently set in `src/CNAME`). Free.
- **Budget:** the campaign's $200 total doesn't stretch to hosting costs. Everything here must be free: Pages, Actions, and YouTube's API quota.

## Approaches considered

| | Approach | Trade-off |
|---|---|---|
| A | Upgrade Gatsby 2 to 5 | Keeps the React code, but it's three major versions, so nearly every file changes anyway. Gatsby has barely moved since 2023. That's about a thousand packages for a five-page site. |
| **B** | **Rebuild in Astro (chosen)** | A current, widely used tool for small content sites. It outputs plain HTML, so pages are fast, and it optimises images itself. It's still Node and npm, but CI builds with a pinned version, so skipped updates don't break anything. |
| C | Rebuild as a small Python generator (Jinja and Pillow) | The fewest moving parts, in the artist's language. But the conveniences become hand-written code, and it's less standard. |

The artist chose **B**. Claude had recommended C. The artist preferred a standard web tool.

## Decided

### Look: "Record sleeve"

The artist chose this over "After dark" and "Cover-led". The mockup is `.superpowers/brainstorm/1503-1796103986/content/visual-style.html`, option B; it's local only.

- **Paper:** a warm cream background (`#f2ead9`) with a faint dot texture. Ink text (`#2b2520`), a muted brown for secondary text (`#6b5f52`), and a rust accent (`#b64223`).
- **Type:**
  - Headings in **Fraunces** (600). Track names and press names are in Fraunces italic.
  - Body text in **Work Sans**.
  - Labels, the nav, dates and section titles in **Courier Prime**, uppercase and letter-spaced.
- **Covers look like prints:** a white border, a soft shadow, and the hero cover tilted slightly.
- **Rules and button:** sections are divided by a double rule in ink. The button is rust with cream text, nearly square corners, and uppercase.
- **Logo:** the existing colourful owl icon (`hootinowl2_icon.png`) beside the word "Hootin" in the nav.
- **Phone first.** On a desktop it's a centred column, with the cover and thumbnail grids widening.

### Pages (the addresses stay the same)

- **`/` Home.** In order:
  1. **Nav:** owl and "Hootin", then Music, Videos, Streams and 30 Minute Jams.
  2. **Latest release block:**
     - A label ("New EP" or "New single") and the cover.
     - The title, then a line with the song count and the date: "Out Friday, [date]" before release, "Out now" after.
     - The story text, the button, and a line under it: "Spotify, Apple Music, YouTube Music, Amazon Music and more".
     - The track list, with featured credits.
  3. **"More music":** two shelves, each cover captioned with its year and linking to its entry on `/music`. *Albums* has every album and EP, and *Singles* has the four newest singles. The latest release isn't repeated. (Changed 2026-12-01, after the artist's review: a single row of "the next four releases" would have shown only singles.)
  4. **"Videos":** the two newest videos from the Videos page's playlists, linking to `/videos`.
  5. **Press:** Drop The Spotlight, Nataliez World, On Magazine and The Phoenix Remix. The old home page also had Evolution 1079, Volatile Weekly and The Musical Hype, but those pages are gone or no longer about Hootin, so the artist dropped them (2026-12-01).
  6. **Footer:** Instagram (`instagram.com/hootinmusic`), Facebook (`facebook.com/hootinMusic`), TikTok (`tiktok.com/@nhoughton`) and YouTube (`youtube.com/@hootinmusic`). Twitter is dropped.
- **`/music`.** Every release, newest first: cover, title, type, year, links (Spotify, Apple Music, and others where known), and credits, plus the track list. An album's or EP's YouTube playlist is a plain "YouTube" link beside its store links, not a grid of its videos (changed 2026-12-01, the artist's call).
  - Below the releases is a **"Singles" section**: the Singles playlist's videos.
  - That's the only place Sign Here appears. It's on YouTube but not on Spotify or the other services, so it isn't a release entry. The *Exit Conditions* credits move here from today's home page: Brin Porter, Kevin Brown, Martha Goddard and Ian Crowe, with the line about recording at home in Vancouver.
- **`/videos`.** One section per playlist, in this order:
  1. Muffin Music. This playlist doesn't exist yet. It shows once it has public videos, and it's hidden while empty.
  2. Loops.
  3. Mister Creant.
- **`/streams`.** The Live playlist.
- **`/30MinuteJams`.** Today's intro line ("30 Minute Jams is a series where I give myself 30 minutes to write and record a quick track"), then the 30 Minute Jams playlist.
- **404 page.**

Each video shows as a thumbnail with a play mark. Tapping it swaps in the YouTube player (`youtube-nocookie.com`) and starts it. No player loads until tapped.

### YouTube playlists (the artist's channel, @hootinmusic)

| Playlist | ID | Used on |
|---|---|---|
| The Sinclair Session | `PLJzkwQ6ijj6k` | Music (first album) |
| Exit Conditions | `PLLNoaX2PYOknl5siWo4Vu5K8m9JlX5f4x` | Music (second album) |
| Singles | `PLLNoaX2PYOkm_V2pzduYJ8dcno8MfTN72` | Music (its own "Singles" section; includes the YouTube-only Sign Here) |
| Loops | `PLLNoaX2PYOklLxZmD4HshnNlcttupcX3v` | Videos |
| Mister Creant | `PLLNoaX2PYOkmQz9cxU8Ng8J7A8Sj5Oa-Z` | Videos (ad-hoc tracks; this will grow) |
| Live | `PLJQ1LPoYx84A` | Streams |
| 30 Minute Jams | `PLLNoaX2PYOkm_KwKF7qRt2_tGXQZDH2oe` | 30 Minute Jams |
| Shorts | `PLBuM-SrxMOe0` | Not used: old promos |
| Muffin Music | not made yet | Videos and Music, once public |

Two of the IDs are in the short form YouTube shows on the channel page. Check that the API accepts them, and use the long form if it doesn't.

The artist will take "Test Stream" out of Live.

### Data

- **Releases file.** One entry per release:
  - Basic details: title, type (album, EP, single), release date, cover image, and story or blurb (optional).
  - Tracks, with any featured artist.
  - Links: Spotify, Apple Music, any others, and the HyperFollow link for *Muffin Music*.
  - The playlist ID, for an album or EP. Singles have no videos in their entry, because their videos are in the Singles section.
  - Credits (optional).

  The newest release with a date is the home page's latest release. An entry without a date is a draft and never shows. *Muffin Music* sits there as a draft until kickoff day, when the artist (with Claude) fills in its date and HyperFollow link and pushes.

  **Aptitude** (ft. Sandy Beach, 2023) is the newest release that's already out, so it leads the "Singles" shelf and comes after *Muffin Music* on `/music`. The singles came out on The Animal Farm, a London label that has since closed; DistroKid re-added them on 2026-10-01, but each keeps its original release date. Every release that's out has its own HyperFollow link.

  *Claude's calls:*
  - **Every release has one main link.** That's its DistroKid HyperFollow page where there is one, and Spotify otherwise. The button and the "Spotify, Apple Music… and more" line use it.
  - **The label** says "New EP" or "New single" for 90 days after a release, and "Latest release" after that.

  *Muffin Music*'s entry:
  - **Tracks:** Faster Than Slow, Old Glitch, Stay Deranged, Seasons (ft. Nicole Smith).
  - **Story:** "Before my daughter was born, I was finishing four songs. The plan was to put them out when she arrived. She showed up six weeks early, and the songs waited. They're finally done." This text comes from `campaign/content-calendar.md`.
- **Playlists file.** Which playlists appear on which page, in order, with their section titles.

### "Coming soon" art

The artist wants the home page to show *Muffin Music* as coming soon. The approach is Claude's call: the site makes this from the cover itself, so it needs no extra art.

- **On the cover:** before release, the hero cover print carries a rust ink stamp in Courier Prime reading "Coming [weekday, month day]". On release day it becomes "Out now". This follows the Record sleeve look.
- **For shared links:** each build generates the preview image, 1200 × 630. It shows the cover with "Muffin Music" and "Out [date]" before release, or "Out now" after, in the site's type and colours. Shared links on Facebook and Messenger then carry the coming-soon message too. How it's generated is left to the builder.
- **Other options:** the artist could have the Fiverr cover artist make a separate "coming soon" piece instead, at extra cost. If one arrives, it replaces the stamp.

### Release-day switch

- **Before the release date:** "Pre-save" and "Out [weekday, month day]".
- **On or after it:** "Listen" and "Out now".
- **How:** the build decides by comparing the date in the artist's time zone (America/Vancouver) with the release date.
- **Schedule:** the site rebuilds every hour (Claude's call). Actions minutes are free for public repos, and each build costs about 10 of YouTube's 10,000 free daily API units. So the switch happens within an hour of midnight, and videos appear within an hour of going public, whatever time the Premiere is.
- **A backup in the browser** (Claude's call). The page also carries a few lines of script. If the visitor's date is on or after the release date, the script shows "Listen" and "Out now", even if that day's builds were late or failed. GitHub's schedules can run late.
- **The button** always uses the same HyperFollow link, which DistroKid itself switches from pre-save to listen.
- **Known limit:** GitHub pauses scheduled workflows in a public repo after 60 days with no commits, and emails the owner. Re-enabling is one click in the Actions tab. During the campaign the repo is active, so this only matters in quiet stretches, when new playlist videos would wait for the next push.

### Reading YouTube

- **API:** the official YouTube Data API v3 (`playlistItems.list`, every page), using a free API key stored as the GitHub secret `YOUTUBE_API_KEY`. Only public videos are kept, so scheduled and private ones are skipped.
- **Thumbnails:** YouTube's own (`i.ytimg.com`), lazy-loaded.
- **Upcoming videos are hidden** (Claude's call). Scheduled Premieres and upcoming live streams count as public once they're set up. So a second call (`videos.list`, `liveBroadcastContent`) filters them out, and a video only shows once it has played. *Muffin Music*'s Premiere, set up on kickoff day, won't sit on the site as a countdown for six weeks.
- **A playlist that's missing, private or empty counts as empty** (Claude's call). Its section is hidden, and the build log notes it. This means a private Muffin Music playlist can't block the kickoff push or the release-day switch.
- **In CI, fail rather than fake it:** a real failure to read YouTube fails the build, and the live site stays as it was. That covers a network error, a bad key, or running out of quota.
- **Locally, with no key:** fall back to the playlist's public feed (`/feeds/videos.xml?playlist_id=`). It's official too, but limited to the newest 15 videos, so the artist can preview without a key.

### Build and deploy

- **Workflow:** a GitHub Actions workflow (`.github/workflows/`) builds the Astro site and deploys it to Pages. It runs:
  - on every push to `master` that touches the site,
  - on the twice-daily schedule,
  - by hand, from GitHub.
- **Node is pinned** to a current LTS release.
- **What the artist does once:**
  - Switches Pages to deploy from GitHub Actions. It currently serves the `gh-pages` branch.
  - Creates the API key and adds the secret.
  - Keeps the custom domain set in Pages settings.
- **The work is done on a branch.** The live site stays as it is until that branch is merged and Pages is switched. After the new site is live, the `gh-pages` branch and the old dependabot branches can be deleted.

### Launch (the artist's call: kickoff day)

**Changed 2026-12-02:** the artist chose to launch as soon as the site was finished. Until kickoff it leads with Aptitude, and *Muffin Music* stays a draft. Kickoff then only adds *Muffin Music* (its cover, date and HyperFollow link), as a normal push to `master`. The original plan, below, is kept for the record.

The new site goes live on the day the campaign starts, with *Muffin Music* on top from its first minute.

- **Before kickoff:**
  - The branch is finished, and the artist has reviewed it locally.
  - CI has built it from the branch, with a build-only job that doesn't deploy. That proves the build, the API key and the YouTube reads before the day.
  - *Muffin Music*'s entry is ready except for its date and HyperFollow link.
- **On kickoff day, first thing, before the posts are loaded:**
  1. Fill in the date and link.
  2. Merge the branch.
  3. Switch Pages to GitHub Actions.
  4. Check the live site on a phone.
- **If anything goes wrong,** switching Pages back to the `gh-pages` branch restores the old site at once, so the rest of kickoff isn't blocked.

### Link previews and housekeeping

- **Every page has:**
  - its own title and description,
  - Open Graph and Twitter-card tags,
  - the latest release's cover as the preview image,
  - a favicon made from the owl.
- **A sitemap.**
- **Images:** optimised at build time. Every unused image goes, including the old banners (the old files stay in git history).
- **Removed:**
  - The Gatsby files and the template's leftovers: its README, and the "gatsby-starter-react-bootstrap" app name.
  - Bootstrap, styled-components, Font Awesome, node-sass and the `gh-pages` package.

### Docs to update when it's built

- **`CLAUDE.md`, the Website section:** the stack, how deploys happen, where releases and playlists live, and that the site rebuilds daily.
- **`campaign/marketing-plan.md`:**
  - The website row in the Tools table, which currently says changes only go live when deployed.
  - The Phase 1 checklist: "the new site is finished and its branch builds in CI".
  - The kickoff steps: the launch steps above.
- **`campaign/content-calendar.md`:**
  - The "News post" item becomes the home page's release block.
  - The optional "add the four YouTube videos and redeploy" release-day step becomes "put them in the Muffin Music playlist ahead of time".

## Left to the builder

- The project structure and component breakdown, and which Astro integrations to use.
- How the fonts are loaded. Self-hosting is preferred over the Google Fonts CDN, so visitors aren't tracked.
- The desktop layout details, spacing, and the exact texture.
- The format of the releases and playlists files (JSON, YAML or a content collection), as long as the artist can edit them by hand.
- How the YouTube fetch is cached during one build, and how to test it.
- Whether to check that the press links still resolve, and how.

## Still needed from the artist

- **The list of releases** for the Music page:
  - Title, type and date.
  - Store links. The Spotify and Apple Music artist pages are already known: `open.spotify.com/artist/0ncw0A7qZrFgdErqI7c1SU` and `music.apple.com/us/artist/hootin/1540209406`.
  - Covers.
- **A YouTube API key** (about 10 minutes in Google Cloud), and the Pages setting switch.
- **The *Muffin Music* cover**, which a Fiverr artist is making.
