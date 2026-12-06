"""Tests for favourite_card.py and R+1 Tue's card in posts.toml. Run from the repo root:
    python -m unittest discover -s campaign/resolve -v"""

import os
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

import favourite_card
from build_timelines import POSTS, STYLES as STYLES_FILE, VIDEOS, seconds, week_label
from cover_media import background_frame, write_clip
from favourite_card import (CARD_FRAMES, LABEL_PX, TILES, Card, CardLine, add_card, card_frame, card_part, grab_still,
                            label_font, labels_font, make, planned, song_stills)
from test_end_cards import FakeFolder, Named
from test_website_tail import NAMES, Clip, Project, Timeline as WebsiteTimeline, rows, spans, title

with POSTS.open("rb") as f:
    DATA = tomllib.load(f)
with STYLES_FILE.open("rb") as f:
    STYLES = tomllib.load(f)
WINDOWS_FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
HAS_FONTS = (WINDOWS_FONTS / "georgiaz.ttf").exists() and (WINDOWS_FONTS / "bahnschrift.ttf").exists()
HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
QUESTION = {"from": "0:00.0", "to": "0:02.5", "style": "headline", "words": "Which one's\nyour favourite?",
            "scale": 0.72, "y": 0.87, "fade_in": 0}
LABELS = ["Faster Than Slow", "Old Glitch", "Stay Deranged", "Seasons"]  # no numbers on the card (artist, 2026-12-06)
COLOURS = [(220, 40, 40), (40, 200, 60), (40, 70, 220), (240, 240, 240)]


def orange(image):
    """How many pixels are style F's headline orange (#ffa347)."""
    return sum(1 for p in image.getdata() if abs(p[0] - 0xff) < 20 and abs(p[1] - 0xa3) < 25 and p[2] < 110)


def centre(box):
    left, top, right, bottom = box
    return (left + right) // 2, (top + bottom) // 2


def r1_tue(data=DATA):
    return next(post for week in data["week"] for post in week["post"]
                if f"{week_label(week['week'])} {post['day']}" == "R+1 Tue")


class RealPosts(unittest.TestCase):
    """R+1 Tue as posts.toml describes it: the card first, then the four sections."""
    def setUp(self):
        self.post = r1_tue()
        self.parts = self.post["clip"]["parts"]
        self.text = self.post["clip"]["text"]

    def test_the_card_is_r1_tues_first_part_and_60_frames(self):
        card = self.parts[0]
        self.assertEqual(card["video"], "Favourite card")
        self.assertEqual(round((seconds(card["end"]) - seconds(card["start"])) * 24), 60)
        self.assertEqual(DATA["videos"]["Favourite card"], "cards/Favourite_Card.mp4")

    def test_the_cards_sound_ends_where_the_first_section_starts(self):
        card, first = self.parts[0], self.parts[1]
        sound = DATA["sound"]["Favourite card"]
        self.assertEqual(sound["file"], DATA["videos"]["Faster Than Slow"])
        self.assertEqual(first["video"], "Faster Than Slow")
        (_, ahead), = sound["ahead"]
        self.assertEqual(seconds(card["end"]) + ahead, seconds(first["start"]))  # 2.5 + 73.5 = 76.0, 1:16

    def test_the_question_comes_first_with_no_fade_in(self):
        question = self.text[0]
        self.assertIn("favourite", question["words"])
        self.assertEqual((question["from"], question["to"], question["style"]), ("0:00.0", "0:02.5", "headline"))
        self.assertEqual(question["fade_in"], 0)
        self.assertIn("y", question)

    def test_the_rest_of_the_text_starts_after_the_card(self):
        self.assertTrue(all(seconds(entry["from"]) >= 2.5 for entry in self.text[1:]))
        self.assertEqual([e["words"] for e in self.text[1:5]],
                         ["1: Faster Than Slow", "2: Old Glitch", "3: Stay Deranged", "4: Seasons"])

    def test_caption_and_title_say_favourite(self):
        for words in (self.post["caption"], self.post["title"]):
            self.assertIn("favourite", words)
            self.assertNotIn("favorite", words)


