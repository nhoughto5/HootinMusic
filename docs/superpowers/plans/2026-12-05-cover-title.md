# The EP title on the cover: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Save the titled cover the artist approved in GIMP, keep the original, and bring the clips' cover media and the docs in line.

**Architecture:**
- The title already exists in the artist's open GIMP, as image 4 ("[Untitled]", a duplicate of the cover). It was laid in by `title_on_road.py` through GIMP's Script-Fu server, on port 10008 at 127.0.0.1.
- This plan saves that image, writes the JPG with Pillow so the original's color profile is kept, moves the two helper scripts into the repo, remakes the cover clips, and reloads them in Resolve.

**Tech stack:** GIMP 3.0.6 (Script-Fu server), Python 3 with Pillow and numpy, ffmpeg, and DaVinci Resolve Studio 21's scripting API.

**Spec:** [docs/superpowers/specs/2026-12-05-cover-title-design.md](../specs/2026-12-05-cover-title-design.md)

## Global constraints

- **Git:** never run any git command. The artist commits when they choose (CLAUDE.md).
- **Resolve:**
  - Touch only the two media pool items `cover.mp4` and `cover-background.mp4` in "Hootin EP clips". Never edit a timeline.
  - The artist has hand-edited the three R-5 timelines.
  - Never touch the artist's other projects.
- **GIMP:** image 3 is the artist's original. Never save or change it.
- **The titled JPG:**
  - 3000 × 3000 px, 300 dpi, with the original's Display P3 ICC profile;
  - quality 97, `subsampling=0`.
- **Files:**
  - The original goes to `campaign/images/Hootin_MuffinMusic_Art_no-title.jpg`, byte-identical.
  - The titled cover goes to `campaign/images/Hootin_MuffinMusic_Art.jpg`.
  - The layered file goes to `campaign/images/Hootin_MuffinMusic_Art.xcf`.
  - Every file must stay under GitHub's 100 MB limit.
- **No stray files:** the scripts write temporary files (the wear mask, the flattened export) to a temp folder, never into the repo.

## Review focus

1. **Resolve may hold `cover.mp4` open,** so ffmpeg can't overwrite it. If `cover_media.py` fails, report it; don't delete files to force it.
2. **The R-5 timelines must keep the artist's edits.** Use `ReplaceClip` on the media pool items only, then check one R-5 end card shows the titled cover.
3. **The wrong GIMP image.** Before saving, check that image 4 has the layers MUFFIN, MUSIC and the two "(flat, to edit)" copies, and that image 3 is unchanged and not dirty.
4. **Only the road may change in the JPG.** Above y 2700 it must match the original within JPEG noise, with a maximum difference of 12 or less. The title region must clearly differ.
5. **A rerun of `title_on_road.py` from the repo** must not leave `wear-mask.png` in `campaign/gimp/`.

---

### Task 1: Keep the original, and save the titled cover (XCF and JPG)

**Files:**
- Create: `campaign/images/Hootin_MuffinMusic_Art_no-title.jpg`, `campaign/images/Hootin_MuffinMusic_Art.xcf`
- Modify: `campaign/images/Hootin_MuffinMusic_Art.jpg` (replaced)

- [ ] **Step 1: Check the GIMP images (focus 3).** List image 4's layers and image 3's dirty flag through the Script-Fu server.
  - Expected: image 4 has MUFFIN, MUSIC, "MUFFIN (flat, to edit)" and "MUSIC (flat, to edit)" above the art.
  - Expected: image 3 is not dirty.
- [ ] **Step 2: Copy the original.** Copy it to `…_no-title.jpg` and compare SHA-256 hashes. Expected: identical.
- [ ] **Step 3: Save the layered file.** Save image 4 as the `.xcf` with `gimp-file-save`. Expected: the file exists and is under 100 MB.
- [ ] **Step 4: Write the JPG.**
  - Export a flattened duplicate of image 4 to a temp PNG.
  - Write `Hootin_MuffinMusic_Art.jpg` with Pillow: `quality=97`, `subsampling=0`, `dpi=(300, 300)`, and `icc_profile` from the `_no-title` copy.
- [ ] **Step 5: Verify the JPG (focus 4).**
  - Size 3000 × 3000, and the profile reads "Display P3".
  - Above y 2700, the maximum difference from the original is 12 or less.
  - Inside the box (720, 2820)–(2330, 2960), the mean difference is above 20.

### Task 2: Move the GIMP helpers into the repo

