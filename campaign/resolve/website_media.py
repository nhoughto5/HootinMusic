"""Make the tall website clip for R+1 Fri from the phone's screen recording of hootinmusic.com.

    python campaign/resolve/website_media.py

Writes campaign/videos/website/Website_Vertical.mp4 (git ignores campaign/videos/): 8 seconds, 1080x1920 at
24 fps, silent. The phone's clock bar and Safari's bar are cropped off, with 30 px off each side; the page's
text starts about 60 px in, so it stays whole. That leaves the page a little short for 9:16, so thin bands of
the site's own background fill the top and bottom. The whole recording plays, sped up evenly, in 6 seconds,
and its last frame holds for 2 more under the cover at the clip's end.

posts.toml names it "Website, scrolled"; website_tail.py put it into R+1 Fri's timeline. Run this again only
if the recording changes. Needs ffmpeg on the PATH.
"""

import shutil
import subprocess
import sys
from pathlib import Path

from build_timelines import VIDEOS

WEBSITE = VIDEOS / "website"
RECORDING = WEBSITE / "ScreenRecording_Website.mp4"
CLIP = WEBSITE / "Website_Vertical.mp4"

CROP = (30, 180, 1150, 2060)  # left, top, right, bottom, in the recording's pixels
SIZE = (1080, 1920)
PAPER = "f0e5d4"  # the site's background, for the bands
SCROLL_SECONDS = 6
HOLD_SECONDS = 2
FPS = 24


def video_filter(duration: float) -> str:
    """The ffmpeg filter chain: crop off the phone's bars, speed the whole recording up to SCROLL_SECONDS, fit it
    to the width, band the top and bottom, and hold the last frame. -frames:v cuts the hold to length."""
    left, top, right, bottom = CROP
    width, height = SIZE
    return ",".join([
        f"crop={right - left}:{bottom - top}:{left}:{top}",
        f"setpts=PTS*{SCROLL_SECONDS / duration:.6f}",
        f"fps={FPS}",
        f"scale={width}:-2",
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=0x{PAPER}",
        f"tpad=stop_mode=clone:stop_duration={HOLD_SECONDS + 1}",
        "setsar=1",
    ])


def make_clip(source: Path, target: Path) -> None:
    """The tall, sped-up, silent clip of source, (SCROLL_SECONDS + HOLD_SECONDS) * FPS frames long."""
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        sys.exit("ffmpeg isn't on the PATH. Install it (choco install ffmpeg) and run this again.")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(source)],
                           capture_output=True, text=True)
    if probe.returncode or not probe.stdout.strip():
        sys.exit(f"ffprobe couldn't read {source}: {probe.stderr.strip()}")
    frames = (SCROLL_SECONDS + HOLD_SECONDS) * FPS
    done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
                           "-vf", video_filter(float(probe.stdout.strip())), "-frames:v", str(frames), "-r", str(FPS),
                           "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(target)],
                          capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"ffmpeg couldn't make {target.name}: {done.stderr.strip()}")


def main() -> None:
    if not RECORDING.exists():
        sys.exit(f"There's no {RECORDING}. Put the phone's screen recording there first.")
    make_clip(RECORDING, CLIP)
    print(CLIP)


if __name__ == "__main__":
    main()