class Stills(unittest.TestCase):
    def test_song_stills_skip_the_card_and_name_the_songs(self):
        post = r1_tue()
        got = song_stills(post, DATA["videos"])
        self.assertEqual([label for label, _, _ in got], LABELS)
        self.assertEqual([path for _, path, _ in got],
                         [VIDEOS / DATA["videos"][p["video"]] for p in post["clip"]["parts"][1:]])
        into = {"Faster Than Slow": 1.0, "Old Glitch": 1.0, "Stay Deranged": 4.0, "Seasons": 5.0}  # picked 2026-12-06
        self.assertEqual([at for _, _, at in got],
                         [seconds(p["start"]) + into[p["video"]] for p in post["clip"]["parts"][1:]])

    @unittest.skipUnless(HAS_FFMPEG and (VIDEOS / DATA["videos"]["Faster Than Slow"]).is_file(),
                         "needs ffmpeg and the Faster Than Slow video")
    def test_grab_still_reads_a_frame(self):
        still = grab_still(VIDEOS / DATA["videos"]["Faster Than Slow"], 77.0)
        self.assertEqual((still.size, still.mode), ((1080, 1920), "RGB"))


@unittest.skipUnless(HAS_FONTS, "needs Windows fonts")
class CardPicture(unittest.TestCase):
    def setUp(self):
        self.art = Image.new("RGB", (300, 300), (200, 120, 100))
        self.stills = [(label, Image.new("RGB", (1080, 1920), colour)) for label, colour in zip(LABELS, COLOURS)]

    def test_it_is_1080_by_1920(self):
        self.assertEqual(card_frame(self.art, self.stills, STYLES).size, (1080, 1920))

    def test_each_still_fills_its_tile(self):
        frame = card_frame(self.art, self.stills, STYLES)
        for box, colour in zip(TILES, COLOURS):
            got = frame.getpixel(centre(box))
            self.assertTrue(all(abs(a - b) <= 8 for a, b in zip(got, colour)), (box, got, colour))

    def test_the_gap_shows_the_darkened_cover(self):
        frame, background = card_frame(self.art, self.stills, STYLES), background_frame(self.art)
        x = (TILES[0][2] + TILES[1][0]) // 2  # between the columns
        y = (TILES[0][3] + TILES[2][1]) // 2  # between the rows
        got, want = frame.getpixel((x, y)), background.getpixel((x, y))
        self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(got, want)), (got, want))

    def test_every_label_fits_its_tile(self):
        style = STYLES["headline"]
        for label, (left, _, right, _) in zip(LABELS + ["Stay Deranged, the long version"], TILES * 2):
            font = label_font(label, style, right - left - 32)
            stroke = max(2, round(font.size * style["outline"] / 2))
            box = font.getbbox(label, stroke_width=stroke)
            self.assertLessEqual(box[2] - box[0], right - left - 32, label)
            self.assertLessEqual(font.size, LABEL_PX)
        self.assertLess(label_font("Stay Deranged, the long version", style, 388).size, LABEL_PX)

    def test_the_labels_share_one_size_the_longest_one_fits(self):
        style = STYLES["headline"]
        font = labels_font(LABELS, style, 388)
        self.assertEqual(font.size, min(label_font(label, style, 388).size for label in LABELS))
        self.assertLess(font.size, label_font("Old Glitch", style, 388).size)  # the short ones come down to match

    def test_the_labels_are_orange_near_the_bottom_of_each_tile(self):
        frame = card_frame(self.art, self.stills, STYLES)
        for left, top, right, bottom in TILES:
            self.assertGreater(orange(frame.crop((left, bottom - 90, right, bottom))), 300)

    def test_the_question_is_drawn_only_when_given(self):
        band = (0, 140, 1080, 360)  # around y = 0.87, 250 px from the top
        self.assertLess(orange(card_frame(self.art, self.stills, STYLES).crop(band)), 50)
        self.assertGreater(orange(card_frame(self.art, self.stills, STYLES, QUESTION).crop(band)), 2000)

    def test_make_writes_the_clip_without_the_question_and_the_png_with_it(self):
        clips = []
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(favourite_card, "grab_still", lambda path, at: Image.new("RGB", (1080, 1920), (90, 90, 90))), \
                mock.patch.object(favourite_card, "write_clip", lambda frame, path, frames: clips.append((frame, path, frames))), \
                mock.patch.object(favourite_card, "ART", Path(tmp) / "art.jpg"):
            self.art.save(Path(tmp) / "art.jpg")
            clip, png = make(DATA, STYLES, Path(tmp))
            (frame, path, frames), = clips
            self.assertEqual((path, frames, clip), (Path(tmp) / "Favourite_Card.mp4", CARD_FRAMES, path))
            band = (0, 140, 1080, 360)
            self.assertLess(orange(frame.crop(band)), 50)
            self.assertGreater(orange(Image.open(png).convert("RGB").crop(band)), 2000)


