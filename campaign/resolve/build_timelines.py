"""Build the campaign's clips as timelines in DaVinci Resolve, from posts.toml.

    python campaign/resolve/build_timelines.py                     every timeline that doesn't exist yet
    python campaign/resolve/build_timelines.py --rebuild "R-4 Wed"  delete that post's timeline and build it again
    python campaign/resolve/build_timelines.py --rebuild all        delete and rebuild every post's timeline

Resolve has to be running with the "Hootin EP clips" project open, and nothing else is
touched. Timelines that already exist are left alone, so edits made in them are safe unless
the post is named with --rebuild.

Each post's timeline goes in "Campaign timelines/<n> <week>", named like "R-4 Wed - Little hands over sound":
  V1  the parts, in order, with their sound. A [sound] file in posts.toml replaces a video's own.
  V2  captions, V3 card headlines, V4 card lines: Text+ titles styled from text-styles.toml
  a blue marker at the start, holding the post's steps
Self-recorded sound comes already levelled, from level_sound.py through [sound]. Every clip gets
a short audio fade in and a picture and audio fade out, unless its clip table says fade = false.

"Campaign timelines/Reference/Stay Deranged session (all takes)" holds the whole studio session
with its Logic sound and a marker at each take, for choosing a take.
"""

import argparse
import os
import sys
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
POSTS = CAMPAIGN / "metricool" / "posts.toml"
STYLES = HERE / "text-styles.toml"
VIDEOS = CAMPAIGN / "videos"

PROJECT = "Hootin EP clips"
FPS = 24
TOP, REFERENCE = "Campaign timelines", "Reference"
SESSION, SESSION_TIMELINE = "Stay Deranged, studio", "Stay Deranged session (all takes)"
TRACKS = {"caption": 2, "headline": 3, "line": 4}
AUDIO_FADE_IN, FADE_OUT, TITLE_FADE = 6, 12, 3  # frames

API = r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting"
LIB = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll"


def connect():
    os.environ["RESOLVE_SCRIPT_API"], os.environ["RESOLVE_SCRIPT_LIB"] = API, LIB
    sys.path.append(API + r"\Modules")
    import DaVinciResolveScript as dvr

    for _ in range(20):
        resolve = dvr.scriptapp("Resolve")
        if resolve and resolve.GetProjectManager():
            return resolve
        time.sleep(3)
    sys.exit("Resolve didn't answer. Is it running, with external scripting set to Local?")


def seconds(stamp):
    minutes, secs = str(stamp).split(":")
    return int(minutes) * 60 + float(secs)


def week_label(week):
    return "R" if week == 0 else f"R{week:+d}"


def is_photo(post):
    """A photo post (type = "image" in posts.toml) has no clip, so no timeline in Resolve."""
    return post.get("type") == "image"


def clip_weeks(data):
    """(folder number, week, its posts with clips) for each week that has any, numbered from 1. A week of only
    photo posts gets no folder, so the week folders keep their numbers ("1 R-5 The story", ...)."""
    weeks = [(week, [post for post in week["post"] if not is_photo(post)]) for week in data["week"]]
    return [(n, week, posts) for n, (week, posts) in enumerate(((w, p) for w, p in weeks if p), 1)]


def timecode(frame):
    return f"{frame // (3600 * FPS):02d}:{frame // (60 * FPS) % 60:02d}:{frame // FPS % 60:02d}:{frame % FPS:02d}"


