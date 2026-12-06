"""Tests for cover_media.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import os
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageCms, ImageDraw, ImageFont, ImageStat

import cover_media
from cover_media import (LINES, background_frame, coming_soon_frame, cover_frame, load_font, thumbnail_frame, write_clip,
                         write_coming_soon)

with (Path(__file__).resolve().parent / "text-styles.toml").open("rb") as f:
    STYLES = tomllib.load(f)
WINDOWS_FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"


class Frames(unittest.TestCase):
    def setUp(self):
        self.art = Image.new("RGB", (300, 300), (200, 120, 100))

    def test_background_fills_the_frame_and_is_darker(self):
        frame = background_frame(self.art)
        self.assertEqual(frame.size, (1080, 1920))
        self.assertLess(ImageStat.Stat(frame).mean[0], 200 * 0.5)

    def test_cover_and_thumbnail_sizes(self):
        self.assertEqual(cover_frame(self.art).size, (1080, 1080))
        thumb = thumbnail_frame(self.art)
        self.assertEqual(thumb.size, (1280, 720))
        self.assertEqual(thumb.getpixel((640, 360)), (200, 120, 100))  # the sharp cover sits in the middle
        self.assertLess(thumb.getpixel((20, 360))[0], 200 * 0.5)  # the blurred, darkened cover fills the sides


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class Clip(unittest.TestCase):
    def test_write_clip_is_48_frames_with_no_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.mp4"
            write_clip(Image.new("RGB", (1080, 1080), (10, 20, 30)), path)
            probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                    "stream=codec_type,r_frame_rate,nb_read_frames", "-of", "csv=p=0", str(path)],
                                   capture_output=True, text=True).stdout.split()
            self.assertEqual(probe, ["video,24/1,48"])


@unittest.skipUnless((WINDOWS_FONTS / "georgiaz.ttf").exists() and (WINDOWS_FONTS / "bahnschrift.ttf").exists(),
                     "needs Windows fonts")
class ComingSoon(unittest.TestCase):
    def setUp(self):
        self.art = Image.new("RGB", (300, 300), (200, 120, 100))

    def test_coming_soon_is_4_by_5_with_the_cover_in_the_lower_middle(self):
        frame = coming_soon_frame(self.art, STYLES)
        self.assertEqual(frame.size, (1080, 1350))
        self.assertEqual(frame.getpixel((540, 824)), (200, 120, 100))  # the sharp cover, centred in its box
        self.assertLess(frame.getpixel((20, 1330))[0], 200 * 0.5)  # the blurred, darkened cover around it

    def test_orange_headline_and_white_lines_sit_above_the_cover(self):
        frame = coming_soon_frame(self.art, STYLES)
        top = frame.crop((0, 0, 1080, 380))
        orange = sum(1 for p in top.getdata() if abs(p[0] - 0xff) < 20 and abs(p[1] - 0xa3) < 25 and p[2] < 110)
        white = sum(1 for p in top.getdata() if min(p) > 235)
        self.assertGreater(orange, 2000)  # "Muffin Music"
        self.assertGreater(white, 1500)  # "Coming soon" and the website

    def test_nothing_but_background_in_the_strips_the_grid_crops(self):
        frame = coming_soon_frame(self.art, STYLES)
        for box in ((0, 0, 34, 1350), (1046, 0, 1080, 1350)):
            self.assertLess(max(max(p) for p in frame.crop(box).getdata()), 120)  # no text, no sharp cover

    def test_the_website_line_matches_the_clips(self):
        from end_cards import WEBSITE  # here, not at the top: end_cards imports cover_media
        self.assertEqual([words for _, words, _ in LINES], ["Muffin Music", "Coming soon", WEBSITE])

    def test_fonts_load_with_their_variation(self):
        def ink(font):
            img = Image.new("L", (700, 100), 0)
            ImageDraw.Draw(img).text((10, 10), "Coming soon", font=font, fill=255)
            return sum(1 for p in img.getdata() if p > 128)

        self.assertEqual(load_font(STYLES["headline"]).size, 104)
        line = load_font(STYLES["line"])
        self.assertEqual(line.size, 58)
        regular = ImageFont.truetype(str(WINDOWS_FONTS / "bahnschrift.ttf"), 58)  # the variable font's default
        self.assertGreater(ink(line), ink(regular))  # SemiBold is heavier

    def test_write_coming_soon_keeps_the_arts_colour_profile(self):
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        self.art.info["icc_profile"] = profile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.jpg"
            write_coming_soon(self.art, path, STYLES)
            with Image.open(path) as saved:
                self.assertEqual((saved.format, saved.size, saved.info.get("icc_profile")), ("JPEG", (1080, 1350), profile))

    def test_coming_soon_flag_writes_only_the_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            art = Path(tmp) / "art.jpg"
            self.art.save(art)
            with mock.patch.object(cover_media, "IMAGES", Path(tmp)), mock.patch.object(cover_media, "ART", art):
                cover_media.main(["--coming-soon"])
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["art.jpg", "coming-soon.jpg"])


class MissingFont(unittest.TestCase):  # no skip: needs no fonts
    def test_a_missing_font_stops_and_names_it(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(SystemExit) as stop:
                load_font(STYLES["headline"], Path(empty))
        self.assertIn("georgiaz.ttf", str(stop.exception.code))


if __name__ == "__main__":
    unittest.main()