TUE = "R+1 Tue - Your favorite"
TUE_BACKUP = f"{TUE} (before card)"
CARD_CLIP, FTS = "Favourite_Card.mp4", "FasterThanSlow_Vertical.mp4"
CARD_DATA = {
    "videos": {"Favourite card": "cards/Favourite_Card.mp4", "Faster Than Slow": f"Vertical/{FTS}"},
    "sound": {"Favourite card": {"file": f"Vertical/{FTS}", "ahead": [[0.0, 73.5]]}},
    "week": [{"week": 1, "post": [{"day": "Tue", "name": "Your favorite", "clip": {
        "parts": [{"video": "Favourite card", "start": "0:00", "end": "0:02.5"},
                  {"video": "Faster Than Slow", "start": "1:16", "end": "1:23"}],
        "text": [QUESTION, {"from": "0:02.5", "to": "0:09.5", "style": "headline", "words": "1: Faster Than Slow"}]}}]}]}


class Timeline(WebsiteTimeline):
    """website_tail's fake timeline, with a start frame, linking, and a DuplicateTimeline that, like Resolve's,
    puts the copy in the project and its media pool's root."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.links, self.project = [], None

    def GetStartFrame(self):
        return 0

    def SetClipsLinked(self, items, linked):
        self.links.append((list(items), linked))
        return True

    def DuplicateTimeline(self, name):
        copy = Timeline({}, {}, self.names, name)
        copy.tracks = {key: [Clip(i.start, i.end, i.name) for i in items] for key, items in self.tracks.items()}
        copy.counts = dict(self.counts)
        self.project.timelines.append(copy)
        self.project.media_pool.GetRootFolder().clips.append(Named(name))
        return copy


class SoundClip(Clip):
    """A sound whose volume, EQ and plugins can be pasted onto other items, as Resolve's Paste Attributes does."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.attributes, self.pasted = {"AudioVolume": -3.0, "AudioEqualizer": "low cut"}, []

    def CopyAttributes(self, targets, options):
        self.pasted.append(([t.name for t in targets], options))
        for target in targets:
            target.attributes = dict(self.attributes)
        return True


def tue_timeline(name=TUE, first_left=1824, first_sound=FTS):
    """R+1 Tue as it stood on 2026-12-06, counted from frame 0: four sections to 738, the ending 690-738."""
    sections = [(0, 168, FTS), (168, 336, "Old_Glitch_Insta.mp4"), (336, 504, "StayDeranged_Insta.mp4"),
                (504, 738, "Seasons_Vertical.mp4")]
    video = {1: [Clip(a, b, n, left=first_left if a == 0 else 0) for a, b, n in sections],
             2: [Clip(690, 738, "cover-background.mp4")], 3: [Clip(690, 738, "cover.mp4")], 4: [],
             5: [title(0, 168, "1: Faster Than Slow"), title(168, 336, "2: Old Glitch"), title(336, 504, "3: Stay Deranged"),
                 title(504, 624, "4:  Seasons"), title(624, 738, "Which one's yours?")],
             6: [title(624, 738, "Comment the number.")], 7: [], 8: [title(690, 738, "Out now")],
             9: [title(690, 738, "www.hootinmusic.com")]}
    audio = {1: [(SoundClip if a == 0 else Clip)(a, b, first_sound if a == 0 else n, left=first_left if a == 0 else 0,
                                                fade_out=12.0 if b == 738 else 0.0) for a, b, n in sections]}
    audio[1][0].fades["FadeIn"] = 6
    return Timeline(video, audio, NAMES, name)


def tue_root(card=True, backup=False):
    """The media pool: the two clips the card needs, and Campaign timelines/Backups, with the backup if asked."""
    backups = FakeFolder("Backups")
    if backup:
        backups.clips.append(Named(TUE_BACKUP))
    root = FakeFolder("Master", [FakeFolder("Campaign timelines", [backups])])
    root.clips += [Named(FTS)] + ([Named(CARD_CLIP)] if card else [])
    return root


def tue_setup(timeline=None, backup=None, root=None):
    """The project as a run sees it: the timeline, any backup, and another timeline the artist has open."""
    timeline = timeline or tue_timeline()
    other = Timeline({1: []}, {}, {}, "R-3 Fri - Old Jack")
    project = Project([timeline, other] + ([backup] if backup else []), root or tue_root(backup=bool(backup)),
                      current=other)
    timeline.project = project
    return timeline, other, project