**Files:**
- Create: `campaign/gimp/sf.py` (from the scratchpad, unchanged)
- Create: `campaign/gimp/title_on_road.py` (from the scratchpad)
- Test: `campaign/gimp/test_title_on_road.py`

**Interfaces:**
- `sf.send(code: str, host="127.0.0.1", port=10008, timeout=120) -> tuple[int, str]`
- `title_on_road.homography(src, dst) -> np.ndarray`
- `title_on_road.on_road(x_bottom: float, y: float) -> float`
- `title_on_road.wear_mask(h_to_image: np.ndarray, scale: float, seed: int) -> np.ndarray`, shape (3000, 3000), values 0..1

- [ ] **Step 1: Write the tests.** In `test_title_on_road.py`, using `unittest`, as in `campaign/resolve`:
  - `test_homography_maps_the_four_corners`: `homography` maps each of four src points onto its dst point, within 1e-6.
  - `test_on_road_is_unchanged_at_the_bottom_and_meets_at_the_vanishing_point`:
    - `on_road(800, Y_BOTTOM) == 800`;
    - `on_road(800, VANISH[1]) == VANISH[0]`.
  - `test_wear_mask_only_varies_inside_the_mask_box_and_stays_in_range`:
    - outside `MASK_BOX`, the mask is all 1;
    - inside it, the values lie in [0, 1];
    - the mean is between 0.6 and 0.95.
  - `test_wear_mask_is_repeatable_for_a_seed`: the same seed gives an identical mask, and another seed gives a different one.
- [ ] **Step 2: Move the files in and change two things in `title_on_road.py`.**
  - `wear_mask` takes the plane homography. The tests build one from the same numbers `main` uses: MUFFIN's ink box at size 400 is x 31–1385, y 34–321, and its bottom runs from x 721 to 1478.
  - `main` writes `wear-mask.png` to `tempfile.gettempdir()`, not next to the script (focus 5).
  - Add a header line to the docstring: "Needs GIMP's Script-Fu server running: Filters → Development → Script-Fu → Start Server…, IP 127.0.0.1, port 10008."
- [ ] **Step 3: Run the tests.** Run `python -m unittest discover -s campaign/gimp`. Expected: 4 tests, OK.

### Task 3: Remake the cover media and reload it in Resolve

**Files:**
- Modify (regenerated): `campaign/images/cover.mp4`, `cover-background.mp4`, `cover-thumbnail.jpg`

- [ ] **Step 1: Run `python campaign/resolve/cover_media.py`.**
  - Expected: it prints the three paths, and their timestamps are new.
  - If ffmpeg can't write a file because Resolve holds it (focus 1), stop and tell the artist.
- [ ] **Step 2: Check the frames.** Pull a frame of `cover.mp4` with ffmpeg and look at the thumbnail. Expected: both show MUFFIN MUSIC on the road.
- [ ] **Step 3: Reload the clips in Resolve.**
  - Connect to Resolve and confirm the current project is "Hootin EP clips". If it's another project, stop and ask.
  - In the media pool bin "images", find `cover.mp4` and `cover-background.mp4`, and call `ReplaceClip(<same path>)` on each.
  - Touch nothing else.
  - Expected: both calls return True.
- [ ] **Step 4: Check one R-5 end card (focus 2).**
  - Make an R-5 timeline current, without editing it, and move the playhead into its last 2 seconds.
  - Export the frame with `Project.ExportCurrentFrameAsStill`.
  - Expected: the cover in the still shows the title.
  - If the API can't export a still, ask the artist to look.

### Task 4: Docs

**Files:**
- Modify: `campaign/marketing-plan.md` (the cover-art item in Phase 1)
- Modify: `CLAUDE.md` (the Folder list)

- [ ] **Step 1: The cover-art item in the plan.**
  - Add that the artist added the title on 2026-12-05: "MUFFIN MUSIC" painted on the road, in GIMP.
  - Name the files: the original is kept as `Hootin_MuffinMusic_Art_no-title.jpg`, and the layered file is `Hootin_MuffinMusic_Art.xcf`.
  - Replace "Its only text is "HOOTIN"" to match.
- [ ] **Step 2: The Folder list in CLAUDE.md.**
  - `campaign/images/`: add the `.xcf` and the `_no-title` original.
  - Add a `campaign/gimp/` entry: what `title_on_road.py` does, that it needs the Script-Fu server, that a rerun replaces the title layers (including any hand painting on their masks), and how to run its tests.
- [ ] **Step 3: Check the docs.** Grep the repo for "only text is" and "Hootin_MuffinMusic_Art". Expected: every mention matches the new state.
