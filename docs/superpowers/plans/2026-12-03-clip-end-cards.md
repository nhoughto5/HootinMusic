# Clip End Cards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a date line and the website to the end of all 20 campaign clips in the artist's existing Resolve timelines now ("Coming soon"). Later, one command swaps every "Coming soon" for the release date.

**Architecture:**
- **`campaign/resolve/end_cards.py`:** one script with two commands, `add` and `date`.
- **Pure logic** (what each clip gets, where it goes, the date text) is unit-tested without Resolve.
- **The Resolve side** reuses `build_timelines.py`'s connection and Text+ styling. It only ever adds titles on three new tracks or edits title text, after backing up each timeline.

**Tech Stack:** Python 3.11 standard library, DaVinci Resolve Studio 21 scripting API, and `unittest` (pytest isn't installed).

**Spec:** `docs/superpowers/specs/2026-12-03-clip-end-cards-design.md`

## Global Constraints

- **No git commands** (CLAUDE.md, set 2026-12-01). No task commits. The artist commits when they choose.
- **Only touch the "Hootin EP clips" project,** and in it only the 20 post timelines whose names come from `posts.toml` (`"<label> - <post name>"`, as `build_timelines.py` names them). Never touch "Text style", "Text style F", the session timeline or any backup.
- **Never move, trim or delete anything already in a timeline.** Duplicate every timeline into "Campaign timelines/Backups" before changing it.
- **Copy, exactly:**
  - "Muffin Music";
  - "Coming soon", or "Out now" on release day and after (R Fri, and every R+1 post);
  - "hootinmusic.com";
  - the date as "March 14th" (full month, day with its ordinal);
  - "Coming soon" becomes "Coming March 14th", keeping the case of the C and any punctuation after it.
- **Style F** comes from `campaign/resolve/text-styles.toml`: headline style for "Muffin Music", line style for the date and website lines.
- **The window is the last 2 seconds of each clip:** 48 frames at 24 fps.
- **Tests:** `python -m unittest discover -s campaign/resolve -v`, run from the repo root.

## Review Focus

1. **Inserting a title must not ripple or overwrite the artist's video, sound or titles.** Snapshot every item on every track before and after. If anything changed, stop and name the timeline; its backup is in Backups. *(Task 3)*
2. **Running `add` a second time must not stack a second set of lines.** A timeline that already has a track named "end date" is skipped and reported. *(Task 3)*
3. **Card tracks hold transitions ("Smooth Cut", "X Wipe") as well as Text+ titles.** Reading cards must skip items with no Text+ "Template" tool, lyric captions (centered below y 0.5) and titles outside the window. *(Task 3, `test_cards_in_window`)*
4. **Backups are also named "R-…".** The `date` command must change only the 20 post timelines, never a backup. Names come from `posts.toml`, never from a prefix. *(Task 1, `test_post_timelines`)*
5. **The date may change after it's been put in.** Running `date` again with a new date must replace "Coming March 14th", not just "Coming soon". *(Task 1, `test_swap_again_with_a_new_date`)*

---

### Task 1: Pure logic: what each clip gets, and the date text

**Files:**
- Create: `campaign/resolve/end_cards.py`, with the constants, dataclasses and pure functions below. No Resolve calls yet.
- Create: `campaign/resolve/test_end_cards.py`

**Interfaces:**
- Consumes: `build_timelines.week_label(week: int) -> str` ("R-5", "R", "R+1").
- Produces:
  - Constants: `EP = "Muffin Music"`, `WEBSITE = "hootinmusic.com"`, `WINDOW = 48`, `ROW = 9 / 16`, `GAP = 0.007`, `CARD_MIN_Y = 0.5`, `TRACK_NAMES = ("end headline", "end date", "end website")`.
  - `@dataclass(frozen=True) class Card: text: str; y: float; size: float`, with a `rows` property: the text's line count.
  - `@dataclass(frozen=True) class NewLine: track: str; style: str; words: str; y: float`.
  - `ordinal_date(day: datetime.date) -> str`
  - `swap_dates(text: str, when: str, out_too: bool = False) -> str`
  - `after_release(week: int, day: str) -> bool`
  - `below(y: float, size: float, rows: int, new_size: float) -> float`
  - `plan_end_card(cards: list[Card], after: bool, styles: dict) -> list[NewLine]`
  - `post_timelines(data: dict) -> list[tuple[str, str, bool]]`, giving (label, timeline name, after_release) in `posts.toml` order.

- [ ] **Step 1: Write the failing tests** in `test_end_cards.py`. Load the real `text-styles.toml` as `STYLES`, and use `assertAlmostEqual(..., places=4)` for positions.

```python
def test_ordinal_date(self):
    for d, want in [((2027, 3, 14), "March 14th"), ((2027, 1, 1), "January 1st"), ((2027, 1, 2), "January 2nd"),
                    ((2027, 1, 3), "January 3rd"), ((2027, 1, 11), "January 11th"), ((2027, 1, 12), "January 12th"),
                    ((2027, 1, 13), "January 13th"), ((2027, 1, 21), "January 21st"), ((2027, 1, 22), "January 22nd"),
                    ((2027, 1, 23), "January 23rd"), ((2027, 1, 31), "January 31st")]:
        self.assertEqual(ordinal_date(date(*d)), want)

def test_swap_coming_soon(self):
    self.assertEqual(swap_dates("Muffin Music. Coming soon.", "March 14th"), "Muffin Music. Coming March 14th.")
    self.assertEqual(swap_dates("New music\ncoming soon", "March 14th"), "New music\ncoming March 14th")
    for same in ("Out now.", "Comment the number.", "Pre-save now."):
        self.assertEqual(swap_dates(same, "March 14th"), same)

def test_swap_again_with_a_new_date(self):
    self.assertEqual(swap_dates("Coming March 14th.", "March 21st"), "Coming March 21st.")
    self.assertEqual(swap_dates("Out March 14th", "March 21st", out_too=True), "Out March 21st")

def test_swap_out_now_only_when_asked(self):
    self.assertEqual(swap_dates("Out now", "March 14th", out_too=True), "Out March 14th")
    self.assertEqual(swap_dates("Out Now!", "March 14th"), "Out Now!")

def test_after_release(self):
    self.assertEqual([after_release(w, d) for w, d in [(-1, "Fri"), (0, "Thu"), (0, "Fri"), (1, "Tue")]],
                     [False, False, True, True])

def test_below(self):
    self.assertAlmostEqual(below(0.748, 0.068, 1, 0.068), 0.70275, places=4)
    self.assertAlmostEqual(below(0.748, 0.068, 2, 0.068), 0.683625, places=4)

def test_plan_with_no_card(self):
    got = plan_end_card([], False, STYLES)
    self.assertEqual([(l.track, l.style, l.words) for l in got], [
        ("end headline", "headline", "Muffin Music"), ("end date", "line", "Coming soon"), ("end website", "line", "hootinmusic.com")])
    for line, y in zip(got, [0.80, 0.748, 0.70275]):
        self.assertAlmostEqual(line.y, y, places=4)
    self.assertEqual(plan_end_card([], True, STYLES)[1].words, "Out now")

def test_plan_under_a_card_that_says_coming_soon(self):
    got = plan_end_card([Card("Muffin Music", 0.80, 0.135), Card("4 new songs. Coming soon.", 0.748, 0.068)], False, STYLES)
    self.assertEqual([(l.track, l.words) for l in got], [("end website", "hootinmusic.com")])
    self.assertAlmostEqual(got[0].y, 0.70275, places=4)

def test_plan_under_any_other_card(self):
    got = plan_end_card([Card("Faster Than Slow", 0.8, 0.108), Card("+ 3 more songs.\nPre-save now.", 0.748, 0.068)], False, STYLES)
    self.assertEqual([(l.track, l.words) for l in got], [("end date", "Coming soon"), ("end website", "hootinmusic.com")])
    self.assertAlmostEqual(got[0].y, 0.683625, places=4)
    self.assertAlmostEqual(got[1].y, 0.638375, places=4)

def test_plan_stacks_under_the_lowest_bottom_edge(self):
    # A three-row headline reaches lower (0.80 - 3*0.135*ROW/2 = 0.686) than a one-row line at 0.748 (0.729)
    got = plan_end_card([Card("A\nB\nC", 0.80, 0.135), Card("x", 0.748, 0.068)], False, STYLES)
    self.assertAlmostEqual(got[0].y, below(0.80, 0.135, 3, 0.068), places=4)

def test_post_timelines(self):
    data = {"week": [{"week": -5, "post": [{"day": "Mon", "name": "The story"}]},
                     {"week": 0, "post": [{"day": "Thu", "name": "Tomorrow"}, {"day": "Fri", "name": "Out now"}]},
                     {"week": 1, "post": [{"day": "Tue", "name": "Your favorite"}]}]}
    self.assertEqual(post_timelines(data), [("R-5 Mon", "R-5 Mon - The story", False), ("R Thu", "R Thu - Tomorrow", False),
                                            ("R Fri", "R Fri - Out now", True), ("R+1 Tue", "R+1 Tue - Your favorite", True)])
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'end_cards'`.

- [ ] **Step 3: Implement the pure functions in `end_cards.py`.**
  - **`below`:** `y - rows*size*ROW/2 - GAP - new_size*ROW/2`.
  - **`swap_dates`:**
    - It matches `\b(coming) (soon|<Month> \d{1,2}(st|nd|rd|th))`, case-insensitively, and keeps group 1 as written.
    - With `out_too`, it also matches `\b(out) (now|<Month> \d{1,2}(st|nd|rd|th))`, case-insensitively. The artist's own "Out Now!" titles are safe because `out_too` is only used on the "end date" track.
  - **`plan_end_card`:**
    - **No cards:** the headline at `styles["headline"]["y"]`, the date at `styles["line"]["y"]`, and the website `below` the date.
    - **A card containing "coming soon"** (case-insensitive): the website only, `below` the card with the lowest bottom edge.
    - **Otherwise:** the date `below` that card, then the website `below` the date.
  - Start the module with a docstring in the style of `build_timelines.py`'s, showing the commands: `add [--dry-run] [--only LABEL]` and `date [--dry-run] [--date YYYY-MM-DD]`.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all 11 tests pass.

---

### Task 2: Let `build_timelines.py`'s Text+ styling be reused

**Files:**
- Modify: `campaign/resolve/build_timelines.py:127-168` (`add_title`)
- Create: `campaign/resolve/test_build_timelines.py`

**Interfaces:**
- Produces: `style_title(title, words: str, style: dict, scale: float = 1.0, y: float | None = None, fade_in: int = TITLE_FADE, fade_out: int = TITLE_FADE) -> None`. It does everything `add_title` does from `tool = ...FindTool("Template")` to `SetFades`, with `y` defaulting to `style["y"]`.
- `add_title` keeps its signature and behavior, and calls `style_title(title, entry["words"], style, entry.get("scale", 1), None, <fade_in frames>, <fade_out frames>)`.

- [ ] **Step 1: Write the failing test,** using a fake title. A `FakeTool` records its inputs in a dict (`SetInput`/`GetInput`). A `FakeTitle` returns a comp whose `FindTool("Template")` gives that tool, and records `SetFades`.

```python
def test_style_title_sets_style_f_and_the_position(self):
    title = FakeTitle()
    style_title(title, "hootinmusic.com", STYLES["line"], y=0.7)
    inputs = title.tool.inputs
    self.assertEqual(inputs["StyledText"], "hootinmusic.com")
    self.assertEqual((inputs["Font"], inputs["Style"], inputs["Size"]), ("Bahnschrift", "SemiBold", 0.068))
    self.assertEqual(inputs["Center"], {1: 0.5, 2: 0.7, 3: 0.0})
    self.assertEqual((inputs["Enabled2"], inputs["Thickness2"], inputs["Alpha3"]), (1.0, 0.07, 0.8))
    self.assertEqual(title.fades, {"FadeIn": 3, "FadeOut": 3})

def test_style_title_defaults_to_the_style_position(self):
    title = FakeTitle()
    style_title(title, "Muffin Music", STYLES["headline"])
    self.assertEqual(title.tool.inputs["Center"], {1: 0.5, 2: 0.80, 3: 0.0})
```

- [ ] **Step 2: Run the tests and check that they fail**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: ERROR, `ImportError: cannot import name 'style_title'`.

- [ ] **Step 3: Extract `style_title` from `add_title`** in `build_timelines.py`, and have `add_title` call it. Nothing else in the file changes.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all 13 tests pass.

---

### Task 3: `end_cards.py add`

**Files:**
- Modify: `campaign/resolve/end_cards.py`
- Modify: `campaign/resolve/test_end_cards.py`

**Interfaces:**
- Consumes:
  - Task 1's `Card`, `plan_end_card`, `post_timelines`, `after_release`, `TRACK_NAMES` and `WINDOW`;
  - Task 2's `style_title`;
  - `build_timelines.connect`, `subfolder`, `find_timeline`, `timecode`, `PROJECT`, `TOP`, `POSTS`, `STYLES`.
- Produces (Task 4 uses `backup` and `main`'s subcommand layout):
  - `cards_in_window(timeline, first: int, last: int) -> list[Card]`: Text+ titles on any video track that overlap `[first, last)` and are centered at `CARD_MIN_Y` or above.
  - `backup(project, timeline, note: str) -> None`: duplicates the timeline as `f"{name} ({note})"` into "Campaign timelines/Backups", creating the folder if it's missing. If a backup with that name already exists, it does nothing.
  - `snapshot(timeline) -> list[tuple]`: `(kind, track, start, end, name)` for every item on every video and audio track.
  - `insert_title(timeline, track: int, first: int, last: int)`: returns a TimelineItem or None.
  - `main()`: argparse subcommands `add` (`--dry-run`, `--only LABEL` repeatable) and `date`.

- [ ] **Step 1: Write the failing test,** using fakes.
  - A `FakeTimeline` has `GetTrackCount("video")` and `GetItemListInTrack`.
  - The items cover the cases: a Text+ card in the window, a transition with `GetFusionCompCount() == 0`, a Text+ lyric caption at y 0.271 in the window, and a Text+ card that ends before the window.

```python
def test_cards_in_window(self):
    timeline = FakeTimeline({3: [title_item(990, 1040, "Pre-save now.", 0.8, 0.108), transition_item(1000, 1024)],
                             2: [title_item(1000, 1040, "a lyric", 0.271, 0.076)],
                             4: [title_item(0, 96, "Muffin Music. Coming soon.", 0.748, 0.068)]})
    self.assertEqual(cards_in_window(timeline, 992, 1040), [Card("Pre-save now.", 0.8, 0.108)])
```

- [ ] **Step 2: Run the tests and check that it fails**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: ERROR, `ImportError: cannot import name 'cards_in_window'`.

- [ ] **Step 3: Implement `cards_in_window`, `backup`, `snapshot`, `insert_title` and the `add` command.**
  - **`cards_in_window`:** read `StyledText`, `Center[2]` and `Size` from each title's "Template" tool. Skip items with no Fusion comp or no Template tool.
  - **`insert_title`:**
    1. Remember every video and audio track's lock state, then lock every track except `track`.
    2. Mark `[first, last - 1]`, put the playhead at `first`, and call `InsertFusionTitleIntoTimeline("Text+")`.
    3. If the item isn't on `track` at `first`, `SetPosition({"trackIndex": track, "startFrame": first})`.
    4. Clear the marks and restore every lock state as it was, even on failure.
  - **For each post timeline** (filtered by `--only`):
    1. Skip it, reported as "already has end tracks", if any video track is named "end date".
    2. The window is `[GetEndFrame() - WINDOW, GetEndFrame())`.
    3. Plan the lines from `cards_in_window`, and print `label: words @ y` for each.
    4. With `--dry-run`, stop there.
    5. Otherwise: back up as `"before end cards"`, take a `snapshot`, add three video tracks named `TRACK_NAMES`, and insert and `style_title` each planned line on its track over the window.
    6. Compare the snapshot of the tracks that were already there. Any difference stops the run with the timeline's name and "its backup is in Campaign timelines/Backups".
  - **At the end:** `SaveProject()`, and a summary of how many timelines were changed and how many skipped.
  - **The `date` subcommand** is registered but exits with "not built yet" until Task 4.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all 14 tests pass.

- [ ] **Step 5: Do a dry run against Resolve and check the plan against the spec.** This needs Resolve running with "Hootin EP clips" open.

Run: `python campaign/resolve/end_cards.py add --dry-run`
Expected: 20 timelines and nothing changed.
- **Headline, date and website (10):** R-4 Mon, R-4 Wed, R-3 Mon, R-3 Wed, R-3 Fri, R-2 Mon, R-2 Wed, R-1 Mon, R Fri and R+1 Fri.
- **Website only (3):** R-5 Mon, R-5 Wed and R-1 Wed.
- **Date and website (7):** R-5 Fri, R-4 Fri, R-2 Fri, R-1 Fri, R Mon, R Thu and R+1 Tue.
- **"Out now"** on R Fri, R+1 Tue and R+1 Fri only.

If the split differs, stop and report it before changing anything.

- [ ] **Step 6: Try one timeline for real**

Run: `python campaign/resolve/end_cards.py add --only "R-4 Fri"`
Expected:
- 1 changed, no snapshot difference.
- In Resolve, "R-4 Fri - Cue the sunrise" has the tracks "end headline", "end date" and "end website". "Coming soon" sits under "+ 3 more songs. / Pre-save now.", with "hootinmusic.com" under that, over the last 2 seconds.
- "Campaign timelines/Backups" holds "R-4 Fri - Cue the sunrise (before end cards)".

- [ ] **Step 7: Run it on the rest, then check that a second run changes nothing**

Run: `python campaign/resolve/end_cards.py add`, then run it again.
Expected:
- **First run:** 19 changed, 1 skipped (R-4 Fri), no snapshot difference.
- **Second run:** 0 changed, 20 skipped.

---

### Task 4: `end_cards.py date`

**Files:**
- Modify: `campaign/resolve/end_cards.py`
- Modify: `campaign/resolve/test_end_cards.py`

**Interfaces:**
- Consumes:
  - Task 1's `ordinal_date` and `swap_dates`;
  - Task 3's `backup` and the subcommand layout in `main`.
- Produces: `swap_timeline(timeline, when: str, dry_run: bool) -> list[tuple[str, str]]`. It returns `(old, new)` for each title whose text changes. It applies `swap_dates` to every Text+ title on every video track, with `out_too=True` only on the track named "end date", and calls `SetInput("StyledText", new)` unless `dry_run`.

- [ ] **Step 1: Write the failing test,** using Task 3's fakes. The fake tool must record `SetInput`, and the fake timeline needs track names.

```python
def test_swap_timeline(self):
    timeline = FakeTimeline({3: [title_item(0, 96, "Old Glitch. Coming soon.", 0.8, 0.098)],
                             4: [title_item(0, 96, "Out now.", 0.748, 0.068)],
                             6: [title_item(900, 948, "Out now", 0.748, 0.068)]},
                            names={6: "end date"})
    self.assertEqual(swap_timeline(timeline, "March 14th", dry_run=True),
                     [("Old Glitch. Coming soon.", "Old Glitch. Coming March 14th."), ("Out now", "Out March 14th")])
    self.assertEqual(timeline.text_on(3), "Old Glitch. Coming soon.")  # dry run changes nothing
    swap_timeline(timeline, "March 14th", dry_run=False)
    self.assertEqual((timeline.text_on(3), timeline.text_on(4), timeline.text_on(6)),
                     ("Old Glitch. Coming March 14th.", "Out now.", "Out March 14th"))
```

- [ ] **Step 2: Run the tests and check that it fails**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: ERROR, `ImportError: cannot import name 'swap_timeline'`.

- [ ] **Step 3: Implement `swap_timeline` and the `date` command.**
  - **Where the date comes from:** `[release] date` in `posts.toml`. `--date YYYY-MM-DD` is accepted only with `--dry-run`, and is refused otherwise.
  - **When it stops:**
    - The date is empty: "fill in [release] date in posts.toml".
    - The date isn't a Friday: say which day of the week it is.
  - **For each post timeline:** back up as `"before the date"` unless `--dry-run`, then run `swap_timeline` with `ordinal_date(date)`.
  - **What it prints:** every change as `label: old → new`, sorted by the new text's longest line, longest first. Then: "Check the longest lines in Resolve before rendering." `SaveProject()` unless `--dry-run`.

- [ ] **Step 4: Run the tests and check that they pass**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all 15 tests pass.

- [ ] **Step 5: Do a dry run against Resolve with a made-up date**

Run: `python campaign/resolve/end_cards.py date --dry-run --date 2027-03-12`
Expected:
- Nothing changes.
- The list covers every "Coming soon":
  - the 17 "end date" or existing end-card lines;
  - the earlier ones in R-4 Mon, R-4 Wed, R-3 Wed, R-3 Fri, R-2 Mon, R-2 Wed, R-2 Fri ("coming March 12th", lowercase) and R-1 Mon.
- Three "Out now" lines become "Out March 12th".
- No line of the artist's that doesn't contain "Coming soon" is listed.

Then run `python campaign/resolve/end_cards.py date --date 2027-03-12`.
Expected: it refuses, saying `--date` only works with `--dry-run`.

---

### Task 5: Docs

**Files:**
- Modify: `campaign/marketing-plan.md`
- Modify: `campaign/content-calendar.md`
- Modify: `campaign/metricool/posts.toml` (header comment and `[clips].every`)
- Modify: `CLAUDE.md`

- [ ] **Step 1: Update `marketing-plan.md`.**
  - **In "Decisions the artist made":** a bullet "**The date and website on screen** (decided 2026-12-03)". It says every clip ends with the date line and hootinmusic.com, added by `resolve/end_cards.py`, and that every "Coming soon" becomes the date in the buffer week. This replaces the old "no dates or links on screen" rule.
  - **In "The roadmap":** "about 7 weeks" becomes "about 8 weeks".
  - **In Phase 1:**
    - Add a done item: "The date and website on every clip (`end_cards.py add`, 2026-12-03). The artist adjusts the look."
    - The Google Drive upload item now says it happens in the buffer week, after the date is on the clips.
  - **Kickoff day:**
    - It becomes "(R−7, one sitting, about 2 hours)", picking "a Friday about 7 weeks out".
    - The three Metricool steps move out of it.
  - **A new "### Buffer week (R−6)" section, before Phase 2,** with these steps in order:
    1. Run `python campaign/resolve/end_cards.py date`, and check the longest lines it lists in Resolve.
    2. Render all 20 clips. Claude re-encodes the audio to 128 kbps AAC.
    3. Put the clips in `GoogleDriveSync/`, share each one, and paste its link into `clip_url`.
    4. The three Metricool steps, moved here unchanged.
  - **"How much work":** the kickoff row becomes about 2 hours, and a new row reads "Buffer week (R−6): about 2 hours: the date on the clips, rendering, uploading and loading Metricool".

- [ ] **Step 2: Update `content-calendar.md`.** Add a "## R−6 · Buffer week" section before R−5. It has one line pointing to the plan's buffer-week steps, plus "Nothing posts this week."

- [ ] **Step 3: Update `posts.toml`.**
  - **The `[clips].every` rule** "No dates or links on screen: …" becomes: "The date and hootinmusic.com close every clip: campaign/resolve/end_cards.py adds them, and once the date is picked it turns every “Coming soon” into the date. No other dates or links on screen. The EP title, Muffin Music, is fine on screen."
  - **Add one line to the header comment's `clip` → `text` entry:** "The artist has since edited the timelines in Resolve, so they, not `text`, hold each clip's final on-screen text."
  - **Check:** `python -c "import tomllib; tomllib.load(open('campaign/metricool/posts.toml','rb'))"` exits 0.

- [ ] **Step 4: Update `CLAUDE.md`.**
  - **In the `campaign/resolve/` folder list:** add `end_cards.py`, which "adds the date and website to the end of every clip, and later swaps "Coming soon" for the date (`add`, then `date` in the buffer week). Both back up each timeline first."
  - **In the Resolve paragraph:** add "Backups" to the folders under "Campaign timelines".
  - **In the Campaign "Clips" bullet:** add that the artist's edited timelines now hold each clip's final on-screen text.

- [ ] **Step 5: Run the tests one last time**

Run: `python -m unittest discover -s campaign/resolve -v`
Expected: all 15 tests pass.
