# R+1 Tue "favourite" card: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** R+1 Tue's clip opens on a 2.5-second card asking "Which one's your favourite?" over the four songs, numbered, in a 2×2 grid, with Faster Than Slow's music leading into the first section.

**Architecture:**
- A new script, `campaign/resolve/favourite_card.py`, with two commands:
  - `make` builds the card picture with Pillow, from one still per song taken with ffmpeg over the blurred cover. It writes the picture as a silent 60-frame clip, plus a PNG with the question drawn on it for the artist to approve.
  - `add` puts the card into the artist's edited "R+1 Tue - Your favorite" timeline, the way `website_tail.py` added the website:
    1. backs the timeline up;
    2. moves everything 60 frames later;
    3. adds the card's picture, its sound and the question;
    4. checks the result.
- `posts.toml` describes the card as R+1 Tue's first part, with a `[sound]` entry that takes Faster Than Slow's music from 1:13.5, so a rebuild and the preview both include it.

**Tech Stack:** Python 3 stdlib with `unittest` and hand-written fakes, Pillow, ffmpeg/ffprobe, and the DaVinci Resolve 21 scripting API.

**Spec:** [docs/superpowers/specs/2026-12-06-favourite-card-design.md](../specs/2026-12-06-favourite-card-design.md)

## Global Constraints

- **Git:** never run any git command, read-only ones included (CLAUDE.md). There are no commit steps, because the artist commits by hand. The ledger is kept by hand in `.superpowers/sdd/2026-12-06-favourite-card/progress.md`.
- **Resolve:**
  - Work only in the "Hootin EP clips" project, and change only the "R+1 Tue - Your favorite" timeline. Back it up first, as "R+1 Tue - Your favorite (before card)", in Campaign timelines/Backups.
  - Never `build_timelines.py --rebuild` anything.
  - Don't leave the artist's open timeline switched.
- **Card:** 60 frames, which is 2.5 s at 24 fps, 1080×1920.
- **Sound:** under the card, `Vertical/FasterThanSlow_Vertical.mp4` from 73.5 s. That's source frames 1764–1824, which end exactly where the first section's sound starts (1824 = 1:16).
- **Question:** the words are "Which one's\nyour favourite?", a Text+ title in style F's headline, with **no fade-in**, because the first frame has to stop the scroll.
- **Spelling:** "favourite" in the card, the caption and the YouTube title. The post's `name` stays "Your favorite".
- **Labels:** each still is labelled "<n>: <song>" ("1: Faster Than Slow" … "4: Seasons"), the way the artist's section titles read.
- **Tests:**
  - `python -m unittest discover -s campaign/resolve` (78 now)
  - `python -m unittest discover -s campaign/metricool` (10 now)
  - Font-dependent tests skip without Windows' fonts, and ffmpeg ones skip without ffmpeg.

## Review Focus

1. **The artist has slipped or trimmed the first section since,** so its sound no longer starts at source frame 1824. `add` must stop with "Nothing was changed" rather than put in music that jumps at 2.5 s.
2. **A locked track:** unlocked for the run, and locked again after, even when the run stops.
3. **A second run** skips. A timeline that has the card but doesn't match what a run leaves, or that differs from its "(before card)" backup, stops with how to restore it.
4. **Resolve refusing to move a track** (a group `MoveItems`) stops and names the backup. Nothing is half-moved silently.
5. **The question is fully visible on frame 0** (fade-in 0), and the card picture has no fade-in.

---

### Task 1: Text entries can set their own height (`y`)

**Files:**
- Modify: `campaign/resolve/build_timelines.py:159` (`add_title`)
- Modify: `campaign/metricool/preview.py:177` (cue dict) and the overlay JS near `:448`
- Test: `campaign/resolve/test_build_timelines.py`, `campaign/metricool/test_preview.py`

**Interfaces:**
- Produces: a `text` entry may carry `y` (0 is the bottom, 1 the top). `add_title` passes `entry.get("y")` to `style_title`. A preview cue carries `"y"` when the entry has one, and the overlay uses `c.y` in place of the style's `y`.

