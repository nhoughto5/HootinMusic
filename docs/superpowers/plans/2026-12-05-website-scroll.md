# The website scroll in R+1 Fri: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** R+1 Fri, *Thank you*, cuts from the bit with Max to 6 seconds of the website scrolling, then ends on the cover as before.

**Architecture:**
- `website_media.py` turns the phone's screen recording into an 8-second, silent, 1080×1920 clip, using ffmpeg.
- `posts.toml` gains it as R+1 Fri's second part, with its text.
- `website_tail.py` puts it into the artist's edited R+1 Fri timeline, once:
  - it backs the timeline up first;
  - it moves the ending, untouched, 8 seconds later;
  - it carries the music bed on under the scroll and adds the two titles;
  - it then checks that nothing else moved.

**Tech stack:**
- Python 3 (stdlib, plus Pillow in the tests) and ffmpeg/ffprobe.
- The DaVinci Resolve Studio 21 scripting API.
- unittest. pytest isn't installed.

**Spec:** [docs/superpowers/specs/2026-12-05-website-scroll-design.md](../specs/2026-12-05-website-scroll-design.md)

## Global constraints

- **No git commands of any kind** (CLAUDE.md, 2026-12-01). The plan has no commit steps; the artist commits.
- **Resolve:** work only in the "Hootin EP clips" project, and change only the "R+1 Fri - Thank you" timeline.
  - Back it up before changing it.
  - Never run `build_timelines.py --rebuild`.
