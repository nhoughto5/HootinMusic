# Hootin EP Release Campaign: Plan

_Written 2026-10-18. Release day: **Friday, February 19, 2027** (picked 2026-12-07)._

## What this is and why

Hootin is the stage name of an amateur musician who has recorded and released music in their spare time for years. There are two albums and five singles on all major platforms (Spotify, YouTube Music, etc.). The singles first came out through a London label, The Animal Farm, which has since closed, and DistroKid re-added everything on 2026-10-01. Hootin has a website, a Facebook profile (HootinMusic, which gets a Page alongside it; see "Facebook moves to a Page"), and Instagram, TikTok and YouTube accounts. Almost all listeners are personal connections: friends, family and existing followers.

Four new songs are recorded, mixed and mastered. Each has a finished music video, rendered at **16:9** (YouTube) and **9:16** (Reels, TikTok, Shorts).

**The story behind them:** these songs were meant to come out when the artist's daughter was born in 2025. She was due in August and arrived in July, six weeks early, before the songs were finished. They sat unfinished for over a year. Now they're done. This story is the thread running through the whole campaign.

Instead of just uploading the songs, the artist wants a short, planned lead-up that builds some excitement, so the release gets more attention than past ones did.

**What happened before:**
- The last single had about two weeks of regular posting before release. A few people saw the posts and eventually listened, but not many.
- The artist once wrote a Python script that scraped Instagram hashtags and auto-liked and auto-commented on posts whose captions matched their music interests. It raised engagement but didn't bring many listeners. It also breaks Instagram's terms. **It is not part of this plan.**

## What success looks like

- One track reaches about **100 plays**.
- Friends and family tell the artist they like the songs.

That's the whole bar. Getting to 100 plays mostly means a few dozen people who care listening a couple of times and maybe sharing it. So the campaign aims at people who already know Hootin, not strangers.

## Goals, non-goals, anti-goals

**Goals**
- Reach the people who already know Hootin, and give them a reason to care: the story.
- Make listening effortless: one link, everywhere, before and after release.
- Do all the writing and editing up front. Once the campaign starts it should run almost entirely on its own.

**Non-goals**
- Growing an audience of strangers, going viral, chasing playlists or making money.

**Anti-goals** (any of these makes it a failure, even if the plays come)
- Posts that feel spammy or repetitive.
- Anything that puts the accounts at risk: scraping, auto-like or auto-comment bots, automated DMs, or unofficial posting tools.
- Revealing the daughter's **name or image**, anywhere, ever. The story is fine to share.
- A campaign that needs daily attention and burns the artist out.

## Constraints

- **Budget:** $200 total, including any paid tool plans and ads. DistroKid's own plan is outside it (the artist, 2026-12-07).
- **No local automation.** The artist's computer isn't always on, so nothing can depend on a local cron job or script. All scheduling runs in the cloud on the platforms' or tools' own servers.
- **Official tools only.** Use each platform's own features, or schedulers that publish through official APIs.
- **The date isn't fixed.** Prep has no deadline. The release date is chosen at kickoff, once every asset is ready.

## Decisions the artist made

- All four songs release **together on one date**, as an EP.
- The story about the daughter's early arrival is shared. Her name and image are not.
- Use an off-the-shelf cloud scheduler rather than custom code: **Metricool**. The artist is setting up the account.
- The distributor is **DistroKid**.
- Don't lock a release date now. Plan in relative weeks, and pick the date when everything is ready. (Picked 2026-12-07: **Friday, February 19, 2027**. It's the first Friday whose whole campaign, from the first warm-up post on Monday, January 4 to the last post on Friday, February 26, misses Christmas and New Year. BC's Family Day, Monday, February 15, only touches release week's Monday post. The artist chose no extra teaser posts in the four weeks before January 4: they'd land over the holidays, the campaign is already 23 posts to the same few dozen people, and the warm-up week already does the teasing. The time goes on getting the prep done early.)
- **Front-load everything.** All posts written and all clips cut before kickoff, with the campaign as automated as possible. Some manual work is fine, such as posting Instagram Stories by hand.
- **After release: "Option A".** All four videos come out on release day, followed by one wrap-up week. The other option, one video per week after release, was turned down.
- **Clips: Claude builds them in Resolve, the artist reviews them.** Each post in `metricool/posts.toml` holds its clip: the parts of which videos, the timed on-screen text, and steps saying what it's for. Claude builds each clip from that as a timeline in the "Hootin EP clips" Resolve project. The artist reviews and tweaks the timelines, and the finished clips go to Google Drive, each share link going into its post's `clip_url`. `metricool/preview.py` shows every post with its parts playing and the on-screen text drawn over them, and whether its clip is ready. Canvas loops stay the artist's call. (Changed 2026-10-31: originally the artist was going to pick every clip alone. Changed again 2026-11-23: originally the artist was going to edit every clip.)
- **Personal posts** (decided 2026-11-02). The people this campaign is for respond to the artist more than to polished footage, and twenty posts cut from the same four videos would start to feel like ads. So four of the twenty posts use something the artist records instead of a clip: the story told to camera (R−5 Mon), the artist playing Stay Deranged's ending in the studio, cut into the finished song's big ending (R−2 Fri), Stay Deranged as first posted on Instagram in 2022 cut against the finished song (R−1 Wed), and a thank-you to camera (R+1 Fri, replacing the cover-art image).
  - The other sixteen stay as clips with lyric captions. Every post keeps captions on screen, because many people watch with the sound off.
  - Each post's `clip` table in `posts.toml` says what to record and what to say, with a fallback if the artist would rather not. It's about an evening's recording. The files go in `videos/SelfRecorded/`, and Claude cuts them in and times the captions to the speech.
  - Changed 2026-11-22: the early demo (R−1 Wed) became the 2022 Instagram video, because the artist had no good way to make a demo. The live take moved from Stay Deranged's opening (R−2 Wed, now a plain clip again) to its ending (R−2 Fri), because that's the part the artist recorded.
  - **No voice-overs** (changed 2026-11-22). Four clips were going to open with a short voice-over: Pre-save (R−5 Fri), Little hands over sound (R−4 Wed), Lena (R−3 Wed) and Old Jack (R−3 Fri). The artist tried them and they weren't working, so what each one said now lives in that post's caption instead.
