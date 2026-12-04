# The Cover at the End of Every Clip: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** For the last 2 seconds of each of the 20 post timelines in Resolve, put the *Muffin Music* cover (over a blurred copy of itself) under the end card's words and over the footage.

**Architecture:**
- `cover_media.py` makes, once, from the cover JPG:
  - two 2-second clips (the background and the cover);
  - the 16:9 Premiere thumbnail.
- A new `cover` subcommand in `end_cards.py` makes room for the cover in each timeline:
  - It adds two tracks at the top, then moves every item above the footage up two tracks, top track first, carrying track names, locks and enabled states.
  - It places the clips on the two tracks freed above the footage.
  - It checks that nothing else moved.

**Tech Stack:**
- Python 3.12 stdlib, `unittest` and Pillow;
- ffmpeg (on PATH, from Chocolatey);
- DaVinci Resolve Studio 21 scripting API.

**Spec:** [docs/superpowers/specs/2026-12-04-cover-end-card-design.md](../specs/2026-12-04-cover-end-card-design.md)

## Global Constraints

- **No git commands at all** (CLAUDE.md). There are no commit steps: the artist commits.
- **Work only in the "Hootin EP clips" project.** Back up every timeline (note `"before cover"`) before changing it, into Campaign timelines/Backups.
- **Nothing outside the last 48 frames (`WINDOW`) may change.** The artist's text is never moved or restyled. Items above the footage change track; their start and end never change.
- **Track names:** `"cover background"` (lower) and `"cover"` (upper). A timeline that already has a `"cover"` track is skipped.
- **The cover layer's transform is the same in every clip:** `ZoomX = ZoomY = 0.8` and `Tilt = -240.0`. That puts it between 0.15 and 0.60 of the frame's height, measured from the bottom. The lowest end-card line, R−4 Fri's at 0.619, stays clear.
- **The clips:** 48 frames at 24 fps, H.264, no audio.
  - `campaign/images/cover-background.mp4`: 1080 × 1920, the cover blurred (`GaussianBlur(40)`) and darkened (`Brightness 0.42`).
  - `campaign/images/cover.mp4`: 1080 × 1080.
  - `campaign/images/cover-thumbnail.jpg`: 1280 × 720.
- **The project's mismatched-resolution setting is `scaleToFit`** (measured), so the square clip shows 1080 × 1080 before zoom.
- **Resolve quirks (measured 2026-12-04):**
  - `GetIsTrackEnabled` reads `False` for every track unless the timeline is current. Locks are treated the same way.
  - `MediaPool.AppendToTimeline` works on the current timeline, won't overwrite a used stretch, and takes `endFrame` as exclusive.
  - `TimelineItem.SetPosition({"trackIndex": n}, False)` moves an item to another track and keeps its times.
- **Tests:** `python -m unittest discover -s campaign/resolve -v` from the repo root. pytest isn't installed.

## Review Focus

1. **Track states read while the timeline isn't current.** Every track reads "off". The run must not copy "off" onto every track: it makes the timeline current first, and stops if every video track still reads off. Test: `test_open_tracks_stops_when_every_track_reads_off`.
2. **An item Resolve won't move,** such as a transition, or a stretch that's already used. The run stops and names the backup, rather than carrying on half-shifted. Test: `test_a_refused_move_stops`.
3. **A clip lands somewhere else** (past the end, or on another track). The run stops and names the backup. Test: `test_a_clip_that_lands_elsewhere_stops`.
4. **The cover clips are missing from `campaign/images/`.** The run stops before any timeline is touched and says to run `cover_media.py`. Test: `test_missing_cover_clips_stop_before_anything`.
5. **Running it again.** A timeline that already has a `"cover"` track is left as it is, and a dry run changes nothing. Test: `test_dry_run_and_skip_change_nothing`.

---

### Task 1: The cover clips and thumbnail

**Files:**
- Create: `campaign/resolve/cover_media.py`
- Test: `campaign/resolve/test_cover_media.py`
- Output (run once, committed by the artist): the three files in `campaign/images/` named in the Global Constraints