class ReadingTheCard(unittest.TestCase):
    def test_card_part_reads_the_card_its_sound_and_question(self):
        self.assertEqual(card_part(CARD_DATA), Card(60, "cards/Favourite_Card.mp4", f"Vertical/{FTS}", 1764, (
            CardLine("headline", "Which one's\nyour favourite?", 0.72, 0.87, 0, 3, 0, 60),)))

    def test_card_part_stops_if_the_first_part_isnt_the_card(self):
        post = CARD_DATA["week"][0]["post"][0]
        data = {**CARD_DATA, "week": [{"week": 1, "post": [{**post, "clip": {**post["clip"],
                                                                              "parts": post["clip"]["parts"][1:]}}]}]}
        with self.assertRaises(SystemExit) as stop:
            card_part(data)
        self.assertIn("Nothing was changed", str(stop.exception.code))


class AddingTheCard(unittest.TestCase):
    def test_the_card_goes_first_and_everything_else_moves_60_later(self):
        tl, other, project = tue_setup()
        before = rows(tl)
        self.assertTrue(add_card(project, CARD_DATA, STYLES, dry_run=False))
        self.assertEqual(rows(tl), planned(before, 0, card_part(CARD_DATA), {name: n for n, name in NAMES.items()}))
        self.assertEqual(tl.GetEndFrame(), 798)
        self.assertEqual(sorted((i.start, i.end, i.name) for i in tl.GetItemListInTrack("video", 1))[:2],
                         [(0, 60, CARD_CLIP), (60, 228, FTS)])
        self.assertIs(project.current, other)

    def test_the_sound_is_faster_than_slow_from_1764_and_linked_to_the_picture(self):
        tl, _, project = tue_setup()
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        sound = next(i for i in tl.GetItemListInTrack("audio", 1) if i.start == 0)
        picture = next(i for i in tl.GetItemListInTrack("video", 1) if i.start == 0)
        self.assertEqual((sound.end, sound.name, sound.left), (60, FTS, 1764))
        self.assertIn(([picture, sound], True), tl.links)

    def test_the_fade_in_moves_from_the_first_section_to_the_card(self):
        tl, _, project = tue_setup()
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        sounds = sorted(tl.GetItemListInTrack("audio", 1), key=lambda i: i.start)
        self.assertEqual(sounds[0].fades, {"FadeIn": 6, "FadeOut": 0})
        self.assertEqual(((sounds[1].start, sounds[1].left), sounds[1].fades), ((60, 1824), {"FadeIn": 0, "FadeOut": 0.0}))
        self.assertEqual(sounds[-1].fades, {"FadeIn": 0.0, "FadeOut": 12.0})
        picture = next(i for i in tl.GetItemListInTrack("video", 1) if i.start == 0)
        self.assertEqual(picture.fades, {"FadeIn": 0.0, "FadeOut": 0.0})

    def test_the_cards_sound_takes_the_first_sections_volume_eq_and_plugins(self):
        tl, _, project = tue_setup()
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        sounds = sorted(tl.GetItemListInTrack("audio", 1), key=lambda i: i.start)
        self.assertEqual(sounds[1].pasted, [([FTS], {"allAudioAttributes": True})])
        self.assertEqual(sounds[0].attributes, {"AudioVolume": -3.0, "AudioEqualizer": "low cut"})

    def test_a_picture_fade_in_on_the_first_section_moves_to_the_card(self):
        timeline = tue_timeline()
        timeline.tracks[("video", 1)][0].fades["FadeIn"] = 8
        tl, _, project = tue_setup(timeline)
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        pictures = sorted(tl.GetItemListInTrack("video", 1), key=lambda i: i.start)
        self.assertEqual((pictures[0].fades["FadeIn"], pictures[1].fades["FadeIn"]), (8, 0))

    def test_the_question_is_a_headline_at_its_y_with_no_fade_in(self):
        tl, _, project = tue_setup()
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        question = next(i for i in tl.GetItemListInTrack("video", 5) if i.start == 0)
        inputs = question.tool.inputs
        self.assertEqual((question.end, inputs["StyledText"], inputs["Center"]),
                         (60, "Which one's\nyour favourite?", {1: 0.5, 2: 0.87, 3: 0.0}))
        self.assertAlmostEqual(inputs["Size"], 0.135 * 0.72)
        self.assertEqual(question.fades, {"FadeIn": 0, "FadeOut": 3})

    def test_the_backup_is_made_first_from_the_timeline_as_it_was(self):
        tl, _, project = tue_setup()
        before = rows(tl)
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        backup = next(t for t in project.timelines if t.GetName() == TUE_BACKUP)
        self.assertEqual(rows(backup), before)
        backups = project.media_pool.GetRootFolder().subs[0].subs[0]
        self.assertEqual([c.GetName() for c in backups.GetClipList()], [TUE_BACKUP])

    def test_dry_run_changes_nothing(self):
        tl, _, project = tue_setup()
        before = rows(tl)
        self.assertFalse(add_card(project, CARD_DATA, STYLES, dry_run=True))
        self.assertEqual(rows(tl), before)
        self.assertEqual([t.GetName() for t in project.timelines], [TUE, "R-3 Fri - Old Jack"])

    def test_a_second_run_skips(self):
        tl, _, project = tue_setup()
        add_card(project, CARD_DATA, STYLES, dry_run=False)
        after = rows(tl)
        self.assertFalse(add_card(project, CARD_DATA, STYLES, dry_run=False))
        self.assertEqual(rows(tl), after)

    def test_checks_stop_before_anything(self):
        cases = {"first section slipped": (tue_timeline(first_left=1800), tue_root(), "music would jump"),
                 "first section isn't Faster Than Slow": (tue_timeline(first_sound="Seasons_Vertical.mp4"), tue_root(),
                                                          "music would jump"),
                 "no card clip": (tue_timeline(), tue_root(card=False), "favourite_card.py make")}
        for case, (tl, root, says) in cases.items():
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp, mock.patch("favourite_card.VIDEOS", Path(tmp)):
                _, _, project = tue_setup(tl, root=root)
                before = rows(tl)
                with self.assertRaises(SystemExit) as stop:
                    add_card(project, CARD_DATA, STYLES, dry_run=False)
                self.assertIn("Nothing was changed", str(stop.exception.code))
                self.assertIn(says, str(stop.exception.code))
                self.assertEqual(rows(tl), before)
                self.assertEqual(len(project.timelines), 2)  # no backup made

    def test_a_timeline_that_differs_from_its_backup_stops(self):
        old = tue_timeline(TUE_BACKUP)
        old.tracks[("video", 6)][0].end = 700
        tl, _, project = tue_setup(backup=old)
        before = rows(tl)
        with self.assertRaises(SystemExit) as stop:
            add_card(project, CARD_DATA, STYLES, dry_run=False)
        self.assertIn("(before card)", str(stop.exception.code))
        self.assertEqual(rows(tl), before)

    def test_a_refused_move_stops_naming_the_backup(self):
        tl, _, project = tue_setup()
        tl.MoveItems = lambda items, position, move_linked=True: False
        with self.assertRaises(SystemExit) as stop:
            add_card(project, CARD_DATA, STYLES, dry_run=False)
        self.assertIn("wouldn't move", str(stop.exception.code))
        self.assertIn("Backups", str(stop.exception.code))

    def test_a_run_after_a_stopped_run_stops(self):
        tl, _, project = tue_setup()
        tl.refuse_titles = True
        with self.assertRaises(SystemExit):
            add_card(project, CARD_DATA, STYLES, dry_run=False)
        tl.refuse_titles = False
        half = rows(tl)
        with self.assertRaises(SystemExit) as stop:
            add_card(project, CARD_DATA, STYLES, dry_run=False)
        self.assertIn("(before card)", str(stop.exception.code))
        self.assertEqual(rows(tl), half)

    def test_locked_tracks_are_unlocked_for_the_run_and_locked_again(self):
        tl, _, project = tue_setup()
        tl.locked = {("video", 1), ("video", 5), ("audio", 1), ("video", 9)}
        self.assertTrue(add_card(project, CARD_DATA, STYLES, dry_run=False))
        self.assertEqual(spans(tl, "video", 9), [(750, 798)])
        self.assertEqual(tl.locked, {("video", 1), ("video", 5), ("audio", 1), ("video", 9)})


@unittest.skipUnless(HAS_FFMPEG, "needs ffmpeg")
class CardClip(unittest.TestCase):
    def test_write_clip_can_be_60_frames_with_no_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.mp4"
            write_clip(Image.new("RGB", (1080, 1920), (10, 20, 30)), path, frames=60)
            probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                    "stream=codec_type,r_frame_rate,nb_read_frames", "-of", "csv=p=0", str(path)],
                                   capture_output=True, text=True).stdout.split()
            self.assertEqual(probe, ["video,24/1,60"])


if __name__ == "__main__":
    unittest.main()
