"""Tests for website_tail.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from test_build_timelines import FakeComp, FakeTool
from test_end_cards import FakeFolder, FakeMediaPool, Named
from website_tail import Line, add_website, expected_after, website_part

with (Path(__file__).resolve().parent / "text-styles.toml").open("rb") as f:
    STYLES = tomllib.load(f)

NAME = "R+1 Fri - Thank you"
BACKUP = f"{NAME} (before website)"
BED = "FasterThanSlow_NoVox_mastered_chrorus.wav"
CLIP = "Website_Vertical.mp4"


class Clip:
    """A timeline item: footage, a sound, or a Text+ title when it has a tool. It moves the way Resolve's do."""
    def __init__(self, start, end, name, kind="video", left=0, right=0, fade_out=0.0, tool=None):
        self.start, self.end, self.name, self.kind = start, end, name, kind
        self.left, self.right, self.tool = left, right, tool
        self.fades = {"FadeIn": 0.0, "FadeOut": fade_out}
        self.timeline, self.track = None, None

    def GetStart(self):
        return self.start

    def GetEnd(self):
        return self.end

    def GetName(self):
        return self.name

    def GetDuration(self):
        return self.end - self.start

    def GetLeftOffset(self):
        return self.left

    def GetRightOffset(self):
        return self.right

    def GetMediaPoolItem(self):
        return None if self.tool else Named(self.name)

    def GetTrackTypeAndIndex(self):
        return [self.kind, self.track]

    def GetFades(self):
        return dict(self.fades)

    def SetFades(self, fades):
        self.fades.update(fades)
        return True

    def GetFusionCompCount(self):
        return 1 if self.tool else 0

    def GetFusionCompByIndex(self, index):
        return FakeComp(self.tool) if self.tool and index == 1 else None

    def SetPosition(self, position, move_linked=True):
        return self.timeline.place(self, position["trackIndex"], position.get("startFrame", self.start))

    def SetRightOffset(self, offset, subframe_precision=False, update_linked=True):
        """Move the end so that offset frames of the source are left after it, keeping everything else."""
        end = self.end + self.right - offset
        if offset < 0 or not self.timeline.fits(self.kind, self.track, self.start, end, [self]):
            return False
        self.end, self.right = end, offset
        return True


def title(start, end, words):
    tool = FakeTool()
    tool.inputs["StyledText"] = words
    return Clip(start, end, "Text+", tool=tool)


class Timeline:
    """Video and audio tracks by number. Like Resolve, it refuses an item on a locked track or over another
    item, and a Text+ insert lands over the marked range on the one unlocked video track."""
    def __init__(self, video, audio, names, name=NAME):
        self.tracks = {**{("video", n): list(items) for n, items in video.items()},
                       **{("audio", n): list(items) for n, items in audio.items()}}
        self.counts = {"video": max(video, default=0), "audio": max(audio, default=0)}
        self.names, self.name = dict(names), name
        self.locked, self.mark, self.refuse_titles = set(), None, False
        for (kind, n), items in self.tracks.items():
            for item in items:
                item.timeline, item.track, item.kind = self, n, kind

    def GetName(self):
        return self.name

    def GetTrackCount(self, kind):
        return self.counts[kind]

    def GetItemListInTrack(self, kind, index):
        return list(self.tracks.get((kind, index), []))

    def GetTrackName(self, kind, index):
        return self.names.get(index, "") if kind == "video" else f"Audio {index}"

    def GetIsTrackLocked(self, kind, index):
        return (kind, index) in self.locked

    def SetTrackLock(self, kind, index, locked):
        (self.locked.add if locked else self.locked.discard)((kind, index))
        return True

    def GetEndFrame(self):
        return max(i.end for items in self.tracks.values() for i in items)

    def fits(self, kind, track, start, end, ignore=()):
        return (kind, track) not in self.locked and not any(
            o.start < end and start < o.end for o in self.tracks.get((kind, track), []) if o not in ignore)

    def put(self, item, kind, track):
        if not self.fits(kind, track, item.start, item.end):
            return False
        item.timeline, item.track, item.kind = self, track, kind
        self.tracks.setdefault((kind, track), []).append(item)
        return True

    def place(self, item, track, start):
        end = start + item.end - item.start
        if (item.kind, item.track) in self.locked or not self.fits(item.kind, track, start, end, [item]):
            return False
        self.tracks[(item.kind, item.track)].remove(item)
        item.start, item.end, item.track = start, end, track
        self.tracks.setdefault((item.kind, track), []).append(item)
        return True

    def MoveItems(self, items, position, move_linked=True):
        """All of them to one track, with the earliest starting at startFrame; refused if any can't get there."""
        track, shift = position["trackIndex"], position["startFrame"] - min(i.start for i in items)
        kind = items[0].kind
        if any((i.kind, i.track) in self.locked for i in items) or not all(
                self.fits(kind, track, i.start + shift, i.end + shift, items) for i in items):
            return False
        for item in items:
            self.tracks[(kind, item.track)].remove(item)
            item.start, item.end, item.track = item.start + shift, item.end + shift, track
            self.tracks.setdefault((kind, track), []).append(item)
        return True

    def SetMarkInOut(self, first, last):
        self.mark = (first, last)
        return True

    def ClearMarkInOut(self):
        self.mark = None
        return True

    def SetCurrentTimecode(self, timecode):
        return True

    def InsertFusionTitleIntoTimeline(self, name):
        open_tracks = [n for n in range(1, self.counts["video"] + 1) if ("video", n) not in self.locked]
        if self.refuse_titles or len(open_tracks) != 1 or not self.mark:
            return None
        made = title(self.mark[0], self.mark[1] + 1, "")
        return made if self.put(made, "video", open_tracks[0]) else None


