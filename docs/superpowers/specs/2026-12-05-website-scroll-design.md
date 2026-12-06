# The website scroll in R+1 Fri: design

Decided 2026-12-05. A small change: one clip.

## Why

R+1 Fri, *Thank you*, is the campaign's last post, and the one that points new listeners to everything else: its caption ends "Everything else I've made is at hootinmusic.com: two albums, five singles and the jam sessions." The artist made a phone screen recording of the website (`campaign/videos/website/ScreenRecording_Website.mp4`) and wants it in the campaign so people **go and explore the rest of the music once they've heard the EP**. Showing the site scrolling makes "everything else" something people see, not just read.

## Goals, non-goals

- **Goal:** R+1 Fri shows the website, between the thank-you and the cover ending.
- **Not:** the lead-up posts. The recording is the site before kickoff (Aptitude on top, no *Muffin Music*), so it would show people a site they won't find. Showing the site before release would take a new recording on kickoff day, and that isn't wanted.
- **Not:** a second link in any caption, or a change to R+1 Fri's caption. "The website in the campaign" (2026-12-03) still holds.
- **Anti-goal:** losing any of the artist's edits to the R+1 Fri timeline.

## The recording

It's 21 seconds long, 1180×2556 at 60 fps, and silent. It starts at the top of the Music page and scrolls down through the albums and singles, then back up. It then taps through Videos, Streams and 30 Minute Jams. The phone's clock bar and Safari's bar are on screen, and the recording shows nothing private.

## Approaches

- **A. Claude adds it to the artist's edited R+1 Fri timeline (chosen).** It matches how every clip was made: Claude builds, the artist reviews.
- **B. Claude makes the clip and the artist drops it in.** Safer for a timeline the artist is mid-edit on, but it costs the artist about 5 minutes.
- **Rebuild R+1 Fri from `posts.toml`.** Ruled out: it throws away the artist's edits.

## Design

**The shape.** After the bit with Max (about 0:25), the clip cuts to the website scrolling, sped up, for 6 seconds. The usual ending then comes in over it for the last 2 seconds: the cover under the end card, with "Out now" and hootinmusic.com. The clip grows by 8 seconds, from about 25 to 33.

1. **The scroll clip.** `campaign/resolve/website_media.py` makes `campaign/videos/website/Website_Vertical.mp4` from the recording, in the same spirit as `cover_media.py`:
   - It's 1080×1920 at 24 fps.
   - **The trim.** The phone's clock bar (the top 180 px) and Safari's bar (from 2060 px down) come off, along with 30 px at each side. The page's text starts about 60 px in, so it stays whole.
     - What's left is 1120×1880, a little short for 9:16. Scaled to 1080 wide, that leaves about 54 px bands top and bottom, filled with the site's own background (#f0e5d4).
     - Trimming more off the sides to fill the frame instead would cut into the page's text. (Changed 2026-12-05 while planning, after measuring: the design had allowed only "a sliver" off the sides.)
   - The whole 21 seconds is sped up evenly to 6 seconds, then the last frame is held for 2 seconds. The cover hides those 2 seconds anyway.
   - The clip is silent.
   - Like every file in `videos/`, it isn't committed. Re-running the script remakes it.

   **Sound.** The artist has already put a *Faster Than Slow* instrumental (`FasterThanSlow_NoVox_mastered_chrorus.wav`, on A2) under the whole thank-you.
   - That music carries on under the scroll: the same file continues for 8 more seconds, from where it was cut. It has over 2 minutes left.
   - Its fade-out moves to the new end.
   - Nothing else is added. (Changed 2026-12-05 while planning: the design had a separate "Cue the sunrise" stretch, but a second piece of the same song after the artist's own bed would clash.)
   - The talking (A1) is left as it is: it already fades out before the cut.
2. **`posts.toml`.**
   - `[videos]` gains "Website, scrolled" = "website/Website_Vertical.mp4".
   - R+1 Fri's `clip` gains a second part, `{ video = "Website, scrolled", start = "0:00", end = "0:08" }`, and a step describing it.
   - It also gains text over the scroll's 6 visible seconds: the headline "Everything else" (scale 0.85, like the other long headlines) with the line "Albums, singles, jam sessions" under it. The wording is my call, and the artist can change it.
   - `website_tail.py` reads the part's length and this text from here, so the words live in one place.
   - So the preview page shows it, and a future `build_timelines.py --rebuild "R+1 Fri"` would rebuild it like any other part.
3. **Into the edited timeline.** `campaign/resolve/website_tail.py`, run once with Resolve open on the campaign project, on R+1 Fri only:
   - It refuses if the timeline already has the scroll.
   - It backs the timeline up first, as "(before website)" in Backups, like `end_cards.py`.
   - It appends the scroll, picture and sound, at the end of the footage.
   - It adds the two titles in style F over its first 6 seconds, on the timeline's "headline" and "line" tracks.
   - It continues the music bed: an item on any audio track but A1 that runs into the last 2 seconds.
   - It sets the footage's picture fade-out to none, so it cuts to the website. The fade-out was 21 frames, hidden under the cover until now; left in, it would dip to black just before the cut.
   - It moves the ending forward to the new last 2 seconds, untouched: everything on the "end headline", "end date", "end website", "cover background" and "cover" tracks.
   - It then checks that nothing else moved and that the cover sits over exactly the last 48 frames.
   - Freeing up the old ending also shows the last 2 seconds of the Max bit again, which the cover used to hide.
   - It has unit tests with fakes, like `test_cover.py`.
4. **Docs.**
   - The plan's "The website in the campaign" decision says R+1 Fri shows the site scrolling.
   - CLAUDE.md lists the two scripts and `videos/website/`.

## The timeline as it is (read 2026-12-05, without changing it)

"R+1 Fri - Thank you" is 610 frames long (86400–87010).

| Track | What's on it | Frames |
|---|---|---|
| V1 "Clip" | Thankyou.mp4 (fade-out 21) | 86400–87010 |
| V2 "cover background" and V3 "cover" | the cover clips | 86962–87010 |
| V4 "caption" | 8 captions | the last ends at 87009 |
| V5 "headline", V6 "line" | nothing | |
| V7–V9 "end headline", "end date", "end website" | the end card | 86962–87010 |
| A1 | Thankyou.wav (fade-out 11) | 86400–87000 |
| A2 | the instrumental, from the file's start (fade-out 18; 3364 frames of the file unused) | 86400–87008 |

That wav is in the artist's Downloads folder, outside the project.

## Left to the builder

- How the move is done in Resolve. Per track, all at once, as the cover work learned.
