"""Put the website scroll into R+1 Fri's edited timeline, between the thank-you and the ending.

    python campaign/resolve/website_tail.py [--dry-run]

Resolve has to be running with the "Hootin EP clips" project open. Only "R+1 Fri - Thank you" is touched,
and it's copied to "Campaign timelines/Backups" as "(before website)" first.

R+1 Fri's clip table in posts.toml has the website as its second part ("Website, scrolled", made by
website_media.py) with its text. The artist had already edited the timeline, so instead of a rebuild this
adds just that part, at the end of the footage on V1:
  the ending (the end card's three tracks and the two cover tracks) moves, untouched, to the new last 2 seconds;
  the website's text goes on the "headline" and "line" tracks, in style F;
  any music on A2 or above that runs into the last 2 seconds is lengthened to carry on under the website, so its
  volume, EQ and fade-out stay as they were. A1, the talking, is left as it is;
  the footage's picture fade-out is taken off, so it cuts to the website.
Locked tracks it works on are unlocked meanwhile and locked again after. Then it checks that nothing else
moved, and puts back the timeline that was open before.

Everything is checked before anything changes, and a problem stops it with "Nothing was changed". A timeline
that already has the website the way this script leaves it is skipped. One with the website but not that way
(a run that stopped part way), or one that no longer matches its "(before website)" backup, stops with how to
restore it. After a build_timelines.py --rebuild "R+1 Fri", the website is already part of the build, so this
isn't needed.
"""

import argparse
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from build_timelines import (FPS, POSTS, PROJECT, STYLES, VIDEOS, connect, find_clip, find_timeline, media, seconds,
                             style_title, week_label)
from cover_media import BACKGROUND_CLIP, COVER_CLIP
from end_cards import (BACKUPS, COVER_TRACKS, TOP, TRACK_NAMES, WINDOW, backup, find_post_timelines, insert_title,
                       pick_posts, refocus, snapshot)

LABEL = "R+1 Fri"
WEBSITE_VIDEO = "Website, scrolled"  # its name in posts.toml [videos]
NOTE = "before website"
ENDING = TRACK_NAMES + COVER_TRACKS  # the tracks whose last 2 seconds move to the new end
TITLE = "Text+"  # what Resolve calls a Text+ title on the timeline
UNCHANGED = "Nothing was changed."
RESTORE = (f'To restore it from its backup in Resolve: delete the timeline, rename its "({NOTE})" backup in '
           f"{TOP}/{BACKUPS} to the timeline's name, move that back to its week folder, and run this again.")


@dataclass(frozen=True)
class Line:
    """A text entry over the website: its style, words and size, and its frames from the part's start."""
    style: str
    words: str
    scale: float
    first: int
    last: int


def website_part(post: dict, video: str = WEBSITE_VIDEO) -> tuple[int, list[Line]]:
    """The website part's length in frames, and the text entries that start within it."""
    start = 0.0
    for part in post.get("clip", {}).get("parts", []):
        length = seconds(part["end"]) - seconds(part["start"])
        if part["video"] == video:
            lines = [Line(e["style"], e["words"], e.get("scale", 1.0), round((seconds(e["from"]) - start) * FPS),
                          round((seconds(e["to"]) - start) * FPS))
                     for e in post["clip"].get("text", []) if start <= seconds(e["from"]) < start + length]
            return round(length * FPS), lines
        start += length
    sys.exit(f"{LABEL} has no {video!r} part in posts.toml. {UNCHANGED}")


def expected_after(before: list, moving: set[int], first: int, length: int) -> list:
    """The snapshot rows, sorted, with every video row on a moving track that starts at or after first moved
    length frames later."""
    return sorted((kind, track, start + length, end + length, name)
                  if kind == "video" and track in moving and start >= first else (kind, track, start, end, name)
                  for kind, track, start, end, name in before)


def planned(before: list, moving: set[int], last: int, length: int, lines: list[Line], tracks: dict,
            beds: list[tuple], clip_name: str) -> list:
    """The snapshot a run leaves, sorted: before with the ending moved, each music bed (track, start, end, name)
    lengthened, and the website and its titles added after the footage, which ends at last."""
    longer = {("audio", n, start, end, name): ("audio", n, start, end + length, name) for n, start, end, name in beds}
    rows = [longer.get(row, row) for row in expected_after(before, moving, last - WINDOW, length)]
    rows.append(("video", 1, last, last + length, clip_name))
    rows += [("video", tracks[line.style], last + line.first, last + line.last, TITLE) for line in lines]
    return sorted(rows)