NAMES = {1: "Clip", 2: "cover background", 3: "cover", 4: "caption", 5: "headline", 6: "line",
         7: "end headline", 8: "end date", 9: "end website"}


def r1_fri(name=NAME, bed_right=3364, footage_end=610, bed=True, bed_end=608):
    """R+1 Fri as it stood on 2026-12-05, counted from frame 0: the thank-you to 610, the ending 562-610."""
    video = {1: [Clip(0, footage_end, "Thankyou.mp4", left=144, right=53, fade_out=21.0)],
             2: [Clip(562, 610, "cover-background.mp4")], 3: [Clip(562, 610, "cover.mp4")],
             4: [title(516, 609, "Yeah, I think you do")], 5: [], 6: [],
             7: [title(562, 610, "Muffin Music")], 8: [title(562, 610, "Out now")], 9: [title(562, 610, "hootinmusic.com")]}
    audio = {1: [Clip(0, 600, "Thankyou.wav", left=144, fade_out=11.0)]}
    if bed:
        audio[2] = [Clip(0, bed_end, BED, right=bed_right, fade_out=18.0)]
    return Timeline(video, audio, NAMES, name)


class Pool(FakeMediaPool):
    """The media pool, appending onto the project's current timeline as Resolve's does."""
    def __init__(self, root, project):
        super().__init__(root)
        self.project = project

    def AppendToTimeline(self, infos):
        placed = []
        for info in infos:
            kind = "audio" if info.get("mediaType") == 2 else "video"
            item = Clip(info["recordFrame"], info["recordFrame"] + info["endFrame"] - info["startFrame"],
                        info["mediaPoolItem"].GetName(), left=info["startFrame"])
            if self.project.current.put(item, kind, info["trackIndex"]):
                placed.append(item)
        return placed


class Project:
    def __init__(self, timelines, root, current=None):
        self.timelines, self.current = list(timelines), current
        self.media_pool = Pool(root, self)

    def GetMediaPool(self):
        return self.media_pool

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, index):
        return self.timelines[index - 1]

    def GetCurrentTimeline(self):
        return self.current

    def SetCurrentTimeline(self, timeline):
        self.current = timeline
        return True


def pool_root(clip=True):
    """A media pool with the website clip in it, and the timeline's backup already in Campaign timelines/Backups."""
    backups = FakeFolder("Backups")
    backups.clips.append(Named(BACKUP))
    root = FakeFolder("Master", [FakeFolder("Campaign timelines", [backups])])
    if clip:
        root.clips.append(Named(CLIP))
    return root


TEXT = [{"from": "0:03.5", "to": "0:06.3", "style": "caption", "words": "Hey, I just wanted\nto say thanks"},
        {"from": "0:25.0", "to": "0:31.0", "style": "headline", "words": "Everything else", "scale": 0.85},
        {"from": "0:25.0", "to": "0:31.0", "style": "line", "words": "Albums, singles, jam sessions"}]
POST = {"day": "Fri", "name": "Thank you",
        "clip": {"parts": [{"video": "Thank you, filmed", "start": "0:06", "end": "0:31"},
                           {"video": "Website, scrolled", "start": "0:00", "end": "0:08"}], "text": TEXT}}
