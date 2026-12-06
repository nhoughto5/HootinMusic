# The warm-up week, and www.hootinmusic.com everywhere: design

Decided 2026-12-05. A small project: one image, three posts, a way to load them early, and the address
made consistent across the campaign.

## Why

- **The warm-up week.** Hootin's Instagram, Facebook and TikTok accounts have been quiet for a long time.
  Before the story post on R−5 Mon, the artist wants a few posts that get the accounts going again and
  remind followers that Hootin exists, so the posts that matter reach people who remember them. These posts
  don't ask for anything.
- **www.** The artist wants the address written **www.hootinmusic.com** wherever people see it: "leaving out
  the www doesn't feel right". They've already fixed some of the clip endings by hand in Resolve, but not
  all of them.

## Goals, non-goals, anti-goals

- **Goals**
  - Three photo posts in the buffer week (R−6): Monday, Wednesday and Friday at 6 pm. Each shows the same
    image, the cover with "Coming soon" and www.hootinmusic.com, with a different caption each time.
  - www.hootinmusic.com everywhere the address is shown: the image, all 20 clip endings, R+1 Fri's caption
    and every bio.
- **Non-goals**
  - **YouTube.** Photo posts skip YouTube, and the artist is fine with that.
  - **The date.** The date is known by R−6, but the posts still say "Coming soon", so the story on R−5 Mon
    stays the announcement.
  - **A link or a pre-save ask** in the captions. The pre-save link is already in the bios from kickoff
    day, and R−5 Fri does the asking.
  - **A longer campaign.** It still runs about 8 weeks from kickoff day to the end of the wrap-up week.
- **Anti-goals**
  - Losing any of the artist's edits to a clip, including the endings they've already fixed by hand.
  - Breaking the Resolve scripts. Today every post in `posts.toml` has a timeline. The new posts won't,
    and `end_cards.py date` has to run cleanly in the buffer week.
  - The warm-up posts going into Metricool twice.
  - Three posts that read as the same post three times. The captions carry the variety.

## Constraints

- **Instagram's limit.** When a scheduler posts a photo, Instagram only accepts shapes from 4:5 portrait to
  1.91:1 landscape. The 9:16 end card can't be used as it is, so the image is **1080×1350**. Instagram's
  profile grid then shows it cropped to 3:4, cutting about 34 px off each side.
- **The cover's colour profile.** The cover art (`campaign/images/Hootin_MuffinMusic_Art.jpg`) carries a
  Display P3 profile. CLAUDE.md asks that the profile be kept when the cover is written out.
- **No dependence on the computer.** Metricool schedules the posts. The scripts are prep only.
- **Never the daughter.** Nothing new shows or names her. The image is the cover, which has already been
  checked.

## Approaches (picked in conversation)

- **Where the warm-up goes.**
  - **Chosen: the buffer week (R−6).** Nothing posts that week today, so the campaign gets no longer. By
    then the cover is the profile picture, HyperFollow is in every bio and the website shows *Muffin Music*.
  - **Rejected: a new week before kickoff.** The cover would go public before the bios and the website are
    ready for it, the campaign would stretch, and "Coming soon" would go stale if kickoff slipped.
- **What the posts show.**
  - **Chosen: the cover all three times, with a different caption each time.** This is the artist's pick.
  - **Rejected:** the cover followed by stills from two of the videos, and the cover followed by frames of
    the artist from the studio footage.
