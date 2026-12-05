"""Tests for end_cards.py cover. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from end_cards import add_covers, cover_slot, moved_as_expected, open_tracks, place_cover
from test_end_cards import FakeFolder, FakeMediaPool, Named


class Item:
    """A timeline item: footage when clip is True, otherwise a title. It moves the way Resolve's do."""
    def __init__(self, start, end, name, clip=False):
        self.start, self.end, self.name, self.clip = start, end, name, clip
        self.timeline, self.track, self.props = None, None, {}

    def GetStart(self):
        return self.start

    def GetEnd(self):
        return self.end

    def GetName(self):
        return self.name

    def GetMediaPoolItem(self):
        return Named(self.name) if self.clip else None

    def GetTrackTypeAndIndex(self):
        return ["video", self.track]

    def SetPosition(self, position, move_linked=True):
        return self.timeline.move(self, position["trackIndex"])

    def SetProperty(self, key, value):
        self.props[key] = value
        return True


class Timeline:
    """Video tracks by number. Like Resolve, it refuses to put an item on a locked track or over another item."""
    def __init__(self, tracks, names=None, locked=(), disabled=(), end=1000, name="R-4 Fri - Cue the sunrise"):
        self.tracks = {n: list(items) for n, items in tracks.items()}
        self.count = max(tracks) if tracks else 0
        self.names, self.locked, self.disabled = dict(names or {}), set(locked), set(disabled)
        self.end, self.name = end, name
        for n, items in self.tracks.items():
            for item in items:
                item.timeline, item.track = self, n

    def GetName(self):
        return self.name

    def GetTrackCount(self, kind):
        return self.count if kind == "video" else 0

    def GetItemListInTrack(self, kind, index):
        return list(self.tracks.get(index, [])) if kind == "video" else []

    def GetTrackName(self, kind, index):
        return self.names.get(index, "")

    def SetTrackName(self, kind, index, name):
        self.names[index] = name
        return True

    def GetIsTrackLocked(self, kind, index):
        return index in self.locked

    def SetTrackLock(self, kind, index, locked):
        (self.locked.add if locked else self.locked.discard)(index)
        return True

    def GetIsTrackEnabled(self, kind, index):
        return index not in self.disabled

    def SetTrackEnable(self, kind, index, enabled):
        (self.disabled.discard if enabled else self.disabled.add)(index)
        return True

    def MoveItems(self, items, position, move_linked=True):
        """All of them to one track, keeping their times: refused like Resolve's if any can't get there."""
        track = position["trackIndex"]
        if position.get("startFrame") != min(i.start for i in items):
            return False  # would shift them in time
        if track in self.locked or any(i.track in self.locked for i in items):
            return False
        if any(o.start < i.end and i.start < o.end for i in items for o in self.tracks.get(track, []) if o not in items):
            return False
        for item in items:
            self.tracks[item.track].remove(item)
            self.tracks.setdefault(track, []).append(item)
            item.track = track
        return True

    def AddTrack(self, kind, sub_type=None):
        self.count += 1
        return True

    def GetEndFrame(self):
        return self.end

    def fits(self, item, track):
        return track not in self.locked and not any(o.start < item.end and item.start < o.end
                                                    for o in self.tracks.get(track, []) if o is not item)

    def move(self, item, track):
        if item.track in self.locked or not self.fits(item, track):
            return False
        self.tracks[item.track].remove(item)
        self.tracks.setdefault(track, []).append(item)
        item.track = track
        return True

    def put(self, item, track):
        if not self.fits(item, track):
            return False
        item.timeline, item.track = self, track
        self.tracks.setdefault(track, []).append(item)
        return True


class Pool:
    """AppendToTimeline onto the given timeline, as Resolve does onto the current one."""
    def __init__(self, timeline):
        self.timeline = timeline

    def AppendToTimeline(self, infos):
        placed = []
        for info in infos:
            item = Item(info["recordFrame"], info["recordFrame"] + info["endFrame"] - info["startFrame"], "cover clip", True)
            if self.timeline.put(item, info["trackIndex"]):
                placed.append(item)
        return placed


