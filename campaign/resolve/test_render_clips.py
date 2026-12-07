"""Tests for render_clips.py. Run from the repo root:  python -m unittest discover -s campaign/resolve -v"""

import os
import struct
import tempfile
import unittest
from pathlib import Path

from render_clips import (AUDIO_LIMIT, DRIVE, RENDERS, VIDEO_LIMIT, audio_command, deliver, drive_name, moov_first,
                          problems, render_settings)

FRAMES = 416


def good_probe(frames=FRAMES):
    """ffprobe's answer for a clip that's ready for Metricool."""
    return {"streams": [
        {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920, "pix_fmt": "yuv420p",
         "avg_frame_rate": "24/1", "nb_frames": str(frames), "bit_rate": "11800000", "start_time": "0.000000"},
        {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2,
         "bit_rate": "127600", "start_time": "0.000000"}]}


def with_stream(kind, **changes):
    probe = good_probe()
    for stream in probe["streams"]:
        if stream["codec_type"] == kind:
            stream.update(changes)
    return probe


def atom(kind, body=b""):
    return struct.pack(">I", 8 + len(body)) + kind + body


class Names(unittest.TestCase):
    def test_drive_file_is_named_after_the_timeline(self):
        self.assertEqual(drive_name("R-5 Mon - The story"), "R-5 Mon - The story.mp4")

    def test_finished_clips_go_in_google_drive_and_renders_stay_out_of_it(self):
        self.assertEqual(DRIVE.name, "GoogleDriveSync")
        self.assertEqual(RENDERS.parent.name, "videos")  # never committed, never synced


class Settings(unittest.TestCase):
    def test_whole_timeline_tall_24fps(self):
        settings = render_settings(Path("E:/x/renders"), "R Mon - This Friday")
        self.assertEqual(settings["SelectAllFrames"], True)
        self.assertEqual((settings["FormatWidth"], settings["FormatHeight"]), (1080, 1920))
        self.assertEqual(settings["FrameRate"], 24.0)
        self.assertEqual(settings["TargetDir"], str(Path("E:/x/renders")))
        self.assertEqual(settings["CustomName"], "R Mon - This Friday")
        self.assertTrue(settings["ExportVideo"] and settings["ExportAudio"])
        self.assertEqual(settings["AudioSampleRate"], 48000)

    def test_picture_quality_is_left_to_resolve_whose_api_refuses_a_bitrate(self):
        self.assertNotIn("VideoQuality", render_settings(Path("E:/x"), "x"))


class Sound(unittest.TestCase):
    def test_picture_is_copied_and_only_the_sound_is_reencoded_to_aac_under_128k(self):
        command = audio_command(Path("in.mp4"), Path("out.mp4"))
        self.assertEqual(command[0], "ffmpeg")
        self.assertEqual(command[command.index("-c:v") + 1], "copy")
        self.assertEqual(command[command.index("-c:a") + 1], "aac")
        rate = command[command.index("-b:a") + 1]
        self.assertTrue(rate.endswith("k"))
        # ffmpeg's AAC overshoots its target, by up to 6% on these clips (120k gave R-5 Mon 127), so aim lower
        self.assertLessEqual(int(rate[:-1]) * 1000 * 1.06, AUDIO_LIMIT)
        self.assertEqual(command[command.index("-ar") + 1], "48000")
        self.assertIn("+faststart", command[command.index("-movflags") + 1])
        self.assertEqual(command[-1], "out.mp4")


class Checks(unittest.TestCase):
    def test_a_clip_ready_for_metricool_has_no_problems(self):
        self.assertEqual(problems(good_probe(), FRAMES), [])

    def test_a_timecode_track_beside_the_picture_and_sound_is_a_problem(self):
        probe = good_probe()
        probe["streams"].append({"codec_type": "data", "codec_tag_string": "tmcd"})
        self.assertTrue(problems(probe, FRAMES))

    def test_sound_over_128k_is_a_problem(self):
        self.assertTrue(problems(with_stream("audio", bit_rate=str(AUDIO_LIMIT + 1)), FRAMES))

    def test_sound_that_isnt_aac_is_a_problem(self):
        self.assertTrue(problems(with_stream("audio", codec_name="pcm_s16le"), FRAMES))

    def test_picture_over_metas_25_megabits_is_a_problem(self):
        self.assertTrue(problems(with_stream("video", bit_rate=str(VIDEO_LIMIT + 1)), FRAMES))
        self.assertEqual(problems(with_stream("video", bit_rate=str(VIDEO_LIMIT)), FRAMES), [])

    def test_wrong_size_is_a_problem(self):
        self.assertTrue(problems(with_stream("video", width=1920, height=1080), FRAMES))

    def test_a_missing_frame_is_a_problem(self):
        self.assertTrue(problems(good_probe(FRAMES - 1), FRAMES))

    def test_ten_bit_or_422_picture_is_a_problem(self):
        self.assertTrue(problems(with_stream("video", pix_fmt="yuv422p10le"), FRAMES))

    def test_sound_starting_late_is_a_problem(self):
        self.assertTrue(problems(with_stream("audio", start_time="0.090000"), FRAMES))

    def test_no_sound_at_all_is_a_problem(self):
        probe = good_probe()
        probe["streams"] = probe["streams"][:1]
        self.assertTrue(problems(probe, FRAMES))


class Files(unittest.TestCase):
    def test_moov_before_mdat_is_fast_start(self):
        with tempfile.TemporaryDirectory() as folder:
            fast, slow = Path(folder, "fast.mp4"), Path(folder, "slow.mp4")
            fast.write_bytes(atom(b"ftyp", b"isom") + atom(b"moov", b"x" * 20) + atom(b"mdat", b"y" * 50))
            slow.write_bytes(atom(b"ftyp", b"isom") + atom(b"mdat", b"y" * 50) + atom(b"moov", b"x" * 20))
            self.assertTrue(moov_first(fast))
            self.assertFalse(moov_first(slow))

    def test_delivering_over_an_existing_clip_keeps_the_same_file_so_its_drive_link_works(self):
        with tempfile.TemporaryDirectory() as folder:
            new, final = Path(folder, "new.mp4"), Path(folder, "R Mon - This Friday.mp4")
            final.write_bytes(b"old clip")
            before = os.stat(final).st_ino
            new.write_bytes(b"new clip, longer")
            deliver(new, final)
            self.assertEqual(final.read_bytes(), b"new clip, longer")
            self.assertEqual(os.stat(final).st_ino, before)

    def test_delivering_a_new_clip_creates_it(self):
        with tempfile.TemporaryDirectory() as folder:
            new, final = Path(folder, "new.mp4"), Path(folder, "drive", "R Fri - Out now.mp4")
            final.parent.mkdir()
            new.write_bytes(b"clip")
            deliver(new, final)
            self.assertEqual(final.read_bytes(), b"clip")


if __name__ == "__main__":
    unittest.main()
