"""R+1 Tue's opening card: "Which one's your favourite?" over the four songs in a grid.

    python campaign/resolve/favourite_card.py make             the card, as a clip and a picture to check
    python campaign/resolve/favourite_card.py add [--dry-run]  put it into R+1 Tue's edited timeline

make writes, in campaign/videos/cards/ (git ignores campaign/videos/):
  Favourite_Card.mp4  60 frames (2.5 seconds at 24 fps), 1080x1920, silent: the blurred, darkened cover with a
                      2x2 grid of stills, one from each song's section of the clip (1 second in, or as STILLS
                      says), each labelled with its song's name in text style F's headline
  Favourite_Card.png  the same with the question drawn on it, as Resolve's title will show it, for checking
The question isn't in the clip: it's a Text+ title in Resolve, so it can be edited like the other cards.
Run make again only if the stills, the layout or the cover change. Needs ffmpeg on the PATH, and Georgia and
Bahnschrift (Windows' own fonts).

posts.toml has the card as R+1 Tue's first part ("Favourite card"), with its sound in [sound]: Faster Than
Slow's own music from 1:13.5, the 2.5 seconds just before the first section, so it runs straight into it.

add needs Resolve running with the "Hootin EP clips" project open. Only "R+1 Tue - Your favorite" is touched,
and it's copied to "Campaign timelines/Backups" as "(before card)" first. The artist had already edited the
timeline, so instead of a rebuild this:
  moves every item on every track 60 frames later, untouched;
  puts the card on V1 at the start, with its sound on A1, linked;
  gives the card's sound the first section's volume, EQ and plugins, so the music doesn't step at the join;
  moves any fade-in, sound or picture, from the first section to the card;
  puts the question, the card's text from posts.toml, on its style's track, in style F, at its height.
Locked tracks are unlocked meanwhile and locked again after. Then it checks that nothing else moved, and puts
back the timeline that was open before.

Everything is checked before anything changes, and a problem stops it with "Nothing was changed". The first
section's sound has to be Faster Than Slow from 1:16 (source frame 1824), where the card's sound ends, or the
music would jump. A timeline that already has the card the way this script leaves it is skipped. One with the
card but not that way (a run that stopped part way), or one that no longer matches its "(before card)" backup,
stops with how to restore it. After a build_timelines.py --rebuild "R+1 Tue", the card is already part of the
build, so this isn't needed.
"""

import argparse
import io
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from build_timelines import (FPS, POSTS, PROJECT, STYLES, TITLE_FADE, VIDEOS, ahead_at, connect, find_clip, find_timeline,
                             media, seconds, style_title, week_label)
from cover_media import ART, FONTS, SHADOW_ALPHA, SHADOW_BLUR, SHADOW_DROP, background_frame, load_font, write_clip
from end_cards import BACKUPS, TOP, backup, find_post_timelines, insert_title, pick_posts, refocus, snapshot
from website_tail import video_tracks

LABEL = "R+1 Tue"
CARD_VIDEO = "Favourite card"  # its name in posts.toml [videos]
CARD_FRAMES = 60  # 2.5 seconds at 24 fps
STILL_AT = 1.0  # seconds into each song's section, for its still
STILLS = {"Stay Deranged": 4.0, "Seasons": 5.0}  # songs whose still comes later (picked 2026-12-06): a face, not a fence or a blur
SIZE = (1080, 1920)

# The grid: two columns of 420 px and two rows of 538, 24 px apart, between the question at the top and the
# bottom fifth and right-hand edge, where Instagram and TikTok draw their caption and buttons
TILE, GAP, GRID = (420, 538), 24, (108, 380)
TILES = tuple((GRID[0] + col * (TILE[0] + GAP), GRID[1] + row * (TILE[1] + GAP),
               GRID[0] + col * (TILE[0] + GAP) + TILE[0], GRID[1] + row * (TILE[1] + GAP) + TILE[1])
              for row in (0, 1) for col in (0, 1))