**Interfaces:**
- Produces:
  - `IMAGES: Path`, which is `CAMPAIGN / "images"` (import `CAMPAIGN` from `build_timelines`);
  - `ART = IMAGES / "Hootin_MuffinMusic_Art.jpg"`;
  - `BACKGROUND_CLIP = "cover-background.mp4"`, `COVER_CLIP = "cover.mp4"`, `THUMBNAIL = "cover-thumbnail.jpg"`;
  - `BLUR = 40`, `BRIGHTNESS = 0.42`, `FRAMES = 48`;
  - `background_frame(art: Image.Image, size: tuple[int, int] = (1080, 1920)) -> Image.Image`: the art scaled to cover `size`, center-cropped, blurred and darkened;
  - `cover_frame(art: Image.Image) -> Image.Image`: 1080 × 1080, RGB;
  - `thumbnail_frame(art: Image.Image) -> Image.Image`: `background_frame(art, (1280, 720))` with the art at 648 × 648 pasted in the center;
  - `write_clip(frame: Image.Image, path: Path) -> None`: a `FRAMES`-frame, 24 fps, yuv420p H.264 MP4 with no audio, made by ffmpeg from a temporary PNG. It calls `sys.exit` with a plain message if ffmpeg is missing or fails;
  - `main() -> None`: writes all three files and prints their paths.

- [ ] **Step 1: Write the failing tests**

```python
class Frames(unittest.TestCase):
    def setUp(self):
        self.art = Image.new("RGB", (300, 300), (200, 120, 100))

    def test_background_fills_the_frame_and_is_darker(self):
        frame = background_frame(self.art)
        self.assertEqual(frame.size, (1080, 1920))
        self.assertLess(ImageStat.Stat(frame).mean[0], 200 * 0.5)

    def test_cover_and_thumbnail_sizes(self):
        self.assertEqual(cover_frame(self.art).size, (1080, 1080))
        thumb = thumbnail_frame(self.art)
        self.assertEqual(thumb.size, (1280, 720))
        self.assertEqual(thumb.getpixel((640, 360)), (200, 120, 100))  # the sharp cover sits in the middle

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class Clip(unittest.TestCase):
    def test_write_clip_is_48_frames_with_no_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.mp4"
            write_clip(Image.new("RGB", (1080, 1080), (10, 20, 30)), path)
            probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                    "stream=codec_type,nb_read_frames,r_frame_rate", "-of", "csv=p=0", str(path)],
                                   capture_output=True, text=True).stdout.split()
            self.assertEqual(probe, ["video,24/1,48"])
```

- [ ] **Step 2: Run them to check they fail**

Run: `python -m unittest discover -s campaign/resolve -p "test_cover_media.py" -v`
Expected: an ImportError (`No module named 'cover_media'`).

- [ ] **Step 3: Implement `cover_media.py` with the interfaces above**

The background:
- `ImageOps.fit(art, size, Image.LANCZOS)`;
- then `ImageFilter.GaussianBlur(BLUR)`;
- then `ImageEnhance.Brightness(...).enhance(BRIGHTNESS)`.

The ffmpeg command: `ffmpeg -y -loglevel error -loop 1 -i <png> -frames:v 48 -r 24 -an -c:v libx264 -pix_fmt yuv420p <path>`.

- [ ] **Step 4: Run them to check they pass**

Run: `python -m unittest discover -s campaign/resolve -p "test_cover_media.py" -v`
Expected: 3 tests OK.

- [ ] **Step 5: Make the files and look at them**

Run: `python campaign/resolve/cover_media.py`
Expected: three paths printed, and the files exist in `campaign/images/`.

Open `cover-thumbnail.jpg`, and a frame of `cover-background.mp4` (`ffmpeg -i ... -frames:v 1 x.png` in the scratchpad), and look at both.

---

### Task 2: The `cover` subcommand