- **How the image is made.**
  - **Chosen: a Python script, in `cover_media.py`**, alongside the other images made from the cover.
  - **Rejected:** a 4:5 Resolve timeline exported as a still (more code, and the cover's placement would
    need working out again). Also rejected: a layered GIMP file (it needs GIMP open with the Script-Fu
    server running, and it's redone by hand if the cover changes).
- **Where www goes.**
  - **Chosen: everywhere.** That's the artist's pick. The clips are changed by script, not by hand.
  - **Rejected:** only on the new image, which would leave the first posts not matching the 20 clips.

## Design

### 1. The image

`python campaign/resolve/cover_media.py` also writes **`campaign/images/coming-soon.jpg`**, at 1080×1350.
Running it again after a cover change remakes it along with the others. The docstring and the printed list
of files say so.

`cover_media.py --coming-soon` writes only the image (my call, from the builder check). A full run also
rewrites `cover.mp4` and `cover-background.mp4`, which Resolve is using, and remaking the image shouldn't
touch them.

- **It mirrors the end card at the end of every clip** (my call), so the warm-up posts look like the
  clips that follow:
  - the cover blurred and darkened, filling the frame (`background_frame` at 1080×1350);
  - the cover itself in front, about 864 px square, centred left to right, in the lower part of the frame;
  - above the cover, the end card's three lines, in its styles from `text-styles.toml`:
    - "Muffin Music" in the `headline` style (Georgia Bold Italic, #ffa347, 104 px);
    - "Coming soon" in the `line` style (Bahnschrift SemiBold, white, 58 px);
    - "www.hootinmusic.com", also in the `line` style.
  - Each line gets a thin black outline and a soft shadow, drawn to look like Text+'s, not to match it
    exactly. The `px` sizes carry over as they are, because the image is 1080 wide like the clips.
  - The words and the cover stay inside the middle 1012 px, which survives the profile grid's 3:4 crop.
  - "Muffin Music" is there because the end card has it. The cover also says it, painted on the road, but
    that reads as part of the art.
- **Fonts** come from `C:\Windows\Fonts`:
  - Georgia Bold Italic is `georgiaz.ttf`.
  - Bahnschrift is one variable font, `bahnschrift.ttf`, set to its SemiBold variation.
  - If a font is missing, the script stops and names it. It never falls back to another font.
- **Colour (my call).** The image embeds the art's ICC profile, so the cover keeps the colours the artist
  made. The orange is then read in that profile too, which is close enough. The cover clips and the
  thumbnail stay as they are: the clips go through Resolve, and changing them isn't asked for here.
- **Who checks it.** The artist looks at the image before it goes to Drive. Claude sends them its path.

### 2. The three posts

`posts.toml` gets a new **first** week:

```toml
[[week]]
week = -6
focus = "Warm-up"
hashtags = "#newmusic #indieartist #comingsoon"
load = "kickoff"      # loaded into Metricool on kickoff day, on its own (see 3)
```

It has three posts. Each has `type = "image"`, the same `clip_url` (the share link of `coming-soon.jpg` in
`GoogleDriveSync/`), the default time of 18:00, and no `clip` table. The captions below are drafts for the
artist to rewrite. None of them has `[LINK]` or `[DATE]`.

| Post | `name` | `title` (TikTok, ≤ 90) | `caption` |
|---|---|---|---|
| R−6 Mon | Coming soon | New music, coming soon \| Hootin | It's been quiet here for a while. That's about to change.<br><br>[EP TITLE]. Coming soon. |
| R−6 Wed | Nearly there | Nearly there \| Hootin | These songs took a lot longer than planned. They're finished now, and nearly here.<br><br>[EP TITLE]. Coming soon. |
| R−6 Fri | Monday | The story starts Monday \| Hootin | On Monday: the story behind these songs, and the day they come out.<br><br>[EP TITLE]. Coming soon. |

- The Wednesday caption hints at the story without telling it. The Friday caption points at R−5 Mon.
- The file goes in `GoogleDriveSync/`, shared as "Anyone with the link" with Editor access, like the
  clips. The artist does this by hand, any time before kickoff day; Claude can't share Drive files. The
  link goes into all three posts.
- If the image is ever remade, the copy in `GoogleDriveSync/` is overwritten under the same name, never
  deleted first, so its share link keeps working. The docs say so.

### 3. Loading them on kickoff day

The clips aren't rendered until the buffer week, and Monday's post is the first day of that week. So the
warm-up has to be in Metricool before then, and it gets loaded on kickoff day, on its own.

- `build_csv.py --kickoff` builds only the weeks marked `load = "kickoff"`, into
  **`metricool-kickoff.csv`**. That's 3 posts as 6 rows: Instagram and TikTok in one row, Facebook in the
  other.
- **`build_csv.py` with no flag leaves those weeks out,** so the buffer-week import can't load them a
  second time. Its printed list ends with a line saying they were left out, and why.
- **`--test`** takes the first post of whichever set is being built, as a draft.
  - `--kickoff --test` gives R−6 Mon, a photo. It's checked for the time zone and that the image shows.
  - `--test` on its own still gives R−5 Mon, a video. In the buffer week it's checked for the video playing.
  - Both write `metricool-test.csv`.
- The existing checks apply to the kickoff set as they are. `[release]` date and link must be filled in.
  Kickoff day fills them in before this step, so that's no change.
- `metricool-kickoff.csv` matches `.gitignore`'s existing `metricool-*.csv` pattern. Check that it does.
- **The preview.** `preview.py` shows the R−6 posts like any other image post: the Drive thumbnail, the
  caption, and the ready check. It has to cope with a post that has no `clip` table.

### 4. The Resolve scripts skip photo posts

Adding R−6 changes nothing in Resolve.

- **`build_timelines.py`** builds no timeline for an image post, and makes no folder for a week that only
  has image posts. The existing week folders keep their names ("1 R-5 The story" and so on), so the
  folder numbers count only the weeks that have clips.
- **`end_cards.py`** (`post_timelines` and `pick_posts`) leaves image posts out. `add`, `date`, `cover`
  and the new `www` (5) never look for an "R-6 Mon - Coming soon" timeline. `--only "R-6 Mon"` stops,
  saying it's a photo post with no clip.
- **`website_tail.py`** finds R+1 Fri by its label and shouldn't be affected. A test should show it.
- Every changed behaviour gets a test, in the existing `campaign/resolve` suite.

### 5. www.hootinmusic.com everywhere

- **A new `end_cards.py www`** works the same way `date` does:
  - **What changes:** in each campaign clip's timeline, every "hootinmusic.com" in a Text+ title that
    isn't already "www.hootinmusic.com" gets "www." put in front. If the letters are all capitals, it
    gets "WWW." instead. The rest of each title stays exactly as it is.
  - **Which timelines:** the 20 posts' own timelines only, not the Backups or Reference timelines.
  - **Already right:** timelines the artist has fixed are reported as already right and left untouched.
    They aren't backed up either.
  - **Backups:** each timeline that will change is backed up first, as `"<name> (before www)"` in
    `Campaign timelines/Backups`.
  - **Checks:** it refocuses each timeline, reads every change back, and stops if one didn't take, naming
    the backup.
  - **Output:** it lists every change, longest line first, and supports `--dry-run` and `--only LABEL`.
  - **Two safety checks** (my calls, from the builder check):
    - It names any of the 20 timelines with no address line at all, so a missing ending isn't silently
      skipped.
    - A line whose address already has "www." in front, in any capitals, never gets a second one.
- **`WEBSITE` becomes "www.hootinmusic.com"**, so `add` writes www after a rebuild. The docstring's
  examples say www too.
- **After the www run:**
  - `end_cards.py date` still works. It only touches date lines; a test shows it.
  - `website_tail.py --dry-run` on R+1 Fri still says it already has the website. Its done check compares
    item names and positions, not words. Check it on the live run.
- **Fit.** "www.hootinmusic.com" at 58 px is about 600 px wide on a 1080 frame, well inside the area
  clear of Instagram's and TikTok's buttons. Still check the longest line in Resolve.
- **The live run** on "Hootin EP clips" happens only after the artist says go, with Resolve open on that
  project and the artist not mid-edit. It's a dry run first, then the real run, then a read-back of every
  website line.
- **The captions.** R+1 Fri's last line becomes "Everything else I've made is at www.hootinmusic.com: two
  albums, five singles and the jam sessions."
- **By hand, written as www.hootinmusic.com** (in the plan's kickoff-day and wrap-up steps):
  - Instagram's second bio link;
  - Facebook's website field;
  - YouTube's channel links;
  - TikTok's bio text;
  - after R+1 Fri, the first bio link everywhere.
- **The website's own source** shows no bare "hootinmusic.com" (checked), so the site doesn't change.

### 6. The docs

- **`campaign/marketing-plan.md`**
  - A new decision, "The warm-up week" (2026-12-05), with the why.
  - "The cover at the end of every clip" no longer says there are no posts with just the art. It now
    says: except the three warm-up posts.
  - "The date and website on screen" uses www.
  - The Phase 1 checklist gets: make the warm-up image, check it, and put it on Drive.
  - The kickoff-day list gets: load the warm-up posts (`--kickoff --test`, check, delete, then
    `--kickoff`), before R−6 Mon at 6 pm.
  - The buffer week becomes "the three warm-up posts go out; nothing else posts".
  - The roadmap gets an R−6 row.
  - The work table and the "Cadence" call are updated to match.
  - Every address shown to people becomes www.hootinmusic.com.
- **`campaign/content-calendar.md`**
  - An R−6 section: nothing to do by hand except, optionally, reply to comments.
  - The wrap-up's bio step uses www.
- **`campaign/metricool/posts.toml`**
  - The header comment documents `load`.
  - The clip rules' "The date and hootinmusic.com close every clip" uses www.
- **`CLAUDE.md`**
  - `cover_media.py` also makes `coming-soon.jpg`.
  - `end_cards.py www`, and `build_csv.py --kickoff`.
  - Photo posts have no timeline, and the Resolve scripts skip them.
- **Earlier design docs** are records, so they stay as they were.

## Left to the builder

- The image's exact positions and spacing, and how the outline and shadow are drawn.
- The test names, and how the image test checks what it checks.
- The exact wording of the scripts' messages, in the style of the existing ones.
- `build_csv.py` has no tests yet, so its new behaviour gets a new `campaign/metricool/test_build_csv.py`.
- Whether `--only` with a photo post's label reuses the "No post is labelled" message or gets its own.
