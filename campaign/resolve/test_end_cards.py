"""Tests for end_cards.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import contextlib
import io
import tomllib
import unittest
from datetime import date
from pathlib import Path

from end_cards import (Card, add_www, after_release, backup, below, cards_in_window, find_post_timelines, has_address,
                       ordinal_date, pick_posts, plan_end_card, post_timelines, put_in_www, swap_dates, swap_timeline,
                       www_timeline)
from test_build_timelines import FakeComp, FakeTool

with (Path(__file__).resolve().parent / "text-styles.toml").open("rb") as f:
    STYLES = tomllib.load(f)


class FakeItem:
    """A timeline item from start to end: a Text+ title when it has a tool, otherwise a transition or plain clip."""
    def __init__(self, start, end, tool=None, name="Text+"):
        self.start, self.end, self.tool, self.name = start, end, tool, name

    def GetStart(self):
        return self.start

    def GetEnd(self):
        return self.end

    def GetName(self):
        return self.name

    def GetFusionCompCount(self):
        return 1 if self.tool else 0

    def GetFusionCompByIndex(self, index):
        return FakeComp(self.tool) if self.tool and index == 1 else None


def title_item(start, end, text, y, size):
    tool = FakeTool()
    tool.inputs.update({"StyledText": text, "Center": {1: 0.5, 2: y, 3: 0.0}, "Size": size})
    return FakeItem(start, end, tool)


def transition_item(start, end):
    return FakeItem(start, end, None, "Smooth Cut")


class FakeTimeline:
    """Video tracks by number, each a list of items, with optional track names."""
    def __init__(self, tracks, names=None):
        self.tracks, self.names = tracks, names or {}

    def GetName(self):
        return "R-4 Mon - Faster Than Slow"

    def GetTrackCount(self, kind):
        return max(self.tracks) if kind == "video" and self.tracks else 0

    def GetItemListInTrack(self, kind, index):
        return self.tracks.get(index, []) if kind == "video" else []

    def GetTrackName(self, kind, index):
        return self.names.get(index, "")

    def text_on(self, track):
        return self.tracks[track][0].tool.inputs["StyledText"]


class DateText(unittest.TestCase):
    def test_ordinal_date(self):
        for d, want in [((2027, 3, 14), "March 14th"), ((2027, 1, 1), "January 1st"), ((2027, 1, 2), "January 2nd"),
                        ((2027, 1, 3), "January 3rd"), ((2027, 1, 11), "January 11th"), ((2027, 1, 12), "January 12th"),
                        ((2027, 1, 13), "January 13th"), ((2027, 1, 21), "January 21st"), ((2027, 1, 22), "January 22nd"),
                        ((2027, 1, 23), "January 23rd"), ((2027, 1, 31), "January 31st")]:
            self.assertEqual(ordinal_date(date(*d)), want)

    def test_swap_coming_soon(self):
        self.assertEqual(swap_dates("Muffin Music. Coming soon.", "March 14th"), "Muffin Music. Coming March 14th.")
        self.assertEqual(swap_dates("New music\ncoming soon", "March 14th"), "New music\ncoming March 14th")
        for same in ("Out now.", "Comment the number.", "Pre-save now."):
            self.assertEqual(swap_dates(same, "March 14th"), same)

    def test_swap_again_with_a_new_date(self):
        self.assertEqual(swap_dates("Coming March 14th.", "March 21st"), "Coming March 21st.")
        self.assertEqual(swap_dates("Out March 14th", "March 21st", out_too=True), "Out March 21st")

    def test_swap_out_now_only_when_asked(self):
        self.assertEqual(swap_dates("Out now", "March 14th", out_too=True), "Out March 14th")
        self.assertEqual(swap_dates("Out Now!", "March 14th"), "Out Now!")

    def test_after_release(self):
        self.assertEqual([after_release(w, d) for w, d in [(-1, "Fri"), (0, "Thu"), (0, "Fri"), (1, "Tue")]],
                         [False, False, True, True])


class EndCardPlan(unittest.TestCase):
    def test_below(self):
        self.assertAlmostEqual(below(0.748, 0.068, 1, 0.068), 0.70275, places=4)
        self.assertAlmostEqual(below(0.748, 0.068, 2, 0.068), 0.683625, places=4)

    def test_plan_with_no_card(self):
        got = plan_end_card([], False, STYLES)
        self.assertEqual([(l.track, l.style, l.words) for l in got], [
            ("end headline", "headline", "Muffin Music"), ("end date", "line", "Coming soon"),
            ("end website", "line", "www.hootinmusic.com")])
        for line, y in zip(got, [0.80, 0.748, 0.70275]):
            self.assertAlmostEqual(line.y, y, places=4)
        self.assertEqual(plan_end_card([], True, STYLES)[1].words, "Out now")

    def test_plan_under_a_card_that_says_coming_soon(self):
        got = plan_end_card([Card("Muffin Music", 0.80, 0.135), Card("4 new songs. Coming soon.", 0.748, 0.068)],
                            False, STYLES)
        self.assertEqual([(l.track, l.words) for l in got], [("end website", "www.hootinmusic.com")])
        self.assertAlmostEqual(got[0].y, 0.70275, places=4)

    def test_plan_under_any_other_card(self):
        got = plan_end_card([Card("Faster Than Slow", 0.8, 0.108), Card("+ 3 more songs.\nPre-save now.", 0.748, 0.068)],
                            False, STYLES)
        self.assertEqual([(l.track, l.words) for l in got], [("end date", "Coming soon"), ("end website", "www.hootinmusic.com")])
        self.assertAlmostEqual(got[0].y, 0.683625, places=4)
        self.assertAlmostEqual(got[1].y, 0.638375, places=4)

    def test_plan_stacks_under_the_lowest_bottom_edge(self):
        # A three-row headline reaches lower (0.80 - 3*0.135*ROW/2 = 0.686) than a one-row line at 0.748 (0.729)
        got = plan_end_card([Card("A\nB\nC", 0.80, 0.135), Card("x", 0.748, 0.068)], False, STYLES)
        self.assertAlmostEqual(got[0].y, below(0.80, 0.135, 3, 0.068), places=4)

    def test_post_timelines(self):
        data = {"week": [{"week": -5, "post": [{"day": "Mon", "name": "The story"}]},
                         {"week": 0, "post": [{"day": "Thu", "name": "Tomorrow"}, {"day": "Fri", "name": "Out now"}]},
                         {"week": 1, "post": [{"day": "Tue", "name": "Your favorite"}]}]}
        self.assertEqual(post_timelines(data), [
            ("R-5 Mon", "R-5 Mon - The story", False), ("R Thu", "R Thu - Tomorrow", False),
            ("R Fri", "R Fri - Out now", True), ("R+1 Tue", "R+1 Tue - Your favorite", True)])


class ReadingTimelines(unittest.TestCase):
    def test_cards_in_window(self):
        timeline = FakeTimeline({3: [title_item(990, 1040, "Pre-save now.", 0.8, 0.108), transition_item(1000, 1024)],
                                 2: [title_item(1000, 1040, "a lyric", 0.271, 0.076)],
                                 4: [title_item(0, 96, "Muffin Music. Coming soon.", 0.748, 0.068)]})
        self.assertEqual(cards_in_window(timeline, 992, 1040), [Card("Pre-save now.", 0.8, 0.108)])

    def test_a_caption_moved_to_the_top_is_not_a_card(self):
        # R+1 Fri: the artist moved the last spoken caption up; it's still a caption, so the clip gets the full card
        timeline = FakeTimeline({2: [title_item(1000, 1040, "Yeah, I think he did", 0.885, 0.076)]}, names={2: "caption"})
        self.assertEqual(cards_in_window(timeline, 992, 1040), [])


class SwappingDates(unittest.TestCase):
    def test_swap_timeline(self):
        timeline = FakeTimeline({3: [title_item(0, 96, "Old Glitch. Coming soon.", 0.8, 0.098)],
                                 4: [title_item(0, 96, "Out now.", 0.748, 0.068)],
                                 6: [title_item(900, 948, "Out now", 0.748, 0.068)]},
                                names={6: "end date"})
        self.assertEqual(swap_timeline(timeline, "March 14th", dry_run=True),
                         [("Old Glitch. Coming soon.", "Old Glitch. Coming March 14th."), ("Out now", "Out March 14th")])
        self.assertEqual(timeline.text_on(3), "Old Glitch. Coming soon.")  # a dry run changes nothing
        swap_timeline(timeline, "March 14th", dry_run=False)
        self.assertEqual((timeline.text_on(3), timeline.text_on(4), timeline.text_on(6)),
                         ("Old Glitch. Coming March 14th.", "Out now.", "Out March 14th"))

    def test_swap_timeline_stops_if_resolve_does_not_keep_the_change(self):
        class StuckTool(FakeTool):
            def SetInput(self, key, value):
                return True  # says yes, keeps the old text

        item = title_item(0, 96, "Coming soon", 0.748, 0.068)
        item.tool = StuckTool()
        item.tool.inputs.update({"StyledText": "Coming soon", "Center": {1: 0.5, 2: 0.748, 3: 0.0}, "Size": 0.068})
        with self.assertRaises(SystemExit) as stop:
            swap_timeline(FakeTimeline({4: [item]}), "March 14th", dry_run=False)
        self.assertIn("R-4 Mon - Faster Than Slow", str(stop.exception.code))


DATA = {"week": [{"week": -4, "post": [{"day": "Mon", "name": "Faster Than Slow"}, {"day": "Fri", "name": "Cue the sunrise"}]},
                 {"week": 0, "post": [{"day": "Fri", "name": "Out now"}]}]}


class PickingPosts(unittest.TestCase):
    def test_only_picks_the_posts_named(self):
        self.assertEqual(pick_posts(DATA, ["R Fri"]), [("R Fri", "R Fri - Out now", True)])
        self.assertEqual(len(pick_posts(DATA, [])), 3)

    def test_an_unknown_label_stops_before_anything(self):
        # "R−4 Fri" with a Unicode minus, as the docs print it, would otherwise match nothing and change nothing
        with self.assertRaises(SystemExit) as stop:
            pick_posts(DATA, ["R−4 Fri"])
        self.assertIn("R−4 Fri", str(stop.exception.code))


PHOTO_DATA = {"week": [{"week": -6, "post": [{"day": "Mon", "name": "Coming soon", "type": "image"}]}] + DATA["week"]}


class PhotoPosts(unittest.TestCase):
    def test_photo_posts_have_no_timeline(self):
        self.assertEqual([p[0] for p in post_timelines(PHOTO_DATA)], ["R-4 Mon", "R-4 Fri", "R Fri"])

    def test_only_a_photo_post_stops_and_says_so(self):
        with self.assertRaises(SystemExit) as stop:
            pick_posts(PHOTO_DATA, ["R-6 Mon"])
        self.assertIn("R-6 Mon", str(stop.exception.code))
        self.assertIn("photo", str(stop.exception.code))


class Named:
    def __init__(self, name):
        self.name = name

    def GetName(self):
        return self.name


class FakeFolder(Named):
    def __init__(self, name, subs=()):
        super().__init__(name)
        self.clips, self.subs = [], list(subs)

    def GetClipList(self):
        return list(self.clips)

    def GetSubFolderList(self):
        return list(self.subs)


class FakeMediaPool:
    def __init__(self, root):
        self.root = root

    def GetRootFolder(self):
        return self.root

    def SetCurrentFolder(self, folder):
        return True

    def AddSubFolder(self, parent, name):
        parent.subs.append(FakeFolder(name))
        return parent.subs[-1]

    def MoveClips(self, clips, target):
        def drop(folder, clip):
            if clip in folder.clips:
                folder.clips.remove(clip)
            for sub in folder.subs:
                drop(sub, clip)
        for clip in clips:
            drop(self.root, clip)
            target.clips.append(clip)
        return True


class FakeProject:
    """Timelines that, like Resolve's, duplicate into their own folder whatever the current folder is."""
    def __init__(self, root):
        self.media_pool, self.timelines = FakeMediaPool(root), []

    def GetMediaPool(self):
        return self.media_pool

    def GetTimelineCount(self):
        return len(self.timelines)

    def GetTimelineByIndex(self, index):
        return self.timelines[index - 1]

    def add_timeline(self, name, folder):
        project = self

        class Timeline(Named):
            def DuplicateTimeline(self, new_name):
                return project.add_timeline(new_name, folder)

        folder.clips.append(Named(name))
        self.timelines.append(Timeline(name))
        return self.timelines[-1]