LABEL_PX = 48  # the labels' largest size; a long one shrinks to fit
LABEL_PAD = 16  # px kept clear at each side of a label
LABEL_LIFT = 40  # the label's centre, this far above the tile's bottom
UNCHANGED = "Nothing was changed."
NOTE = "before card"
TITLE = "Text+"  # what Resolve calls a Text+ title on the timeline
RESTORE = (f'To restore it from its backup in Resolve: delete the timeline, rename its "({NOTE})" backup in '
           f"{TOP}/{BACKUPS} to the timeline's name, move that back to its week folder, and run this again.")


@dataclass(frozen=True)
class CardLine:
    """A text entry on the card: its style, words, size and height, its fades and its frames from the card's start."""
    style: str
    words: str
    scale: float
    y: float | None
    fade_in: int
    fade_out: int
    first: int
    last: int


@dataclass(frozen=True)
class Card:
    """The card as posts.toml describes it: its length in frames, its clip, its sound and where in that sound it
    starts, and its text."""
    frames: int
    clip: str
    sound: str
    sound_first: int
    lines: tuple[CardLine, ...]


def the_post(data: dict) -> dict:
    for week in data["week"]:
        for post in week["post"]:
            if f"{week_label(week['week'])} {post['day']}" == LABEL:
                return post
    sys.exit(f"posts.toml has no {LABEL} post. {UNCHANGED}")


def song_stills(post: dict, videos: dict) -> list[tuple[str, Path, float]]:
    """(label, video file, time in it) for each song's section of the clip, the card skipped. The label is the
    song's name, with no number (the artist's call, 2026-12-06)."""
    songs = [part for part in post["clip"]["parts"] if part["video"] != CARD_VIDEO]
    return [(part["video"], VIDEOS / videos[part["video"]], seconds(part["start"]) + STILLS.get(part["video"], STILL_AT))
            for part in songs]


def grab_still(path: Path, at: float) -> Image.Image:
    """The frame at `at` seconds in the video, through ffmpeg."""
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg isn't on the PATH. Install it (choco install ffmpeg) and run this again.")
    done = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{at:.3f}", "-i", str(path), "-frames:v", "1",
                           "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if done.returncode or not done.stdout:
        sys.exit(f"ffmpeg couldn't take a still from {path} at {at:g} s: {done.stderr.decode(errors='replace').strip()}")
    return Image.open(io.BytesIO(done.stdout)).convert("RGB")


def stroke_for(style: dict, px: int) -> int:
    """Text+'s outline, as a Pillow stroke width at px: the same as the warm-up image's."""
    return max(2, round(px * style["outline"] / 2))


def label_font(text: str, style: dict, width: int, fonts: Path = FONTS) -> ImageFont.FreeTypeFont:
    """The style's font at the largest size up to LABEL_PX at which text, outline included, fits in width."""
    for px in range(LABEL_PX, 11, -1):
        font = load_font({**style, "px": px}, fonts)
        left, _, right, _ = font.getbbox(text, stroke_width=stroke_for(style, px))
        if right - left <= width:
            return font
    return font


def labels_font(labels: list[str], style: dict, width: int, fonts: Path = FONTS) -> ImageFont.FreeTypeFont:
    """One font for every label: the size at which the longest fits, so they all match."""
    return min((label_font(label, style, width, fonts) for label in labels), key=lambda font: font.size)


def draw_words(layers, xy: tuple[int, int], text: str, font, style: dict) -> None:
    """Text centred on xy, in the style's colour with its black outline, and its soft shadow on the shadow layer."""
    shadow, words = layers
    stroke = stroke_for(style, font.size)
    spacing = round(font.size * 0.15)
    x, y = xy
    ImageDraw.Draw(shadow).multiline_text((x, y + SHADOW_DROP), text, font=font, anchor="mm", align="center",
                                          spacing=spacing, fill=(0, 0, 0, SHADOW_ALPHA), stroke_width=stroke,
                                          stroke_fill=(0, 0, 0, SHADOW_ALPHA))
    ImageDraw.Draw(words).multiline_text(xy, text, font=font, anchor="mm", align="center", spacing=spacing,
                                         fill=style["color"], stroke_width=stroke, stroke_fill="black")