def music_beds(timeline, last: int) -> list:
    """The items on A2 and up that run into the last 2 seconds: music laid under the clip, not its own sound."""
    return [item for n in range(2, timeline.GetTrackCount("audio") + 1)
            for item in timeline.GetItemListInTrack("audio", n) or [] if last - WINDOW < item.GetEnd() <= last]


def bed_rows(beds: list) -> list[tuple]:
    return [(bed.GetTrackTypeAndIndex()[1], bed.GetStart(), bed.GetEnd(), bed.GetName()) for bed in beds]


def video_tracks(timeline) -> dict[str, int]:
    return {timeline.GetTrackName("video", n): n for n in range(1, timeline.GetTrackCount("video") + 1)}


def ends_on_cover(timeline, first: int, last: int) -> bool:
    """True if both cover clips sit on their tracks over exactly [first, last)."""
    tracks = video_tracks(timeline)
    return all(track in tracks and any(i.GetName() == clip and (i.GetStart(), i.GetEnd()) == (first, last)
                                       for i in timeline.GetItemListInTrack("video", tracks[track]) or [])
               for track, clip in zip(COVER_TRACKS, (BACKGROUND_CLIP, COVER_CLIP)))


def has_website(timeline, clip_name: str) -> bool:
    return any(item.GetName() == clip_name for n in range(1, timeline.GetTrackCount("video") + 1)
               for item in timeline.GetItemListInTrack("video", n) or [])


def the_post(data: dict) -> dict:
    for week in data["week"]:
        for post in week["post"]:
            if f"{week_label(week['week'])} {post['day']}" == LABEL:
                return post
    sys.exit(f"posts.toml has no {LABEL} post. {UNCHANGED}")


def what_a_run_leaves(timeline, length: int, lines: list[Line], clip_name: str) -> list:
    """planned() for a timeline as it stood before a run: its backup."""
    last = timeline.GetEndFrame()
    tracks = video_tracks(timeline)
    return planned(snapshot(timeline), {tracks[t] for t in ENDING if t in tracks}, last, length, lines, tracks,
                   bed_rows(music_beds(timeline, last)), clip_name)