- **No asking for favors** (decided 2026-11-08). The songs and the story do the persuading. Posts can say plainly where to pre-save or listen, but they don't plead: no "help a small artist", no "it genuinely helps".
- **Say where to listen** (decided 2026-11-29). On Instagram, TikTok and YouTube the link only reads "link in bio", so a few posts name the services outright: Spotify, Apple Music, YouTube Music, Amazon Music "and everywhere else", all of which DistroKid delivers to. They are the pre-save how-to (R−5 Fri), R Mon, release day, and both wrap-up posts. Every post from R Mon on carries the link, except R Thu's thank-you.
- **The website in the campaign** (decided 2026-12-03). The feed posts keep one link, HyperFollow: a second address splits the ask, can't be tapped on Instagram, TikTok or Shorts, and would repeat under every post. The website goes where it costs nothing instead: the profiles (see kickoff day), a "More from Hootin" line in the four YouTube descriptions, the end of every clip (next point), and the last post, R+1 Fri, which points new listeners to everything else. When the campaign ends, it becomes the first bio link everywhere. R+1 Fri also shows the site itself (decided 2026-12-05): after the thank-you, 6 seconds of the artist's phone recording of hootinmusic.com, scrolling under “Everything else”, before the cover ending (`resolve/website_media.py` and `resolve/website_tail.py`).
- **The date and website on screen** (decided 2026-12-03). Every clip ends with a date line and www.hootinmusic.com, under any card already there, so they travel with the clip when it's reshared without its caption. `resolve/end_cards.py add` put them into the artist's edited timelines, reading "Coming soon" ("Out now" from release day on). In the buffer week, `end_cards.py date` turns every "Coming soon" in the clips, the earlier ones included, into the date, like "Coming March 14th". This replaces the old rule of no dates or links on screen.
- **The address is www.hootinmusic.com** (decided 2026-12-05). The artist wants the "www." wherever people see the address, because leaving it out doesn't feel right: the end of every clip, the warm-up image, R+1 Fri's caption and every bio. `resolve/end_cards.py www` puts it in front of every bare "hootinmusic.com" in the clips, leaving the ones the artist has already fixed (see Phase 1), and `add` writes www from now on.
- **The cover at the end of every clip** (decided 2026-12-04). The cover art is how people remember the EP: seeing it again and again ties the clips together, and the 20 clips are all a little different, so they share one anchor. For the last 2 seconds of every clip the footage gives way to the cover, the same size and in the same place each time, with the date and website above it (`resolve/end_cards.py cover`). Apart from the three warm-up posts in the buffer week (next point), there are no posts with just the art: 20 clips ending on it give the repetition. It also goes where it costs nothing: the website, the YouTube Premiere's thumbnail, and the profile picture on the Hootin Instagram, Facebook and YouTube accounts from kickoff day until after R+1 Fri.
- **The warm-up week** (decided 2026-12-05). The Hootin accounts have been quiet for a long time, so before the story on R−5 Mon, three photo posts in the buffer week (R−6) get them going again and remind followers that Hootin exists. They ask for nothing.
  - **What:** the same image all three times, `images/coming-soon.jpg`: the clips' end card as a still, with the cover, "Muffin Music", "Coming soon" and www.hootinmusic.com. `resolve/cover_media.py --coming-soon` makes it, at 1080×1350, because Instagram takes nothing taller from a scheduler.
  - **When:** Monday, Wednesday and Friday at 6 pm, each with its own caption (R−6 in `posts.toml`). They're photos on Instagram, TikTok and Facebook. There's no YouTube, link or date: R−5 Mon stays the announcement.
  - **Why the buffer week:** nothing else posts then, so the campaign gets no longer, and by then the cover is the profile picture, the pre-save link is in every bio, and the website shows *Muffin Music*.
  - **Loading:** the week is marked `load = "kickoff"`, so it's loaded into Metricool on kickoff day, on its own (`build_csv.py --kickoff`), and the buffer-week import leaves it out.
  - **If the image is ever remade:** overwrite the copy in `GoogleDriveSync/` under the same name, never deleting it first, so its share link keeps working.