DATA = {"videos": {"Thank you, filmed": "SelfRecorded/Thankyou.mp4", "Website, scrolled": "website/Website_Vertical.mp4"},
        "week": [{"week": 1, "post": [POST]}]}


def rows(timeline):
    return sorted((kind, n, i.start, i.end, i.name) for (kind, n), items in timeline.tracks.items() for i in items)


def spans(timeline, kind, track):
    return sorted((i.start, i.end) for i in timeline.GetItemListInTrack(kind, track))


def setup(timeline=None, backup=None, root=None):
    """The project as a run sees it: the timeline, its backup, and the timeline the artist has open."""
    timeline = timeline or r1_fri()
    other = Timeline({1: []}, {}, {}, "R-3 Fri - Old Jack")
    return timeline, other, Project([timeline, backup or r1_fri(BACKUP), other], root or pool_root(), current=other)


class ReadingThePost(unittest.TestCase):
    def test_website_part_reads_length_and_lines(self):
        self.assertEqual(website_part(POST), (192, [Line("headline", "Everything else", 0.85, 0, 144),
                                                    Line("line", "Albums, singles, jam sessions", 1.0, 0, 144)]))

    def test_website_part_missing_stops(self):
        with self.assertRaises(SystemExit):
            website_part({"clip": {"parts": POST["clip"]["parts"][:1], "text": TEXT}})

    def test_expected_after_shifts_only_the_ending(self):
        before = [("video", 1, 0, 610, "Thankyou.mp4"), ("video", 2, 562, 610, "cover-background.mp4"),
                  ("video", 2, 100, 200, "earlier"), ("video", 4, 516, 609, "Text+"), ("audio", 2, 0, 608, BED)]
        self.assertEqual(expected_after(before, {2}, 562, 192), sorted([
            ("video", 1, 0, 610, "Thankyou.mp4"), ("video", 2, 754, 802, "cover-background.mp4"),
            ("video", 2, 100, 200, "earlier"), ("video", 4, 516, 609, "Text+"), ("audio", 2, 0, 608, BED)]))


