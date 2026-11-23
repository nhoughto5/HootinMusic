# Hootin EP: Recording Guide

How to set up and record the three posts you film yourself, and get the old video a fourth one uses. Written 2026-11-14. On 2026-11-22 the voice-overs were dropped, and the early demo was swapped for your 2022 Instagram video.

What to say in each one lives in [metricool/posts.toml](metricool/posts.toml). The preview page (`python campaign/metricool/preview.py`) lists them all in its "To record yourself" box, and its "For anything you record yourself" box is the short checklist version of this guide.

## What you're recording

| What | Posts | Gear |
|---|---|---|
| Two videos to camera | The story (R−5 Mon), Thank you (R+1 Fri) | iPhone and the wireless mic |
| Stay Deranged's ending, played live | Big ending (R−2 Fri) | iPhone, plus studio mic → iD44 → DAW |
| Your 2022 Instagram video of Stay Deranged | Finally finishing these (R−1 Wed) | Nothing to film: just get the file |

Film them all in one evening, in the studio.

## When: at night

- With this setup the window is behind you. In daylight you'd be a dark silhouette against it, and the light would change as the evening went on, so your takes wouldn't match.
- At night the room is dark, so every light in the shot is one you put there. Close the blind anyway.

## Where you sit

```
              window (blind down)
     +---------------------------------+
     | DRUMS              CORNER DESK  |
     |  LED glow          TV, guitars  |   <- what's behind you,
     |                    LED glow     |      8–10 ft back
     |                                 |
     | COUCH         YOU       STUDIO  |
     |              (chair)    DESK    |
     |         fill        key         |
     |              PHONE              |
     |                                 |
     | door                       door |
     +---------------------------------+
```

- Sit on a chair in the middle of the room, facing the doors. The camera looks back past you at the drums, the guitars and the corner desk. That's the most "musician" part of the room, and having it 8–10 feet behind you gives the shot depth.
- Not the couch: it's against a wall, so the background would be flat.

## Lights

- **Overhead fluorescents off.** Light from straight above shadows your eyes and looks like an office. Fluorescents can also flicker on camera and buzz into the mic.
- **Main light:** one ring light about 45° to one side of the phone, a little above eye level, 2–3 feet from your face, angled slightly down.
- **Fill light:** the other ring light on the opposite side, at about a third of the brightness. It softens the shadows without flattening your face.
- **Both on the same neutral white.** No colored light on your face, because it makes skin look strange.
- **If you wear glasses,** raise both lights and move them further to the side to keep reflections off the lenses.

## Background

- **LED strips** hidden behind the drums and the corner desk, in the Faster Than Slow sunrise colors: purple and orange. The story video ends on that sunrise, so the two flow together.
- **Dimmer than your face, and one steady color.** Anything moving or cycling pulls attention from your face and makes the phone's brightness jump around. Leave the light ball off.
- **The TV:** off, or showing a still from one of the music videos with the brightness turned way down.
- **Check the frame before you film:** no photos of your daughter, and nothing with her name on it.

## Camera: the iPhone

- **Settings > Camera > Record Video:** 4K at 24 fps, which matches the music videos. Turn **HDR Video off**, because HDR footage tends to look washed out next to the music videos and once it's posted.
- **Setup:** the back camera, held vertically, at 1x zoom, on a tripod at eye level, about 3 feet from you.
- **Lock it:** hold your finger on your face on screen until it says AE/AF LOCK, so the focus and brightness don't drift.
- **Framing:** your eyes about a third of the way down the frame. Keep the bottom fifth free of anything important, because that's where the apps put captions and buttons.
- **Look at the lens,** not the screen.
- **Why not the DSLR or webcam:** the DSLR would blur the background more nicely, but it's awkward to mount vertically and fussier to run. The webcam is the weakest of the three.

## Sound

**Talking videos: the wireless mic,** recording straight into the phone. It sits much closer to your mouth than a studio mic could while staying out of the shot, so the speech is clearer with less room echo, and there's nothing to line up afterwards.
- Clip it to your shirt a hand's width below your chin, away from collars and jackets that rub. Don't touch it while you talk.
- Turn its noise cancelling off if there's a switch. The basement is quiet enough, and noise reduction makes voices sound processed.
- You only need one transmitter. Charge the transmitters and the receiver the day before.
- **Optional safety net:** run the studio mic into your DAW at the same time and clap at the start. If the wireless sound crackles or drops out, Claude uses the DAW recording instead.

**Acoustic take: studio mic → iD44 → DAW,** with the Ableton or Logic project set to 48 kHz, the standard for video. Mic your voice and instrument the way you normally would. Clap once at the start of the take so Claude can line the sound up with the video.

**Every time:** fluorescents off, speakers off, phone on airplane mode.

## Each recording

### The two videos to camera

- Read the talking points, then put them away and say it in your own words. Reading sounds stiff. Do two or three takes and keep the most natural one.
- Start talking straight away, with no "hi" or "so". The first second decides whether people keep watching.
- Keep to the story as the plan sets it out: "my daughter", six weeks early, the songs waited. Her name, your wife's name and any hospital details stay out.
- Say where the songs are, but don't ask for favors (see "No asking for favors" in the plan).
- **The story:** 30–45 seconds.
- **The thank-you:** 10–20 seconds. It's filmed weeks before the release, so leave out anything that depends on how release week goes, like numbers.

### Stay Deranged, played live

Done 2026-11-22: the "Oooo, what a state I'm in" ending, several takes, with the sound recorded in Logic. The post plays the end of one take, then hard-cuts into the finished song's big ending.
- Same spot and lights. Move the phone back so you're in frame from the waist up, with both hands and the instrument showing.
- Record the sound in your DAW, and say "take N" and clap before each take, so Claude can line the sound up with the video.

### The 2022 Instagram video

Done 2026-11-22: you found the original. The post cuts its first chorus against the same chorus in the finished song.
- **Look for the original first:** your camera roll from 2022, iCloud or Google Photos, or an old phone's backup. It will look and sound better than Instagram's compressed copy.
- **Otherwise, get it from Instagram:** check the ⋯ menu on the post for a download option. If there isn't one, use Accounts Center → Your information and permissions → Download (or Export) your information. Pick the Instagram account and just your posts, at high quality. Instagram emails a link when the file is ready, which can take a while.
- **Not a third-party "Instagram downloader" site.** They're unofficial, and the campaign sticks to official tools.

## The test take

Before the real takes, film 10 seconds of yourself talking with the wireless mic and save it as `campaign/videos/SelfRecorded/test.mov`. Claude checks the light, the framing and the sound, including that the phone really is recording from the wireless mic. Listen back on headphones yourself too.

## Files

- Save everything in `campaign/videos/SelfRecorded/`. It's inside `campaign/videos/`, which git ignores, so none of it reaches the public repo.
- Name the files however you like, and tell Claude what each one is. Claude adds them to `[videos]` in `posts.toml` and points each post at the right moments.
- The preview's "To record yourself" box ticks a post off once its footage is wired in and the file is there.
- Claude then cuts them in and times the captions to what you say.
