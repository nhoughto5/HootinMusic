"""Tests for banners.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import tempfile
import tomllib
import unittest
from pathlib import Path

from PIL import Image, ImageCms, ImageStat

from banners import (FACEBOOK, FACEBOOK_PHONE, HORIZONTAL, SHADE, YOUTUBE, YOUTUBE_BAND, YOUTUBE_SAFE, banner_stills,
                     cover_box, even_out, facebook_banner, sky, still_band, to_srgb, write_banners, youtube_banner)
from build_timelines import POSTS, VIDEOS
from favourite_card import song_stills
from test_favourite_card import LABELS, r1_tue

with POSTS.open("rb") as f:
    DATA = tomllib.load(f)
COVER = (200, 120, 100)
NIGHT = (60, 100, 180)  # the art's top eighth, its sky
COLOURS = [(220, 40, 40), (40, 200, 60), (40, 70, 220), (200, 200, 200)]  # one still per song, in song order


def art_with_sky():
    art = Image.new("RGB", (400, 400), COVER)
    art.paste(NIGHT, (0, 0, 400, 50))
    return art


def stills():
    return [(label, Image.new("RGB", (1920, 1080), colour)) for label, colour in zip(LABELS, COLOURS)]


def on_the_blue(pixel, art, tolerance=8):
    """Whether pixel lies on the one-colour ramp, from SHADE up to the art's sky at 80%."""
    top = [round(c * 0.8) for c in sky(art)]
    t = (pixel[2] - SHADE[2]) / (top[2] - SHADE[2])
    return all(abs(p - (s + t * (w - s))) <= tolerance for p, s, w in zip(pixel, SHADE, top))


def inside(box, area):
    return area[0] <= box[0] and area[1] <= box[1] and box[2] <= area[2] and box[3] <= area[3]


class Layout(unittest.TestCase):
    def setUp(self):
        self.art = art_with_sky()
        self.youtube = youtube_banner(self.art, stills())
        self.facebook = facebook_banner(self.art, stills())

    def test_sizes(self):
        self.assertEqual(self.youtube.size, YOUTUBE)
        self.assertEqual(self.facebook.size, FACEBOOK)

    def test_the_cover_sits_sharp_in_the_middle_of_the_band(self):
        for image, band in ((self.youtube, YOUTUBE_BAND), (self.facebook, (0, 0) + FACEBOOK)):
            box = cover_box(image.size, band)
            self.assertAlmostEqual((box[0] + box[2]) / 2, image.width / 2, delta=1)
            self.assertAlmostEqual((box[1] + box[3]) / 2, (band[1] + band[3]) / 2, delta=1)
            self.assertEqual(box[3] - box[1], round((band[3] - band[1]) * 0.88))  # room around it
            self.assertEqual(image.getpixel(((box[0] + box[2]) // 2, box[3] - 20)), COVER)

    def test_the_cover_is_where_every_screen_shows_it(self):
        self.assertTrue(inside(cover_box(YOUTUBE, YOUTUBE_BAND), YOUTUBE_SAFE))
        self.assertTrue(inside(cover_box(FACEBOOK, (0, 0) + FACEBOOK), FACEBOOK_PHONE))

    def test_everything_but_the_cover_is_one_blue(self):
        middle = (YOUTUBE_BAND[1] + YOUTUBE_BAND[3]) // 2
        for x, y in ((10, middle), (700, middle), (1900, middle), (2550, middle), (1280, 60), (1280, 1400)):
            self.assertTrue(on_the_blue(self.youtube.getpixel((x, y)), self.art), (x, y, self.youtube.getpixel((x, y))))
        for x, y in ((10, 312), (300, 600), (1350, 20), (1630, 312)):
            self.assertTrue(on_the_blue(self.facebook.getpixel((x, y)), self.art), (x, y, self.facebook.getpixel((x, y))))


class Band(unittest.TestCase):
    def test_two_stills_either_side_of_the_cover_in_song_order(self):
        width, height = YOUTUBE[0], 423
        left, _, right, _ = cover_box((width, height), (0, 0, width, height))
        band = still_band(art_with_sky(), stills(), (width, height), left, right)
        for x, colour in zip((10, left - 10, right + 10, width - 10), COLOURS):
            got = band.getpixel((x, height // 2))
            if len(set(colour)) == 1:
                self.assertLess(max(got) - min(got), 4, (x, got))  # the grey still stays grey
            else:
                self.assertEqual(got.index(max(got)), colour.index(max(colour)), (x, got))

    def test_even_out_brings_each_still_to_the_same_brightness(self):
        def mean(image):
            return ImageStat.Stat(image.convert("L")).mean[0]
        self.assertAlmostEqual(mean(even_out(Image.new("RGB", (8, 8), (40, 40, 40)))), 80, delta=2)
        self.assertAlmostEqual(mean(even_out(Image.new("RGB", (8, 8), (160, 160, 160)))), 80, delta=2)
        self.assertAlmostEqual(mean(even_out(Image.new("RGB", (8, 8), (10, 10, 10)))), 25, delta=2)  # at most 2.5x brighter
        self.assertAlmostEqual(mean(even_out(Image.new("RGB", (8, 8), (250, 250, 250)))), 125, delta=2)  # at most half

    def test_sky_is_the_arts_top_eighth(self):
        self.assertEqual(sky(art_with_sky()), NIGHT)


class Stills(unittest.TestCase):
    def test_the_favourite_cards_moments_from_the_wide_videos(self):
        post = r1_tue()
        got = banner_stills(post, DATA["videos"])
        card = song_stills(post, DATA["videos"])
        self.assertEqual([name for name, _, _ in got], LABELS)
        self.assertEqual([at for _, _, at in got], [at for _, _, at in card])
        self.assertEqual([path for _, path, _ in got], [VIDEOS / "Horizontal" / HORIZONTAL[name] for name in LABELS])

    @unittest.skipUnless((VIDEOS / "Horizontal").is_dir(), "needs the videos")
    def test_the_wide_videos_are_there(self):
        for name in LABELS:
            self.assertTrue((VIDEOS / "Horizontal" / HORIZONTAL[name]).is_file(), name)


class Writing(unittest.TestCase):
    def test_to_srgb_converts_a_profiled_art_and_drops_the_profile(self):
        art = Image.new("RGB", (8, 8), COVER)
        art.info["icc_profile"] = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        converted = to_srgb(art)
        self.assertNotIn("icc_profile", converted.info)
        self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(converted.getpixel((4, 4)), COVER)))
        self.assertEqual(to_srgb(Image.new("RGB", (8, 8), COVER)).getpixel((4, 4)), COVER)

    def test_write_banners_writes_both_jpegs(self):
        with tempfile.TemporaryDirectory() as tmp:
            youtube, facebook = write_banners(art_with_sky(), stills(), Path(tmp))
            self.assertEqual((youtube.name, facebook.name), ("banner-youtube.jpg", "banner-facebook.jpg"))
            for path, size in ((youtube, YOUTUBE), (facebook, FACEBOOK)):
                with Image.open(path) as image:
                    self.assertEqual((image.format, image.size), ("JPEG", size))
                    self.assertNotIn("icc_profile", image.info)
            self.assertLess(youtube.stat().st_size, 6 * 1024 * 1024)  # YouTube's limit


if __name__ == "__main__":
    unittest.main()
