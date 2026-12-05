"""Make the cover clips for the end of every campaign clip, and the YouTube Premiere thumbnail, from the cover art.

    python campaign/resolve/cover_media.py

Writes, next to the art in campaign/images/:
  cover-background.mp4   2 seconds, 1080x1920: the cover blurred and darkened, filling the frame
  cover.mp4              2 seconds, 1080x1080: the cover itself
  cover-thumbnail.jpg    1280x720: the cover in the middle of its blurred self, for the Premiere

end_cards.py cover puts the two clips under the end card. Run this again only if the cover changes.
Needs ffmpeg on the PATH.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from build_timelines import CAMPAIGN

IMAGES = CAMPAIGN / "images"
ART = IMAGES / "Hootin_MuffinMusic_Art.jpg"
BACKGROUND_CLIP = "cover-background.mp4"
COVER_CLIP = "cover.mp4"
THUMBNAIL = "cover-thumbnail.jpg"

BLUR = 40
BRIGHTNESS = 0.42
FRAMES = 48  # 2 seconds at 24 fps, the length of the end card
FPS = 24


def background_frame(art: Image.Image, size: tuple[int, int] = (1080, 1920)) -> Image.Image:
    """The art scaled to cover size, center-cropped, blurred and darkened."""
    filled = ImageOps.fit(art.convert("RGB"), size, Image.LANCZOS)
    return ImageEnhance.Brightness(filled.filter(ImageFilter.GaussianBlur(BLUR))).enhance(BRIGHTNESS)


def cover_frame(art: Image.Image) -> Image.Image:
    return art.convert("RGB").resize((1080, 1080), Image.LANCZOS)


def thumbnail_frame(art: Image.Image) -> Image.Image:
    """16:9 for YouTube: the cover, 648 px square, in the middle of its blurred self."""
    frame = background_frame(art, (1280, 720))
    frame.paste(art.convert("RGB").resize((648, 648), Image.LANCZOS), ((1280 - 648) // 2, (720 - 648) // 2))
    return frame


def write_clip(frame: Image.Image, path: Path) -> None:
    """A FRAMES-long, 24 fps H.264 clip of one still frame, with no audio."""
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg isn't on the PATH. Install it (choco install ffmpeg) and run this again.")
    with tempfile.TemporaryDirectory() as tmp:
        still = Path(tmp) / "frame.png"
        frame.save(still)
        done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(still),
                               "-frames:v", str(FRAMES), "-r", str(FPS), "-an", "-c:v", "libx264",
                               "-pix_fmt", "yuv420p", str(path)], capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"ffmpeg couldn't make {path.name}: {done.stderr.strip()}")


def main() -> None:
    art = Image.open(ART)
    write_clip(background_frame(art), IMAGES / BACKGROUND_CLIP)
    write_clip(cover_frame(art), IMAGES / COVER_CLIP)
    thumbnail_frame(art).save(IMAGES / THUMBNAIL, quality=92)
    for name in (BACKGROUND_CLIP, COVER_CLIP, THUMBNAIL):
        print(IMAGES / name)


if __name__ == "__main__":
    main()