**Files:**
- Modify: `campaign/resolve/end_cards.py`:
  - the constants after `TRACK_NAMES`;
  - new functions after `put_in_date`;
  - `main()`;
  - the module docstring.
- Test: `campaign/resolve/test_cover.py` (new). It reuses `FakeFolder`, `FakeMediaPool` and `Named` from `test_end_cards`.

**Interfaces:**
- Consumes:
  - from Task 1: `IMAGES`, `BACKGROUND_CLIP` and `COVER_CLIP`;
  - existing: `backup`, `refocus`, `snapshot`, `pick_posts`, `find_post_timelines`, `find_clip`, `subfolder`, `WINDOW`, `TOP`, `BACKUPS`.
- Produces:
  - **Constants:**
    - `COVER_TRACKS = ("cover background", "cover")`, with `BACKGROUND_TRACK, COVER_TRACK = COVER_TRACKS`;
    - `COVER_ZOOM = 0.8`, `COVER_TILT = -240.0`.
  - **`cover_slot(timeline, first: int, last: int) -> int`:** one above the highest video track holding a media pool clip (`item.GetMediaPoolItem()` is truthy) that overlaps `[first, last)`. Exits, naming the timeline, if there's none.
  - **`open_tracks(timeline, slot: int) -> None`:** the timeline must already be current.
    1. Read every video track's (name, locked, enabled). If every track reads not enabled, exit with a message that says Resolve reported every track as off.
    2. Add `len(COVER_TRACKS)` tracks.
    3. Unlock all video tracks.
    4. From the old top track down to `slot`, move every item with `SetPosition({"trackIndex": n + 2}, False)`, and exit on the first `False`. Then give track `n + 2` the old track `n`'s name, enabled state and lock.
    5. Name tracks `slot` and `slot + 1` after `COVER_TRACKS`, enabled and unlocked.
    6. Put back the locks of tracks below `slot`.
  - **`moved_as_expected(before: list[tuple], after: list[tuple], slot: int) -> bool`:** both are `snapshot()` rows. It's True when `after`, without the rows on tracks `slot` and `slot + 1`, equals `before` with every video row on track `>= slot` shifted up by 2. Compare them sorted.
  - **`cover_clips(media_pool) -> tuple`:** (background, cover) media pool items. It finds them by name anywhere in the pool, otherwise imports them from `IMAGES` into a root bin named `"images"`. It exits, before anything changes, with `Run python campaign/resolve/cover_media.py first.` if a file is missing.
  - **`place_cover(media_pool, timeline, clips: tuple, slot: int, first: int, last: int) -> None`:**
    - One `AppendToTimeline` per clip: `{"mediaPoolItem", "startFrame": 0, "endFrame": last - first, "mediaType": 1, "trackIndex": slot (background) / slot + 1 (cover), "recordFrame": first}`.
    - Exit unless each returned item is on that track with start `first` and end `last`.
    - On the cover item, `SetProperty("ZoomX", COVER_ZOOM)`, `SetProperty("ZoomY", COVER_ZOOM)` and `SetProperty("Tilt", COVER_TILT)`.
  - **`add_covers(project, data, only: list[str], dry_run: bool) -> tuple[list[str], list[str]]`:** returns (changed, skipped). Order:
    1. `cover_clips` first, even on a dry run, so missing files stop it before anything.
    2. Then, for each post: skip it if there's a `"cover"` track; otherwise compute `cover_slot` and print `"{label}: the cover goes on V{slot}; V{slot}-V{top} move up 2"`.
    3. Unless it's a dry run: `backup(..., "before cover")`, `refocus`, `snapshot`, `open_tracks`, `place_cover`.
    4. Exit naming the backup unless `moved_as_expected(...)` holds and `GetEndFrame()` is unchanged.
  - **`main()`:** a `cover` subparser with `--dry-run` and `--only` (repeatable), like `add`. After a real run it saves the project and prints `"{n} changed, {m} left as they were. Backups are in Campaign timelines/Backups."`.

