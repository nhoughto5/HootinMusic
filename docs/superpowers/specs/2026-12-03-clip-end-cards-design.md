# Clip end cards: the date and the website on every clip

_Short design, 2026-12-03._

## Why

Viewers should see when *Muffin Music* comes out and where to find Hootin. That should be on the clip itself, which travels when someone reshares or forwards it, and not only in a caption that can't be tapped. The clips are already built and edited by the artist in Resolve, and the artist is happy with them.

## What the artist decided

- **The date and the website go on all 20 clips**, at the end, under any card that's already there ("A").
- **The date doesn't exist yet**, so the clips say "Coming soon" for now.
- **Every "Coming soon" already in a clip**, including the ones earlier in it, becomes the date once it's picked.
- **The release date** will be about 7 weeks after kickoff: the 6-week campaign plus a buffer week. In that week the text is updated and the clips are rendered and uploaded.
- **A script adds the text to the existing timelines** (approach 1). The artist then adjusts how it looks by hand, and no stills are needed.

## Approaches considered

1. **A script adds the lines, the artist reviews them** (picked). It's quick and consistent, and the date swap later is one command.
2. **The artist adds them by hand from a list.** This is about 25 lines now and about 30 edits later, and the date swap is easy to miss somewhere.
3. **Rebuild the timelines from `posts.toml`.** Ruled out: it throws away the artist's edits.

## The design

A new script, `campaign/resolve/end_cards.py`, has two commands. Both refuse to run unless the "Hootin EP clips" project is open. Both touch only the 20 post timelines, named from `posts.toml` the same way `build_timelines.py` names them. Before changing a timeline, each command duplicates it into "Campaign timelines/Backups".

### `end_cards.py add`: today

- **It works over the last 2 seconds of every clip.** It never moves, trims or deletes anything already there.
- **It adds up to three lines**, each a Text+ title in style F on its own new track: "end headline", "end date" and "end website".
- **Which lines a clip gets:**
  - **No card on screen in those 2 seconds:** "Muffin Music" (headline style), the date line and the website line (line style). That's 10 clips: R−4 Mon, R−4 Wed, R−3 Mon, R−3 Wed, R−3 Fri, R−2 Mon, R−2 Wed, R−1 Mon, R Fri and R+1 Fri.
  - **A card that already says "Coming soon":** the website line only. That's 3 clips: R−5 Mon, R−5 Wed and R−1 Wed.
  - **Any other card:** the date line and the website line, below it. That's 7 clips: R−5 Fri, R−4 Fri, R−2 Fri, R−1 Fri, R Mon, R Thu and R+1 Tue.
- **What the lines say:**
  - **The date line:** "Coming soon". On release day and after (R Fri, R+1 Tue, R+1 Fri) it says "Out now" instead, because "Coming" would be wrong by then.
  - **The website line:** "hootinmusic.com". It's shorter than with the www, and both addresses work.
- **Where the lines go:** stacked below the lowest card text already on screen, read from each title's own position, size and line count, so they never overlap the artist's text.
- **Fades:** the same short fades as the build's other titles.
- **Running it twice:** it skips any timeline that already has the "end" tracks.

### `end_cards.py date`: in the buffer week

- **It reads `[release] date` from `posts.toml`,** and stops if the date is empty or isn't a Friday.
- **It changes the text:**
  - In every title on any track, "Coming soon" becomes "Coming March 14th". It keeps the capital or lowercase c as written, and leaves the punctuation alone.
  - On the "end date" track only, "Out now" becomes "Out March 14th".
- **Running it again with a new date** updates the text again: it matches "Coming soon" and "Coming [a date]" alike.
- **It lists every line it changed, longest first.** A date is longer than "soon", so the artist checks the widest lines before rendering.

### Docs to update

- **`marketing-plan.md`:**
  - A dated decision: the date and website now go on screen, replacing the old "no dates or links on screen" rule.
  - Kickoff picks a Friday about 7 weeks out.
  - A new buffer week, R−6: run `date`, check, render, re-encode the audio, upload to Drive and fill in `clip_url`, then build the CSV and import it into Metricool. Those steps move here from Phase 1 and kickoff day.
  - "About 7 weeks" becomes "about 8".
- **`content-calendar.md`:** a short R−6 section.
- **`posts.toml`:**
  - The `[clips]` rule about dates and links on screen is updated.
  - A note says the Resolve timelines, not `text`, now hold each clip's final on-screen text, because the artist has edited them.
- **`CLAUDE.md`:** the new script, and the "Backups" folder.

## Left to the builder

- Reusing `build_timelines.py`'s connect and Text+ styling. That includes letting its title helper take a track, without changing how `build_timelines.py` behaves.
- The exact spacing between stacked lines.
- How the run is reported.
- Unit tests (stdlib `unittest`, since pytest isn't installed) for the parts that don't need Resolve:
  - the ordinal date;
  - the text swap;
  - which lines a clip gets;
  - the stacking positions.