class Backups(unittest.TestCase):
    def setUp(self):
        self.week = FakeFolder("2 R-4 Faster Than Slow")
        self.top = FakeFolder("Campaign timelines", [self.week])
        self.project = FakeProject(FakeFolder("Master", [self.top]))

    def names_in(self, folder_name):
        folder = next(f for f in self.top.subs if f.GetName() == folder_name)
        return [c.GetName() for c in folder.clips]

    def test_a_backup_lands_in_the_backups_folder_once(self):
        timeline = self.project.add_timeline("R-4 Fri - Cue the sunrise", self.week)
        backup(self.project, timeline, "before end cards")
        backup(self.project, timeline, "before end cards")
        self.assertEqual(self.names_in("Backups"), ["R-4 Fri - Cue the sunrise (before end cards)"])
        self.assertEqual(self.names_in("2 R-4 Faster Than Slow"), ["R-4 Fri - Cue the sunrise"])
        self.assertEqual(self.project.GetTimelineCount(), 2)

    def test_every_timeline_is_found_before_anything_changes(self):
        found = self.project.add_timeline("R-4 Fri - Cue the sunrise", self.week)
        posts = [("R-4 Mon", "R-4 Mon - Faster Than Slow", False), ("R-4 Fri", "R-4 Fri - Cue the sunrise", False),
                 ("R Thu", "R Thu - Tomorrow", False)]
        with self.assertRaises(SystemExit) as stop:
            find_post_timelines(self.project, posts)
        self.assertIn("R-4 Mon - Faster Than Slow", str(stop.exception.code))
        self.assertIn("R Thu - Tomorrow", str(stop.exception.code))
        self.assertEqual(find_post_timelines(self.project, posts[1:2]), [("R-4 Fri", "R-4 Fri - Cue the sunrise", False, found)])

    def test_a_backup_left_in_a_week_folder_is_moved_to_backups(self):
        timeline = self.project.add_timeline("R-4 Fri - Cue the sunrise", self.week)
        self.project.add_timeline("R-4 Fri - Cue the sunrise (before end cards)", self.week)
        backup(self.project, timeline, "before end cards")
        self.assertEqual(self.names_in("Backups"), ["R-4 Fri - Cue the sunrise (before end cards)"])
        self.assertEqual(self.project.GetTimelineCount(), 2)