- [ ] **Step 1: Write the fakes and the failing tests in `test_cover.py`**

**Fakes:**
- **`Item(start, end, name, clip=False)`:**
  - `GetMediaPoolItem()` returns `object()` if `clip`, otherwise `None`;
  - `GetTrackTypeAndIndex()`;
  - `SetPosition(pos, linked)` asks its timeline to move it;
  - `SetProperty(key, value)` records into `.props`.
- **`Timeline(tracks: dict[int, list[Item]], names=None, locked=(), disabled=(), end=1000)`:**
  - It implements `GetName`, `GetTrackCount`, `GetItemListInTrack` (video and audio; audio is empty), `GetTrackName`/`SetTrackName`, `GetIsTrackLocked`/`SetTrackLock`, `GetIsTrackEnabled`/`SetTrackEnable`, `AddTrack` and `GetEndFrame`.
  - A move is **refused (returns False) when the destination track is locked or has an item overlapping the same stretch,** like Resolve.
- **`Pool(timeline)`:** `AppendToTimeline(infos)` puts a new `Item` on `infos[0]["trackIndex"]` at `recordFrame`, lasting `endFrame - startFrame`, and returns it in a list.

```python
def end_timeline(**kw):
    # V1 footage to the end, V2 a caption into the window, V3 and V4 cards, like most clips; window is [952, 1000).
    # V4 overlaps V2's stretch, so moving bottom-first (V2 -> V4 before V4 has moved) is refused by the fake.
    return Timeline({1: [Item(0, 1000, "Old_Glitch_Insta.mp4", clip=True)],
                     2: [Item(900, 990, "Text+")], 3: [Item(952, 1000, "Text+")], 4: [Item(900, 1000, "Text+")]},
                    names={1: "Clip", 2: "caption", 3: "headline", 4: "line"}, **kw)

class Slot(unittest.TestCase):
    def test_slot_is_above_the_highest_footage_at_the_end(self):
        self.assertEqual(cover_slot(end_timeline(), 952, 1000), 2)
        r5_mon = Timeline({1: [Item(0, 900, "talk.mp4", clip=True)], 2: [Item(890, 1000, "FTS.mp4", clip=True)],
                           3: [Item(952, 1000, "Text+")], 4: [Item(0, 100, "late.mp4", clip=True)]})
        self.assertEqual(cover_slot(r5_mon, 952, 1000), 3)  # V4's clip is long over by the end

    def test_no_footage_at_the_end_stops(self):
        with self.assertRaises(SystemExit):
            cover_slot(Timeline({2: [Item(952, 1000, "Text+")]}), 952, 1000)

class OpeningTracks(unittest.TestCase):
    def test_items_move_up_two_with_names_locks_and_enabled(self):
        tl = end_timeline(locked={2}, disabled={3})
        open_tracks(tl, 2)
        self.assertEqual([tl.GetTrackName("video", n) for n in range(1, 7)],
                         ["Clip", "cover background", "cover", "caption", "headline", "line"])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 4)], [(900, 990)])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 5)], [(952, 1000)])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 6)], [(900, 1000)])
        self.assertEqual((tl.GetIsTrackLocked("video", 4), tl.GetIsTrackEnabled("video", 5)), (True, False))
        self.assertEqual((tl.GetItemListInTrack("video", 2), tl.GetItemListInTrack("video", 3)), ([], []))
        self.assertTrue(all(tl.GetIsTrackEnabled("video", n) for n in (1, 2, 3, 4)))

    def test_open_tracks_stops_when_every_track_reads_off(self):
        tl = end_timeline(disabled={1, 2, 3, 4})
        with self.assertRaises(SystemExit) as stop:
            open_tracks(tl, 2)
        self.assertIn("off", str(stop.exception.code))
        self.assertEqual(tl.GetTrackCount("video"), 4)  # nothing added

    def test_a_refused_move_stops(self):
        tl = end_timeline()
        tl.GetItemListInTrack("video", 3)[0].SetPosition = lambda pos, linked=True: False
        with self.assertRaises(SystemExit):
            open_tracks(tl, 2)

class Checking(unittest.TestCase):
    def test_moved_as_expected(self):
        before = [("video", 1, 0, 1000, "a.mp4"), ("video", 2, 900, 990, "Text+"), ("audio", 1, 0, 1000, "a.mp4")]
        good = [("video", 1, 0, 1000, "a.mp4"), ("video", 2, 952, 1000, "cover-background.mp4"),
                ("video", 3, 952, 1000, "cover.mp4"), ("video", 4, 900, 990, "Text+"), ("audio", 1, 0, 1000, "a.mp4")]
        self.assertTrue(moved_as_expected(before, good, 2))
        self.assertFalse(moved_as_expected(before, [r if r[1] != 4 else ("video", 4, 901, 990, "Text+") for r in good], 2))

class Placing(unittest.TestCase):
    def test_both_clips_land_over_the_window_and_the_cover_is_sized(self):
        tl = end_timeline()
        open_tracks(tl, 2)
        place_cover(Pool(tl), tl, (object(), object()), 2, 952, 1000)
        bg, cover = tl.GetItemListInTrack("video", 2)[0], tl.GetItemListInTrack("video", 3)[0]
        self.assertEqual([(bg.start, bg.end), (cover.start, cover.end)], [(952, 1000), (952, 1000)])
        self.assertEqual(cover.props, {"ZoomX": 0.8, "ZoomY": 0.8, "Tilt": -240.0})

    def test_a_clip_that_lands_elsewhere_stops(self):
        tl = end_timeline()
        open_tracks(tl, 2)
        pool = Pool(tl)
        pool.AppendToTimeline = lambda infos: [Item(1000, 1048, "cover.mp4")]  # Resolve's "after the end"
        with self.assertRaises(SystemExit):
            place_cover(pool, tl, (object(), object()), 2, 952, 1000)
```