def add_website(project, data: dict, styles: dict, dry_run: bool) -> bool:
    """The website between R+1 Fri's footage and its ending. True if the timeline changed."""
    length, lines = website_part(the_post(data))
    path = data["videos"][WEBSITE_VIDEO]
    clip_name = Path(path).name
    (_, name, _, timeline), = find_post_timelines(project, pick_posts(data, [LABEL]))
    old = find_timeline(project, f"{name} ({NOTE})")
    if has_website(timeline, clip_name):
        if not old or sorted(snapshot(timeline)) == what_a_run_leaves(old, length, lines, clip_name):
            print(f"{LABEL}: already has the website, left as it is")
            return False
        sys.exit(f'{LABEL}: {name!r} has the website, but not the way this script leaves it from its "({NOTE})" '
                 f"backup, so it was left as it is. If an earlier run stopped part way through it: {RESTORE} If you've "
                 "edited it since a run that finished, or rebuilt it with build_timelines.py, there's nothing to do.")
    if old and snapshot(old) != snapshot(timeline):
        sys.exit(f'{LABEL}: {name!r} doesn\'t match its "({NOTE})" backup, so it was left as it is. If an earlier '
                 f"run stopped part way through it: {RESTORE} If you changed the timeline since, delete or rename "
                 "that old backup, then run this again.")

    # Everything is checked before anything changes
    last = timeline.GetEndFrame()
    first = last - WINDOW
    if not ends_on_cover(timeline, first, last):
        sys.exit(f"{LABEL}: {name!r} doesn't end on the cover: something runs on to frame {last}, past the cover's "
                 "last 2 seconds, or the cover isn't there. Line its end up with the cover again (or run end_cards.py "
                 f"add and cover on it), then run this again. {UNCHANGED}")
    footage = next((i for i in timeline.GetItemListInTrack("video", 1) or [] if i.GetEnd() == last), None)
    if not footage:
        sys.exit(f"{LABEL}: nothing on V1 runs to the end of {name!r}, so there's no footage to cut from. {UNCHANGED}")
    tracks = video_tracks(timeline)
    missing = [track for track in (*ENDING, *(line.style for line in lines)) if track not in tracks]
    if missing:
        sys.exit(f"{LABEL}: {name!r} has no {', '.join(map(repr, missing))} track. {UNCHANGED}")
    beds = music_beds(timeline, last)
    short = [bed.GetName() for bed in beds if bed.GetRightOffset() < length]
    if short:
        sys.exit(f"{LABEL}: the music in {', '.join(short)} hasn't {length} frames left to carry on with. {UNCHANGED}")
    media_pool = project.GetMediaPool()
    if not find_clip(media_pool.GetRootFolder(), clip_name) and not (VIDEOS / path).is_file():
        sys.exit(f"There's no {VIDEOS / path}. Run python campaign/resolve/website_media.py first. {UNCHANGED}")

    music = ", ".join(f"A{bed.GetTrackTypeAndIndex()[1]}" for bed in beds) or "none"
    print(f"{LABEL}: the website goes on V1 at frame {last} for {length} frames; the ending moves to "
          f"{first + length}-{last + length}; music carrying on: {music}")
    if dry_run:
        return False

    previous = project.GetCurrentTimeline()
    backup(project, timeline, NOTE)
    refocus(project, timeline)  # lock states read right only on the current timeline
    moving = {tracks[track] for track in ENDING}
    touched = [("video", 1), *(("video", n) for n in sorted(moving)),
               *(("audio", bed.GetTrackTypeAndIndex()[1]) for bed in beds)]
    locks = {key: timeline.GetIsTrackLocked(*key) for key in touched}
    kept = f"Its backup is in {TOP}/{BACKUPS}. {RESTORE}"
    try:
        for key in locks:
            timeline.SetTrackLock(*key, False)
        before, music_before = snapshot(timeline), bed_rows(beds)
        clip = media(media_pool, path)

        for n in sorted(moving):
            items = [i for i in timeline.GetItemListInTrack("video", n) or [] if i.GetStart() >= first]
            if items and not timeline.MoveItems(items, {"trackIndex": n, "startFrame": min(i.GetStart() for i in items) + length},
                                                False):
                sys.exit(f"{LABEL}: Resolve wouldn't move the ending on V{n}. {kept}")

        got = media_pool.AppendToTimeline([{"mediaPoolItem": clip, "startFrame": 0, "endFrame": length, "mediaType": 1,
                                            "trackIndex": 1, "recordFrame": last}])
        scroll = got[0] if got else None
        if not scroll or scroll.GetTrackTypeAndIndex()[1] != 1 or (scroll.GetStart(), scroll.GetEnd()) != (last, last + length):
            sys.exit(f"{LABEL}: Resolve didn't put the website on V1 right after the footage. {kept}")
        fades = footage.GetFades() or {}
        footage.SetFades({"FadeIn": fades.get("FadeIn", 0), "FadeOut": 0})

        for bed in beds:
            end = bed.GetEnd()
            # Lengthened, not added to: the same clip keeps its volume, EQ and plugins, and its fade-out stays at its end
            if not bed.SetRightOffset(bed.GetRightOffset() - length, False, False) or bed.GetEnd() != end + length:
                sys.exit(f"{LABEL}: Resolve wouldn't lengthen the music on A{bed.GetTrackTypeAndIndex()[1]} "
                         f"to carry on under the website. {kept}")

        for line in lines:
            refocus(project, timeline)
            title = insert_title(timeline, tracks[line.style], last + line.first, last + line.last)
            if not title:
                sys.exit(f"{LABEL}: Resolve wouldn't insert {line.words!r}. {kept}")
            style_title(title, line.words, styles[line.style], line.scale)

        if (sorted(snapshot(timeline)) != planned(before, moving, last, length, lines, tracks, music_before, clip_name)
                or timeline.GetEndFrame() != last + length or not ends_on_cover(timeline, first + length, last + length)):
            sys.exit(f"{LABEL}: {name!r} didn't come out as expected. {kept}")
    finally:
        for key, locked in locks.items():
            timeline.SetTrackLock(*key, locked)
        if previous:
            project.SetCurrentTimeline(previous)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="say what would change, and change nothing")
    args = parser.parse_args()

    with POSTS.open("rb") as f:
        data = tomllib.load(f)
    with STYLES.open("rb") as f:
        styles = tomllib.load(f)
    resolve = connect()
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project or project.GetName() != PROJECT:
        sys.exit(f"Open the {PROJECT!r} project in Resolve first. This script never touches any other project.")
    resolve.OpenPage("edit")

    changed = add_website(project, data, styles, args.dry_run)
    if args.dry_run:
        print("\nDry run: nothing was changed.")
    elif changed:
        resolve.GetProjectManager().SaveProject()
        print(f"\nDone. The backup is in {TOP}/{BACKUPS}.")


if __name__ == "__main__":
    main()
