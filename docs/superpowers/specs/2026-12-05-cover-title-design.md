# The EP title on the cover: design

2026-12-05. A small change. The artist approved the look as a rough in GIMP. This document covers saving the result and what it affects.

## Why

The cover's only text was "HOOTIN". With the title on it as well, everyone who sees the cover also learns the EP's name. That includes the end of every campaign clip, the Premiere thumbnail, the streaming services and the profile pictures.

## What the artist decided

- **The words:** "MUFFIN" in the left lane and "MUSIC" in the right. They lie flat on the stretch of road at the bottom of the cover and tilt back with the road's own perspective, like an opening crawl.
- **Color and font:** yellow, #F4C440. The font doesn't need to match HOOTIN's.
- **Texture:** "a little texture … a worn out look".

## Calls I made (correct any of them)

- **Font:** Bahnschrift Bold, the Windows version of the DIN typeface used on German road signs.
- **Placement:**
  - On the 3000 px cover, the road's lines meet at about (1525, 2570). Both words follow that one perspective.
  - The letters run from y 2815 to y 2965.
  - Each word sits in its own lane, clear of the road's edges, the center line and the dashes beside it.
- **Wear:** a layer mask on each word.
  - About 9% of the paint is flaked off, and more along the wheel tracks.
  - There are small chips, plus a grain to match the cover's film grain.
  - All of it follows the road's perspective, so the patches shrink toward the top of the letters.
  - It was lightened once, after the first try wore away most of the U in MUSIC.

## Goals and limits

- **Goal:** both words are easy to read at the size the cover appears in the end cards, 1080 px.
- **Non-goals:** matching HOOTIN's font, or changing anything else in the art.
- **Anti-goal:** wear so heavy that a letter disappears.

## Approaches

**Where on the road.** The artist chose the first option.

- **The flat stretch at the bottom.** The lanes are about 1,000 px wide there, so the words can be large and easy to read.
- **The climbing stretch toward the sun.** This looks even more like the crawl, but its lanes are only 130–270 px wide. The letters would have to stack up the lanes and would be small.

**How it gets made.** The artist chose to drive their open GIMP through its Script-Fu server, so the result is a normal GIMP file they can edit by hand. The alternatives were:

- a Python script with no GIMP, which gives the artist no hand edits;
- the artist doing it all by hand, which makes it hard to match the road's perspective.

## Saving it (my calls)

- **Keep the original.** Copy it, byte for byte, to `campaign/images/Hootin_MuffinMusic_Art_no-title.jpg`.
- **The titled cover keeps the existing name,** `campaign/images/Hootin_MuffinMusic_Art.jpg`. `cover_media.py` and the plan's kickoff steps (DistroKid, the website) already point there.
  - Size and profile: 3000 × 3000 px at 300 dpi, keeping the original's Display P3 color profile. GIMP's PNG export drops the profile but not the colors, so the JPG is written from that export with the profile attached.
  - Quality: 97, with no chroma subsampling, so the yellow edges stay sharp. The original is about quality 98, with 4:2:0 subsampling.
- **The layered GIMP file:** `campaign/images/Hootin_MuffinMusic_Art.xcf`. It holds the art, the two words with their wear masks, and hidden flat copies of the words for retyping.
- **The two helper scripts** go in `campaign/gimp/`, so that changing the tilt or the wear is one rerun:
  - `sf.py`, which talks to the Script-Fu server;
  - `title_on_road.py`, which lays the words and their wear.

## What it affects

- **The end cards and the Premiere thumbnail:** run `campaign/resolve/cover_media.py` again. It remakes `cover.mp4`, `cover-background.mp4` and `cover-thumbnail.jpg` from the new cover.
- **Resolve:** it is open. In "Hootin EP clips", make the two cover clips reload from the remade files, then check one clip's end card.
- **Documents:**
  - `campaign/marketing-plan.md`: the cover item.
  - `CLAUDE.md`: the Folder list, for `campaign/images/` and the new `campaign/gimp/`.
- **Nothing else changes.** No finished clips are on Drive yet. DistroKid and the website take the cover on kickoff day, as planned.
- **The original's GIMP window** still shows the old file. Close it without saving, so the original can't be written back over the titled cover by accident.

## Left to the builder

- How to make Resolve reload the clips. If it can't, the artist relinks them by hand.