class AddingWww(unittest.TestCase):
    def test_add_www(self):
        for old, new in [("hootinmusic.com", "www.hootinmusic.com"),
                         ("www.hootinmusic.com", "www.hootinmusic.com"),
                         ("WWW.hootinmusic.com", "WWW.hootinmusic.com"),
                         ("Www.HootinMusic.com", "Www.HootinMusic.com"),
                         ("HOOTINMUSIC.COM", "WWW.HOOTINMUSIC.COM"),
                         ("More at\nhootinmusic.com!", "More at\nwww.hootinmusic.com!"),
                         ("https://hootinmusic.com", "https://www.hootinmusic.com"),
                         ("Coming soon", "Coming soon")]:
            self.assertEqual(add_www(old), new, old)

    def test_add_www_never_adds_a_second_one_or_touches_an_email(self):
        # hand-typed lines in the clips: "www." already there with a space or a line break before the address
        for text in ["www. hootinmusic.com", "www.\nhootinmusic.com", "WWW.  hootinmusic.com", "hello@hootinmusic.com"]:
            self.assertEqual(add_www(text), text)

    def test_www_timeline(self):
        timeline = FakeTimeline({3: [title_item(0, 96, "Old Glitch. Coming soon.", 0.8, 0.098)],
                                 7: [title_item(900, 948, "hootinmusic.com", 0.70275, 0.068)],
                                 8: [title_item(900, 948, "www.hootinmusic.com", 0.6, 0.068)]})
        self.assertEqual(www_timeline(timeline, dry_run=True), [("hootinmusic.com", "www.hootinmusic.com")])
        self.assertEqual(timeline.text_on(7), "hootinmusic.com")  # a dry run changes nothing
        www_timeline(timeline, dry_run=False)
        self.assertEqual((timeline.text_on(3), timeline.text_on(7), timeline.text_on(8)),
                         ("Old Glitch. Coming soon.", "www.hootinmusic.com", "www.hootinmusic.com"))

    def test_www_timeline_stops_if_resolve_does_not_keep_the_change(self):
        class StuckTool(FakeTool):
            def SetInput(self, key, value):
                return True  # says yes, keeps the old text

        item = title_item(0, 96, "hootinmusic.com", 0.70275, 0.068)
        item.tool = StuckTool()
        item.tool.inputs.update({"StyledText": "hootinmusic.com", "Center": {1: 0.5, 2: 0.70275, 3: 0.0}, "Size": 0.068})
        with self.assertRaises(SystemExit) as stop:
            www_timeline(FakeTimeline({7: [item]}), dry_run=False)
        self.assertIn('"R-4 Mon - Faster Than Slow (before www)"', str(stop.exception.code))  # the backup to restore from
        self.assertIn("run www again", str(stop.exception.code))

    def test_has_address(self):
        self.assertTrue(has_address(FakeTimeline({7: [title_item(0, 48, "WWW.HootinMusic.com", 0.7, 0.068)]})))
        self.assertFalse(has_address(FakeTimeline({3: [title_item(0, 48, "Coming soon", 0.7, 0.068)]})))

    def test_the_date_swap_leaves_the_website_alone(self):
        timeline = FakeTimeline({7: [title_item(900, 948, "www.hootinmusic.com", 0.7, 0.068)]})
        self.assertEqual(swap_timeline(timeline, "March 14th", dry_run=True), [])