**`CoverCommand` tests:** build a project from `test_end_cards.FakeProject`-style fakes with one post timeline, `"R-4 Fri - Cue the sunrise"`. Use `DATA` limited to that post.
- **`test_missing_cover_clips_stop_before_anything`:** with `IMAGES` patched (`unittest.mock.patch("end_cards.IMAGES", Path(tmp))`) to an empty temporary folder, `add_covers(...)` raises `SystemExit` naming `cover_media.py`. No backup appears, and the timeline's tracks are unchanged.
- **`test_dry_run_and_skip_change_nothing`:**
  - The clips are found in the pool (put `Named("cover-background.mp4")` and `Named("cover.mp4")` in the root folder).
  - `add_covers(..., dry_run=True)` returns `([], [])` and leaves the track count unchanged.
  - With a `"cover"` track already there, a real run returns `([], ["R-4 Fri"])`.

- [ ] **Step 2: Run them to check they fail**

Run: `python -m unittest discover -s campaign/resolve -p "test_cover.py" -v`
Expected: an ImportError on `cover_slot`.

- [ ] **Step 3: Implement the constants and functions above in `end_cards.py`**

- **The `cover` subparser:** help `"put the cover under the end card in the last 2 seconds of every clip"`.
- **The docstring:** add the usage line `python campaign/resolve/end_cards.py cover [--dry-run] [--only "R-4 Fri"]`, and a short paragraph:
  - the two tracks, and which items move;
  - the backup;
  - the skip;
  - "run cover_media.py first".

- [ ] **Step 4: Run every test**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all OK. That's the 22 existing tests plus the new ones, with no failures.

---

### Task 3: Run it in Resolve

**Files:** none changed. This task changes the "Hootin EP clips" project.

**Interfaces:**
- Consumes: `end_cards.py cover` (Task 2) and the clips (Task 1).
- Produces: all 20 post timelines with the cover, plus 20 `"(before cover)"` backups.

- [ ] **Step 1: Dry run**

