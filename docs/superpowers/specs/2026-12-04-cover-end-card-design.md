# The cover at the end of every clip: design

Approved 2026-12-04. A small change, building on [the end cards](2026-12-03-clip-end-cards-design.md).

## Why

The artist wants the cover art to work as **a mechanism of association**: seeing it again and again helps people remember the EP. The 20 clips are all a little different, so they should share one anchor, and that anchor is the cover.

## What (decided by the artist)

- **Option A from the mockups.** For the last 2 seconds of each of the 20 clips, the footage gives way to the cover. The end card's words (the date, the website and any card text of the artist's own) stay on top of it. Nothing before those 2 seconds changes.
- **No posts with just the art.** 20 clips ending on the cover give the repetition.
- **The quiet places instead:**
  - the website at kickoff (already planned);
  - the YouTube Premiere thumbnail;
  - the cover as the profile picture on the Hootin Instagram, Facebook and YouTube accounts, from kickoff day until after R+1 Fri.
- **R+1 Fri** ends like every other clip. Its "end on the cover if it's ready" step goes away.
- **The artist tidies up any overflow by hand** in a quality pass of the timelines: lyric lines that run into the last 2 seconds now sit over the cover.

## Goals, non-goals, anti-goals

- **Goal:** the same cover, at the same size and in the same place, at the end of all 20 clips.
- **Non-goals:**
  - animation or fades (the artist can add a fade-in);
  - posts with just the art;
  - per-clip placement.
- **Anti-goals:**
  - changing anything outside the last 2 seconds;
  - moving or restyling the artist's text;
  - posts that feel like ads.

## Constraints

- **What Resolve's scripting can and can't do.** Tested on throwaway copies on 2026-12-04; the copies were deleted.
  - `AppendToTimeline` won't lay a clip over a stretch that's already used. It puts the clip after the timeline's end instead.
  - `AddTrack` only adds a track at the top.
  - `TimelineItem.SetPosition({"trackIndex": n})` moves an item to another track and keeps its times. On a copy of R−5 Mon, every item kept its times and the track names moved with them. A frame from the middle of the clip came out pixel-identical to the original. The cover landed under the words and over the footage.
  - A still image appended with `startFrame`/`endFrame` didn't take the length asked for (120 frames instead of 47). So the cover goes in as 2-second video clips. For video, `startFrame`/`endFrame` gave `end − start` frames (0 and 47 gave 47), so ask for 0 and 48.
- **Rules for the Resolve project:**
  - Work only in "Hootin EP clips".
  - Back up every timeline before changing it, in Campaign timelines/Backups.
  - Never touch the artist's other projects.
- **The repo is public.** The cover JPG and the clips made from it get committed, so the cover is visible on GitHub before kickoff. It's the artist's call when to commit.

## Approaches

1. **A script (picked).** It's consistent across all 20 clips, backs up first, can be re-run, and works like the end cards.
2. **By hand.** That means moving tracks around in 20 timelines, and small differences between clips would weaken the anchor.
3. **Cut the footage's last 2 seconds and put the cover on the footage track.** Then nothing could fade over the footage. It also breaks on R−5 Mon, where the footage at the end is on the "caption" track.
4. **Put the cover inside the footage clip's Fusion composition.** It wouldn't show on the Edit page, so it would be hard for the artist to adjust.

## How (decided)

**A new subcommand, `end_cards.py cover [--dry-run] [--only LABEL]`.** It reuses `pick_posts`, `find_post_timelines`, `backup` (note "before cover") and `refocus`.

**For each post timeline:**
1. **Skip** the timeline if it already has a "cover" track.
2. **Find the slot:** the highest video track holding a video clip (a media pool clip, not a title) anywhere in the last 48 frames. The cover goes right above it.
3. **Open two tracks there.** Add two tracks at the top. Then, from the top track down to the slot, move every item two tracks up, and carry each track's name, lock and enable state with it. Unlock tracks while moving them, then put the locks back. Name the two freed tracks "cover background" (the lower one) and "cover" (the upper one).
4. **Place the two clips** over the last 48 frames, video only.
5. **Check the result.** Every item that was there before must have the same start and end, and be on the same track, or two higher if it was above the slot. The timeline's end must not have moved. If anything is off, stop and name the backup.

**The two clips** are made once from `campaign/images/Hootin_MuffinMusic_Art.jpg` and saved next to it. Each is 2 seconds at 24 fps, with no audio.
- **The background:** the cover, blurred and darkened, filling a 1080 × 1920 frame.
- **The cover itself:** square.

**The cover's size and position** are set with the item's Zoom and Tilt, so the artist sees the values in the Inspector and can change them. They're the same in every clip:
- just below the lowest end-card line across all 20 clips, measured from the timelines;
- as large as fits above Instagram's caption area.

**The media pool:** both clips go in a bin named after their folder, the way `build_timelines.py` files the videos.

**Docs:**
- **`CLAUDE.md`:** add `cover` to the `end_cards.py` entry. After a `--rebuild`, run `add`, then `cover`, then `date` if the date is in.
- **`marketing-plan.md`:**
  - a decision recording this;
  - the Phase 1 cover-art item marked received;
  - drop "Whether cover art exists" from "Still unknown";
  - kickoff gets the profile pictures and the Premiere thumbnail;
  - R+1 gets the profile pictures switched back.
- **`content-calendar.md`:** the matching kickoff and R+1 steps.
- **`posts.toml`:** the `[clips].every` rule, and R+1 Fri's step.

**Tests:** stdlib `unittest` with the existing fakes. They cover:
- choosing the slot, including a clip on the "caption" track;
- the shift: the top track moves first, and names, locks and enable states move with it;
- skipping a timeline that already has a "cover" track;
- a dry run changing nothing;
- a failed check stopping the run.

## Left to the builder

- The exact size and position numbers, measured from the 20 timelines.
- The blur and darkening (the first try in the mockups used blur 40 and brightness 0.42).
- The file names.
- The 16:9 Premiere thumbnail: the cover centered on the blurred cover, 1280 × 720.
