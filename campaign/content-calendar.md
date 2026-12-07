# Hootin EP: Content Calendar

Everything for the campaign apart from the feed posts, week by week: what you do by hand, the DMs, Story ideas, and the website, profile and YouTube copy. The overall plan is in [marketing-plan.md](marketing-plan.md).

**Feed posts live in [metricool/posts.toml](metricool/posts.toml):** every caption, clip link, YouTube title and the hashtags. `metricool/build_csv.py` turns that file into the CSV you import into Metricool. Edit captions there, not here.

## How to read this

- **Weeks** count back from release day (**R**, a Friday). Feed posts go out **Monday, Wednesday and Friday**.
- Each feed post goes to **Instagram, TikTok, YouTube Shorts and Facebook** from Metricool, using the same vertical clip.
- **The EP is called *Muffin Music*.**
- **Placeholders** get filled in on kickoff day:
  - `[DATE]`: the release date, written like "Friday, March 5"
  - `[LINK]`: the DistroKid HyperFollow link. In `posts.toml`, the script writes "link in bio" for Instagram, TikTok and YouTube, and the link itself for Facebook.
- **The story stays conservative.** Your daughter is mentioned only as "my daughter". There's no name, no photo, and no hospital details, and your wife isn't named.

---

## R−6 · Buffer week, and the warm-up

**Scheduled (loaded on kickoff day):** Mon *Coming soon* · Wed *Nearly there* · Fri *Monday*. All three are the same image, the cover with "Coming soon" (`campaign/images/coming-soon.jpg`), as a photo on Instagram, TikTok and Facebook, with no YouTube, link or date. They wake the accounts up before the story on R−5 Mon.
**By hand:** nothing required. Optional: reply to comments.

Otherwise the week is for putting the date on the clips, rendering them, uploading them to Drive and loading Metricool. The steps are in the plan's [buffer week](marketing-plan.md#buffer-week-r6-about-2-hours).

---

## R−5 · The story

**Scheduled:** Mon *The story* · Wed *Teaser* · Fri *Pre-save*
**DM #1, sent by hand on Monday or Tuesday after the story post is up.** The wording is in the DMs section below.
**Boost the story post, by hand, Monday evening once it's up or Tuesday morning (about 5 min):** about $40 over 3 days, in Meta Ads Manager. Audience: a custom audience of people who follow or have engaged with the Hootin Instagram and Facebook, with audience expansion off. Not Instagram's "Automatic" audience, which reaches strangers too, and this post is about your daughter. If Meta says the audience is too small, skip it and keep the money for release week.
**Share the story post from your personal accounts, by hand (about 3 min):** on Facebook, share the Page's post to your personal profile and to the HootinMusic profile; on Instagram, Repost it or share it to your Story.
**Website:** nothing to do. *Muffin Music* went on the home page on kickoff day.
**Optional Story:** a pre-save link sticker with "Four new songs, [DATE]."

---

## R−4 · Faster Than Slow

**Scheduled:** Mon *Faster Than Slow* · Wed *Little hands over sound* · Fri *Cue the sunrise*
**Required this week:** once the release shows up in Spotify for Artists, pitch *Faster Than Slow* and upload `videos/canvas/MuffinMusic_Canvas_8s.mp4` as the Canvas on all four songs.
**Optional Story:** a "Cue the sunrise" lyric card with a poll: "Sunrise person or sunset person?"

---

## R−3 · Old Glitch

**Scheduled:** Mon *Come on in* · Wed *Lena* · Fri *Old Jack*
**Optional Story:** a poll: "Who are you buying a drink: Lena or old Jack?"

---

## R−2 · Stay Deranged

**Scheduled:** Mon *Starts quiet* · Wed *About the song* · Fri *Big ending*
**Optional Story:** a "what a state I'm in" lyric card, or a short behind-the-scenes shot from recording.

---

## R−1 · Seasons

**Scheduled:** Mon *Seasons* · Wed *Finally finishing these* · Fri *One week*
**Share Friday's post from your personal accounts, by hand (about 3 min):** on Facebook, share the Page's post to your personal profile and to the HootinMusic profile; on Instagram, Repost it or share it to your Story.
**Optional Story:** a countdown sticker set to release day. People can tap it to get a reminder.

---

## R · Release week

**Scheduled:** Mon *This Friday* · Thu *Tomorrow* · Fri *Out now* (9 am)
**Fri on YouTube (set up in YouTube Studio on kickoff day):** the *Faster Than Slow* Premiere, plus the other three videos published at the same moment in a "Muffin Music" playlist. Descriptions are in the YouTube section below.
**DM #2, sent by hand on Friday.**
**Share *Out now* from your personal accounts, by hand on Friday (about 3 min):** on Facebook, share the Page's post to your personal profile and to the HootinMusic profile; on Instagram, Repost it or share it to your Story.
**Website, by hand on Friday (optional, about 5 min):**
- Add the Muffin Music playlist's ID to `src/data/releases.json` (`muffin-music.playlist`) and push, so the Music page links it. The site does everything else by itself.
- In Facebook's Sharing Debugger (developers.facebook.com/tools/debug), click **Scrape Again** for `https://www.hootinmusic.com/`, so shared links show "Out now".

**Optional Story:** "Out now" with a link sticker.
**By hand, Saturday or Sunday (about 5 min):** boost whichever lead-up clip did best.

---

## R+1 · Wrap-up

