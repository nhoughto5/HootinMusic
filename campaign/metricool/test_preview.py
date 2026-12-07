"""Tests for preview.py's photo posts. Run from the repo root:  python -m unittest discover -s campaign/metricool -v"""

import html
import http.server
import json
import re
import tempfile
import threading
import time
import tomllib
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import preview

PHOTO = {"day": "Mon", "name": "Coming soon", "type": "image", "image": "coming-soon.jpg", "clip_url": ""}


class PhotoPosts(unittest.TestCase):
    def test_a_photo_post_shows_its_image_from_campaign_images(self):
        status, page = preview.render_clip(PHOTO, {})
        self.assertIn('src="/images/coming-soon.jpg"', page)
        self.assertNotIn("No clip instructions yet", page)
        self.assertEqual(status, "todo")  # still not ready: Metricool needs the Drive link

    def test_a_missing_image_says_so(self):
        _, page = preview.render_clip({**PHOTO, "image": "nope.jpg"}, {})
        self.assertIn("nope.jpg isn't in campaign/images/", page)
        self.assertNotIn("<img", page.split("thumb")[-1])

    def test_image_file_stays_inside_campaign_images(self):
        self.assertEqual(preview.image_file("coming-soon.jpg"), (preview.IMAGES / "coming-soon.jpg").resolve())
        self.assertIsNone(preview.image_file("../metricool/posts.toml"))
        self.assertIsNone(preview.image_file("nope.jpg"))

    def test_the_server_sends_the_image(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), preview.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            with urllib.request.urlopen(f"{base}/images/coming-soon.jpg") as reply:
                self.assertEqual((reply.status, reply.headers["Content-Type"]), (200, "image/jpeg"))
                self.assertEqual(reply.read(), (preview.IMAGES / "coming-soon.jpg").read_bytes())
            with self.assertRaises(urllib.error.HTTPError) as missing:
                urllib.request.urlopen(f"{base}/images/..%2Fmetricool%2Fposts.toml")
            self.assertEqual(missing.exception.code, 404)
        finally:
            server.shutdown()
            server.server_close()


CLIP_POST = {"day": "Mon", "name": "This Friday", "clip_url": "", "clip": {
    "parts": [{"video": "Faster Than Slow", "start": "1:16", "end": "1:23"}],
    "steps": ["Cut the chorus."]}}


class RenderedClips(unittest.TestCase):
    """The finished clip from GoogleDriveSync/, next to the captions."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.drive, preview.DRIVE = preview.DRIVE, Path(self.folder.name, "GoogleDriveSync")
        preview.DRIVE.mkdir()
        Path(self.folder.name, "outside.mp4").write_bytes(b"not a clip")

    def tearDown(self):
        preview.DRIVE = self.drive
        self.folder.cleanup()

    def test_named_like_its_timeline(self):
        self.assertEqual(preview.rendered_name({"week": 0}, CLIP_POST), "R Mon - This Friday.mp4")
        self.assertEqual(preview.rendered_name({"week": -5}, {"day": "Mon", "name": "The story"}),
                         "R-5 Mon - The story.mp4")
        self.assertEqual(preview.rendered_name({"week": 1}, {"day": "Fri", "name": "Thank you"}),
                         "R+1 Fri - Thank you.mp4")

    def test_a_rendered_clip_plays_first_and_the_plan_folds_away_under_it(self):
        (preview.DRIVE / "R Mon - This Friday.mp4").write_bytes(b"clip")
        _, page = preview.render_clip(CLIP_POST, {}, "R Mon - This Friday.mp4")
        player = page.index('src="/rendered/R%20Mon%20-%20This%20Friday.mp4')
        plan = page.index('<details class="plan">')
        self.assertLess(player, plan)
        self.assertLess(plan, page.index("Cut the chorus."))

    def test_without_a_render_the_plan_shows_as_before(self):
        _, page = preview.render_clip(CLIP_POST, {}, "R Mon - This Friday.mp4")
        self.assertNotIn("/rendered/", page)
        self.assertNotIn('<details class="plan">', page)
        self.assertIn("Cut the chorus.", page)

    def test_a_photo_post_has_no_render(self):
        (preview.DRIVE / "R-6 Mon - Coming soon.mp4").write_bytes(b"clip")
        _, page = preview.render_clip(PHOTO, {}, "R-6 Mon - Coming soon.mp4")
        self.assertNotIn("/rendered/", page)

    def test_rerendering_changes_the_page_so_it_reloads(self):
        before = preview.version()
        time.sleep(0.02)
        (preview.DRIVE / "R Mon - This Friday.mp4").write_bytes(b"clip")
        self.assertNotEqual(preview.version(), before)

    def test_the_server_sends_a_rendered_clip_in_pieces_and_nothing_outside_its_folder(self):
        (preview.DRIVE / "R Mon - This Friday.mp4").write_bytes(b"0123456789")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), preview.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}/rendered/"
            ask = urllib.request.Request(base + "R%20Mon%20-%20This%20Friday.mp4", headers={"Range": "bytes=2-5"})
            with urllib.request.urlopen(ask) as reply:
                self.assertEqual((reply.status, reply.headers["Content-Type"]), (206, "video/mp4"))
                self.assertEqual(reply.read(), b"2345")
            with self.assertRaises(urllib.error.HTTPError) as outside:
                urllib.request.urlopen(base + "..%2Foutside.mp4")
            self.assertEqual(outside.exception.code, 404)
        finally:
            server.shutdown()
            server.server_close()


class Cues(unittest.TestCase):
    def test_a_cue_carries_its_y(self):
        with (preview.bc.HERE / "posts.toml").open("rb") as f:
            file = tomllib.load(f)["videos"].get("Faster Than Slow")
        if not file or not (preview.VIDEOS / file).is_file():
            self.skipTest("the Faster Than Slow video isn't in campaign/videos/")
        post = {"day": "Tue", "name": "Test", "clip_url": "", "clip": {
            "parts": [{"video": "Faster Than Slow", "start": "1:16", "end": "1:23"}],
            "text": [{"from": "0:00.0", "to": "0:02.5", "style": "headline", "words": "Q", "y": 0.87}]}}
        _, page = preview.render_clip(post, {"Faster Than Slow": file})
        cues = json.loads(html.unescape(re.search(r'data-cues="([^"]*)"', page).group(1)))
        self.assertEqual([c.get("y") for c in cues], [0.87])


if __name__ == "__main__":
    unittest.main()
