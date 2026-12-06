# The warm-up week and www.hootinmusic.com: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three "Coming soon" photo posts of the cover go out in the buffer week (R−6), loaded into
Metricool on kickoff day. "www.hootinmusic.com" replaces the bare address everywhere people see it,
including the end of all 20 clips in Resolve.

**Architecture:**
- `cover_media.py` draws a 1080×1350 image with Pillow.
- `posts.toml` gets a week marked `load = "kickoff"`, which `build_csv.py --kickoff` builds on its own and
  the normal build leaves out.
- The Resolve scripts skip photo posts (`type = "image"`).
- A new `end_cards.py www` puts "www." in front of every bare address in the clip timelines, the way
  `date` swaps dates, with a backup first.

**Tech Stack:** Python 3.11+ (tomllib), Pillow, the DaVinci Resolve Studio 21 scripting API, stdlib
unittest with hand-written fakes.

**Spec:** [docs/superpowers/specs/2026-12-05-warm-up-week-design.md](../specs/2026-12-05-warm-up-week-design.md)

## Global Constraints

- **Never run any git command,** read-only ones included (CLAUDE.md). Each task's "commit" step is a
  ledger line listing the files touched. The artist commits by hand.
- **Never use the daughter's name or any image of her**, in any file or image. "Max" in R+1 Fri is the
  artist's dog and is fine.
- **Resolve:**
  - Work only in the "Hootin EP clips" project.
  - Never switch the artist's open project.
  - Never run `build_timelines.py`; it isn't needed here.
  - Run `end_cards.py www` for real only after the artist says go.
- **The address** shown to people is exactly `www.hootinmusic.com`.
- **The image** is exactly 1080×1350. It uses the `headline` and `line` styles from
  `campaign/resolve/text-styles.toml`: font, style, colour, `px` and `outline`.
- **Photo posts** are the ones with `type = "image"` in `posts.toml`. They have no Resolve timeline.
- **The warm-up week** is `week = -6` with `load = "kickoff"`. `load` is either absent or exactly
  `"kickoff"`.
- **Tests:**
  - `python -m unittest discover -s campaign/resolve`, which has 57 tests passing today.
  - `python -m unittest discover -s campaign/metricool`, which is new.
  - In PowerShell, capture the output with `cmd /c "... > file 2>&1"` and read the summary lines.

## Review Focus