Run: `python campaign/resolve/end_cards.py cover --dry-run`
Expected:
- 20 lines;
- `R-5 Mon: the cover goes on V3`;
- every other clip on V2;
- `Dry run: nothing was changed.`

- [ ] **Step 2: One clip first**

Run: `python campaign/resolve/end_cards.py cover --only "R-5 Mon"`
Expected: `1 changed, 0 left as they were.`

- [ ] **Step 3: Check R−5 Mon by its frames**

With `timeline.ExportFrame(offset, {"outputType": "file", "filePath": ...})`, export the frames at one third of the way through and 12 frames before the end, into the scratchpad.

Expected:
- The mid frame is pixel-identical to the scratchpad's `stills/Rm5_Mon_mid.png`: `ImageChops.difference(...).getbbox()` is `None`.
- In the end frame, the cover sits under "hootinmusic.com", its top edge near 40% from the top of the frame and its bottom edge near 85%.
- If Tilt went the wrong way (the cover sits high), flip the sign of `COVER_TILT`, rerun Task 2's tests, restore R−5 Mon from its backup (delete the timeline, rename the backup) and run Step 2 again.

- [ ] **Step 4: The rest**

Run: `python campaign/resolve/end_cards.py cover`
Expected: `19 changed, 1 left as they were.`

- [ ] **Step 5: Look at all 20**

- Export each clip's mid frame and end frame.
- Compare each mid frame with the scratchpad's `stills/*_mid.png`. Expected: all identical.
- Make a contact sheet of the end frames and look at it.

Then delete the stray scratch files, and nothing else.

---

### Task 4: Docs

**Files:**
- Modify: `CLAUDE.md`, `campaign/marketing-plan.md`, `campaign/content-calendar.md`, `campaign/metricool/posts.toml`

- [ ] **Step 1: `CLAUDE.md`**
  - In the `end_cards.py` bullet, add the `cover` subcommand: it puts the cover under the end card's last 2 seconds; it runs after `add`; after a `build_timelines.py --rebuild` of a clip, run `add`, then `cover`, then `date` if the date is in.
  - Add a `cover_media.py` bullet: it makes the cover clips and the Premiere thumbnail; run it again only if the cover changes.
  - In the Folder list, add `campaign/images/`: the cover art, plus the clips and thumbnail made from it.
- [ ] **Step 2: `campaign/marketing-plan.md`**
  - **Decisions:** add "**The cover at the end of every clip** (decided 2026-12-04)" with:
    - the why: association by repetition, one anchor across clips that differ;
    - the last 2 seconds of every clip end on the cover;
    - no posts with just the art;
    - the profile pictures and the Premiere thumbnail.
  - **Phase 1:** mark the cover-art item received (2026-12-04; the only text is "HOOTIN"; no text-free version came). Add a done item for `end_cards.py cover`.
  - **Kickoff day:** DistroKid and the website use `campaign/images/Hootin_MuffinMusic_Art.jpg`. Set it as the profile picture on the Hootin Instagram, Facebook and YouTube accounts. When scheduling the Premiere, upload `campaign/images/cover-thumbnail.jpg` as its thumbnail.
  - **Wrap-up week (R+1):** after Friday's post, switch the profile pictures back.
  - **Still unknown:** remove "Whether cover art exists."
- [ ] **Step 3: `campaign/content-calendar.md`**
  - In R+1's "After Friday's post" step, add switching the profile pictures back.
  - In "YouTube video descriptions", add one line: the Premiere uses `campaign/images/cover-thumbnail.jpg` as its thumbnail.
- [ ] **Step 4: `campaign/metricool/posts.toml`**
  - Extend the `[clips].every` date-and-website rule: for those last 2 seconds the cover sits under the words (`end_cards.py cover`).
  - Delete R+1 Fri's step `"If the cover art is ready, end on it for 2 seconds."`.
- [ ] **Step 5: Check the TOML still loads and the preview's checks pass**

Run: `python campaign/metricool/build_csv.py --test`
Expected: it writes the test CSV with no errors.

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all OK.
