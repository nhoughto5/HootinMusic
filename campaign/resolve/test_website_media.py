"""Tests for website_media.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from website_media import make_clip

BLUE, GREEN = (0x30, 0x60, 0xC0), (0x30, 0xC0, 0x60)
PAPER = (0xF0, 0xE5, 0xD4)


def close(got, want, within=8):
    return all(abs(a - b) <= within for a, b in zip(got, want))


def synth(path, segments):
    """A 1180x2556, 60 fps stand-in for the phone recording: each (color, seconds) in turn, with red boxes where
    the phone's clock bar (y 0-180) and Safari's bar (y 2060 down) sit."""
    sources = ";".join(f"color=c=0x{r:02x}{g:02x}{b:02x}:s=1180x2556:r=60:d={secs}[s{n}]"
                       for n, ((r, g, b), secs) in enumerate(segments))
    joined = "".join(f"[s{n}]" for n in range(len(segments)))
    graph = (f"{sources};{joined}concat=n={len(segments)}:v=1:a=0,"
             "drawbox=x=0:y=0:w=1180:h=180:color=red:t=fill,drawbox=x=0:y=2060:w=1180:h=496:color=red:t=fill[out0]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", graph, "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(path)], check=True)


def frame_at(path, n, out):
    """Frame n of a clip, as an RGB image."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vf", f"select=eq(n\\,{n})",
                    "-frames:v", "1", str(out)], check=True)
    return Image.open(out).convert("RGB")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class Clip(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_clip_is_192_frames_tall_24fps_and_silent(self):
        source, clip = self.dir / "s.mp4", self.dir / "c.mp4"
        synth(source, [(BLUE, 3)])
        make_clip(source, clip)
        probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                "stream=codec_type,width,height,r_frame_rate,nb_read_frames", "-of", "csv=p=0",
                                str(clip)], capture_output=True, text=True).stdout.split()
        self.assertEqual(probe, ["video,1080,1920,24/1,192"])

    def test_bars_are_gone_and_bands_are_the_site_background(self):
        source, clip = self.dir / "s.mp4", self.dir / "c.mp4"
        synth(source, [(BLUE, 3)])
        make_clip(source, clip)
        for n in (24, 191):
            frame = frame_at(clip, n, self.dir / f"f{n}.png")
            self.assertFalse(any(r > 150 and g < 100 and b < 100 for r, g, b in frame.getdata()), f"red in frame {n}")
            for xy in ((540, 10), (540, 1910)):
                self.assertTrue(close(frame.getpixel(xy), PAPER, 6), f"{frame.getpixel(xy)} at {xy}")
            self.assertTrue(close(frame.getpixel((540, 960)), BLUE), frame.getpixel((540, 960)))

    def test_the_whole_recording_plays_in_6_seconds_then_holds(self):
        # Green starts 2/3 of the way through the source, so at 4 s of the 6: frame 96
        source, clip = self.dir / "s.mp4", self.dir / "c.mp4"
        synth(source, [(BLUE, 2), (GREEN, 1)])
        make_clip(source, clip)
        for n, want in ((90, BLUE), (102, GREEN), (191, GREEN)):
            got = frame_at(clip, n, self.dir / f"f{n}.png").getpixel((540, 960))
            self.assertTrue(close(got, want), f"frame {n}: {got}")


if __name__ == "__main__":
    unittest.main()