1. **A title with the address inside other text**, like "More at\nhootinmusic.com!". It gets "www."
   with the rest untouched (Task 5's `test_add_www`).
2. **An address that already has www in other capitals**, like "WWW.hootinmusic.com" or "Www.". It
   never gets a second one (Task 5's `test_add_www`).
3. **`--only "R-6 Mon"` given to `end_cards.py`.** It stops and says it's a photo post. It never silently
   matches nothing (Task 2's `test_only_a_photo_post_stops_and_says_so`).
4. **`--kickoff` when no week is marked**, or `load` misspelt. Either stops with a message and writes
   nothing (Task 3's `test_kickoff_with_no_kickoff_week_stops` and `test_load_must_be_kickoff`).
5. **Bahnschrift's variation name in another case** ("SemiBold" or "Semibold"). It's matched regardless
   of case. A font or variation that isn't there stops the run and names it (Task 1's
   `test_fonts_load_with_their_variation` and `test_a_missing_font_stops_and_names_it`).

---

### Task 1: The "Coming soon" image

**Files:**
- Modify: `campaign/resolve/cover_media.py`
- Test: `campaign/resolve/test_cover_media.py`
- Writes: `campaign/images/coming-soon.jpg`

**Interfaces:**
- Produces:
  - `coming_soon_frame(art: Image.Image, styles: dict, fonts: Path = FONTS) -> Image.Image`
  - `load_font(style: dict, fonts: Path = FONTS) -> ImageFont.FreeTypeFont`
  - `write_coming_soon(art: Image.Image, path: Path, styles: dict, fonts: Path = FONTS) -> None`
  - `main(argv: list[str] | None = None) -> None`, which takes `--coming-soon`
  - the constants `COMING_SOON = "coming-soon.jpg"`, `COMING_SOON_SIZE = (1080, 1350)` and `LINES`
  - Task 4 hands the file to the artist. Task 6 documents it.

- [ ] **Step 1: Write the failing tests** in `test_cover_media.py`. Load `STYLES` from `text-styles.toml`
  the same way `test_end_cards.py` does. `WINDOWS_FONTS` is
  `Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"`, and the tests needing real fonts are under
  `@unittest.skipUnless((WINDOWS_FONTS / "georgiaz.ttf").exists() and (WINDOWS_FONTS / "bahnschrift.ttf").exists(), "needs Windows fonts")`.

```python
class ComingSoon(unittest.TestCase):
    def setUp(self):
        self.art = Image.new("RGB", (300, 300), (200, 120, 100))

    def test_coming_soon_is_4_by_5_with_the_cover_in_the_lower_middle(self):
        frame = coming_soon_frame(self.art, STYLES)
        self.assertEqual(frame.size, (1080, 1350))
        self.assertEqual(frame.getpixel((540, 824)), (200, 120, 100))   # the sharp cover, centred in its box
        self.assertLess(frame.getpixel((20, 1330))[0], 200 * 0.5)        # the blurred, darkened cover around it

    def test_orange_headline_and_white_lines_sit_above_the_cover(self):
        frame = coming_soon_frame(self.art, STYLES)
        top = frame.crop((0, 0, 1080, 380))
        orange = sum(1 for p in top.getdata() if abs(p[0] - 0xff) < 20 and abs(p[1] - 0xa3) < 25 and p[2] < 110)
        white = sum(1 for p in top.getdata() if min(p) > 235)
        self.assertGreater(orange, 2000)   # "Muffin Music"
        self.assertGreater(white, 1500)    # "Coming soon" and the website

    def test_nothing_but_background_in_the_strips_the_grid_crops(self):
        frame = coming_soon_frame(self.art, STYLES)
        for box in ((0, 0, 34, 1350), (1046, 0, 1080, 1350)):
            self.assertLess(max(max(p) for p in frame.crop(box).getdata()), 120)  # no text, no sharp cover

    def test_the_website_line_matches_the_clips(self):
        from end_cards import WEBSITE   # inside the test: end_cards imports cover_media
        self.assertEqual([words for _, words, _ in LINES], ["Muffin Music", "Coming soon", WEBSITE])

    def test_fonts_load_with_their_variation(self):
        def ink(font):
            img = Image.new("L", (700, 100), 0)
            ImageDraw.Draw(img).text((10, 10), "Coming soon", font=font, fill=255)
            return sum(1 for p in img.getdata() if p > 128)

        self.assertEqual(load_font(STYLES["headline"]).size, 104)
        line = load_font(STYLES["line"])
        self.assertEqual(line.size, 58)
        regular = ImageFont.truetype(str(WINDOWS_FONTS / "bahnschrift.ttf"), 58)   # the variable font's default
        self.assertGreater(ink(line), ink(regular))                                # SemiBold is heavier

    def test_write_coming_soon_keeps_the_arts_colour_profile(self):
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        self.art.info["icc_profile"] = profile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.jpg"
            write_coming_soon(self.art, path, STYLES)
            with Image.open(path) as saved:
                self.assertEqual((saved.format, saved.size, saved.info.get("icc_profile")), ("JPEG", (1080, 1350), profile))

    def test_coming_soon_flag_writes_only_the_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            art = Path(tmp) / "art.jpg"
            self.art.save(art)
            with mock.patch.object(cover_media, "IMAGES", Path(tmp)), mock.patch.object(cover_media, "ART", art):
                cover_media.main(["--coming-soon"])
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["art.jpg", "coming-soon.jpg"])


class MissingFont(unittest.TestCase):   # no skip: needs no fonts
    def test_a_missing_font_stops_and_names_it(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(SystemExit) as stop:
                load_font(STYLES["headline"], Path(empty))
        self.assertIn("georgiaz.ttf", str(stop.exception.code))
```

  `ComingSoon` takes the skip decorator. The imports grow to `os`, `from unittest import mock`,
  `from PIL import ImageCms, ImageDraw, ImageFont`, `import cover_media`, and the new names from
  `cover_media`.

- [ ] **Step 2: Run the tests to see them fail.**
  Run: `python -m unittest discover -s campaign/resolve -p test_cover_media.py -v`
  Expected: an ImportError for `coming_soon_frame` (the whole module fails to load).

- [ ] **Step 3: Implement it in `cover_media.py`.**
  - **Fonts.** `FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"`.
    - `FONT_FILES = {("Georgia", "Bold Italic"): ("georgiaz.ttf", None), ("Bahnschrift", "SemiBold"): ("bahnschrift.ttf", "SemiBold")}`.
    - `load_font` opens the file at `style["px"]`.
    - When there's a variation, it picks it from `get_variation_names()` regardless of case and spaces.
    - A missing file, or a missing variation, is a `sys.exit` naming it, like "georgiaz.ttf isn't in
      C:\Windows\Fonts". It never falls back to another font.
  - **Layout.** Use these starting values and tune them by eye in Step 5:
    - `LINES = (("headline", "Muffin Music", 128), ("line", "Coming soon", 226), ("line", "www.hootinmusic.com", 292))`,
      as style, words and centre y in px.
    - `COVER_BOX = (108, 392, 972, 1256)`, an 864 px square.
  - **`coming_soon_frame`**, in order:
    1. `background_frame(art, COMING_SOON_SIZE)`;
    2. paste the art resized to 864×864 at `COVER_BOX`;
    3. draw each line centred at x=540 with `anchor="mm"`.
       - Fill: the style's colour.
       - Outline: a black stroke of `max(2, round(px * outline / 2))`.
       - Shadow, drawn under the text: black at alpha 204, 8 px lower, blurred with `GaussianBlur(6)`
         on its own RGBA layer and composited.
  - **`write_coming_soon`** saves a JPEG at quality 92. It passes `icc_profile=art.info["icc_profile"]`
    when the art has one.
  - **`main(argv)`** parses `--coming-soon`.
    - It loads the styles from `STYLES` (import it from `build_timelines`, as `CAMPAIGN` already is).
    - It always writes `coming-soon.jpg`. Without the flag it also writes the two clips and the
      thumbnail, as today.
    - It prints the path of each file it wrote.
  - **The docstring** lists `coming-soon.jpg` (1080×1350, the warm-up posts' image) and `--coming-soon`.

- [ ] **Step 4: Run the tests to see them pass.**
  Run: `python -m unittest discover -s campaign/resolve -p test_cover_media.py -v`
  Expected: all pass, with none skipped on this machine.

- [ ] **Step 5: Make the real image and look at it.**
  Run: `python campaign/resolve/cover_media.py --coming-soon`
  Expected: it prints `...\campaign\images\coming-soon.jpg`. Open the image with Read and check:
  - the three lines are readable, above the cover, with nothing touching;
  - the cover isn't cropped;
  - the outer 34 px on each side hold only background.

  Adjust `LINES` and `COVER_BOX` until it looks like the clips' end card, then re-run Step 4. Record the
  final values in the ledger.

- [ ] **Step 6: Run the whole suite.**
  Run: `cmd /c "python -m unittest discover -s campaign/resolve > <workspace>\t1.txt 2>&1"`, then read the
  last lines.
  Expected: `Ran 65 tests` and `OK`. That's 57 plus 8, or fewer if some are skipped, with the skips named.

- [ ] **Step 7: Ledger line** (no commit): files `cover_media.py`, `test_cover_media.py` and
  `campaign/images/coming-soon.jpg`.

### Task 2: The Resolve scripts skip photo posts

**Files:**
- Modify: `campaign/resolve/build_timelines.py` (the main loop)
- Modify: `campaign/resolve/end_cards.py` (`post_timelines`, `pick_posts`)
- Test: `campaign/resolve/test_build_timelines.py`, `campaign/resolve/test_end_cards.py`,
  `campaign/resolve/test_website_tail.py`

**Interfaces:**
- Produces, in `build_timelines.py`:
  - `is_photo(post: dict) -> bool`, which is true when `post.get("type") == "image"`;
  - `clip_weeks(data: dict) -> list[tuple[int, dict, list[dict]]]`, giving the folder number, the week
    and its non-photo posts, for the weeks that have any, numbered from 1.
- `end_cards.post_timelines` leaves photo posts out.
- `end_cards.pick_posts` stops on a photo post's label, saying it's a photo post with no clip.
- Task 5's `www` and the existing `add`, `date` and `cover` all go through `pick_posts`.

- [ ] **Step 1: Write the failing tests.**

```python
# test_build_timelines.py
WEEKS = {"week": [
    {"week": -6, "focus": "Warm-up", "post": [{"day": "Mon", "name": "Coming soon", "type": "image"}]},
    {"week": -5, "focus": "The story", "post": [{"day": "Mon", "name": "The story"},
                                                {"day": "Fri", "name": "A photo", "type": "image"}]},
    {"week": -4, "focus": "Faster Than Slow", "post": [{"day": "Mon", "name": "Faster Than Slow"}]}]}

class ClipWeeks(unittest.TestCase):
    def test_photo_posts_and_photo_only_weeks_get_no_timeline_or_folder(self):
        got = [(n, week["week"], [p["name"] for p in posts]) for n, week, posts in clip_weeks(WEEKS)]
        self.assertEqual(got, [(1, -5, ["The story"]), (2, -4, ["Faster Than Slow"])])  # folders keep "1 R-5 ..."

# test_end_cards.py
PHOTO_DATA = {"week": [{"week": -6, "post": [{"day": "Mon", "name": "Coming soon", "type": "image"}]}] + DATA["week"]}

class PhotoPosts(unittest.TestCase):
    def test_photo_posts_have_no_timeline(self):
        self.assertEqual([p[0] for p in post_timelines(PHOTO_DATA)], ["R-4 Mon", "R-4 Fri", "R Fri"])

    def test_only_a_photo_post_stops_and_says_so(self):
        with self.assertRaises(SystemExit) as stop:
            pick_posts(PHOTO_DATA, ["R-6 Mon"])
        self.assertIn("R-6 Mon", str(stop.exception.code))
        self.assertIn("photo", str(stop.exception.code))
```

  In `test_website_tail.py`, add a test showing that `the_post` and `pick_posts(data, ["R+1 Fri"])` still
  find R+1 Fri when the data starts with a photo-only R−6 week. Build that data from the module's
  existing test data, with the R−6 week put first.

- [ ] **Step 2: Run the tests to see them fail.**
  Run: `python -m unittest discover -s campaign/resolve -v`
  Expected:
  - an ImportError for `clip_weeks`;
  - `test_photo_posts_have_no_timeline` fails, listing "R-6 Mon";
  - the photo `--only` test fails because nothing stops (no SystemExit).
  - The website_tail test may already pass. If it does, that's evidence, not a defect: note it in the
    ledger.

- [ ] **Step 3: Implement it.**
  - `is_photo` and `clip_weeks` go in `build_timelines.py`. Its main loop becomes
    `for n, week, posts in clip_weeks(data):`, with the folder named `f"{n} {week_label(week['week'])} {week['focus']}"`
    as before.
  - `end_cards.post_timelines` skips `is_photo` posts.
  - `pick_posts` first checks the `only` labels against the photo posts' labels. It stops with
    `R-6 Mon is a photo post, with no clip in Resolve. Nothing was changed.` (joined for several), then
    does the existing unknown-label check.

- [ ] **Step 4: Run the tests to see them pass.**
  Run: `cmd /c "python -m unittest discover -s campaign/resolve > <workspace>\t2.txt 2>&1"`
  Expected: `OK`, with 4 more tests than after Task 1.

- [ ] **Step 5: Ledger line** (no commit): files `build_timelines.py`, `end_cards.py` and the three test
  files.

### Task 3: `build_csv.py --kickoff`

**Files:**
- Modify: `campaign/metricool/build_csv.py`
- Create: `campaign/metricool/test_build_csv.py`

**Interfaces:**
- Produces:
  - `select_posts(data: dict, kickoff: bool) -> tuple[list[tuple[dict, dict]], list[tuple[dict, dict]]]`,
    which returns the (week, post) pairs built and the ones left out;
  - `out_name(test: bool, kickoff: bool) -> str`;
  - the CLI flag `--kickoff`.
- Task 6 documents it.

- [ ] **Step 1: Write the failing tests** in the new `test_build_csv.py`.
  - The module docstring is the run line:
    `python -m unittest discover -s campaign/metricool -v`.
  - `POSTS_TOML` is a string holding:
    - `[release]`: `date = 2027-03-05`, `ep_title = "Muffin Music"`,
      `link = "https://distrokid.com/hyperfollow/hootin/muffin-music"` and `time = "18:00"`;
    - week −6, with `load = "kickoff"`, `focus = "Warm-up"` and `hashtags = "#newmusic"`, and two image
      posts (Mon and Wed) with `clip_url = "https://drive.google.com/file/d/IMG/view"`;
    - week −5, with one video post (Mon) and `clip_url = "https://drive.google.com/file/d/VID/view"`.
  - Each post has a title and a caption containing `[EP TITLE]`.
  - A helper `run(args, toml=POSTS_TOML)`:
    - writes the TOML to a temp dir;
    - patches `build_csv.POSTS` and `build_csv.HERE` to that dir, and `sys.argv` to
      `["build_csv.py", *args]`;
    - calls `build_csv.main()` with stdout and stderr captured, catching `SystemExit` as `code` (0 when
      there was none);
    - returns `(stdout, stderr, rows_by_file, code)`, where `rows_by_file` maps each CSV written in the
      temp dir to its rows as dicts, read with `encoding="utf-8-sig"`.

```python
class Kickoff(unittest.TestCase):
    def test_the_default_build_leaves_the_kickoff_week_out(self):
        out, _, files, code = run([])
        self.assertEqual(code, 0)
        rows = files["metricool-import.csv"]
        self.assertEqual([r["Date"] for r in rows], ["2027-01-25", "2027-01-25"])   # R-5 Mon only
        self.assertIn("R-6 Mon", out)
        self.assertIn("--kickoff", out)

    def test_kickoff_builds_only_the_kickoff_week(self):
        _, _, files, _ = run(["--kickoff"])
        self.assertEqual(list(files), ["metricool-kickoff.csv"])
        rows = files["metricool-kickoff.csv"]
        self.assertEqual(sorted({r["Date"] for r in rows}), ["2027-01-18", "2027-01-20"])
        self.assertEqual(len(rows), 4)
        self.assertEqual({(r["Youtube"], r["Draft"]) for r in rows}, {("false", "false")})
        self.assertEqual({r["Instagram Post Type"] for r in rows if r["Instagram"] == "true"}, {"POST"})

    def test_kickoff_test_is_the_first_warm_up_post_as_a_draft(self):
        _, _, files, _ = run(["--kickoff", "--test"])
        rows = files["metricool-test.csv"]
        self.assertEqual({(r["Date"], r["Draft"]) for r in rows}, {("2027-01-18", "true")})

    def test_test_alone_is_still_the_first_clip(self):
        _, _, files, _ = run(["--test"])
        self.assertEqual({r["Date"] for r in files["metricool-test.csv"]}, {"2027-01-25"})

    def test_load_must_be_kickoff(self):
        _, err, files, code = run([], POSTS_TOML.replace('load = "kickoff"', 'load = "kick-off"'))
        self.assertNotEqual(code, 0)
        self.assertIn("load", err)
        self.assertEqual(files, {})

    def test_kickoff_with_no_kickoff_week_stops(self):
        _, err, files, code = run(["--kickoff"], POSTS_TOML.replace('load = "kickoff"\n', ""))
        self.assertNotEqual(code, 0)
        self.assertIn("kickoff", err)
        self.assertEqual(files, {})
```

- [ ] **Step 2: Run the tests to see them fail.**
  Run: `python -m unittest discover -s campaign/metricool -v`
  Expected:
  - the default-build test fails, because R−6's dates are in the file;
  - the `--kickoff` tests fail with argparse's "unrecognized arguments" (SystemExit 2);
  - the `load` test fails, because nothing checks `load`.

- [ ] **Step 3: Implement it.**
  - `select_posts` splits the pairs on `week.get("load") == "kickoff"`. It returns the matching pairs
    when `kickoff` is true, and the others otherwise, together with the left-out pairs.
  - In `main`:
    - Check every week's `load` (absent or `"kickoff"`) before anything else, adding
      `R-6: load must be "kickoff", or left out.` to `errors`.
    - With `--kickoff` and no kickoff pairs, `fail` with
      `No week has load = "kickoff" in posts.toml, so there's nothing to load on kickoff day.`
    - `--test` takes the first selected pair.
    - The file name comes from `out_name`: test → `metricool-test.csv`, kickoff →
      `metricool-kickoff.csv`, otherwise `metricool-import.csv`.
    - After its list, the default build prints a line naming the left-out posts, like
      `Left out, because they're loaded on kickoff day with --kickoff: R-6 Mon (Coming soon), R-6 Wed (Nearly there).`
  - Add `--kickoff` to the docstring's usage lines.

- [ ] **Step 4: Run the tests to see them pass.**
  Run: `cmd /c "python -m unittest discover -s campaign/metricool -v > <workspace>\t3.txt 2>&1"`
  Expected: `Ran 6 tests` and `OK`.

- [ ] **Step 5: Ledger line** (no commit): files `build_csv.py` and `test_build_csv.py`.
  `metricool-kickoff.csv` matches `.gitignore`'s `campaign/metricool/metricool-*.csv`, which the builder
  check already confirmed.

### Task 4: The warm-up week in `posts.toml`, and R+1 Fri's caption

**Files:**
- Modify: `campaign/metricool/posts.toml`

**Interfaces:**
- Consumes:
  - from Task 1, `coming-soon.jpg`;
  - from Task 2, photo posts being skipped;
  - from Task 3, `load = "kickoff"`.
- Produces: week −6, first in the file, with the three posts in the spec's table.

- [ ] **Step 1: Record the folders and timelines as they stand today.**
  In one Python one-off, from `campaign/resolve`, run:
  - `[(n, w["week"]) for n, w, _ in clip_weeks(data)]`;
  - `[p[1] for p in post_timelines(data)]`.

  Save both to `<workspace>\before.json`.
  Expected: 7 weeks (R−5 to R+1) numbered 1–7, and 20 timeline names.

- [ ] **Step 2: Edit `posts.toml`.**
  - **The header comment.** Under "Each post", add a "Each week" note:
    `load = "kickoff"` means the week is loaded into Metricool on kickoff day with
    `build_csv.py --kickoff`, and left out of the normal import.
  - **The new week.** Add it before `# ---- R-5`, with its own `# ---------------- R-6` divider:
    - `week = -6`, `focus = "Warm-up"`, `hashtags = "#newmusic #indieartist #comingsoon"` and
      `load = "kickoff"`;
    - three `[[week.post]]` entries, each with `type = "image"` and `clip_url = ""` (the artist fills it
      in once the image is on Drive).
    - The days, names, titles and captions are exactly the spec's table: R−6 Mon "Coming soon", Wed
      "Nearly there", Fri "Monday". Each caption's two paragraphs are separated by a blank line.
    - A comment above the week:
      `# The warm-up: the cover with "Coming soon" (campaign/images/coming-soon.jpg, from cover_media.py), the same image all three times. No YouTube, no link.`
  - **R+1 Fri's caption.** Its last line becomes
    `Everything else I've made is at www.hootinmusic.com: two albums, five singles and the jam sessions.`
  - **The clip rule.** `[clips] every`'s "The date and hootinmusic.com close every clip" becomes
    "The date and www.hootinmusic.com close every clip".

- [ ] **Step 3: Check it.** Run one Python one-off and compare with the expected results:
  - `clip_weeks` and `post_timelines` give exactly what `before.json` holds, so no folder or timeline name
    changes.
  - Week −6 has 3 posts, all `type = "image"`.
  - There's no `[LINK]` or `[DATE]` in their captions.
  - Each title is at most 90 characters with the EP title filled in.
  - `build_csv.check_post` on each gives only the `clip_url is empty` error.
  - `preview.render_page()` returns HTML containing "Coming soon", "Nearly there" and "Monday".
  - A grep of `posts.toml` for `hootinmusic.com` not preceded by `www.` finds only the `[videos]`
    comment `# The phone's screen recording of hootinmusic.com, …`. It names the site as a thing, not
    an address for people to type, so it stays.

  Expected: every check true. Record the outputs in the ledger.

- [ ] **Step 4: Run both suites.**
  Expected: `campaign/resolve` OK (same count as after Task 2), and `campaign/metricool` OK (6).

- [ ] **Step 5: Ledger line** (no commit): file `posts.toml`.

### Task 5: `end_cards.py www`

**Files:**
- Modify: `campaign/resolve/end_cards.py`
- Test: `campaign/resolve/test_end_cards.py`

**Interfaces:**
- Consumes: from Task 2, `pick_posts` without photo posts.
- Produces:
  - `add_www(text: str) -> str`;
  - `www_timeline(timeline, dry_run: bool) -> list[tuple[str, str]]`;
  - `has_address(timeline) -> bool`;
  - `put_in_www(project, data, only: list[str], dry_run: bool) -> tuple[list[str], list[str], list[str]]`,
    which returns the labels changed, already right, and with no address;
  - the subcommand `www [--dry-run] [--only LABEL]`;
  - `WEBSITE = "www.hootinmusic.com"`.
- Task 7 runs it live.

- [ ] **Step 1: Write the failing tests.**
  - Change the three existing expectations of `"hootinmusic.com"` in `EndCardPlan` to
    `"www.hootinmusic.com"`.
  - Add:

```python
class AddingWww(unittest.TestCase):
    def test_add_www(self):
        for old, new in [("hootinmusic.com", "www.hootinmusic.com"),
                         ("www.hootinmusic.com", "www.hootinmusic.com"),
                         ("WWW.hootinmusic.com", "WWW.hootinmusic.com"),
                         ("Www.HootinMusic.com", "Www.HootinMusic.com"),
                         ("HOOTINMUSIC.COM", "WWW.HOOTINMUSIC.COM"),
                         ("More at\nhootinmusic.com!", "More at\nwww.hootinmusic.com!"),
                         ("https://hootinmusic.com", "https://www.hootinmusic.com"),
                         ("Coming soon", "Coming soon")]:
            self.assertEqual(add_www(old), new, old)

    def test_www_timeline(self):
        timeline = FakeTimeline({3: [title_item(0, 96, "Old Glitch. Coming soon.", 0.8, 0.098)],
                                 7: [title_item(900, 948, "hootinmusic.com", 0.70275, 0.068)],
                                 8: [title_item(900, 948, "www.hootinmusic.com", 0.6, 0.068)]})
        self.assertEqual(www_timeline(timeline, dry_run=True), [("hootinmusic.com", "www.hootinmusic.com")])
        self.assertEqual(timeline.text_on(7), "hootinmusic.com")   # a dry run changes nothing
        www_timeline(timeline, dry_run=False)
        self.assertEqual((timeline.text_on(3), timeline.text_on(7), timeline.text_on(8)),
                         ("Old Glitch. Coming soon.", "www.hootinmusic.com", "www.hootinmusic.com"))

    def test_www_timeline_stops_if_resolve_does_not_keep_the_change(self):
        class StuckTool(FakeTool):
            def SetInput(self, key, value):
                return True  # says yes, keeps the old text

        item = title_item(0, 96, "hootinmusic.com", 0.70275, 0.068)
        item.tool = StuckTool()
        item.tool.inputs.update({"StyledText": "hootinmusic.com", "Center": {1: 0.5, 2: 0.70275, 3: 0.0}, "Size": 0.068})
        with self.assertRaises(SystemExit) as stop:
            www_timeline(FakeTimeline({7: [item]}), dry_run=False)
        self.assertIn("R-4 Mon - Faster Than Slow", str(stop.exception.code))

    def test_has_address(self):
        self.assertTrue(has_address(FakeTimeline({7: [title_item(0, 48, "WWW.HootinMusic.com", 0.7, 0.068)]})))
        self.assertFalse(has_address(FakeTimeline({3: [title_item(0, 48, "Coming soon", 0.7, 0.068)]})))

    def test_the_date_swap_leaves_the_website_alone(self):
        timeline = FakeTimeline({7: [title_item(900, 948, "www.hootinmusic.com", 0.7, 0.068)]})
        self.assertEqual(swap_timeline(timeline, "March 14th", dry_run=True), [])
```

  For `put_in_www`, add a `PuttingInWww` class with its own fake project, built on the existing fakes:

```python
class WwwProject(FakeProject):
    """FakeProject whose timelines carry titles, and which can be made current (refocus needs it)."""
    def add_titled(self, name, folder, tracks):
        project = self

        class Timeline(FakeTimeline):
            def GetName(self):
                return name

            def DuplicateTimeline(self, new_name):
                return project.add_titled(new_name, folder, {})

        folder.clips.append(Named(name))
        self.timelines.append(Timeline(tracks, names={7: "end website"}))
        return self.timelines[-1]

    def SetCurrentTimeline(self, timeline):
        return True

WWW_DATA = {"week": [{"week": -4, "post": [{"day": "Mon", "name": "Faster Than Slow"},
                                           {"day": "Wed", "name": "Fixed"}, {"day": "Fri", "name": "Bare"}]}]}
```

  `setUp` makes week and Backups folders as `Backups.setUp` does. It adds:
  - "R-4 Mon - Faster Than Slow", with "hootinmusic.com" on track 7;
  - "R-4 Wed - Fixed", with "www.hootinmusic.com" on track 7;
  - "R-4 Fri - Bare", with only "Coming soon" on track 6.

  `FakeTimeline.GetName` is overridden per timeline, so each one keeps its own name. Then assert:
  - **A timeline reading "hootinmusic.com":** it's backed up as `"<name> (before www)"` in Backups and
    changed, and its label is in `changed`.
  - **A timeline already reading "www.hootinmusic.com":** no backup, unchanged, label in
    `already right`.
  - **A timeline with no address title:** no backup, label in `no address`.
  - **With `dry_run=True`:** no backups, no changes, the same three lists.

- [ ] **Step 2: Run the tests to see them fail.**
  Run: `python -m unittest discover -s campaign/resolve -p test_end_cards.py -v`
  Expected: an ImportError for `add_www` (the whole module fails to load). With the import temporarily
  narrowed, the three `EndCardPlan` tests fail on "hootinmusic.com" != "www.hootinmusic.com".

- [ ] **Step 3: Implement it.**
  - **`add_www`** uses `re.sub(r"(?<!www\.)\bhootinmusic\.com", ..., flags=re.I)`. It puts `"WWW."`
    in front when the matched text `isupper()`, and `"www."` otherwise.
  - **`www_timeline`** mirrors `swap_timeline`: it changes, reads back, and stops naming the timeline
    and `{TOP}/{BACKUPS}`.
  - **`has_address`** is true for any Text+ title containing `hootinmusic.com`, regardless of case.
  - **`put_in_www`**, for each post timeline from `find_post_timelines(project, pick_posts(data, only))`:
    - it first gets the changes with `dry_run=True`;
    - if there are none, the label goes into `no address` (when not `has_address`) or `already right`;
    - otherwise, unless it's a dry run, it backs up with `backup(project, timeline, "before www")`, calls
      `refocus`, then `www_timeline(timeline, False)`.
    - It prints every `label: 'old' -> 'new'`, longest new line first.
    - It then prints the counts, and names the no-address timelines with "check these in Resolve".
  - **The `www` subparser** has `--dry-run` and `--only`, as `date` has. `main` saves the project after a
    real run. The final line names the backups folder.
  - **`WEBSITE`** becomes `"www.hootinmusic.com"`.
  - **The docstring** gains the `www` usage line and a paragraph on what it does. Its examples say
    "www.hootinmusic.com".

- [ ] **Step 4: Run the suite to see it pass.**
  Run: `cmd /c "python -m unittest discover -s campaign/resolve > <workspace>\t5.txt 2>&1"`
  Expected: `OK`.

- [ ] **Step 5: Ledger line** (no commit): files `end_cards.py` and `test_end_cards.py`.

### Task 6: The docs

**Files:**
- Modify: `campaign/marketing-plan.md`, `campaign/content-calendar.md`, `CLAUDE.md`

- [ ] **Step 1: Make the edits in the spec's "6. The docs".** Each one is:
  - **`marketing-plan.md`:**
    - **The new decision**, "The warm-up week (decided 2026-12-05)". Put it after "The cover at the end
      of every clip". It says:
      - why: the dormant accounts;
      - what: three photo posts of `coming-soon.jpg` in R−6, Mon/Wed/Fri at 6 pm;
      - no YouTube, no link and no date;
      - loaded on kickoff day;
      - the image is overwritten in `GoogleDriveSync/` under the same name if it's ever remade.
    - **"The cover at the end of every clip"**: "There are no posts with just the art" gains "except
      the three warm-up posts in the buffer week".
    - **"The date and website on screen"**, and the Phase 1 and kickoff bullets that name the address,
      use www.hootinmusic.com. That includes the Instagram, Facebook, YouTube and TikTok bio steps.
    - **The Phase 1 checklist** gains: "**The warm-up image.** `python campaign/resolve/cover_media.py --coming-soon` makes `campaign/images/coming-soon.jpg`; check it, put it in `GoogleDriveSync/`, share it like the clips, and paste its link into the three R−6 posts' `clip_url`."
    - **Kickoff day**, after "Fill in `[release]`", gains a step:
      - **When:** before R−6 Mon at 6 pm.
      - **First:** `python campaign/metricool/build_csv.py --kickoff --test`. Import it and check the time
        and the image, then delete it.
      - **Then:** `build_csv.py --kickoff`, and import `metricool-kickoff.csv`, which holds 3 posts as 6
        rows.
      - Kickoff therefore has to happen by the weekend before R−6.
    - **The buffer week's** "Nothing posts this week" becomes "The three warm-up posts go out (loaded on
      kickoff day). Otherwise this week is for…".
    - **The buffer week's step 4.2** notes that the import leaves out the warm-up posts.
    - **The Phase 2 table** gains an R−6 row: "Warm-up", "the cover, 'Coming soon', three times", by
      hand "Optional: reply to comments".
    - **"How much work"**: kickoff day "about 2 hours" stays, with a note "plus about 10 min loading the
      warm-up".
    - **"My calls" → Cadence** mentions the warm-up week.
  - **`content-calendar.md`:**
    - an R−6 section before R−5, with nothing required by hand and optionally replying to comments;
    - line 82's bio step uses www.hootinmusic.com.
  - **`CLAUDE.md`:**
    - In the `cover_media.py` bullet: it also makes `coming-soon.jpg`, and `--coming-soon` makes only
      that.
    - In the `end_cards.py` bullet: `www` puts "www." in front of every bare address, once (done
      date to be filled in by Task 7), backing up as "(before www)". "hootinmusic.com" in the `add`
      sentence becomes www.
    - The Metricool bullet: `build_csv.py --kickoff` builds the weeks marked `load = "kickoff"`.
    - A line saying photo posts (`type = "image"`) have no Resolve timeline, and the Resolve scripts skip
      them.
    - The tests line adds `python -m unittest discover -s campaign/metricool`.

- [ ] **Step 2: Check it.** Grep the three files, and `posts.toml`, for `hootinmusic.com` not preceded by
  `www.`.
  Expected: only historical mentions remain: the site's own name in "the phone's recording of
  hootinmusic.com", and dated past records like "`add` put … there (done 2026-12-03)", where the text
  describes what happened then. List each one left, and why, in the ledger.

- [ ] **Step 3: Ledger line** (no commit): the three files.

### Task 7: The live `www` run in Resolve

**Files:** none in the repo. It changes the "Hootin EP clips" project and updates `CLAUDE.md` with the
done date.

**Interfaces:**
- Consumes: from Task 5, `end_cards.py www`.

- [ ] **Step 1: Ask the artist for the go-ahead.**
  - Ask them to open "Hootin EP clips" in Resolve and to say they're not mid-edit.
  - Don't switch projects yourself.
  - This step is a stop: wait for the answer.

- [ ] **Step 2: The dry run.**
  Run: `python campaign/resolve/end_cards.py www --dry-run`
  Expected:
  - a list of `label: '…hootinmusic.com…' -> '…www.hootinmusic.com…'` lines;
  - "already right" for the clips the artist fixed;
  - no "no address" clips, or each one named;
  - "Dry run: nothing was changed."

  Show the artist the counts. If any clip has no address, ask before going on.

- [ ] **Step 3: The real run.**
  Run: `python campaign/resolve/end_cards.py www`
  Expected:
  - the same changes as the dry run;
  - a backup "(before www)" for each changed clip;
  - the project saved.

- [ ] **Step 4: Read back.** A throwaway scratchpad script lists every Text+ title containing
  "hootinmusic" in the 20 timelines, and puts the current timeline back after.
  Expected:
  - every one reads "www.hootinmusic.com", possibly with the artist's other text around it;
  - a second `end_cards.py www --dry-run` lists 0 changes;
  - `website_tail.py --dry-run` still says R+1 Fri already has the website;
  - `end_cards.py add --dry-run` and `cover --dry-run` still say each clip already has its end card and
    cover.

- [ ] **Step 5: Run both suites, then write the ledger lines.**
  - Fill in CLAUDE.md's "(done …)" for `www`.
  - Ledger: Task 7 complete, with the counts and the read-back.