def end_timeline(**kw):
    # V1 footage to the end, V2 a caption into the window, V3 and V4 cards, like most clips; window is [952, 1000).
    # V4 overlaps V2's stretch, so moving bottom-first (V2 -> V4 before V4 has moved) is refused by the fake.
    return Timeline({1: [Item(0, 1000, "Old_Glitch_Insta.mp4", clip=True)],
                     2: [Item(900, 990, "Text+")], 3: [Item(952, 1000, "Text+")], 4: [Item(900, 1000, "Text+")]},
                    names={1: "Clip", 2: "caption", 3: "headline", 4: "line"}, **kw)


class Slot(unittest.TestCase):
    def test_slot_is_above_the_highest_footage_at_the_end(self):
        self.assertEqual(cover_slot(end_timeline(), 952, 1000), 2)
        r5_mon = Timeline({1: [Item(0, 900, "talk.mp4", clip=True)], 2: [Item(890, 1000, "FTS.mp4", clip=True)],
                           3: [Item(952, 1000, "Text+")], 4: [Item(0, 100, "late.mp4", clip=True)]})
        self.assertEqual(cover_slot(r5_mon, 952, 1000), 3)  # V4's clip is long over by the end

    def test_no_footage_at_the_end_stops(self):
        with self.assertRaises(SystemExit):
            cover_slot(Timeline({2: [Item(952, 1000, "Text+")]}), 952, 1000)


class OpeningTracks(unittest.TestCase):
    def test_items_move_up_two_with_names_locks_and_enabled(self):
        tl = end_timeline(locked={2}, disabled={3})
        open_tracks(tl, 2)
        self.assertEqual([tl.GetTrackName("video", n) for n in range(1, 7)],
                         ["Clip", "cover background", "cover", "caption", "headline", "line"])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 4)], [(900, 990)])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 5)], [(952, 1000)])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 6)], [(900, 1000)])
        self.assertEqual((tl.GetIsTrackLocked("video", 4), tl.GetIsTrackEnabled("video", 5)), (True, False))
        self.assertEqual((tl.GetItemListInTrack("video", 2), tl.GetItemListInTrack("video", 3)), ([], []))
        self.assertTrue(all(tl.GetIsTrackEnabled("video", n) for n in (1, 2, 3, 4, 6)))
        self.assertFalse(any(tl.GetIsTrackLocked("video", n) for n in (1, 2, 3, 5, 6)))

    def test_a_lock_below_the_slot_is_put_back(self):
        tl = end_timeline(locked={1})
        open_tracks(tl, 2)
        self.assertTrue(tl.GetIsTrackLocked("video", 1))

    def test_open_tracks_stops_when_every_track_reads_off(self):
        tl = end_timeline(disabled={1, 2, 3, 4})
        with self.assertRaises(SystemExit) as stop:
            open_tracks(tl, 2)
        self.assertIn("off", str(stop.exception.code))
        self.assertEqual(tl.GetTrackCount("video"), 4)  # nothing added

    def test_a_transition_that_moved_with_its_title_is_fine(self):
        # R-4 Mon: Resolve lists a title's Smooth Cut as an item of its own; it goes along when the title moves,
        # and SetPosition on the transition itself is refused
        tl = end_timeline()
        title = tl.GetItemListInTrack("video", 3)[0]
        smooth = Item(976, 1000, "Smooth Cut")  # sits on the title's tail, so put() would refuse it
        smooth.timeline, smooth.track = tl, 3
        tl.tracks[3].append(smooth)
        smooth.SetPosition = lambda position, move_linked=True: False
        moving = tl.move

        def move_with_transition(item, track):
            done = moving(item, track)
            if done and item is title:
                tl.tracks[smooth.track].remove(smooth)
                tl.tracks.setdefault(track, []).append(smooth)
                smooth.track = track
            return done
        tl.move = move_with_transition
        open_tracks(tl, 2)
        self.assertEqual([i.name for i in tl.GetItemListInTrack("video", 5)], ["Text+", "Smooth Cut"])
        self.assertEqual(tl.GetTrackName("video", 5), "headline")

    def test_a_dissolve_between_two_titles_survives(self):
        # R-1 Wed: a Cross Dissolve joins two headline titles. Moved one by one, Resolve drops it; moved together
        # with them, it stays.
        a, dissolve, b = Item(900, 966, "Text+"), Item(954, 978, "Cross Dissolve"), Item(966, 1000, "Text+")
        tl = Timeline({1: [Item(0, 1000, "clip.mp4", clip=True)], 2: [a, dissolve, b]}, names={1: "Clip", 2: "headline"})

        def one_by_one(item):
            def set_position(position, move_linked=True):
                if dissolve in tl.tracks[dissolve.track]:
                    tl.tracks[dissolve.track].remove(dissolve)  # the join is broken, so Resolve deletes the dissolve
                return tl.move(item, position["trackIndex"])
            return set_position
        a.SetPosition, b.SetPosition = one_by_one(a), one_by_one(b)
        dissolve.SetPosition = lambda position, move_linked=True: False
        open_tracks(tl, 2)
        self.assertEqual([(i.name, i.start, i.end) for i in tl.GetItemListInTrack("video", 4)],
                         [("Text+", 900, 966), ("Cross Dissolve", 954, 978), ("Text+", 966, 1000)])

    def test_a_refused_move_stops(self):
        tl = end_timeline()
        moving = tl.MoveItems
        tl.MoveItems = lambda items, position, move_linked=True: (position["trackIndex"] != 5
                                                                  and moving(items, position, move_linked))
        with self.assertRaises(SystemExit):
            open_tracks(tl, 2)

    def test_a_move_that_leaves_items_behind_stops(self):
        tl = end_timeline()
        tl.MoveItems = lambda items, position, move_linked=True: True  # says yes, moves nothing
        with self.assertRaises(SystemExit):
            open_tracks(tl, 2)