class AddingTheWebsite(unittest.TestCase):
    def test_adds_the_website_before_the_ending(self):
        tl, other, project = setup()
        self.assertTrue(add_website(project, DATA, STYLES, dry_run=False))
        self.assertEqual(sorted((i.start, i.end, i.name) for i in tl.GetItemListInTrack("video", 1)),
                         [(0, 610, "Thankyou.mp4"), (610, 802, CLIP)])
        for n in (2, 3, 7, 8, 9):
            self.assertEqual(spans(tl, "video", n), [(754, 802)], f"V{n}")
        self.assertEqual(spans(tl, "video", 4), [(516, 609)])
        (headline,), (line,) = tl.GetItemListInTrack("video", 5), tl.GetItemListInTrack("video", 6)
        self.assertEqual(((headline.start, headline.end), headline.tool.inputs["StyledText"]), ((610, 754), "Everything else"))
        self.assertAlmostEqual(headline.tool.inputs["Size"], 0.135 * 0.85)
        self.assertEqual(((line.start, line.end), line.tool.inputs["StyledText"]), ((610, 754), "Albums, singles, jam sessions"))
        (bed,) = tl.GetItemListInTrack("audio", 2)
        self.assertEqual([(bed.start, bed.end), bed.right, bed.fades["FadeOut"]], [(0, 800), 3364 - 192, 18.0])
        (talk,) = tl.GetItemListInTrack("audio", 1)
        self.assertEqual(((talk.start, talk.end), talk.fades["FadeOut"]), ((0, 600), 11.0))
        (footage, _) = sorted(tl.GetItemListInTrack("video", 1), key=lambda i: i.start)
        self.assertEqual(footage.fades, {"FadeIn": 0.0, "FadeOut": 0})
        self.assertIs(project.current, other)

    def test_a_photo_week_first_changes_nothing_for_r1_fri(self):
        tl, _, project = setup()
        photo_first = {**DATA, "week": [{"week": -6, "post": [{"day": "Mon", "name": "Coming soon", "type": "image"}]}]
                       + DATA["week"]}
        self.assertTrue(add_website(project, photo_first, STYLES, dry_run=False))
        self.assertEqual(sorted((i.start, i.end, i.name) for i in tl.GetItemListInTrack("video", 1)),
                         [(0, 610, "Thankyou.mp4"), (610, 802, CLIP)])

    def test_dry_run_changes_nothing(self):
        tl, _, project = setup()
        before = rows(tl)
        self.assertFalse(add_website(project, DATA, STYLES, dry_run=True))
        self.assertEqual(rows(tl), before)

    def test_a_second_run_skips(self):
        tl, _, project = setup()
        add_website(project, DATA, STYLES, dry_run=False)
        after = rows(tl)
        self.assertFalse(add_website(project, DATA, STYLES, dry_run=False))
        self.assertEqual(rows(tl), after)

    def test_a_timeline_that_differs_from_its_backup_stops(self):
        # a run that stopped part way, or a timeline changed since its "(before website)" backup
        old = r1_fri(BACKUP)
        old.tracks[("video", 4)][0].end = 600
        tl, _, project = setup(backup=old)
        before = rows(tl)
        with self.assertRaises(SystemExit) as stop:
            add_website(project, DATA, STYLES, dry_run=False)
        self.assertIn("(before website)", str(stop.exception.code))
        self.assertEqual(rows(tl), before)

    def test_checks_stop_before_anything(self):
        no_cover = r1_fri()
        for n in (2, 3):
            no_cover.tracks[("video", n)] = []
            no_cover.names[n] = ""
        cases = {"no cover at the end": (no_cover, pool_root()),
                 "footage ending early": (r1_fri(footage_end=600), pool_root()),
                 "music too short": (r1_fri(bed_right=100), pool_root()),
                 "footage running past the cover": (r1_fri(footage_end=620), pool_root()),
                 "music running past the cover": (r1_fri(bed_end=620), pool_root()),
                 "no website clip": (r1_fri(), pool_root(clip=False))}
        for case, (tl, root) in cases.items():
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp, mock.patch("website_tail.VIDEOS", Path(tmp)):
                _, _, project = setup(tl, tl_copy(tl), root)
                before = rows(tl)
                with self.assertRaises(SystemExit) as stop:
                    add_website(project, DATA, STYLES, dry_run=False)
                self.assertIn("Nothing was changed", str(stop.exception.code))
                if case == "no website clip":
                    self.assertIn("website_media.py", str(stop.exception.code))
                self.assertEqual(rows(tl), before)

    def test_a_refused_title_stops_naming_the_backup(self):
        tl, _, project = setup()
        tl.refuse_titles = True
        with self.assertRaises(SystemExit) as stop:
            add_website(project, DATA, STYLES, dry_run=False)
        self.assertIn("wouldn't insert 'Everything else'", str(stop.exception.code))
        self.assertIn("Backups", str(stop.exception.code))

    def test_a_run_after_a_stopped_run_stops(self):
        # the website went in, then a title was refused: a second run mustn't call that done
        tl, _, project = setup()
        tl.refuse_titles = True
        with self.assertRaises(SystemExit):
            add_website(project, DATA, STYLES, dry_run=False)
        tl.refuse_titles = False
        half = rows(tl)
        with self.assertRaises(SystemExit) as stop:
            add_website(project, DATA, STYLES, dry_run=False)
        self.assertIn("(before website)", str(stop.exception.code))
        self.assertEqual(rows(tl), half)

    def test_locked_tracks_are_unlocked_for_the_run_and_locked_again(self):
        tl, _, project = setup()
        tl.locked = {("video", 1), ("video", 8), ("audio", 2), ("video", 4)}
        self.assertTrue(add_website(project, DATA, STYLES, dry_run=False))
        self.assertEqual(spans(tl, "video", 8), [(754, 802)])
        self.assertEqual(spans(tl, "audio", 2), [(0, 800)])
        self.assertEqual(tl.locked, {("video", 1), ("video", 8), ("audio", 2), ("video", 4)})

    def test_no_music_bed_is_fine(self):
        tl, _, project = setup(r1_fri(bed=False), r1_fri(BACKUP, bed=False))
        self.assertTrue(add_website(project, DATA, STYLES, dry_run=False))
        self.assertEqual(spans(tl, "audio", 1), [(0, 600)])
        self.assertEqual(spans(tl, "audio", 2), [])


def tl_copy(timeline):
    """A backup that matches a hand-made timeline: the same items under the backup's name."""
    copy = r1_fri(BACKUP)
    copy.tracks = {key: [Clip(i.start, i.end, i.name) for i in items] for key, items in timeline.tracks.items()}
    return copy


if __name__ == "__main__":
    unittest.main()