- [ ] **Step 1: Write the failing tests**
  - `test_build_timelines.AddTitle.test_an_entry_can_set_its_height`:
    - Build `website_tail`'s fake `Timeline` (import it from `test_website_tail`) with video tracks 1–4 named Clip, caption, headline and line, all empty.
    - Call `add_title(timeline, 0, {"from": "0:00.0", "to": "0:02.5", "style": "headline", "words": "Q", "y": 0.87, "fade_in": 0}, STYLES)`.
    - Assert that it returns `None`.
    - Assert that the one item on track 3 has `Center[2] == 0.87`, and fades `{"FadeIn": 0, "FadeOut": 3}`.
  - `test_build_timelines.AddTitle.test_without_y_it_uses_the_style_height`: the same, without `y`, gives `Center[2] == STYLES["headline"]["y"]`.
  - `test_preview.Cues.test_a_cue_carries_its_y`: `render_clip` of a post with one part and a text entry with `"y": 0.87` gives a page whose `data-cues` JSON has a cue with `"y": 0.87`. A part's video must exist for cues to render, so use `"Faster Than Slow"` from the real `[videos]`, and skip if that file isn't there.

- [ ] **Step 2:** Run `python -m unittest test_build_timelines -v` (from campaign/resolve) and `python -m unittest test_preview -v` (from campaign/metricool). Expected: the two `y` tests FAIL (0.80 ≠ 0.87; no `"y"` key), and the default test PASSES.
- [ ] **Step 3:** Implement:
  - In `add_title`, pass `entry.get("y")` in place of `None`.
  - In `preview.py`, add `"y"` to the cue when the entry has it.
  - In the overlay JS, use `(c.y ?? style.y)`.
- [ ] **Step 4:** Run both test modules, then both full suites. Expected: all pass.

### Task 2: posts.toml describes the card

**Files:**
- Modify: `campaign/metricool/posts.toml` (`[videos]`, a new `[sound."Favourite card"]`, and the R+1 Tue post)
- Create: `campaign/resolve/test_favourite_card.py` (the `RealPosts` class)

**Interfaces:**
- Produces:
  - In `[videos]`: `"Favourite card" = "cards/Favourite_Card.mp4"`.
  - `[sound."Favourite card"]`:
    - `file = "Vertical/FasterThanSlow_Vertical.mp4"`, `ahead = [[0.0, 73.5]]`.
    - A comment says that the card's sound is Faster Than Slow's own music, from the 2.5 seconds before the first section.
  - R+1 Tue's `parts` start with `{ video = "Favourite card", start = "0:00", end = "0:02.5" }`.
  - Its `text` starts with the question:
    - `{ from = "0:00.0", to = "0:02.5", style = "headline", words = "Which one's\nyour favourite?", scale = 0.72, y = 0.87, fade_in = 0 }`;
    - the scale and y are refined in Task 3's approval.
  - The other entries move 2.5 s later, and their words become "1: Faster Than Slow" … "4: Seasons", as the timeline has them.
  - `steps` say the clip opens on the card.
  - The caption and title say "favourite".

- [ ] **Step 1: Write the failing tests** (`RealPosts`, reading the real posts.toml):
  - `test_the_card_is_r1_tues_first_part_and_60_frames`.
  - `test_the_cards_sound_ends_where_the_first_section_starts`:
    - `seconds(card.end) + ahead == seconds(first_song.start)`, and that song's video is `"Faster Than Slow"`.
    - That's `73.5 + 2.5 == 76.0`.
  - `test_the_question_comes_first_with_no_fade_in`:
    - the first text entry's words contain "favourite";
    - it runs from 0:00.0 to 0:02.5, `fade_in == 0`, and it has `y`.
  - `test_the_rest_of_the_text_starts_after_the_card`: every other entry has `from >= 2.5`.
  - `test_caption_and_title_say_favourite`: both contain "favourite", and neither contains "favorite".