**Scheduled:** Tue *Your favorite* · Fri *Thank you* (you, to camera, then the website scrolling)
**DM #3, sent by hand mid-week.**
**Optional Stories:** reshare friends' posts and messages about the songs (with their OK).
**After Friday's post, by hand (about 10 min):** make www.hootinmusic.com the first link in every bio, in place of HyperFollow. The HyperFollow page is only about *Muffin Music*, while the website keeps up with everything you release. Change the bios to the ones for after the campaign (see [Profiles](#profiles) below), and switch the Instagram, Facebook and YouTube profile pictures back from the cover, too. The banners stay.

---

## DMs

Send these one by one, by hand, from Messenger, Instagram or TikTok, depending on how you usually talk to each person. Start each one with their name. Change the wording for anyone you're especially close to.

**DM #1 · R−5 (heads-up)**
> Hey [name]! I finally finished the four songs I was working on before my daughter showed up six weeks early. They're coming out [DATE].
>
> If you've got ten seconds, this link lets you pre-save them so they land in your library on release day: [LINK]
>
> No pressure at all, I just wanted you to hear it from me first.

**DM #2 · R (release day)**
> They're out! [LINK]
>
> It would mean a lot if you gave them a listen this weekend. Faster Than Slow is the one closest to my heart.

**DM #3 · R+1 (feedback)**
> Thanks again for checking out the songs, if you got the chance. Honest question: which one did you like best?

**Who gets which:**
- Anyone who replies "I listened!" to DM #2 doesn't need DM #3. Just say thanks instead.
- Anyone who never replied to #1 or #2 still gets #3. It's the most low-key ask of the three.

---

## Website

**The home page is the release page.** From kickoff day it leads with *Muffin Music*: the cover, stamped "Coming [date]", the story, the HyperFollow button and the songs. It switches to "Out now" and "Listen" on release day by itself. The words come from `src/data/releases.json`, so change them there. There's no separate news post, because the home page's release block is the announcement.

The copy it was written from:
> **Muffin Music**: four new songs from Hootin, out [DATE].
>
> Before my daughter was born, I was finishing four songs. The plan was to put them out when she arrived. She showed up six weeks early, and the songs waited. They're finally done.
>
> [Pre-save / listen button → LINK]
>
> - **Faster Than Slow:** cue the sunrise.
> - **Old Glitch:** a bar on a space station, where the misfits meet.
> - **Stay Deranged:** starts quiet, ends loud.
> - **Seasons (ft. Nicole Smith):** moving on, and the guilt that comes with it.

(The one-liner for each song isn't on the site yet. It shows the plain track list.)

**The four videos:** once they're uploaded, put them in a public "Muffin Music" YouTube playlist, and send Claude its ID. Each video appears on the site within an hour of going public; a Premiere stays hidden until it has played. Nothing to do on release day itself.

---

## Profiles

The profiles change on kickoff day and change back after R+1 Fri's post. Why, and what stays, is in the plan's "The profiles change twice". `[DATE]` is the release date, as in the posts.

**On kickoff day:**
- **Bio, on all four:**
  > New EP, Muffin Music, out [DATE] ↓

  On TikTok, if there's no website field (see the plan's kickoff day), use this instead, so the address is in the text:
  > New EP, Muffin Music, out [DATE] · www.hootinmusic.com

  On YouTube, make it the first line of the channel description and keep the rest. Before changing TikTok's bio, copy the old one somewhere.
- **Picture:** the cover, `images/Hootin_MuffinMusic_Art.jpg`, on Instagram, Facebook and YouTube. TikTok keeps yours.
- **Header:** the Facebook banner as the Page's cover photo, and the YouTube banner as the channel banner. Instagram and TikTok don't have one.
- **Links:** HyperFollow first, the website second, as the plan's kickoff day says.

**After R+1 Fri's post:**
- **Bio, on Instagram, Facebook and YouTube:**
  > Music recorded at home in Vancouver. Latest: Muffin Music ↓

  On TikTok, put your old bio back.
- **Picture:** switch back from the cover.
- **Header:** leave it. It shows the latest release until the next one.
- **Links:** www.hootinmusic.com first, in place of HyperFollow.

---

## YouTube video descriptions

Use this for all four videos, and adjust the one-line description for each song:

> **[SONG]** by Hootin, from the EP Muffin Music.
> [One line about the song, taken from its week's posts.]
>
> Listen everywhere: [LINK]
> More from Hootin: https://www.hootinmusic.com
>
> Lyrics:
> [paste from the `lyrics/` folder]

The *Faster Than Slow* Premiere uses `images/cover-thumbnail.jpg` as its thumbnail, so the countdown page shows the cover.

For Seasons, credit Nicole Smith in both places: title the video "Seasons (ft. Nicole Smith)", and start the description with "**Seasons** by Hootin, featuring Nicole Smith, from the EP Muffin Music."

---

## Clips

Every post's clip instructions are in `posts.toml`, and the checklist is the preview page:

    python campaign/metricool/preview.py

Make a clip, upload it to Google Drive (shared as "Anyone with the link", Editor), and send Claude the link. When the card turns green, it's ready.

Posts marked ● in the calendar need something from you: a phone video, or your 2022 Instagram video of Stay Deranged. Each card says what to record and what to say, and the page's "For anything you record yourself" box covers how.

- Export every clip with audio at **128 kbps or lower**, because Instagram rejects anything higher.
- A post that uses the cover art needs `type = "image"` in `posts.toml`. Image posts go to Instagram, TikTok (as a photo) and Facebook, but not YouTube, and have no timeline in Resolve. The three R−6 warm-up posts are the only ones. Their `image` names the file in `campaign/images/`, which the preview shows until the Drive link is in.

That's **20 clips plus 3 warm-up photos: 23 feed posts** in total, plus 4 videos on YouTube, 3 rounds of DMs, and the optional Stories.
