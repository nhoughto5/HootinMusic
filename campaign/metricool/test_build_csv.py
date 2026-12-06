"""Tests for build_csv.py. Run from the repo root:  python -m unittest discover -s campaign/metricool -v"""

import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build_csv

POSTS_TOML = '''
[release]
date = 2027-03-05
ep_title = "Muffin Music"
link = "https://distrokid.com/hyperfollow/hootin/muffin-music"
time = "18:00"

[[week]]
week = -6
focus = "Warm-up"
hashtags = "#newmusic"
load = "kickoff"

[[week.post]]
day = "Mon"
name = "Coming soon"
type = "image"
clip_url = "https://drive.google.com/file/d/IMG/view"
title = "New music, coming soon | Hootin"
caption = """
It's been quiet here for a while.

[EP TITLE]. Coming soon.
"""

[[week.post]]
day = "Wed"
name = "Nearly there"
type = "image"
clip_url = "https://drive.google.com/file/d/IMG/view"
title = "Nearly there | Hootin"
caption = """
Nearly here.

[EP TITLE]. Coming soon.
"""

[[week]]
week = -5
focus = "The story"
hashtags = "#newmusic"

[[week.post]]
day = "Mon"
name = "The story"
clip_url = "https://drive.google.com/file/d/VID/view"
title = "Four new songs | Hootin"
caption = """
[EP TITLE], out [DATE]. Pre-save: [LINK]
"""
'''


def run(args, toml=POSTS_TOML):
    """build_csv.main() over toml, in a temp dir: (stdout, stderr, {csv name: rows as dicts}, exit code)."""
    with tempfile.TemporaryDirectory() as tmp:
        here = Path(tmp)
        (here / "posts.toml").write_text(toml, encoding="utf-8")
        out, err, code = io.StringIO(), io.StringIO(), 0
        with mock.patch.object(build_csv, "POSTS", here / "posts.toml"), mock.patch.object(build_csv, "HERE", here), \
                mock.patch.object(sys, "argv", ["build_csv.py", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                build_csv.main()
            except SystemExit as stop:
                code = stop.code if isinstance(stop.code, int) else 1
        files = {}
        for path in sorted(here.glob("*.csv")):
            with path.open(encoding="utf-8-sig", newline="") as f:
                files[path.name] = list(csv.DictReader(f))
        return out.getvalue(), err.getvalue(), files, code


class Kickoff(unittest.TestCase):
    def test_the_default_build_leaves_the_kickoff_week_out(self):
        out, _, files, code = run([])
        self.assertEqual(code, 0)
        rows = files["metricool-import.csv"]
        self.assertEqual([r["Date"] for r in rows], ["2027-01-25", "2027-01-25"])  # R-5 Mon only
        self.assertIn("R-6 Mon", out)
        self.assertIn("--kickoff", out)

    def test_kickoff_builds_only_the_kickoff_week(self):
        _, _, files, _ = run(["--kickoff"])
        self.assertEqual(list(files), ["metricool-kickoff.csv"])
        rows = files["metricool-kickoff.csv"]
        self.assertEqual(sorted({r["Date"] for r in rows}), ["2027-01-18", "2027-01-20"])
        self.assertEqual(len(rows), 4)
        self.assertEqual({(r["Youtube"], r["Draft"]) for r in rows}, {("false", "false")})
        self.assertEqual({r["Instagram Post Type"] for r in rows if r["Instagram"] == "true"}, {"POST"})

    def test_kickoff_test_is_the_first_warm_up_post_as_a_draft(self):
        _, _, files, _ = run(["--kickoff", "--test"])
        rows = files["metricool-test.csv"]
        self.assertEqual({(r["Date"], r["Draft"]) for r in rows}, {("2027-01-18", "true")})

    def test_test_alone_is_still_the_first_clip(self):
        _, _, files, _ = run(["--test"])
        self.assertEqual({r["Date"] for r in files["metricool-test.csv"]}, {"2027-01-25"})

    def test_load_must_be_kickoff(self):
        _, err, files, code = run([], POSTS_TOML.replace('load = "kickoff"', 'load = "kick-off"'))
        self.assertNotEqual(code, 0)
        self.assertIn("load", err)
        self.assertEqual(files, {})

    def test_kickoff_with_no_kickoff_week_stops(self):
        _, err, files, code = run(["--kickoff"], POSTS_TOML.replace('load = "kickoff"\n', ""))
        self.assertNotEqual(code, 0)
        self.assertIn('No week has load = "kickoff"', err)
        self.assertEqual(files, {})


if __name__ == "__main__":
    unittest.main()