- [ ] **Step 2:** Run `python -m unittest test_favourite_card -v`. Expected: all 5 FAIL.
- [ ] **Step 3:** Edit `posts.toml` as above.
- [ ] **Step 4:** Run `test_favourite_card`, then both full suites. Expected: all pass. `build_csv.py --test` still builds, and the preview test still passes.

### Task 3: `favourite_card.py make`: the card picture and clip

**Files:**
- Create: `campaign/resolve/favourite_card.py`
- Modify: `campaign/resolve/cover_media.py` (`write_clip(frame, path, frames=FRAMES)`)
- Test: `campaign/resolve/test_favourite_card.py` (the `Stills`, `CardPicture` and `CardClip` classes)

**Interfaces:**
- Consumes:
  - from `cover_media`: `background_frame(art, size)`, `load_font(style, fonts)`, `write_clip(frame, path, frames)`, `ART`, `FONTS`, `SHADOW_*`;
  - from `build_timelines`: `POSTS`, `STYLES`, `VIDEOS`, `seconds`, `week_label`.
- Produces:
  - `LABEL = "R+1 Tue"`, `CARD_VIDEO = "Favourite card"`, `CARD_FRAMES = 60`, `STILL_AT = 1.0` (seconds into each section).
  - `the_post(data) -> dict`.
  - `song_stills(post, videos) -> list[tuple[str, Path, float]]`: `(label, file, seconds)` for each part after the card, numbered from 1. The label is "<n>: <video>".
  - `grab_still(path: Path, at: float) -> Image.Image`: one frame through ffmpeg, as RGB.
  - `card_frame(art, stills: list[tuple[str, Image.Image]], styles, question: dict | None = None, fonts=FONTS) -> Image.Image`:
    - 1080×1920: the background, with 4 tiles at `TILES` (a 2×2 grid; first pass: 420×538 tiles, a 24 px gap, x 108–972, y 380–1480);
    - each still `ImageOps.fit` into its tile, and its label in the headline style (with outline and shadow, as in `coming_soon_frame`) at the largest size up to `LABEL_PX = 48` that fits the tile less 16 px a side, centred 40 px above the tile's bottom;
    - `question` (a posts.toml text entry) is drawn only when given, at its `y`, scale and two lines, for the PNG.
  - `make(data, styles) -> tuple[Path, Path]`: writes `VIDEOS/cards/Favourite_Card.mp4` (silent, `CARD_FRAMES` long) and `VIDEOS/cards/Favourite_Card.png` (with the question), and returns both.

- [ ] **Step 1: Write the failing tests**
  - `Stills.test_song_stills_skip_the_card_and_number_the_songs`, on the real post:
    - labels `["1: Faster Than Slow", "2: Old Glitch", "3: Stay Deranged", "4: Seasons"]`;
    - each time is `seconds(part.start) + 1.0`.
  - `CardPicture` (skip without fonts):
    - `test_it_is_1080_by_1920`.
    - `test_each_still_fills_its_tile`: four solid-colour stills (red, green, blue, white); each tile's centre pixel is within 8 of its colour.
    - `test_the_gap_shows_the_darkened_cover`: the pixel at the grid's middle cross equals `background_frame(art)` there.
    - `test_every_label_fits_its_tile`: for each label, `font.getbbox(label, stroke_width=…)` width ≤ tile width − 32.
    - `test_the_question_is_drawn_only_when_given`: the area around its y differs with and without.
  - `CardClip` (skip without ffmpeg): `write_clip(..., frames=60)` gives a clip whose ffprobe frame count is 60 and which has no audio stream.
  - `Stills.test_grab_still_reads_a_frame` (skip without ffmpeg or the video): a 1080×1920 RGB image from the Faster Than Slow video at 77.0 s.
