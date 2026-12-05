"""Tests for cover_media.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageStat

from cover_media import background_frame, cover_frame, thumbnail_frame, write_clip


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


if __name__ == "__main__":
    unittest.main()