class Checking(unittest.TestCase):
    def test_moved_as_expected(self):
        before = [("video", 1, 0, 1000, "a.mp4"), ("video", 2, 900, 990, "Text+"), ("audio", 1, 0, 1000, "a.mp4")]
        good = [("video", 1, 0, 1000, "a.mp4"), ("video", 2, 952, 1000, "cover-background.mp4"),
                ("video", 3, 952, 1000, "cover.mp4"), ("video", 4, 900, 990, "Text+"), ("audio", 1, 0, 1000, "a.mp4")]
        self.assertTrue(moved_as_expected(before, good, 2))
        nudged = [r if r[1] != 4 else ("video", 4, 901, 990, "Text+") for r in good]
        self.assertFalse(moved_as_expected(before, nudged, 2))
        self.assertFalse(moved_as_expected(before, [r for r in good if r[1] != 4], 2))  # an item went missing
        self.assertFalse(moved_as_expected(before, [r if r[0] != "audio" else ("audio", 2) + r[2:] for r in good], 2))


class Placing(unittest.TestCase):
    def test_both_clips_land_over_the_window_and_the_cover_is_sized(self):
        tl = end_timeline()
        open_tracks(tl, 2)
        place_cover(Pool(tl), tl, (Named("cover-background.mp4"), Named("cover.mp4")), 2, 952, 1000)
        bg, cover = tl.GetItemListInTrack("video", 2)[0], tl.GetItemListInTrack("video", 3)[0]
        self.assertEqual([(bg.start, bg.end), (cover.start, cover.end)], [(952, 1000), (952, 1000)])
        # Resolve moves an item by Tilt x 1080/1920 px on this vertical timeline (measured on R-5 Mon: -240 moved it
        # 135 px), so 240 px down, to span 0.15-0.60 of the height, takes a Tilt of -240 * 1920/1080
        self.assertEqual((cover.props["ZoomX"], cover.props["ZoomY"]), (0.8, 0.8))
        self.assertAlmostEqual(cover.props["Tilt"], -426.667, places=2)
        self.assertEqual(bg.props, {})

    def test_a_clip_that_lands_elsewhere_stops(self):
        tl = end_timeline()
        open_tracks(tl, 2)
        pool = Pool(tl)
        pool.AppendToTimeline = lambda infos: [Item(1000, 1048, "cover.mp4")]  # Resolve's "after the end"
        with self.assertRaises(SystemExit):
            place_cover(pool, tl, (Named("cover-background.mp4"), Named("cover.mp4")), 2, 952, 1000)


DATA = {"week": [{"week": -4, "post": [{"day": "Fri", "name": "Cue the sunrise"}]}]}


class ProjectPool(FakeMediaPool):
    """The media pool, appending onto the project's current timeline as Resolve's does."""
    def __init__(self, root, project):
        super().__init__(root)
        self.project = project

    def AppendToTimeline(self, infos):
        return Pool(self.project.current).AppendToTimeline(infos)