def rgb(color):
    return [int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def ahead_at(points, t):
    """How far ahead of the video a [sound] file runs at video time t, interpolated between the measured points."""
    points = sorted(points)
    if t <= points[0][0]:
        return points[0][1]
    for (t0, a0), (t1, a1) in zip(points, points[1:]):
        if t <= t1:
            return a0 + (a1 - a0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def subfolder(media_pool, parent, name):
    found = next((f for f in parent.GetSubFolderList() if f.GetName() == name), None)
    return found or media_pool.AddSubFolder(parent, name)


def find_clip(folder, name):
    for clip in folder.GetClipList():
        if clip.GetName() == name:
            return clip
    for sub in folder.GetSubFolderList():
        found = find_clip(sub, name)
        if found:
            return found
    return None


def find_timeline(project, name):
    for i in range(1, project.GetTimelineCount() + 1):
        timeline = project.GetTimelineByIndex(i)
        if timeline and timeline.GetName() == name:
            return timeline
    return None


def media(media_pool, path):
    """The media pool clip for a file under campaign/videos/, imported into bins matching its folders if needed."""
    root = media_pool.GetRootFolder()
    clip = find_clip(root, Path(path).name)
    if not clip:
        folder = root
        for name in Path(path).parent.parts:
            folder = subfolder(media_pool, folder, name)
        media_pool.SetCurrentFolder(folder)
        imported = media_pool.ImportMedia([str(VIDEOS / path)])
        if not imported:
            sys.exit(f"Resolve couldn't import {path}.")
        clip = imported[0]
    return clip


def add_title(timeline, start, entry, styles):
    """A Text+ title for one `text` entry, on its style's track."""
    first = start + round(seconds(entry["from"]) * FPS)
    last = start + round(seconds(entry["to"]) * FPS)
    if last <= first:
        return f"{entry['words']!r} is too short to show"
    # The insert lands on the empty V1 (the text tracks are locked), takes the length of the marked range,
    # and then moves up: so no insert can cut into anything already placed.
    timeline.SetMarkInOut(first, last - 1)
    timeline.SetCurrentTimecode(timecode(first))
    for track in TRACKS.values():
        timeline.SetTrackLock("video", track, True)
    title = timeline.InsertFusionTitleIntoTimeline("Text+")
    for track in TRACKS.values():
        timeline.SetTrackLock("video", track, False)
    timeline.ClearMarkInOut()
    if not title:
        return f"Resolve wouldn't insert {entry['words']!r}"
    if not title.SetPosition({"trackIndex": TRACKS[entry["style"]], "startFrame": first}):
        return f"{entry['words']!r} overlaps another {entry['style']}"
    style_title(title, entry["words"], styles[entry["style"]], entry.get("scale", 1), entry.get("y"),
                round(entry.get("fade_in", TITLE_FADE / FPS) * FPS), round(entry.get("fade_out", TITLE_FADE / FPS) * FPS))
    return None


def style_title(title, words, style, scale=1.0, y=None, fade_in=TITLE_FADE, fade_out=TITLE_FADE):
    """Style F on a Text+ title: its words, font, size and color, at height y (the style's own if None), and its fades."""
    tool = title.GetFusionCompByIndex(1).FindTool("Template")
    tool.SetInput("StyledText", words)
    tool.SetInput("Font", style["font"])
    tool.SetInput("Style", style["style"])
    tool.SetInput("Size", style["size"] * scale)
    tool.SetInput("Center", {1: 0.5, 2: style["y"] if y is None else y, 3: 0.0})
    for key, value in zip(("Red1", "Green1", "Blue1"), rgb(style["color"])):
        tool.SetInput(key, value)
    tool.SetInput("Enabled2", 1.0)  # element 2: the black outline
    tool.SetInput("Thickness2", style["outline"])
    tool.SetInput("Enabled3", 1.0)  # element 3: a soft black shadow
    for key in ("Red2", "Green2", "Blue2", "Red3", "Green3", "Blue3"):
        tool.SetInput(key, 0.0)
    tool.SetInput("Alpha3", 0.8)
    tool.SetInput("Offset3", {1: 0.0, 2: -0.004, 3: 0.0})
    tool.SetInput("SoftnessX3", 6.0)
    tool.SetInput("SoftnessY3", 6.0)
    title.SetFades({"FadeIn": fade_in, "FadeOut": fade_out})


def add_parts(media_pool, timeline, start, parts, data):
    """The parts on V1 in order, each with its sound. Returns [(part, [timeline items])]."""
    placed, elapsed = [], 0.0
    for part in parts:
        a, b = seconds(part["start"]), seconds(part["end"])
        record_first, record_last = round(elapsed * FPS), round((elapsed + b - a) * FPS)
        clip = media(media_pool, data["videos"][part["video"]])
        rate = float(clip.GetClipProperty("FPS"))
        source_first = round(a * rate)
        # Halves round up: a 25 fps source can land on half a frame, and rounding that down loses a timeline frame
        info = {"mediaPoolItem": clip, "startFrame": source_first, "trackIndex": 1, "recordFrame": start + record_first,
                "endFrame": source_first + int((record_last - record_first) * rate / FPS + 0.5)}
        sound = data.get("sound", {}).get(part["video"])
        if sound:
            video = media_pool.AppendToTimeline([{**info, "mediaType": 1}])
            sound_first = round((a + ahead_at(sound["ahead"], a)) * FPS)
            audio = media_pool.AppendToTimeline([{
                "mediaPoolItem": media(media_pool, sound["file"]), "startFrame": sound_first,
                "endFrame": sound_first + record_last - record_first, "mediaType": 2, "trackIndex": 1,
                "recordFrame": start + record_first}])
            timeline.SetClipsLinked(video + audio, True)
            items = video + audio
        else:
            items = media_pool.AppendToTimeline([info])
            # Resolve hands back only the video; its sound comes as the items linked to it
            items += [linked for item in items for linked in (item.GetLinkedItems() or [])]
        placed.append((part, items))
        elapsed += b - a
    return placed


def of_kind(items, kind):
    return [i for i in items if i.GetTrackTypeAndIndex()[0] == kind]


def fade_clip(placed, fade):
    """A short audio fade in, and a picture and audio fade out unless the clip says fade = false."""
    for item in of_kind(placed[0][1], "audio"):
        item.SetFades({"FadeIn": AUDIO_FADE_IN, "FadeOut": 0})
    if fade:
        for item in placed[-1][1]:
            fades = item.GetFades() or {}
            item.SetFades({"FadeIn": fades.get("FadeIn", 0), "FadeOut": FADE_OUT})


def mark_takes(media_pool, data):
    """Markers on source clips, from [markers] in posts.toml. Clip markers move with the clip when it's slipped."""
    for name, rows in data.get("markers", {}).items():
        clip = media(media_pool, data["videos"][name])
        rate, existing = float(clip.GetClipProperty("FPS")), clip.GetMarkers() or {}
        for t, label, note in rows:
            frame = round(t * rate)
            if frame not in existing:
                clip.AddMarker(frame, "Yellow", label, note, 1)


def build_post(project, folder, label, post, data, styles):
    media_pool = project.GetMediaPool()
    name = f"{label} - {post['name']}"
    clip_table = post.get("clip", {})
    media_pool.SetCurrentFolder(folder)
    timeline = media_pool.CreateEmptyTimeline(name)
    if not timeline:
        return name, ["Resolve wouldn't create the timeline"]
    project.SetCurrentTimeline(timeline)
    start = timeline.GetStartFrame()
    for _ in TRACKS:
        timeline.AddTrack("video")
    timeline.SetTrackName("video", 1, "Clip")
    for kind, track in TRACKS.items():
        timeline.SetTrackName("video", track, kind)

    # Titles first, while V1 is still empty, then the video under them
    problems = [p for p in (add_title(timeline, start, e, styles) for e in clip_table.get("text", [])) if p]
    placed = add_parts(media_pool, timeline, start, clip_table.get("parts", []), data)
    fade_clip(placed, clip_table.get("fade", True))
    timeline.AddMarker(0, "Blue", post["name"], "\n".join(clip_table.get("steps", [])), 1)

    pieces = sorted(timeline.GetItemListInTrack("video", 1), key=lambda i: i.GetStart())
    for before, after in zip(pieces, pieces[1:]):
        if before.GetEnd() != after.GetStart():
            problems.append(f"V1 has a gap or overlap at frame {before.GetEnd() - start}")
    titles = sum(len(timeline.GetItemListInTrack("video", t)) for t in TRACKS.values())
    if titles != len(clip_table.get("text", [])):
        problems.append(f"{titles} titles for {len(clip_table.get('text', []))} text entries")
    return name, problems


def build_session(project, folder, data):
    """The whole studio session, with its Logic sound, for choosing a take."""
    media_pool = project.GetMediaPool()
    media_pool.SetCurrentFolder(folder)
    timeline = media_pool.CreateEmptyTimeline(SESSION_TIMELINE)
    project.SetCurrentTimeline(timeline)
    start = timeline.GetStartFrame()
    video_clip = media(media_pool, data["videos"][SESSION])
    sound = data["sound"][SESSION]
    rate = float(video_clip.GetClipProperty("FPS"))
    length = int(video_clip.GetClipProperty("Frames"))
    video = media_pool.AppendToTimeline([{"mediaPoolItem": video_clip, "startFrame": 0, "endFrame": length,
                                          "mediaType": 1, "trackIndex": 1, "recordFrame": start}])
    middle = length / rate / 2  # one offset for the whole session: the drift is under a frame either side
    sound_first = round(ahead_at(sound["ahead"], middle) * FPS)
    audio = media_pool.AppendToTimeline([{"mediaPoolItem": media(media_pool, sound["file"]), "startFrame": sound_first,
                                          "endFrame": sound_first + round(length * FPS / rate), "mediaType": 2,
                                          "trackIndex": 1, "recordFrame": start}])
    timeline.SetClipsLinked(video + audio, True)
    for t, label, note in data.get("markers", {}).get(SESSION, []):
        timeline.AddMarker(round(t * FPS), "Yellow", label, note, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rebuild", action="append", default=[], metavar="LABEL",
                        help='a post to delete and build again, like "R-4 Wed", or "all" (repeatable)')
    args = parser.parse_args()

    with POSTS.open("rb") as f:
        data = tomllib.load(f)
    with STYLES.open("rb") as f:
        styles = tomllib.load(f)

    resolve = connect()
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project or project.GetName() != PROJECT:
        sys.exit(f"Open the {PROJECT!r} project in Resolve first. This script never touches any other project.")
    media_pool = project.GetMediaPool()
    resolve.OpenPage("edit")
    top = subfolder(media_pool, media_pool.GetRootFolder(), TOP)
    reference = subfolder(media_pool, top, REFERENCE)
    mark_takes(media_pool, data)

    built, skipped, problems = [], [], {}
    for n, week, posts in clip_weeks(data):
        folder = subfolder(media_pool, top, f"{n} {week_label(week['week'])} {week['focus']}")
        for post in posts:
            label = f"{week_label(week['week'])} {post['day']}"
            name = f"{label} - {post['name']}"
            existing = find_timeline(project, name)
            if existing and (label in args.rebuild or "all" in args.rebuild):
                media_pool.DeleteTimelines([existing])
                existing = None
            if existing:
                skipped.append(name)
                continue
            name, issues = build_post(project, folder, label, post, data, styles)
            built.append(name)
            if issues:
                problems[name] = issues
            print(f"built {name}{'  (' + str(len(issues)) + ' problems)' if issues else ''}", flush=True)

    if not find_timeline(project, SESSION_TIMELINE):
        build_session(project, reference, data)
        built.append(SESSION_TIMELINE)
        print("built", SESSION_TIMELINE)

    resolve.GetProjectManager().SaveProject()
    print(f"\n{len(built)} built, {len(skipped)} left as they were (already there).")
    for name, issues in problems.items():
        print(f"\n{name}:", *issues, sep="\n  ")


if __name__ == "__main__":
    main()