class WwwProject(FakeProject):
    """FakeProject whose timelines carry titles, and which can be made current (refocus needs it)."""
    def add_titled(self, name, folder, tracks):
        project = self

        class Timeline(FakeTimeline):
            def GetName(self):
                return name

            def DuplicateTimeline(self, new_name):
                return project.add_titled(new_name, folder, {})

        folder.clips.append(Named(name))
        self.timelines.append(Timeline(tracks, names={7: "end website"}))
        return self.timelines[-1]

    def SetCurrentTimeline(self, timeline):
        return True


WWW_DATA = {"week": [{"week": -4, "post": [{"day": "Mon", "name": "Faster Than Slow"},
                                           {"day": "Wed", "name": "Fixed"}, {"day": "Fri", "name": "Bare"}]}]}


class PuttingInWww(unittest.TestCase):
    def setUp(self):
        self.week = FakeFolder("2 R-4 Faster Than Slow")
        self.top = FakeFolder("Campaign timelines", [self.week])
        self.project = WwwProject(FakeFolder("Master", [self.top]))
        self.bare = self.project.add_titled("R-4 Mon - Faster Than Slow", self.week,
                                            {7: [title_item(900, 948, "hootinmusic.com", 0.70275, 0.068)]})
        self.fixed = self.project.add_titled("R-4 Wed - Fixed", self.week,
                                             {7: [title_item(900, 948, "www.hootinmusic.com", 0.70275, 0.068)]})
        self.none = self.project.add_titled("R-4 Fri - Bare", self.week,
                                            {6: [title_item(900, 948, "Coming soon", 0.748, 0.068)]})

    def backups(self):
        folder = next((f for f in self.top.subs if f.GetName() == "Backups"), None)
        return [c.GetName() for c in folder.clips] if folder else []

    def test_put_in_www(self):
        got = put_in_www(self.project, WWW_DATA, [], dry_run=False)
        self.assertEqual(got, (["R-4 Mon"], ["R-4 Wed"], ["R-4 Fri"]))
        self.assertEqual(self.backups(), ["R-4 Mon - Faster Than Slow (before www)"])
        self.assertEqual((self.bare.text_on(7), self.fixed.text_on(7), self.none.text_on(6)),
                         ("www.hootinmusic.com", "www.hootinmusic.com", "Coming soon"))

    def test_put_in_www_names_the_clips_already_right(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            put_in_www(self.project, WWW_DATA, [], dry_run=True)
        self.assertIn("Already had www: R-4 Wed.", out.getvalue())  # the artist sees their own fixes recognised
        self.assertIn("1 line in 1 clip would change", out.getvalue())

    def test_put_in_www_dry_run_changes_nothing(self):
        got = put_in_www(self.project, WWW_DATA, [], dry_run=True)
        self.assertEqual(got, (["R-4 Mon"], ["R-4 Wed"], ["R-4 Fri"]))
        self.assertEqual(self.backups(), [])
        self.assertEqual(self.bare.text_on(7), "hootinmusic.com")


if __name__ == "__main__":
    unittest.main()
