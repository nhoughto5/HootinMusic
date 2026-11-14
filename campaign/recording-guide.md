# Hootin EP: Recording Guide

How to set up and record the eight posts you record yourself. Written 2026-11-14.

What to say in each one lives in [metricool/posts.toml](metricool/posts.toml). The preview page (`python campaign/metricool/preview.py`) lists them all in its "To record yourself" box, and its "For anything you record yourself" box is the short checklist version of this guide.

## What you're recording

| What | Posts | Gear |
|---|---|---|
| Two videos to camera | The story (R−5 Mon), Thank you (R+1 Fri) | iPhone and the wireless mic |
| Stay Deranged's opening, played live | About the song (R−2 Wed) | iPhone, plus studio mic → iD44 → DAW |
| Four voice-overs | Pre-save (R−5 Fri), Little hands over sound (R−4 Wed), Lena (R−3 Wed), Old Jack (R−3 Fri) | Studio mic → iD44 → DAW |
| An early demo, screen-recorded | Finally finishing these (R−1 Wed) | The laptop |

Do them all in one evening, in the studio.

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

**Acoustic take and voice-overs: studio mic → iD44 → DAW,** with the Ableton or Logic project set to 48 kHz, the standard for video.
- **Acoustic:** mic your voice and instrument the way you normally would. Clap once at the start of the take so Claude can line the sound up with the video.
- **Voice-overs:** at the studio desk, with no camera.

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

- Same spot and lights. Move the phone back so you're in frame from the waist up, with both hands and the instrument showing.
- Play and sing "Please don't tell me it's ok / Or there's nothing wrong with being that way", 20–30 seconds.
- Record the sound in your DAW, with a clap at the start.

### The voice-overs

- Four short lines, on the preview page. Stay close to the written wording: each is timed to fit in the few seconds before a lyric.
- Leave a second of silence before and after each one.
- Your own voice only, never text-to-speech.

### The demo

- 5–10 seconds of an early demo or rough mix, ideally of the Seasons bridge.
- Screen-record the laptop while the old session plays, with the DAW full screen and zoomed in so the waveforms are big. Claude fits it into the vertical frame.
- Make sure nothing personal shows: file names, other windows, notifications.
- If there's no demo, skip it. The post falls back to the finished Seasons bridge.

## The test take

Before the real takes, film 10 seconds of yourself talking with the wireless mic and save it as `campaign/videos/Recorded/test.mov`. Claude checks the light, the framing and the sound, including that the phone really is recording from the wireless mic. Listen back on headphones yourself too.

## Files

- Save everything in `campaign/videos/Recorded/`. It's inside `campaign/videos/`, which git ignores, so none of it reaches the public repo.
- Name each file after its post: `R-5 Mon.mov`, `R-4 Wed voice.wav`, `R-2 Wed.mov` with its DAW sound as `R-2 Wed audio.wav`.
- The preview's "To record yourself" box ticks each post off as its file appears.
- Claude then cuts them in and times the captions to what you say.