- **R+1 Tue opens on a question** (decided 2026-12-06). "Your favourite" asks people to comment the number of their favourite song, but the question used to come only at the end. Now the clip opens on a 2.5-second card: "Which one's your favourite?" over the four songs, by name, in a 2×2 grid of stills on the blurred cover, with Faster Than Slow's music already playing into the first section (`resolve/favourite_card.py`). The caption and title say "favourite".
- **EP title: *Muffin Music*** (decided 2026-11-22). It's in `[release]` in `posts.toml`, and fine on screen in clips.
- **Seasons features Nicole Smith** (decided 2026-11-29). The song is "Seasons (ft. Nicole Smith)": she's credited on its title card and caption in R−1 Mon, on the website release page, in its YouTube title and description, and as the featured artist on the track in DistroKid. Only the credit goes out, nothing else about her.
- **Text style "F"** (decided 2026-11-23). Captions are white Bahnschrift SemiBold with a thin dark outline and a soft shadow. Cards have an orange (#ffa347) Georgia Bold Italic headline, the Faster Than Slow sunrise colour, with any second line in the caption style. The settings are in `resolve/text-styles.toml`, and the "Text style F" timeline in Resolve shows them.
- **Clip finishing** (confirmed 2026-11-23). Every clip gets a short audio fade in and out. The picture fades out at the end but not in, because the first frame has to stop the scroll. (R−2 Mon was going to cut off mid-noise with no fade. On 2026-11-29 the artist dropped its hard cut to the loud ending, so it now stays quiet and fades out like the rest. Monday then ran through all of R−2 Wed's old clip, so Wednesday moved to the second verse.) The phone recordings came in far quieter than the songs, so they're levelled before the build: speech to −16 LUFS across the whole recording (about −13 over the parts the clips use), and the 2022 song to −14. Resolve renders audio at 320 kbps, so after each render Claude re-encodes just the audio to AAC at 128 kbps, Instagram's limit, and leaves the picture untouched.
- **Accounts:** Instagram and YouTube are Hootin accounts, and Facebook is the Hootin Page (see below). TikTok is the artist's personal account.
- **Facebook moves to a Page** (decided 2026-12-06). Hootin's Facebook, HootinMusic, turned out to be a personal profile, with about 68 followers. Metricool, like every scheduler, can post only to Pages. Facebook's old tool for turning a profile into a Page, which moved friends across as followers, appears to be gone, so the followers can't be moved. Instead:
  - A **Hootin Page** is made from the HootinMusic profile, which stays its admin, so Metricool finds the Page when Facebook is connected through that profile. The artist's personal profile becomes a second admin, in case the profile is ever restricted: Facebook's rules say profiles are for people.
  - The Page invites the profile's friends with Facebook's own "Invite friends". That's a plain notification, not a plea, so it fits "No asking for favors". Followers who aren't friends can't be invited, so the profile also posts once, plainly, that Hootin's on a Page now.
  - The HootinMusic profile shares the same three key posts as the personal accounts (below).
  - **Turned down:** keeping only the profile and posting to it by hand. That's about 23 posts over seven weeks, and no Facebook boosts.
- **No personal messages** (decided 2026-12-07). The plan had three rounds of DMs, written ahead and sent by hand: a heads-up with the pre-save link on R−5, "it's out" on release day, and a question about which song people liked on R+1. The artist dropped them because they felt a bit cheesy. Friends and family now hear through the three shares from the personal accounts (below), and R+1 Tue's "Your favourite" asks the feedback question in public. If the shares seem to reach too few people, sharing more of the weeks' posts from the personal accounts is the fallback (see "How much work").
- **A boost for the story, and shares from the personal accounts** (decided 2026-12-06). The Hootin accounts have been quiet for a long time, and many friends and family may follow only the artist's personal profiles, so three things reach them more directly:
  - **The story post gets a small boost:** about $40, by hand, on R−5 Mon, the first post that asks for anything and the one followers most need to see. It goes only to people who follow or have engaged with the Hootin Instagram and Facebook, because the post is about the artist's daughter. Instagram's "Automatic" audience and Meta's Advantage+ audience both reach strangers too, so build a custom audience in Meta Ads Manager and leave audience expansion off. If Meta says the audience is too small, skip it and keep the money for release week.
  - **Three posts get shared from the artist's personal Facebook and Instagram, by hand:** the story (R−5 Mon), "One week" (R−1 Fri) and "Out now" (R Fri). On Facebook, share the Page's post to your personal profile, and to the HootinMusic profile too. On Instagram, Repost it, which can show it in your followers' feeds and keeps it on your profile, or share it to your Story. About a minute each. Metricool can't do it: it connects only Facebook Pages and professional Instagram accounts, and its free plan holds one account per network. TikTok needs nothing, because it already is the personal account.
  - **Turned down:** Reddit, whose music communities are strangers, mostly restrict posting your own music and can't be scheduled; and Spotify's Countdown Pages, which need about 5,000 monthly listeners.
- **The profiles change twice** (decided 2026-12-07). Anyone who taps through from a post lands on a profile, so from kickoff day until after R+1 Fri every profile says *Muffin Music*. The exact text is in the content calendar's "Profiles" section.
  - **Bio:** one line with the date, the same on all four accounts. It reads right both before and after release, so release day needs no change, and at under 80 characters it fits TikTok's limit, the shortest. After R+1 Fri, the Hootin accounts get a line that lasts until the next release, and TikTok, the artist's personal account, gets its old bio back.
  - **Picture and links:** the cover as the profile picture, and HyperFollow as the first link (see kickoff day).
  - **Header:** the Facebook Page's cover photo and the YouTube channel banner become the cover in the middle, over the four songs' stills, two either side. The stills are blended into one strip, blurred and turned the cover's night-sky blue, so they read as texture and the cover stays the focus (the artist's pick, 2026-12-07, after the stills at full colour looked too busy). The cover sits where every screen shows it, computer or phone. They carry no date, so they go up on kickoff day and stay up after the campaign, until the next release. Instagram and TikTok have no header.
  - **The names stay as they are.** "Hootin" is how people find the accounts, and Instagram allows only two name changes in 14 days.

## Tools

| Tool | Used for | Notes |
|---|---|---|
| **Metricool** | Scheduling every feed post to Instagram (Reels/posts), Facebook, TikTok and YouTube (Shorts and full videos) | Start on the free plan and upgrade if limits get in the way. Paid was about $20–25/month last checked (not re-verified). Every feed post is loaded in one go by importing a CSV. `metricool/build_csv.py` builds it from `metricool/posts.toml`. Metricool fetches each clip from a Google Drive link, and the link never appears in the post. Check that Import CSV is available on your plan. |
| **DistroKid** | Delivering the songs. Its **HyperFollow** page is the one link used everywhere | HyperFollow acts as a pre-save page before release and switches to "listen now" links on release day. Confirm this at kickoff. A future release date needs the Musician Plus or Ultimate plan; the artist is on Ultimate (confirmed 2026-12-07). Leave YouTube Content ID off in the upload form, so the campaign's own videos and Shorts can't get claimed. |
| **YouTube Studio** | Scheduling the release-day video(s) and the Premiere | Premieres give a countdown page with a "notify me" button. |
| **Spotify for Artists** | Pitching one song (gets it into followers' Release Radar) and uploading the Canvas | The pitch must be in at least 7 days before release. It only works once the release appears in Spotify for Artists, a few days after the DistroKid upload. The artist has access to Hootin's profile (confirmed 2026-12-07). |
| **Meta Ads Manager** (or the "Boost" button) | Boosting the story post on R−5, and a clip on release week | Done by hand. The story post goes to followers only, through a custom audience with audience expansion off. On release week it boosts whichever clip actually did best. |
| **Instagram app** | Optional Stories by hand: link stickers, countdown sticker, reshared reactions | Schedulers can't add Story stickers. |
| **Hootin website** | From kickoff day, the home page leads with *Muffin Music*: the cover with a "Coming [date]" stamp, the story, the songs and the HyperFollow button. That's the release page and the announcement in one. | Rebuilt in Astro and launched early, on 2026-12-02, so kickoff only adds *Muffin Music* to it. GitHub rebuilds it every hour, so "Pre-save" switches to "Listen" on release day, and the four videos show up once they're public in a "Muffin Music" playlist, all without the computer on. See `CLAUDE.md`. |

**Budget split (my call):** up to about $50 for Metricool if the free plan isn't enough, about $40 to boost the story post on R−5 Mon to followers, and the remaining about $110 for release-week boosts aimed at current followers and their friends.

## The roadmap

Weeks count back from release day, **R**. The campaign runs **about 8 weeks** from kickoff day to the end of the wrap-up week, counting the buffer week.

### Phase 1: Get ready (no deadline)

Everything here gets finished before a date is picked:

- [ ] Cut **2–3 vertical clips (15–30s)** from each of the four 9:16 videos. Export the audio at 128 kbps or lower, because Instagram rejects anything higher.
- [ ] Cut **one teaser** that mixes all four songs.
- [ ] Record the **personal pieces**, in about an evening: two short videos to camera and Stay Deranged's ending played live. Also get the original file of the 2022 Instagram video of Stay Deranged. (Done 2026-11-22: all four are in.) What to record and say is in `metricool/posts.toml`, and the preview marks those posts with ●. How to set up and record them is in [recording-guide.md](recording-guide.md). Put the files in `videos/SelfRecorded/`.
- [ ] **The Spotify Canvas.** (Done 2026-12-06: the cover's artist made an 8-second loop of the cover art, `videos/canvas/MuffinMusic_Canvas.mp4`. It goes on all four songs, instead of a loop cut from each video, because it has no text, loops cleanly and keeps the cover's look on the Now Playing screen. Upload `MuffinMusic_Canvas_8s.mp4`, a copy trimmed to exactly 8.00 seconds, because the original runs 8.03 and Spotify's limit is 3–8 seconds. A song's Canvas can be swapped any time later.)
- [ ] **The date and website on every clip.** (Done 2026-12-03: `python campaign/resolve/end_cards.py add` put "Coming soon" and hootinmusic.com at the end of all 20 timelines, backing each up first to "Campaign timelines/Backups". The artist adjusts how they look.)
- [ ] **The cover at the end of every clip.** (Done 2026-12-04: `python campaign/resolve/cover_media.py` made the clips in `campaign/images/`, and `python campaign/resolve/end_cards.py cover` put the cover under the end card in all 20 timelines, backing each up first. The artist tidies up the lyric lines that now run over it.)
- [ ] **www.hootinmusic.com on every clip.** (Done 2026-12-05: `python campaign/resolve/end_cards.py www` changed 15 clips, each backed up first as "(before www)". The other 5 the artist had already fixed. All 20 read www.hootinmusic.com.)
- [ ] **The warm-up image.** `python campaign/resolve/cover_media.py --coming-soon` makes `campaign/images/coming-soon.jpg`. (Made, approved by the artist and copied into `GoogleDriveSync/` on 2026-12-05. Done 2026-12-06: shared, and its link is in the `clip_url` of all three R−6 posts in `metricool/posts.toml`.)
- [ ] **Banners for Facebook and YouTube.** Claude makes them from the cover art: one for the Facebook Page's cover photo, one for the YouTube channel banner. They go up on kickoff day (see "The profiles change twice"). (Done 2026-12-07: `python campaign/resolve/banners.py` made `campaign/images/banner-facebook.jpg` and `banner-youtube.jpg`.)
- Rendering the clips and uploading them to **Google Drive** waits for the buffer week (R−6), once the date is on them.
- [ ] Write **every post caption** for the whole campaign, with `[DATE]` and `[LINK]` placeholders. Done: they're in `metricool/posts.toml`.
- [ ] **The new website.** (Done: rebuilt in Astro. It launches early, before kickoff, at the artist's call, with Aptitude at the top until *Muffin Music* goes on at kickoff.)
- [ ] **Cover art.** (Done 2026-12-04: made by a human, non-AI collage artist on Fiverr, and saved as `campaign/images/Hootin_MuffinMusic_Art.jpg`, 3000 × 3000 px. It came with only "HOOTIN" on it; no version without text came with it. Nothing in it could read as the daughter. On 2026-12-05 the artist added the title in GIMP, so the cover ties the art to the music: "MUFFIN MUSIC" painted on the road in worn yellow, one word per lane. The original, with only "HOOTIN", is kept as `Hootin_MuffinMusic_Art_no-title.jpg`. The layered GIMP file is `Hootin_MuffinMusic_Art.xcf`. The cover clips and the Premiere thumbnail were remade from the titled cover the same day.) The EP title is done: *Muffin Music*.
- [ ] **Make the Hootin Facebook Page** from the HootinMusic profile (see "Facebook moves to a Page"): named Hootin, category Musician/band, website www.hootinmusic.com. Add the personal profile as a second admin with full control, invite the profile's friends, and post once on the profile that Hootin's on a Page now. (Made 2026-12-06, at facebook.com/profile.php?id=61597317000107, and the website's Facebook link in `src/data/site.json` now goes to it. If the Page gets a username, that link can switch to the shorter address; the id one keeps working either way.)
- [ ] Connect Instagram, Facebook, TikTok and YouTube to Metricool. (All four connected: Instagram, TikTok and YouTube on 2026-12-06, and the Hootin Facebook Page on 2026-12-07.) Check first that the Hootin Instagram is a **Professional** (Creator or Business) account, which Metricool needs before it can publish. Also check that Metricool can publish to the personal TikTok account. If it can't, post the TikTok clips by hand, or use TikTok's own scheduler, which only works about 10 days ahead.

### Kickoff day (R−7, one sitting, about 2 hours)

**For February 19:** the DistroKid upload is done (2026-12-07). Do the rest of this list by Sunday, January 3, because the first warm-up post goes out Monday, January 4 at 6 pm. The buffer week's steps can be done any time before Monday, January 11, when the first clip post, the story, goes out.

- Pick a **Friday at least 7 weeks out**: the campaign's 6 weeks plus a buffer week (R−6) to put the date on the clips, render them and load Metricool. "At least" matters: the first warm-up post goes out on R−6 Mon, 46 days before release day, so a Friday 49 or more days away always leaves that Monday ahead, and one 6½ weeks away may not. Friday is the industry release day and when Release Radar updates. Avoid holiday weeks. (Done: February 19, 2027.)
- Upload to DistroKid with that date and the cover (`campaign/images/Hootin_MuffinMusic_Art.jpg`), and get the HyperFollow link. Do it as soon as the date is picked: nothing else has to happen first, and the earlier it's in, the sooner the Spotify pitch and the Canvas can go in. Leave YouTube Content ID and the Social Media Pack off. (Done 2026-12-07. DistroKid makes one HyperFollow page for the whole EP, which is all the campaign uses: https://distrokid.com/hyperfollow/hootin/muffin-music.) On Seasons, add **Nicole Smith as a featured artist**, so streaming services show "Seasons (feat. Nicole Smith)".
- Fill in `[release]` at the top of `metricool/posts.toml`: the date and the HyperFollow link. The EP title is already there. (Both are in, 2026-12-07.)
- **Load the warm-up posts**, which go out from R−6 Mon at 6 pm, so kickoff has to happen by the weekend before. (Done early, 2026-12-07: imported from `metricool-kickoff.csv` alongside the clip posts, with `coming-soon.jpg` on Editor for the import and back on Viewer after.)
  1. Run `python campaign/metricool/build_csv.py --kickoff --test` and import `metricool-test.csv`. It holds R−6 Mon as a draft. Check that it shows up at the right time in your time zone and that the image shows, then delete it.
  2. Run `python campaign/metricool/build_csv.py --kickoff` and import `metricool-kickoff.csv`: 3 posts as 6 rows.
- Upload the YouTube videos as scheduled for release day, and set up the Premiere, with `campaign/images/cover-thumbnail.jpg` as its thumbnail. Titles, descriptions and settings are in [youtube-videos.md](youtube-videos.md): all four at 9:00 am on release day, the same moment as the "Out now" post, which says each song has a video on YouTube. (Uploaded 2026-12-07. None of them is public yet, which the YouTube API confirmed. What's left: switch Faster Than Slow from Private to a scheduled Premiere on January 2 or 3. That creates its public countdown page.)
- **Update every profile** (about 15 minutes; see "The profiles change twice"). The bios' text is in the content calendar's [Profiles](content-calendar.md#profiles) section. Before changing TikTok's bio, copy the old one somewhere, because it goes back after R+1 Fri.
  - **Picture:** the cover, on the Hootin Instagram, Facebook and YouTube accounts. It switches back after R+1 Fri.
  - **Bio:** the campaign line, on all four.
  - **Header:** the banners from Phase 1, as the Facebook Page's cover photo and the YouTube channel banner. They stay up after the campaign.
  - **Links:** the HyperFollow link first. Add the website where there's room for a second:
    - **Instagram:** www.hootinmusic.com as a second bio link. Instagram allows five, and the first one shows.
    - **Facebook:** the Page's website field.
    - **YouTube:** the channel's links.
    - **TikTok** has one bio link, so it stays HyperFollow. A personal account needs about 1,000 followers before TikTok shows a website field at all. If yours doesn't have one, write www.hootinmusic.com in the bio text instead. It can't be tapped there, but it's short enough to type, and the site's button leads to HyperFollow. Otherwise "link in bio" on TikTok points nowhere.
- **Put *Muffin Music* on the website.**
  1. Add the real cover (`campaign/images/Hootin_MuffinMusic_Art.jpg`) to `src/assets/covers/`, and name it and the HyperFollow link in `src/data/releases.json`. (Done 2026-12-07, as `muffin-music.jpg`. With no date, nothing shows yet, so it's safe to push. `npm run preview:launch` shows how it will look.)
  2. In `src/data/releases.json`, set `muffin-music`'s `date` to `"2027-02-19"`. That's the only change left on the day.
  3. Run `npm test` and `npm run test:build`, then commit and push to `master`. GitHub deploys it within a few minutes.
  4. Check www.hootinmusic.com on a phone. It should say "Coming [date]" and "Pre-save".
  5. In Facebook's Sharing Debugger (developers.facebook.com/tools/debug), enter `https://www.hootinmusic.com/` and click **Scrape Again**. Facebook and Messenger keep their own copy of a page's preview, and this refreshes it so shared links show the *Muffin Music* card.
- **Later, once the videos are uploaded:** make a public "Muffin Music" YouTube playlist with the four videos, and put its ID in `src/data/playlists.json`, in the Videos section. Keep the playlist private until kickoff, because a public one shows the EP's name on the channel, and add its ID only once it's public. Scheduled Premieres stay hidden there until they've played.
  - Add the same ID to `src/data/releases.json` (`muffin-music.playlist`) only on release day. The Music page links the playlist as soon as it's there, scheduled videos or not.

### Buffer week (R−6, about 2 hours)

The three warm-up posts go out this week, Monday, Wednesday and Friday, loaded on kickoff day (see "The warm-up week" above). Nothing else posts. With the date picked early, the steps below can be done any time before R−5 Mon (January 11). The week is for putting the date on the clips and getting them out of Resolve and into Metricool:

1. With Resolve open on "Hootin EP clips", run `python campaign/resolve/end_cards.py date --only "R-5 Mon"` and check that clip in Resolve. Then run `python campaign/resolve/end_cards.py date` for the rest. Every "Coming soon" in the clips becomes the date ("Coming February 19th"), and the end cards' "Out now" becomes "Out February 19th". It backs up each timeline first, checks that each change took, then lists every line it changed, longest first. A date is longer than "soon", so check the longest ones in Resolve. To see the list without changing anything, add `--dry-run`. (Done 2026-12-07: 29 lines in all 20 clips, each timeline backed up as "(before the date)". Claude checked a still of every changed line. Two of the artist's headline cards ran off the screen, so Claude fixed them: R−2 Fri's "New music / coming February 19th" shrunk from size 0.134 to 0.107, and R−3 Fri's "Old Glitch. Coming February 19th." split onto two lines at the same size, raised to y 0.821 so it stays clear of the lyric under it.)
2. Render all 20 clips into `GoogleDriveSync/` with `python campaign/resolve/render_clips.py` (Resolve open on "Hootin EP clips"). Resolve renders each timeline as a 1080×1920 MP4 (H.264), and ffmpeg re-encodes only the sound to AAC under 128 kbps, Instagram's limit, leaving the picture untouched. Each file is checked against Meta's limits before it goes in. After changing a clip, re-render just that one with `--only "R-4 Fri"`: it overwrites the file in place, so its share link keeps working. (Done 2026-12-07: all 20, 971 MB, picture 11–17 Mb/s, sound 120–127 kbps.)
3. Share each file in `GoogleDriveSync/` as "Anyone with the link", as **Viewer**, and put each share link in its post's `clip_url` in `metricool/posts.toml`. Keep the files there, shared, until the campaign ends. (Done 2026-12-07: all 20 shared by the artist, links filled in by Claude through the Google Drive connector, all 20 pass the preview's ready check.) Metricool's help asks for Editor access, but it only needs it while importing: switch the files to Editor just before an import and back to Viewer straight after. Editor links in this public repo would let anyone replace a clip. The connector can read Drive but not change sharing on these files, so the artist switches them in Drive.
4. Load **every** feed post through the wrap-up week into Metricool:
   1. Run `python campaign/metricool/build_csv.py --test`. Import `metricool-test.csv` into Metricool. It holds one post, as drafts. Check that it shows up at the right time in your time zone and that the video plays. Then delete it. (Done 2026-12-07 with R−5 Mon: both drafts at 6 pm, the video played, no warnings, and it still played after the file went back to Viewer.)
   2. Run `python campaign/metricool/build_csv.py` and import `metricool-import.csv`, which has all 20 clip posts as 40 rows. Each post has one row for Instagram, TikTok and YouTube, and a separate row for Facebook because its caption carries the link. It leaves out the three warm-up posts, which went in on kickoff day, and says so. (Done 2026-12-07: imported, and everything looked right. The warm-up posts went in the same day, from `metricool-kickoff.csv`, rather than waiting for kickoff day.)

### Phase 2: Lead-up (5 weeks)

About 3 feed posts a week. Each 9:16 post is cross-posted to Instagram Reels, TikTok, YouTube Shorts and Facebook from Metricool. One song per week. The song order is my guess and easy to swap.

| Week | Focus | Scheduled | By hand |
|---|---|---|---|
| **R−5** | **The story.** "These songs were meant to arrive with my daughter. She came six weeks early." Announce the date. | Story video (the artist, to camera), four-song teaser, website post | Once the story post is up: **boost it** (about $40, followers only) and **share it** from your personal Facebook and Instagram. Optional: Story with a pre-save link sticker |
| **R−4** | **Faster Than Slow.** The pregnancy, becoming a dad, and not running from it. It follows straight on from the story. | Clip, a note on what the song is about, second clip | **Required (about 20 min), if not done already:** once the release shows in Spotify for Artists, pitch a song and upload the Canvas to all four songs. Do it as soon as it shows; this week is the latest. Optional: Stories. |
| **R−3** | **Old Glitch.** Electric alt-disco, set in a space station bar with two characters, Lena and old Jack, each dealing with tragedy alongside the other without either knowing. One post per character, opening on the "Come on in" hook. | Clip, character posts, second clip | Optional: Stories |
| **R−2** | **Stay Deranged.** Lead with the hook: _"Honestly, I might change if this world weren't so strange, maybe I should stay deranged."_ It opens as an acoustic song and builds into a rock anthem. | Clip, a note on the song, the ending played live into the big finish | Optional: Stories |
| **R−1** | **Seasons.** The guilt of moving on from trauma into something more hopeful. It pairs with a reflective "finally finishing these" post. Countdown starts. | Clip, reflective post (Stay Deranged in 2022 against the finished song), countdown post | **Share Friday's "One week" post** from your personal Facebook and Instagram. Optional: Story with a countdown sticker |

### Release week (R, Friday)

- **Scheduled:** the songs go live via DistroKid, along with "out now" posts on every platform.
- **By hand:** **share the "Out now" post** from your personal Facebook and Instagram.
- **Scheduled, YouTube:** all four videos go up on release day. My call is to make the **focus track** a Premiere and publish the other three at the same moment in an EP playlist. Four simultaneous Premieres would split the audience.
- **By hand (about 5 min):** boost the clip that did best during the lead-up.
- **Optional:** an "out now" Story with a listen link.

### Wrap-up week (R+1)

- **Scheduled:** a thank-you video (the artist, to camera), ending on the website scrolling.
- **Optional:** reshare friends' reactions to Stories, and reply to comments.
- **By hand, after the last post:** make www.hootinmusic.com the first bio link everywhere, in place of HyperFollow, change the bios to the ones for after the campaign (content calendar, "Profiles"), and switch the profile pictures back from the cover. The banners stay.

## How much work, and when

| When | Work |
|---|---|
| Phase 1 | All the creative work, at the artist's own pace |
| Kickoff day | About 2 hours in one sitting, plus about 10 minutes loading the warm-up posts |
| Buffer week (R−6) | About 2 hours: the date on the clips, rendering, uploading, and loading Metricool |
| During the campaign | **Required, by hand:** the Spotify pitch + Canvas (about 20 min, once), about 5 min boosting on R−5 and again on release week, and three shares from the personal Facebook and Instagram (R−5 Mon, R−1 Fri, R Fri; about a minute each) |
| Optional, weekly | About 15 min: Stories, replying to comments, checking Metricool for failed posts (it emails you if one fails). Also sharing other weeks' main posts from the personal accounts, but only if many friends and family don't follow the Hootin accounts. |

## My calls (the artist can override any of these)

- **Release on a Friday, with a 5-week lead-up.** The last release had 2 weeks. Much longer than 5 risks people tuning out.
- **Song order:** Faster Than Slow → Old Glitch → Stay Deranged → Seasons.
- **Focus track:** _Faster Than Slow_. It gets the Spotify pitch and the YouTube Premiere because it's closest to the story.
- **Cadence:** about 3 feed posts a week, with the same clip cross-posted to all four platforms. The buffer week has three too: the warm-up photos, on every platform but YouTube.
- **Posting time:** 6 pm in the brand's time zone, and 9 am for "Out now" on release day. The CSV needs fixed times, so Metricool's suggested times aren't used. Change it in `posts.toml`.
- **How posts go out:** Reels on Instagram and Facebook, also shown on the Instagram feed. Shorts on YouTube in the Music category. Public on TikTok. Hashtags go everywhere except Facebook.
- **How much of the story to tell.** The artist hasn't set the limits, so this plan stays conservative. The story is "these were meant to arrive with my daughter; she came six weeks early; the songs sat unfinished until now." The artist's wife isn't named, tagged or shown, and the hospital stay isn't described. Loosen this if the artist wants. None of the four videos shows the daughter (the artist confirmed it, 2026-12-07).
- **Spending:** Metricool free plan first. A small boost for the story post on R−5, to followers only, then boosts on release week, picked by hand.
- **"Never her image"** means no photo of her at all, including partial shots (a hand, a foot), silhouettes and ultrasounds.
- **Assets:** most posts are built from the existing videos plus text overlays and lyric captions. Four use something the artist records (see "Personal posts" above). The story video to camera is the strongest single piece for a friends-and-family audience.

## Left to whoever builds this out

- The exact captions, hashtags, post times and Story ideas.
- Whether the Old Glitch character posts use clips, stills or text.
- How assets are organized in this folder.
- Whether any scripting would speed up the prep work, such as batch-cutting clips with ffmpeg or drafting caption variations. It can run locally because prep doesn't need the computer to stay on. Nothing in the campaign itself may depend on a local machine.

## Inputs to gather before writing captions

- ~~Lyrics for all four songs.~~ Done: in `lyrics/`.
- ~~The video files.~~ Done: `videos/Horizontal/` (16:9) and `videos/Vertical/` (9:16), with identical lengths.
- ~~A short description of Old Glitch's characters.~~ Done: there are two, Lena and old Jack, as described in the lyrics.

## Still unknown

- How active the Facebook and TikTok audiences are compared with Instagram.
- How many of the HootinMusic profile's friends follow the new Hootin Page by kickoff. The three key posts get shared from both profiles either way; this decides whether other weeks' posts are worth sharing too.