def card_frame(art: Image.Image, stills: list[tuple[str, Image.Image]], styles: dict, question: dict | None = None,
               fonts: Path = FONTS) -> Image.Image:
    """The card: the four stills in TILES over the blurred, darkened cover, each labelled in the headline style.
    question, a posts.toml text entry, is drawn too when given, at its height and scale: for the picture to check."""
    frame = background_frame(art, SIZE).convert("RGBA")
    shadow, words = (Image.new("RGBA", SIZE, (0, 0, 0, 0)) for _ in range(2))
    headline = styles["headline"]
    font = labels_font([label for label, _ in stills], headline, TILE[0] - 2 * LABEL_PAD, fonts)
    for (label, still), box in zip(stills, TILES):
        left, top, right, bottom = box
        frame.paste(ImageOps.fit(still.convert("RGB"), (right - left, bottom - top), Image.LANCZOS), (left, top))
        draw_words((shadow, words), ((left + right) // 2, bottom - LABEL_LIFT), label, font, headline)
    if question:
        style = styles[question["style"]]
        font = load_font({**style, "px": round(style["px"] * question.get("scale", 1))}, fonts)
        draw_words((shadow, words), (SIZE[0] // 2, round((1 - question.get("y", style["y"])) * SIZE[1])),
                   question["words"], font, style)
    frame = Image.alpha_composite(frame, shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR)))
    return Image.alpha_composite(frame, words).convert("RGB")


def card_text(post: dict) -> list[dict]:
    """The text entries that start on the card."""
    return [entry for entry in post["clip"]["text"] if seconds(entry["from"]) < CARD_FRAMES / FPS]


def make(data: dict, styles: dict, out: Path = VIDEOS / "cards") -> tuple[Path, Path]:
    """The card's clip (no question) and its picture to check (with the question). Returns both paths."""
    post = the_post(data)
    stills = [(label, grab_still(path, at)) for label, path, at in song_stills(post, data["videos"])]
    art = Image.open(ART)
    out.mkdir(parents=True, exist_ok=True)
    clip = out / Path(data["videos"][CARD_VIDEO]).name
    png = clip.with_suffix(".png")
    write_clip(card_frame(art, stills, styles), clip, frames=CARD_FRAMES)
    question = next(iter(card_text(post)), None)
    card_frame(art, stills, styles, question).save(png)
    return clip, png


def card_part(data: dict) -> Card:
    """The card from posts.toml: R+1 Tue's first part, its [sound], and the text that starts on it."""
    post = the_post(data)
    parts = post.get("clip", {}).get("parts", [])
    if not parts or parts[0]["video"] != CARD_VIDEO:
        sys.exit(f"{LABEL}'s first part in posts.toml isn't {CARD_VIDEO!r}. {UNCHANGED}")
    sound = data.get("sound", {}).get(CARD_VIDEO)
    if not sound:
        sys.exit(f"posts.toml has no [sound.{CARD_VIDEO!r}] for the card's music. {UNCHANGED}")
    frames = round((seconds(parts[0]["end"]) - seconds(parts[0]["start"])) * FPS)
    lines = tuple(CardLine(e["style"], e["words"], e.get("scale", 1.0), e.get("y"),
                           round(e.get("fade_in", TITLE_FADE / FPS) * FPS), round(e.get("fade_out", TITLE_FADE / FPS) * FPS),
                           round(seconds(e["from"]) * FPS), round(seconds(e["to"]) * FPS)) for e in card_text(post))
    return Card(frames, data["videos"][CARD_VIDEO], sound["file"], round(ahead_at(sound["ahead"], 0.0) * FPS), lines)


def planned(before: list, start: int, card: Card, tracks: dict[str, int]) -> list:
    """The snapshot a run leaves, sorted: everything in before card.frames later, and the card's picture, sound
    and text at the start."""
    rows = [(kind, track, first + card.frames, last + card.frames, name) for kind, track, first, last, name in before]
    rows += [("video", 1, start, start + card.frames, Path(card.clip).name),
             ("audio", 1, start, start + card.frames, Path(card.sound).name)]
    rows += [("video", tracks[line.style], start + line.first, start + line.last, TITLE) for line in card.lines]
    return sorted(rows)


def has_card(timeline, clip_name: str) -> bool:
    return any(item.GetName() == clip_name for item in timeline.GetItemListInTrack("video", 1) or [])


def at_start(timeline, kind: str, start: int):
    return next((i for i in timeline.GetItemListInTrack(kind, 1) or [] if i.GetStart() == start), None)


def add_card(project, data: dict, styles: dict, dry_run: bool) -> bool:
    """The card at the start of R+1 Tue's edited timeline, everything else 60 frames later. True if it changed."""
    card = card_part(data)
    clip_name, sound_name = Path(card.clip).name, Path(card.sound).name
    (_, name, _, timeline), = find_post_timelines(project, pick_posts(data, [LABEL]))
    old = find_timeline(project, f"{name} ({NOTE})")
    start = timeline.GetStartFrame()
    if has_card(timeline, clip_name):
        if not old or sorted(snapshot(timeline)) == planned(snapshot(old), old.GetStartFrame(), card, video_tracks(old)):
            print(f"{LABEL}: already has the card, left as it is")
            return False
        sys.exit(f'{LABEL}: {name!r} has the card, but not the way this script leaves it from its "({NOTE})" backup, '
                 f"so it was left as it is. If an earlier run stopped part way through it: {RESTORE} If you've edited "
                 "it since a run that finished, or rebuilt it with build_timelines.py, there's nothing to do.")
    if old and snapshot(old) != snapshot(timeline):
        sys.exit(f'{LABEL}: {name!r} doesn\'t match its "({NOTE})" backup, so it was left as it is. If an earlier run '
                 f"stopped part way through it: {RESTORE} If you changed the timeline since, delete or rename that old "
                 "backup, then run this again.")

    # Everything is checked before anything changes
    footage, sound = at_start(timeline, "video", start), at_start(timeline, "audio", start)
    if not footage or not sound:
        sys.exit(f"{LABEL}: nothing starts at the beginning of {name!r} on V1 and A1. {UNCHANGED}")
    joins_at = card.sound_first + card.frames
    if sound.GetName() != sound_name or sound.GetLeftOffset() != joins_at:
        sys.exit(f"{LABEL}: the first section's sound is {sound.GetName()} from source frame {sound.GetLeftOffset()}, "
                 f"not {sound_name} from {joins_at}, where the card's sound ends, so the music would jump at "
                 f"{card.frames / FPS:g} seconds. Put the first section back to Faster Than Slow from 1:16, or change "
                 f"the card's [sound] in posts.toml. {UNCHANGED}")
    tracks = video_tracks(timeline)
    missing = sorted({line.style for line in card.lines} - set(tracks))
    if missing:
        sys.exit(f"{LABEL}: {name!r} has no {', '.join(map(repr, missing))} track. {UNCHANGED}")
    media_pool = project.GetMediaPool()
    root = media_pool.GetRootFolder()
    if not find_clip(root, clip_name) and not (VIDEOS / card.clip).is_file():
        sys.exit(f"There's no {VIDEOS / card.clip}. Run python campaign/resolve/favourite_card.py make first. {UNCHANGED}")
    if not find_clip(root, sound_name) and not (VIDEOS / card.sound).is_file():
        sys.exit(f"There's no {VIDEOS / card.sound} for the card's music. {UNCHANGED}")

    end = timeline.GetEndFrame()
    print(f"{LABEL}: the card goes on V1 and A1 at the start for {card.frames} frames, with {sound_name} from source "
          f"frame {card.sound_first}; everything else moves {card.frames} frames later, to end at "
          f"{end - start + card.frames}; text: " + ", ".join(repr(line.words) for line in card.lines))
    if dry_run:
        return False

    previous = project.GetCurrentTimeline()
    backup(project, timeline, NOTE)
    refocus(project, timeline)  # lock states read right only on the current timeline
    keys = [(kind, n) for kind in ("video", "audio") for n in range(1, timeline.GetTrackCount(kind) + 1)]
    locks = {key: timeline.GetIsTrackLocked(*key) for key in keys}
    kept = f"Its backup is in {TOP}/{BACKUPS}. {RESTORE}"
    try:
        for key in locks:
            timeline.SetTrackLock(*key, False)
        before = snapshot(timeline)
        fades, picture_fades = sound.GetFades() or {}, footage.GetFades() or {}
        picture_clip, sound_clip = media(media_pool, card.clip), media(media_pool, card.sound)

        for kind, n in reversed(keys):
            items = timeline.GetItemListInTrack(kind, n) or []
            if items and not timeline.MoveItems(items, {"trackIndex": n, "startFrame": min(i.GetStart() for i in items)
                                                        + card.frames}, False):
                sys.exit(f"{LABEL}: Resolve wouldn't move {kind} track {n} {card.frames} frames later. {kept}")

        placed = []
        for clip, first, kind, code in ((picture_clip, 0, "video", 1), (sound_clip, card.sound_first, "audio", 2)):
            got = media_pool.AppendToTimeline([{"mediaPoolItem": clip, "startFrame": first, "endFrame": first + card.frames,
                                                "mediaType": code, "trackIndex": 1, "recordFrame": start}])
            item = got[0] if got else None
            if (not item or item.GetTrackTypeAndIndex() != [kind, 1]
                    or (item.GetStart(), item.GetEnd()) != (start, start + card.frames)):
                sys.exit(f"{LABEL}: Resolve didn't put the card's {kind} on track 1 at the start. {kept}")
            placed.append(item)
        timeline.SetClipsLinked(placed, True)
        # The card's sound is the same music, so it takes the first section's volume, EQ and plugins: no step at the join
        if not sound.CopyAttributes([placed[1]], {"allAudioAttributes": True}):
            sys.exit(f"{LABEL}: Resolve wouldn't give the card's sound the first section's volume, EQ and plugins. {kept}")
        # Fade-ins move to the card, the clip's new start: none is left to dip at the join
        placed[1].SetFades({"FadeIn": fades.get("FadeIn", 0), "FadeOut": 0})
        sound.SetFades({"FadeIn": 0, "FadeOut": fades.get("FadeOut", 0)})
        placed[0].SetFades({"FadeIn": picture_fades.get("FadeIn", 0), "FadeOut": 0})
        footage.SetFades({"FadeIn": 0, "FadeOut": picture_fades.get("FadeOut", 0)})

        for line in card.lines:
            refocus(project, timeline)
            title = insert_title(timeline, tracks[line.style], start + line.first, start + line.last)
            if not title:
                sys.exit(f"{LABEL}: Resolve wouldn't insert {line.words!r}. {kept}")
            style_title(title, line.words, styles[line.style], line.scale, line.y, line.fade_in, line.fade_out)

        if sorted(snapshot(timeline)) != planned(before, start, card, tracks) or timeline.GetEndFrame() != end + card.frames:
            sys.exit(f"{LABEL}: {name!r} didn't come out as expected. {kept}")
    finally:
        for key, locked in locks.items():
            timeline.SetTrackLock(*key, locked)
        if previous:
            project.SetCurrentTimeline(previous)
    return True


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("make", help="make the card's clip, and a picture of it with the question, to check")
    add = commands.add_parser("add", help="put the card into R+1 Tue's edited timeline in Resolve")
    add.add_argument("--dry-run", action="store_true", help="say what would change, and change nothing")
    args = parser.parse_args(argv)
    with POSTS.open("rb") as f:
        data = tomllib.load(f)
    with STYLES.open("rb") as f:
        styles = tomllib.load(f)
    if args.command == "make":
        for path in make(data, styles):
            print(path)
        return

    resolve = connect()
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project or project.GetName() != PROJECT:
        sys.exit(f"Open the {PROJECT!r} project in Resolve first. This script never touches any other project.")
    resolve.OpenPage("edit")
    changed = add_card(project, data, styles, args.dry_run)
    if args.dry_run:
        print("\nDry run: nothing was changed.")
    elif changed:
        resolve.GetProjectManager().SaveProject()
        print(f"\nDone. The backup is in {TOP}/{BACKUPS}.")


if __name__ == "__main__":
    main()
