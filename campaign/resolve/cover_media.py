"""Make the cover clips for the end of every campaign clip, the YouTube Premiere thumbnail, and the warm-up
posts' image, from the cover art.

    python campaign/resolve/cover_media.py                 all four
    python campaign/resolve/cover_media.py --coming-soon   just coming-soon.jpg

Writes, next to the art in campaign/images/:
  cover-background.mp4   2 seconds, 1080x1920: the cover blurred and darkened, filling the frame
  cover.mp4              2 seconds, 1080x1080: the cover itself
  cover-thumbnail.jpg    1280x720: the cover in the middle of its blurred self, for the Premiere
  coming-soon.jpg        1080x1350: the clips' end card as a still, for the three warm-up posts in R-6:
                         the cover over its blurred self, with "Muffin Music", "Coming soon" and the website
                         above it in text style F. It keeps the art's colour profile.

end_cards.py cover puts the two clips under the end card. Run this again only if the cover changes. Resolve
uses the two clips, so to remake just the image, use --coming-soon. Then overwrite the copy in
GoogleDriveSync/ under the same name, never deleting it first, so its share link keeps working.
Needs ffmpeg on the PATH for the clips, and Georgia and Bahnschrift (Windows' own fonts) for the image.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from build_timelines import CAMPAIGN, STYLES

IMAGES = CAMPAIGN / "images"
ART = IMAGES / "Hootin_MuffinMusic_Art.jpg"
BACKGROUND_CLIP = "cover-background.mp4"
COVER_CLIP = "cover.mp4"
THUMBNAIL = "cover-thumbnail.jpg"
COMING_SOON = "coming-soon.jpg"
COMING_SOON_SIZE = (1080, 1350)  # 4:5, the tallest photo Instagram takes from a scheduler

BLUR = 40
BRIGHTNESS = 0.42
FRAMES = 48  # 2 seconds at 24 fps, the length of the end card
FPS = 24

FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
# text-styles.toml's (font, style) -> the file in FONTS, and the variation to pick in it (Bahnschrift is one
# variable font)
FONT_FILES = {("Georgia", "Bold Italic"): ("georgiaz.ttf", None), ("Bahnschrift", "SemiBold"): ("bahnschrift.ttf", "SemiBold")}
# The image's words, as the clips' end card has them: (style in text-styles.toml, words, centre height in px)
LINES = (("headline", "Muffin Music", 128), ("line", "Coming soon", 226), ("line", "www.hootinmusic.com", 292))
COVER_BOX = (108, 392, 972, 1256)  # the cover, 864 px square, under the words
SHADOW_ALPHA, SHADOW_DROP, SHADOW_BLUR = 204, 8, 6  # Text+'s soft shadow: alpha 0.8, a little lower, softness 6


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


def load_font(style: dict, fonts: Path = FONTS) -> ImageFont.FreeTypeFont:
    """The style's font at its px size. A missing font or variation stops the run; nothing falls back."""
    file, variation = FONT_FILES[(style["font"], style["style"])]
    path = fonts / file
    if not path.exists():
        sys.exit(f"{file} isn't in {fonts}. It's {style['font']} {style['style']}, which the image needs.")
    font = ImageFont.truetype(str(path), style["px"])
    if variation:
        def plain(name):
            return (name.decode() if isinstance(name, bytes) else name).lower().replace(" ", "")
        names = font.get_variation_names()
        match = next((n for n in names if plain(n) == plain(variation)), None)
        if match is None:
            sys.exit(f"{file} has no {variation} variation, which the image needs.")
        font.set_variation_by_name(match)
    return font


def coming_soon_frame(art: Image.Image, styles: dict, fonts: Path = FONTS) -> Image.Image:
    """4:5 for the warm-up posts: the clips' end card as a still. The cover over its blurred self, with the
    end card's three lines above it, each with a thin black outline and a soft shadow."""
    frame = background_frame(art, COMING_SOON_SIZE).convert("RGBA")
    left, top, right, bottom = COVER_BOX
    frame.paste(art.convert("RGB").resize((right - left, bottom - top), Image.LANCZOS), (left, top))
    shadow = Image.new("RGBA", COMING_SOON_SIZE, (0, 0, 0, 0))
    words = Image.new("RGBA", COMING_SOON_SIZE, (0, 0, 0, 0))
    for style_name, text, y in LINES:
        style = styles[style_name]
        font = load_font(style, fonts)
        stroke = max(2, round(style["px"] * style["outline"] / 2))
        ImageDraw.Draw(shadow).text((COMING_SOON_SIZE[0] // 2, y + SHADOW_DROP), text, font=font, anchor="mm",
                                    fill=(0, 0, 0, SHADOW_ALPHA), stroke_width=stroke, stroke_fill=(0, 0, 0, SHADOW_ALPHA))
        ImageDraw.Draw(words).text((COMING_SOON_SIZE[0] // 2, y), text, font=font, anchor="mm", fill=style["color"],
                                   stroke_width=stroke, stroke_fill="black")
    frame = Image.alpha_composite(frame, shadow.filter(ImageFilter.GaussianBlur(SHADOW_BLUR)))
    return Image.alpha_composite(frame, words).convert("RGB")


def write_coming_soon(art: Image.Image, path: Path, styles: dict, fonts: Path = FONTS) -> None:
    """coming_soon_frame as a JPEG, with the art's colour profile when it has one."""
    extra = {"icc_profile": art.info["icc_profile"]} if art.info.get("icc_profile") else {}
    coming_soon_frame(art, styles, fonts).save(path, quality=92, **extra)


def write_clip(frame: Image.Image, path: Path, frames: int = FRAMES) -> None:
    """A frames-long (2 seconds unless given), 24 fps H.264 clip of one still frame, with no audio."""
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg isn't on the PATH. Install it (choco install ffmpeg) and run this again.")
    with tempfile.TemporaryDirectory() as tmp:
        still = Path(tmp) / "frame.png"
        frame.save(still)
        done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(still),
                               "-frames:v", str(frames), "-r", str(FPS), "-an", "-c:v", "libx264",
                               "-pix_fmt", "yuv420p", str(path)], capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"ffmpeg couldn't make {path.name}: {done.stderr.strip()}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--coming-soon", action="store_true",
                        help="make only coming-soon.jpg, leaving the clips Resolve uses alone")
    args = parser.parse_args(argv)
    with STYLES.open("rb") as f:
        styles = tomllib.load(f)
    art = Image.open(ART)
    write_coming_soon(art, IMAGES / COMING_SOON, styles)
    written = [COMING_SOON]
    if not args.coming_soon:
        write_clip(background_frame(art), IMAGES / BACKGROUND_CLIP)
        write_clip(cover_frame(art), IMAGES / COVER_CLIP)
        thumbnail_frame(art).save(IMAGES / THUMBNAIL, quality=92)
        written += [BACKGROUND_CLIP, COVER_CLIP, THUMBNAIL]
    for name in written:
        print(IMAGES / name)


if __name__ == "__main__":
    main()