- [ ] **Step 2:** Run `python -m unittest test_favourite_card -v`. Expected: the new tests FAIL with ImportError or AttributeError, and `RealPosts` passes.
- [ ] **Step 3:** Implement the functions above, and `main()` with argparse subcommands `make` and `add` (`add` comes in Task 4). The module docstring covers both, in the style of `website_tail.py`'s.
- [ ] **Step 4:** Run `test_favourite_card`, `test_cover_media`, then both full suites. Expected: all pass.
- [ ] **Step 5: The artist's approval.**
  1. Run `python campaign/resolve/favourite_card.py make`.
  2. Look at the PNG yourself first: the labels can be read, nothing sits under the bottom fifth or the right-hand buttons, and the question fits.
  3. Show it to the artist.
  4. **Stop until the artist approves.** Tweaks (frame times, tile sizes, the question's y or scale) change constants, or posts.toml's question entry, and the tests stay green. Task 4 and Task 5 wait for the OK.

### Task 4: `favourite_card.py add`: into the edited timeline

**Files:**
- Modify: `campaign/resolve/favourite_card.py`
- Test: `campaign/resolve/test_favourite_card.py` (the `AddingTheCard` class)

**Interfaces:**
- Consumes:
  - from `end_cards`: `backup`, `snapshot`, `refocus`, `insert_title`, `find_post_timelines`, `pick_posts`, `TOP`, `BACKUPS`;
  - from `build_timelines`: `style_title`, `media`, `find_clip`, `find_timeline`, `ahead_at`, `TITLE_FADE`;
  - the posts.toml shapes from Task 2;
  - the fakes `Clip`, `Timeline`, `Pool`, `Project` and `title` from `test_website_tail`, extended in the test file with:
    - `Timeline.GetStartFrame()` (returns 0);
    - `SetClipsLinked`, which records the pair;
    - `Clip.GetLeftOffset` (it already has `left`).
- Produces:
  - `NOTE = "before card"`.
  - `card_part(data) -> Card`: a frozen dataclass of `frames`, `clip` (the posts.toml path), `sound` (its file), `sound_first` (`round(ahead_at(ahead, 0) * 24)` = 1764) and `lines` (`Line` with `style`, `words`, `scale`, `y`, `fade_in`, `fade_out` in frames, and `first`/`last` in frames from the card's start). It stops with "Nothing was changed" if R+1 Tue's first part isn't the card, or it has no `[sound]`.
  - `planned(before, start, card: Card, tracks: dict[str, int]) -> list`, sorted, made of:
    - every row of `before` shifted by `card.frames`;
    - `("video", 1, start, start + 60, "Favourite_Card.mp4")` and `("audio", 1, start, start + 60, "FasterThanSlow_Vertical.mp4")`;
    - one `("video", tracks[line.style], start + first, start + last, "Text+")` per line.
  - `add_card(project, data, styles, dry_run) -> bool`, which checks before it changes anything (any failure exits with "Nothing was changed."):
    - the timeline exists;
    - it already has `Favourite_Card.mp4` on V1:
      - skip if `sorted(snapshot) == planned(snapshot(backup), …)` or there's no backup;
      - otherwise stop with how to restore it;
    - a "(before card)" backup that differs from the timeline stops;
    - V1 and A1 each have an item starting at the timeline's start;
    - **the A1 item's `GetLeftOffset()` equals `sound_first + frames`** (1824), or it stops, because the music would jump;
    - the line styles' tracks exist;
    - the card clip is in the pool or on disk (otherwise "run favourite_card.py make first").
  - Then, unless `dry_run`:
    1. `backup(project, timeline, NOTE)`, then `refocus`;
    2. record and unlock every track;
    3. for every track with items, last track first, `MoveItems(all its items, {"trackIndex": n, "startFrame": min(start) + frames}, False)`; a refusal stops and names the backup;
    4. `AppendToTimeline` the card picture (`mediaType` 1, V1, `recordFrame` start, source 0–60) and the sound (`mediaType` 2, A1, source `sound_first` to `sound_first + 60`), each checked to have landed at `start` to `start + 60` on track 1, then `SetClipsLinked([picture, sound], True)`;
    5. fades: the card's sound gets the first section's sound's old `FadeIn` (`FadeOut` 0); the first section's sound gets `FadeIn` 0 and keeps its `FadeOut`; the card picture gets none;
    6. each line: `refocus`, then `insert_title(timeline, tracks[style], start + first, start + last)`, then `style_title(title, words, styles[style], scale, y, fade_in, fade_out)`;
    7. verify that `sorted(snapshot) == planned(...)` and the end is the old end + 60; otherwise stop and name the backup;
    8. `finally`: put every lock back, and make the previous timeline current again.
  - `main` runs `add [--dry-run]`, checks that the project is "Hootin EP clips", opens the edit page, and saves the project after a change.

- [ ] **Step 1: Write the failing tests** (`AddingTheCard`), on a fake R+1 Tue as it stood on 2026-12-06:
  - V1 has 4 sections: 0–168, 168–336, 336–504 and 504–738. The first is "FasterThanSlow_Vertical.mp4" with left=1824.
  - A1 has the same 4. The first has `fade_in` 6.
  - The cover tracks are at 690–738.
  - Titles: on headline 0–168, 168–336, 336–504, 504–624 and 624–738; on line 624–738; the end date and end website at 690–738.
  - Track names are as `NAMES` in `test_website_tail`.

  The tests:
  - `test_the_card_goes_first_and_everything_else_moves_60_later`: snapshot == `planned`; end 798.
  - `test_the_sound_is_faster_than_slow_from_1764_and_linked_to_the_picture`.
  - `test_the_fade_in_moves_from_the_first_section_to_the_card`: the card's sound FadeIn is 6; the old first sound's FadeIn is 0 and its FadeOut is unchanged.
  - `test_the_question_is_a_headline_at_its_y_with_no_fade_in`: Center y, Size, FadeIn 0.
  - `test_the_backup_is_made_first`.
  - `test_dry_run_changes_nothing`.
  - `test_a_second_run_skips`.
  - `test_a_slipped_first_section_stops_before_anything`: with left=1800, the snapshot is unchanged, there's no backup, and the message says "Nothing was changed".
  - `test_a_timeline_that_differs_from_its_backup_stops`.
  - `test_a_refused_move_stops_naming_the_backup`.
  - `test_locked_tracks_are_unlocked_for_the_run_and_locked_again`.
  - `test_without_the_card_clip_it_says_run_make_first`.
- [ ] **Step 2:** Run `python -m unittest test_favourite_card -v`. Expected: the new tests FAIL with ImportError on `add_card`, `card_part` and `planned`, and the rest pass.
- [ ] **Step 3:** Implement `card_part`, `planned`, `has_card`, `add_card` and the `add` command.
- [ ] **Step 4:** Run `test_favourite_card`, then both full suites. Expected: all pass.

### Task 5: The live run, checks and docs

**Files:**
- Modify: `CLAUDE.md` (Resolve section: one bullet for `favourite_card.py`, like `website_tail.py`'s, including "after a `--rebuild "R+1 Tue"` the card is already part of the build").
- Modify: `campaign/marketing-plan.md`: one sentence in "Decisions the artist made", under "Personal posts" or a new short bullet, dated 2026-12-06.
- Modify: `docs/superpowers/specs/2026-12-06-favourite-card-design.md`: "Status: done" line.

- [ ] **Step 1:** With the artist's OK from Task 3 and Resolve open on "Hootin EP clips", run `python campaign/resolve/favourite_card.py add --dry-run`. Expected: it prints the plan and changes nothing.
- [ ] **Step 2:** Run `python campaign/resolve/favourite_card.py add`. Expected: "Done. The backup is in Campaign timelines/Backups."
- [ ] **Step 3:** Verify read-only with the probe:
  - every old item is exactly 60 frames later;
  - the card's picture and sound are at 0–60, with the sound's source in at 1764;
  - the question is on the headline track at 0–60;
  - the timeline is 798 frames;
  - the backup matches the old layout.
  - Then run `end_cards.py add --dry-run --only "R+1 Tue"` and `cover --dry-run --only "R+1 Tue"`, and `website_tail.py --dry-run` (R+1 Fri untouched). Note what each says.
- [ ] **Step 4:** Update the docs above. Run both full suites. Expected: all pass.
- [ ] **Step 5:** Final review, then report to the artist:
  - what changed;
  - what to check in Resolve (the music at 2.5 s, the question on frame 0);
  - the files to commit by hand.