- **Tests:** `python -m unittest discover -s campaign/resolve -v`, from the repo root. The whole suite must stay green; it's 42 tests before this plan.
- **The trim:** `CROP = (30, 180, 1150, 2060)` (left, top, right, bottom, in the recording's pixels).
  - The output is 1080×1920 at 24 fps, with bands of `#f0e5d4` filling the rest.
  - The scroll is 6 seconds, then the last frame is held for 2: 192 frames, with no audio.
- **On screen:** the headline "Everything else" (scale 0.85) and the line "Albums, singles, jam sessions", over the scroll's first 6 seconds.
- **The music bed:** the same file continues from its out-point for the part's length (192 frames), and its fade-out moves to the continuation. A1, the talking, is never touched.
- **The footage:** its picture FadeOut becomes 0, and its FadeIn is kept.
- **The daughter:** never use her name or any image of her. Nothing here touches that.

## Review focus

1. **The timeline changes before the run.** The artist is mid-pass, and the live end, bed or tracks may differ from the spec's table. Every check reads the live timeline, and any mismatch stops with "Nothing was changed" (Task 3, test 8).
2. **A second run.** After a good run, it's skipped. After a stopped run, it stops and names the "(before website)" backup (Task 3, tests 6–7).
3. **Safari's bar shows up in some frames.** The bar's height changes as it animates. Task 1's last step checks a contact sheet of every half second.
4. **Resolve refuses a title, or puts an item somewhere else.** The run stops and points at the backup (Task 3, test 9).
5. **Running while the artist works in another timeline.** The run puts back the timeline that was current before it (Task 3, test 4).

---

### Task 1: The tall scroll clip

**Files:**
- Create: `campaign/resolve/website_media.py`
- Test: `campaign/resolve/test_website_media.py`

**Interfaces:**
- Consumes: `build_timelines.VIDEOS`.
- Produces:
  - `WEBSITE = VIDEOS / "website"`, `RECORDING = WEBSITE / "ScreenRecording_Website.mp4"` and `CLIP = WEBSITE / "Website_Vertical.mp4"`.
  - `video_filter(duration: float) -> str`.
  - `make_clip(source: Path, target: Path) -> None`.

- [ ] **Step 1: Write the failing tests.**
  - **The helper:** `synth(path, segments)` makes a 1180×2556, 60 fps source with ffmpeg's `lavfi`. Each segment is (colour, seconds), concatenated, with red boxes drawn over y 0–180 and y 2060–2556 (the bars).
  - **The class:** it's skipped without ffmpeg and ffprobe.

  ```python
  def test_clip_is_192_frames_tall_24fps_and_silent(self):
      # synth 3 s of blue -> make_clip -> ffprobe -count_frames
      self.assertEqual(streams, ["video,1080,1920,24/1,192"])   # codec_type,width,height,r_frame_rate,nb_read_frames; no audio row

  def test_bars_are_gone_and_bands_are_the_site_background(self):
      # frames 24 and 191, extracted as PNGs
      self.assertFalse(any(r > 150 and g < 100 and b < 100 for r, g, b in frame.getdata()))   # no red bar anywhere
      for xy in ((540, 10), (540, 1910)):                       # the bands
          self.assertTrue(all(abs(a - b) <= 6 for a, b in zip(frame.getpixel(xy), (0xf0, 0xe5, 0xd4))))
      self.assertTrue(close(frame.getpixel((540, 960)), BLUE))  # the page fills the middle

  def test_the_whole_recording_plays_in_6_seconds_then_holds(self):
      # synth 2 s blue + 1 s green: green starts 2/3 of the way in, so at 4 s = frame 96 of the output
      # frame 90 blue, frame 102 green, frame 191 green (the hold)
  ```

- [ ] **Step 2: Run them to watch them fail.**
  Run: `python -m unittest campaign/resolve/test_website_media.py -v` from `campaign/resolve`, or use the discover command.
  Expected: ImportError, because there's no `website_media` module.

- [ ] **Step 3: Implement `website_media.py`.**
  - **The docstring:** usage, what it writes, and "Run it again only if the recording changes. Needs ffmpeg on the PATH", in `cover_media.py`'s manner.
  - **The constants:** `CROP`, `SIZE = (1080, 1920)`, `PAPER = "f0e5d4"`, `SCROLL_SECONDS = 6`, `HOLD_SECONDS = 2`, `FPS = 24`.
  - **`video_filter(duration)`:** `crop` to CROP, then `setpts=PTS*{SCROLL_SECONDS/duration}`, `fps=24`, `scale=1080:-2`, `pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0xf0e5d4`, `tpad=stop_mode=clone:stop_duration=3`, `setsar=1`. The hold is padded generously; `-frames:v 192` cuts it to length, so one frame short from `fps` can't leave the clip short.
  - **`make_clip`:**
    - It reads the duration with ffprobe.
    - It runs `ffmpeg -y -loglevel error -i source -vf <filter> -frames:v 192 -r 24 -an -c:v libx264 -crf 18 -pix_fmt yuv420p target`.
    - It calls `sys.exit` with a plain message if ffmpeg is missing or fails, as `cover_media.write_clip` does.
  - **`main()`:** `make_clip(RECORDING, CLIP)` and print the path.

- [ ] **Step 4: Run the tests to watch them pass.**
  Run: `python -m unittest discover -s campaign/resolve -v`
  Expected: 45 tests, all OK.

- [ ] **Step 5: Make the real clip and look at it.**
  Run: `python campaign/resolve/website_media.py`, then `ffprobe` on `campaign/videos/website/Website_Vertical.mp4`, then a contact sheet (`fps=2,scale=270:-1,tile=8x2`) into the scratchpad. Read the sheet.
  Expected:
  - 1080×1920, 24 fps, 192 frames, no audio.
  - No clock bar or Safari bar in any tile, and thin beige bands top and bottom.
  - All four pages go by: Music, Videos, Streams, 30 Minute Jams.

  If a bar shows in any tile, it's a ruling: move CROP's top or bottom and say so in the ledger.

- [ ] **Step 6: No commit** (the git rule).

---

### Task 2: R+1 Fri in `posts.toml`

**Files:**
- Modify: `campaign/metricool/posts.toml`, in `[videos]` and in R+1 Fri's `[week.post.clip]`.

**Interfaces:**
- Produces: `data["videos"]["Website, scrolled"] == "website/Website_Vertical.mp4"`. R+1 Fri's clip has two parts, and its text ends with the two lines below. Task 3 reads both.

- [ ] **Step 1: Add the video, after "Thank you, filmed".**

  ```toml
  # The phone's screen recording of hootinmusic.com, made tall, sped up and silent by campaign/resolve/website_media.py.
  "Website, scrolled" = "website/Website_Vertical.mp4"
  ```

- [ ] **Step 2: Extend R+1 Fri's clip table.**
  - `parts` gains `{ video = "Website, scrolled", start = "0:00", end = "0:08" }`.
  - `steps` gains: `"Then cut to the website scrolling, with “Everything else” over it. The ending comes in over its last 2 seconds, and the music under the talking carries on under it."`
  - `text` gains:

  ```toml
    { from = "0:25.0", to = "0:31.0", style = "headline", words = "Everything else", scale = 0.85 },
    { from = "0:25.0", to = "0:31.0", style = "line", words = "Albums, singles, jam sessions" },
  ```

- [ ] **Step 3: Check that it loads and the preview renders it.**
  Run, from `campaign/metricool`:
  ```
  python -c "import tomllib; d = tomllib.load(open('posts.toml','rb')); p = [p for w in d['week'] if w['week'] == 1 for p in w['post'] if p['day'] == 'Fri'][0]; print(d['videos']['Website, scrolled'], p['clip']['parts'][-1], p['clip']['text'][-2:])"
  python -c "import preview; print('Website_Vertical.mp4' in preview.render_page())"
  ```
  Expected: the path, the part and the two lines are printed, then `True`.

- [ ] **Step 4: No commit.**

---

### Task 3: `website_tail.py`

**Files:**
- Create: `campaign/resolve/website_tail.py`
- Test: `campaign/resolve/test_website_tail.py`

**Interfaces:**
- Consumes:
  - from `build_timelines`: `FPS, POSTS, PROJECT, STYLES, VIDEOS, connect, find_clip, find_timeline, media, seconds, style_title`;
  - from `end_cards`: `BACKUPS, COVER_TRACKS, TRACK_NAMES, TOP, WINDOW, backup, cover_done, find_post_timelines, insert_title, pick_posts, refocus, snapshot`;
  - Task 2's posts.toml entries.
- Produces:
  - `LABEL = "R+1 Fri"`, `WEBSITE_VIDEO = "Website, scrolled"`, `NOTE = "before website"`, `ENDING = TRACK_NAMES + COVER_TRACKS`;
  - `@dataclass(frozen=True) class Line: style: str; words: str; scale: float; first: int; last: int`, where `first` and `last` are frames from the part's start;
  - `website_part(post: dict, video: str = WEBSITE_VIDEO) -> tuple[int, list[Line]]`: the part's length in frames, and the text entries that start within it;
  - `expected_after(before: list, moving: set[int], first: int, length: int) -> list`: the snapshot rows, sorted, with the video rows on the `moving` tracks that start at or after `first` shifted by `length`;
  - `music_beds(timeline, last: int) -> list`: the items on audio tracks 2 and up whose end is in `(last - WINDOW, last]`;
  - `add_website(project, data: dict, styles: dict, dry_run: bool) -> bool`: True if it changed the timeline.

**What `add_website` does, in order.** Every stop before step 7 says "Nothing was changed"; every stop from step 7 on names the backup in `Campaign timelines/Backups`.
1. **Read the part.** `length, lines = website_part(post)`, with `path = data["videos"][WEBSITE_VIDEO]`. Find the timeline: `find_post_timelines(project, pick_posts(data, [LABEL]))`.
2. **Skip a finished timeline.** If any video item is named `Path(path).name`, print "R+1 Fri: already has the website, left as it is" and return False.
3. **Stop on a mismatched backup.** If a `"<name> (before website)"` timeline exists and its `snapshot` differs, stop. Say how to restore: delete the timeline, rename the backup to the timeline's name, move it back to its week folder, and run again.
4. **Check everything first.** `last = GetEndFrame()` and `first = last - WINDOW`. Stop if any of these fails:
   - `cover_done(timeline, first, last)`;
   - an item on V1 ends at `last` (the footage);
   - every name in `ENDING`, and every `line.style`, is a video track name;
   - every bed has `GetRightOffset() >= length`;
   - the clip is in the pool (`find_clip`), or `(VIDEOS / path).is_file()`. Otherwise the stop says to run `python campaign/resolve/website_media.py` first.
5. **Say what will happen.** Print one line: where the website goes, where the ending moves to, and which tracks' music carries on.
6. **A dry run stops here.** If `dry_run`, return False.
7. **Back up.** Note `previous = project.GetCurrentTimeline()`, then `backup(project, timeline, NOTE)`, `refocus`, and `before = snapshot(timeline)`.
8. **Import the clip.** `clip = media(media_pool, path)`.
9. **Move the ending.** For each `ENDING` track, the items in `[first, last)` go through one `MoveItems(items, {"trackIndex": n, "startFrame": first + length}, False)`. Stop if it's refused.
10. **Place the scroll.** `AppendToTimeline([{mediaPoolItem: clip, startFrame: 0, endFrame: length, mediaType: 1, trackIndex: 1, recordFrame: last}])`. Stop unless it lands on V1 at `(last, last + length)`.
11. **Cut to the website.** The footage gets `SetFades({"FadeIn": <its own>, "FadeOut": 0})`.
12. **Carry the music on.** Each bed on track n gets `AppendToTimeline([{mediaPoolItem: bed.GetMediaPoolItem(), startFrame: s, endFrame: s + length, mediaType: 2, trackIndex: n, recordFrame: bed.GetEnd()}])`, where `s = bed.GetLeftOffset() + bed.GetDuration()`.
    - Stop unless it lands at `(bed end, bed end + length)` on An.
    - The bed's FadeOut becomes 0, and the continuation's FadeOut becomes the bed's old one.
13. **Add the titles.** Each line gets `refocus`, then `insert_title(timeline, tracks[line.style], last + line.first, last + line.last)` (stop if it's None), then `style_title(title, line.words, styles[line.style], line.scale)`.
14. **Check the result.** Stop unless all of these hold:
    - `sorted(snapshot(timeline))` equals `expected_after(before, ending track numbers, first, length)` plus the added rows, sorted. The added rows are the scroll, the titles (named "Text+") and the continuations.
    - `GetEndFrame() == last + length`.
    - `cover_done(timeline, first + length, last + length)`.
15. **Put the artist's timeline back.** `project.SetCurrentTimeline(previous)` if there was one, then return True.

**`main()`.**
- It takes `--dry-run`, loads `POSTS` and `STYLES`, connects, and checks the project is `PROJECT`, as `end_cards.main` does.
- It calls `OpenPage("edit")` and runs `add_website`.
- On a dry run it prints "Dry run: nothing was changed."
- Otherwise it calls `SaveProject()` only if something changed, then prints where the backup is.
- **The docstring** covers usage, what it does, the stops, and that the timeline is skipped if it already has the scroll.

- [ ] **Step 1: Write the failing tests.**
  - **The fakes** go in the test file. They:
    - reuse `Named`, `FakeFolder` and `FakeMediaPool` from `test_end_cards`, and `FakeTool`/`FakeComp` from `test_build_timelines`;
    - have a `Clip` with kind, track, start, end, name, fades, left and right offsets, and a media pool item;
    - have a timeline with video and audio tracks, names and locks:
      - `MoveItems` allows a time shift on the same track and refuses an overlap or a locked track;
      - `SetMarkInOut` with `InsertFusionTitleIntoTimeline` adds a titled clip (with a `FakeTool`) over `[in, out + 1)` on the one unlocked video track. That's what `end_cards.insert_title` relies on, along with `GetIsTrackLocked`/`SetTrackLock` for both kinds, `ClearMarkInOut`, `SetCurrentTimecode`, and the title's `GetTrackTypeAndIndex` and `SetPosition`;
      - `GetEndFrame` is the latest end;
    - have a pool whose `AppendToTimeline` puts a clip named after the media pool item on `project.current`, on the video or audio track by `mediaType`, with left offset `startFrame`;
    - have a project with `GetCurrentTimeline` and `SetCurrentTimeline`.
  - **The fixture `r1_fri()`** copies the spec's table, with frames from 0:
    - V1 `Thankyou.mp4` 0–610 (FadeOut 21);
    - V2 and V3 the cover clips, 562–610;
    - V4 a caption ending at 609;
    - V5 and V6 empty;
    - V7–V9 end titles, 562–610;
    - A1 `Thankyou.wav` 0–600 (FadeOut 11);
    - A2 the bed 0–608: left 0, right 3364, FadeOut 18.
  - **The pool root** holds `Website_Vertical.mp4` and the "(before website)" backup already in Backups. The project's timelines are the fixture and an identical backup.

  1. `test_website_part_reads_length_and_lines`. A post with parts Thank you 0:06–0:31 and Website 0:00–0:08, and text of one caption at 0:03.5–0:06.3 plus the two lines at 0:25–0:31. It gives `(192, [Line("headline", "Everything else", 0.85, 0, 144), Line("line", "Albums, singles, jam sessions", 1.0, 0, 144)])`.
  2. `test_website_part_missing_stops`. Without the part: `SystemExit`.
  3. `test_expected_after_shifts_only_the_ending`. Rows on moving tracks that start at or after `first` shift. A caption on another track, and an earlier item on a moving track, don't.
  4. `test_adds_the_website_before_the_ending`. `add_website` returns True, and then:
     - V1 is `[(0, 610, "Thankyou.mp4"), (610, 802, "Website_Vertical.mp4")]`;
     - V2, V3 and V7–V9 are at `(754, 802)`;
     - the caption still ends at 609;
     - V5 holds a title at `(610, 754)` with StyledText "Everything else" and Size `0.135 * 0.85`, and V6 one at `(610, 754)` with "Albums, singles, jam sessions";
     - A2 is `[(0, 608), (608, 800)]`, with the continuation's left offset 608, the bed's FadeOut 0 and the continuation's 18;
     - A1 is unchanged;
     - the footage's FadeOut is 0;
     - the current timeline is back to the one that was current before.
  5. `test_dry_run_changes_nothing`. It returns False, and the snapshot is unchanged.
  6. `test_a_second_run_skips`. It returns False, and nothing changes.
  7. `test_a_timeline_that_differs_from_its_backup_stops`. The backup has a different V4. `SystemExit` naming "(before website)", and the timeline is untouched.
  8. `test_checks_stop_before_anything`, with subTests:
     - no cover at the end;
     - footage ending at 600;
     - the bed with right offset 100;
     - no clip in the pool and none on disk (patch `website_tail.VIDEOS` to a temp dir).

     Each gives `SystemExit` containing "Nothing was changed" (and "website_media.py" for the last), and leaves the snapshot unchanged.
  9. `test_a_refused_title_stops_naming_the_backup`. The fake insert returns None: `SystemExit` containing "Backups".
  10. `test_no_music_bed_is_fine`. With A2 removed: True, and no audio item after 600.

- [ ] **Step 2: Run them to watch them fail.**
  Run: `python -m unittest discover -s campaign/resolve -v`
  Expected: an ImportError for `website_tail`. The 45 earlier tests are still OK.

- [ ] **Step 3: Implement `website_tail.py`** as the Interfaces and the ordered steps above say.

- [ ] **Step 4: Run the suite to watch it pass.**
  Run: `python -m unittest discover -s campaign/resolve -v`
  Expected: 55 tests, all OK.

- [ ] **Step 5: No commit.**

---

### Task 4: The live run, and the docs

**Files:**
- Resolve: "R+1 Fri - Thank you", in the "Hootin EP clips" project.
- Modify: `campaign/marketing-plan.md`, `campaign/content-calendar.md`, `CLAUDE.md`.

**Precondition:** the artist has said Resolve is free, and that they aren't editing R+1 Fri. This was asked at the plan handoff. If they haven't said so, ask before Step 2. It's the one stop in this plan.

- [ ] **Step 1: Dry run.**
  Run: `python campaign/resolve/website_tail.py --dry-run`
  Expected: one line saying the website goes on V1 at 87010, the ending moves to 87154–87202, and A2's music carries on. Then "Dry run: nothing was changed."

- [ ] **Step 2: The real run.**
  Run: `python campaign/resolve/website_tail.py`
  Expected: the same line, then that it's done, with the backup's place.

- [ ] **Step 3: Check it in Resolve (read-only).**
  - Print every track's items, fades and offsets, as the spec's table was read.
  - Expected:
    - V1 is Thankyou.mp4 86400–87010 (FadeOut 0), then Website_Vertical.mp4 87010–87202;
    - V2, V3 and V7–V9 are at 87154–87202;
    - V5 and V6 hold titles at 87010–87154;
    - A2 is 86400–87008, then 87008–87200 (FadeOut 18);
    - A1 is unchanged.
  - Then export stills at 26 s, 30 s and 32.5 s, the way the cover check did. Read them. Expected:
    - the website with "Everything else" and its line;
    - the website further down;
    - the cover with the end card.
  - Run `python campaign/resolve/end_cards.py cover --dry-run --only "R+1 Fri"`. Expected: "already has the cover".
  - Run `python campaign/resolve/end_cards.py add --dry-run --only "R+1 Fri"`. Expected: "already has end tracks".

- [ ] **Step 4: The docs.**
  - **`marketing-plan.md`:** "The website in the campaign" gains a sentence. R+1 Fri shows the site itself (decided 2026-12-05): after the thank-you, 6 seconds of the artist's phone recording of hootinmusic.com scrolling, under "Everything else", before the cover ending. The wrap-up week's "Scheduled" line reads "a thank-you video (the artist, to camera), ending on the website scrolling".
  - **`content-calendar.md`:** R+1's Scheduled line becomes "Fri *Thank you* (you, to camera, then the website scrolling)".
  - **`CLAUDE.md`:**
    - **Folder, `campaign/videos/`:** add "`website/` holds the phone's screen recording of the site, and the tall clip `website_media.py` makes from it".
    - **`campaign/resolve/`:** add a `website_media.py` bullet ("makes `videos/website/Website_Vertical.mp4`; run it again only if the recording changes"). Add a `website_tail.py` bullet, which says:
      - it put the website scroll into R+1 Fri's edited timeline (done 2026-12-05), before the ending, and carried on the music bed;
      - it skips a timeline that already has the scroll;
      - after a `build_timelines.py --rebuild "R+1 Fri"`, the scroll is already part of the build, so don't run it.
    - **A note** that R+1 Fri's music bed is a file in the artist's Downloads folder, outside the project.

- [ ] **Step 5: The whole suite, one last time.**
  Run: `python -m unittest discover -s campaign/resolve -v`
  Expected: 55 tests, all OK.

- [ ] **Step 6: No commit.** The artist commits `website_media.py`, `website_tail.py`, the two test files, `posts.toml`, the three docs, and the spec and plan.
