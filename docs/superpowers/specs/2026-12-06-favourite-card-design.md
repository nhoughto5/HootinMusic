# R+1 Tue: the "favourite" card (design)

_2026-12-06. A small change, approved approach C. **Status: done 2026-12-06**: the card is in "R+1 Tue - Your favorite", backed up first as "(before card)"._

## Why

R+1 Tue ("Your favorite") asks people which of the four songs is their favourite and to comment its number. Today the clip opens straight on Faster Than Slow with "1: Faster Than Slow" on screen, and the question only comes in at 26 seconds of 30.75. Someone who scrolls in sees a number and a song with no reason for either. The artist wants the question asked first, on a still card.

## Goals, non-goals, anti-goals

- **Goal:** the first thing on screen asks "Which one's your favourite?" and shows the four songs, so the numbered sections and the closing "Comment the number." make sense from the start.
- **Non-goal:** changing anything else in the clip. The artist's edit, the sections, the end card and the cover ending stay exactly as they are, only 2.5 seconds later.
- **Anti-goals:**
  - A silent opening, or a jump in the music where the card meets the first section.
  - Losing the artist's edits to the timeline.
  - Words or numbers under the parts of the screen Instagram and TikTok cover with their own buttons and caption.

## Approaches

- **A. The question over the opening footage.** Nothing moves, but it isn't a card, and the question competes with "1: Faster Than Slow".
- **B. A card on the blurred cover.** Simple, but the clip would start and end on the same image.
- **C. A card with the four songs in a 2×2 grid, before the footage.** Shows people the choices they're asked to pick from by number. **Picked by the artist.**

## The design

**The card (2.5 seconds, 60 frames, before the footage):**
- **Picture:** still, 1080×1920. A 2×2 grid of stills, one from each song's section of this clip, near its start. Each still is labelled with its song's name, in style F's headline look, all four at one size. (Changed 2026-12-06 on seeing the card: no number before each name. The numbered section titles and "Comment the number." in the artist's edit stay as they are.) The background is the cover, blurred and darkened, as behind the end card.
  - Kept clear of the top, where the question goes, and of the bottom and right edge, where Instagram and TikTok draw their buttons and caption.
- **The question:** "Which one's your favourite?" as a Text+ headline in style F, at the usual headline spot. It's a title in Resolve, not part of the picture, so the artist can edit it like the other cards.
- **Sound:** Faster Than Slow's own music from 1:13.5 to 1:16. That's the 2.5 seconds just before the first section, a little quieter than what follows, so it leads straight into it with no jump. The clip's short audio fade-in moves from the first section to the start of the card.

**Spelling:** "favourite" on the card, and in the post's caption and YouTube title. The post's name stays "Your favorite", because the timeline is named after it.

**In the artist's edited timeline:** it's backed up first, as "(before card)". Every item on every track moves 60 frames later without any change, and the card and its question go into the gap. Nothing else changes; the script checks that before it finishes. Like `website_tail.py`, it skips a timeline that already has the card, and stops with how to restore from the backup if a run stopped part way.

**In `posts.toml`:**
- The card becomes the first part of R+1 Tue's clip, and the question its first text entry.
- The other text entries move 2.5 seconds later.
- A `build_timelines.py --rebuild "R+1 Tue"` would build it with the card, and `preview.py` shows it.

**Making the card:** a script makes it as a short clip with its sound, the way `website_media.py` makes the website clip. Before anything goes into Resolve, the artist sees a still of the card and approves it.

## Left to the builder

- The exact grid layout, which frame each still uses, the label sizes, and the background's blur and darkness. All of these get settled on the still the artist approves.
- The clip's file format and where it lives under `campaign/videos/`, as long as the join with the first section is seamless: no gap, click or repeated sound.
- Whether the script that makes the card and the one that puts it into the timeline are one file or two.