class FakeProject:
    def __init__(self, timelines, root):
        self.timelines = timelines if isinstance(timelines, list) else [timelines]
        self.media_pool, self.current = ProjectPool(root, self), None

    def GetMediaPool(self):
        return self.media_pool

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, index):
        return self.timelines[index - 1]

    def SetCurrentTimeline(self, timeline):
        self.current = timeline
        return True


BACKUP_NAME = "R-4 Fri - Cue the sunrise (before cover)"


def pool_root():
    """A media pool with the two cover clips in it and the post's backup already in Campaign timelines/Backups."""
    backups = FakeFolder("Backups")
    backups.clips.append(Named(BACKUP_NAME))
    root = FakeFolder("Master", [FakeFolder("Campaign timelines", [backups])])
    root.clips += [Named("cover-background.mp4"), Named("cover.mp4")]
    return root


def finished_timeline():
    return Timeline({1: [Item(0, 1000, "clip.mp4", clip=True)], 2: [Item(952, 1000, "cover-background.mp4", clip=True)],
                     3: [Item(952, 1000, "cover.mp4", clip=True)], 4: [Item(900, 990, "Text+")]},
                    names={1: "Clip", 2: "cover background", 3: "cover", 4: "caption"})


class CoverCommand(unittest.TestCase):
    def test_missing_cover_clips_stop_before_anything(self):
        tl = end_timeline()
        with tempfile.TemporaryDirectory() as tmp, mock.patch("end_cards.IMAGES", Path(tmp)):
            with self.assertRaises(SystemExit) as stop:
                add_covers(FakeProject(tl, FakeFolder("Master")), DATA, [], dry_run=False)
        self.assertIn("cover_media.py", str(stop.exception.code))
        self.assertEqual(tl.GetTrackCount("video"), 4)

    def test_dry_run_and_skip_change_nothing(self):
        root = FakeFolder("Master")
        root.clips += [Named("cover-background.mp4"), Named("cover.mp4")]
        tl = end_timeline()
        self.assertEqual(add_covers(FakeProject(tl, root), DATA, [], dry_run=True), ([], []))
        self.assertEqual(tl.GetTrackCount("video"), 4)
        done = finished_timeline()
        self.assertEqual(add_covers(FakeProject(done, root), DATA, [], dry_run=False), ([], ["R-4 Fri"]))
        self.assertEqual(done.GetTrackCount("video"), 4)

    def test_a_cover_track_without_the_cover_stops(self):
        # the run stopped after naming the tracks but before the clips went in: not done, so not skipped
        half = end_timeline()
        half.names[3] = "cover"
        with self.assertRaises(SystemExit) as stop:
            add_covers(FakeProject(half, pool_root()), DATA, [], dry_run=False)
        self.assertIn("backup", str(stop.exception.code))
        self.assertEqual(half.GetTrackCount("video"), 4)

    def test_a_timeline_that_differs_from_its_backup_stops(self):
        # a run that stopped part way through the moves, or a clip rebuilt since its "(before cover)" backup
        half = end_timeline()
        half.AddTrack("video")
        half.AddTrack("video")
        half.MoveItems(half.GetItemListInTrack("video", 4), {"trackIndex": 6, "startFrame": 900})
        old = end_timeline(name=BACKUP_NAME)
        with self.assertRaises(SystemExit) as stop:
            add_covers(FakeProject([half, old], pool_root()), DATA, [], dry_run=False)
        self.assertIn("(before cover)", str(stop.exception.code))
        self.assertEqual(half.GetTrackCount("video"), 6)
        self.assertEqual(half.GetItemListInTrack("video", 3)[0].GetName(), "Text+")  # nothing moved

    def test_a_clip_that_matches_its_backup_gets_the_cover(self):
        # e.g. restored from its backup after a stopped run: the run carries on as normal
        tl, old = end_timeline(), end_timeline(name=BACKUP_NAME)
        self.assertEqual(add_covers(FakeProject([tl, old], pool_root()), DATA, [], dry_run=False), (["R-4 Fri"], []))
        self.assertEqual([tl.GetTrackName("video", n) for n in range(1, 7)],
                         ["Clip", "cover background", "cover", "caption", "headline", "line"])
        self.assertEqual([(i.start, i.end) for i in tl.GetItemListInTrack("video", 3)], [(952, 1000)])


if __name__ == "__main__":
    unittest.main()
