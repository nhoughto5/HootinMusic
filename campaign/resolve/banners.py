"""The Facebook Page's cover photo and the YouTube channel banner, from the cover art and the four videos.

    python campaign/resolve/banners.py

Writes, in campaign/images/:
  banner-youtube.jpg   2560x1440. A computer shows the middle 423 rows, all the way across; a phone the middle
                       1546x423, which every screen shows; a TV all of it.
  banner-facebook.jpg  1640x624, twice the 820x312 a computer shows. A phone shows the middle 1110 px across.
Each has the cover in the middle, sharp, with a little room around it, over the four songs' stills: two either
side, in song order, fading into each other, blurred and turned one colour, from near-black up to the night-sky
blue at the top of the cover, so they read as texture and the cover stays the focus (the artist's pick,
2026-12-07). The stills are the favourite card's moments (favourite_card.py), taken from the wide videos.
Both are sRGB, which Facebook and YouTube expect, converted from the art's own colour profile.

They go up on kickoff day and stay after the campaign. Run this again only if the cover or the stills change.
Needs ffmpeg on the PATH.
"""

import io
import sys
import tomllib
from pathlib import Path

from PIL import Image, ImageCms, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat

from build_timelines import POSTS, VIDEOS
from cover_media import ART, IMAGES, background_frame
from favourite_card import grab_still, song_stills, the_post

YOUTUBE = (2560, 1440)
YOUTUBE_BAND = (0, 508, 2560, 931)  # the middle 423 rows, all a computer shows
YOUTUBE_SAFE = (507, 508, 2053, 931)  # the middle 1546x423, which every screen shows
FACEBOOK = (1640, 624)
FACEBOOK_PHONE = (265, 0, 1375, 624)  # the middle a phone shows: its 640x360 is wider for its height than 820x312
YOUTUBE_FILE, FACEBOOK_FILE = "banner-youtube.jpg", "banner-facebook.jpg"

# The wide versions of posts.toml's [videos]: the same edits, the same lengths, so the same times work
HORIZONTAL = {"Faster Than Slow": "FasterThanSlow_Horizontal.mp4", "Old Glitch": "Old_Glitch_Youtube.mp4",
              "Stay Deranged": "StayDeranged_Youtube.mp4", "Seasons": "Seasons_Horizontal.mp4"}
CENTRING = {"Stay Deranged": (0.6, 0.5), "Seasons": (0.62, 0.5)}  # where in the frame the person is, across

ROOM = 0.88  # the cover's height, as a share of the band
LEVEL = 80  # every still's average brightness, of 255, so a dark doorway and a sunny hill match
SHADE = (4, 6, 12)  # the blue's darkest; its lightest is the cover's sky at 80%
BLUR = 5  # px at a 423 px band, and in proportion at other sizes
OVERHANG = 40  # px the stills next to the cover run under it, so no gap shows at its edge
SHADOW = dict(drop=(6, 10), blur=24, alpha=200)
OUTSIDE_BLUR, OUTSIDE_BRIGHTNESS = 40, 0.6  # past the band, which only a TV shows: the band, stretched and dimmed


def to_srgb(art: Image.Image) -> Image.Image:
    """The art in sRGB, from its own colour profile if it has one. The result carries no profile."""
    icc = art.info.get("icc_profile")
    art = art.convert("RGB")
    art.info.pop("icc_profile", None)
    if not icc:
        return art
    converted = ImageCms.profileToProfile(art, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                          ImageCms.createProfile("sRGB"), outputMode="RGB")
    converted.info.pop("icc_profile", None)
    return converted


def sky(art: Image.Image) -> tuple[int, int, int]:
    """The average colour of the art's top eighth: the cover's night sky."""
    top = art.convert("RGB").crop((0, 0, art.width, max(1, art.height // 8)))
    return tuple(round(c) for c in ImageStat.Stat(top).mean)


def even_out(tile: Image.Image, level: int = LEVEL) -> Image.Image:
    """The tile, brightened or darkened to an average of `level`, but never more than 2.5x or less than half."""
    mean = ImageStat.Stat(tile.convert("L")).mean[0]
    return ImageEnhance.Brightness(tile).enhance(max(0.5, min(2.5, level / max(mean, 1))))


def cover_box(size: tuple[int, int], band: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Where the cover goes: ROOM of the band's height, square, in the middle of the band."""
    side = round((band[3] - band[1]) * ROOM)
    left = (size[0] - side) // 2
    top = band[1] + (band[3] - band[1] - side) // 2
    return left, top, left + side, top + side


def fade_in_from_left(size: tuple[int, int], fade: int) -> Image.Image:
    """A mask, clear at the left edge and solid `fade` px in."""
    mask = Image.new("L", size, 255)
    draw = ImageDraw.Draw(mask)
    for x in range(fade):
        draw.line([(x, 0), (x, size[1])], fill=round(255 * x / fade))
    return mask


def still_band(art: Image.Image, stills: list[tuple[str, Image.Image]], size: tuple[int, int],
               cover_left: int, cover_right: int) -> Image.Image:
    """The four stills as one strip, two either side of the cover, each fading into the next, before the blue.
    Above and below the cover, between the stills, is the blurred cover."""
    width, height = size
    a = cover_left // 2  # where the first two meet
    b = cover_right + (width - cover_right) // 2  # where the last two meet
    fade = a // 2
    spans = [(0, a + fade // 2), (a - fade // 2, cover_left + OVERHANG),
             (cover_right - OVERHANG, b + fade // 2), (b - fade // 2, width)]
    band = background_frame(art, size)
    for i, ((x0, x1), (name, still)) in enumerate(zip(spans, stills)):
        tile = even_out(ImageOps.fit(still.convert("RGB"), (x1 - x0, height), Image.LANCZOS,
                                     centering=CENTRING.get(name, (0.5, 0.5))))
        band.paste(tile, (x0, 0), fade_in_from_left(tile.size, fade) if i in (1, 3) else None)
    return band


def in_blue(band: Image.Image, art: Image.Image) -> Image.Image:
    """The band blurred and turned one colour, from SHADE up to the cover's sky at 80%."""
    grey = ImageOps.grayscale(band.filter(ImageFilter.GaussianBlur(BLUR * band.height / 423)))
    return ImageOps.colorize(ImageOps.autocontrast(grey, cutoff=1), black=SHADE,
                             white=tuple(round(c * 0.8) for c in sky(art)))


def banner(art: Image.Image, stills: list[tuple[str, Image.Image]], size: tuple[int, int],
           band: tuple[int, int, int, int]) -> Image.Image:
    """The cover, with room around it and a soft shadow, over the stills in blue."""
    left, top, right, bottom = cover_box(size, band)
    strip = in_blue(still_band(art, stills, (size[0], band[3] - band[1]), left, right), art)
    frame = ImageEnhance.Brightness(ImageOps.fit(strip, size).filter(ImageFilter.GaussianBlur(OUTSIDE_BLUR))) \
        .enhance(OUTSIDE_BRIGHTNESS)
    frame.paste(strip, (0, band[1]))
    (dx, dy), shadow = SHADOW["drop"], Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle((left + dx, top + dy, right + dx, bottom + dy), fill=(0, 0, 0, SHADOW["alpha"]))
    frame = Image.alpha_composite(frame.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(SHADOW["blur"])))
    frame = frame.convert("RGB")
    frame.paste(art.convert("RGB").resize((right - left, bottom - top), Image.LANCZOS), (left, top))
    return frame


def youtube_banner(art: Image.Image, stills: list[tuple[str, Image.Image]]) -> Image.Image:
    return banner(art, stills, YOUTUBE, YOUTUBE_BAND)


def facebook_banner(art: Image.Image, stills: list[tuple[str, Image.Image]]) -> Image.Image:
    return banner(art, stills, FACEBOOK, (0, 0) + FACEBOOK)


def banner_stills(post: dict, videos: dict) -> list[tuple[str, Path, float]]:
    """(song, wide video, time in it): the favourite card's moments, from the 16:9 videos."""
    return [(name, VIDEOS / "Horizontal" / HORIZONTAL[name], at) for name, _, at in song_stills(post, videos)]


def write_banners(art: Image.Image, stills: list[tuple[str, Image.Image]], folder: Path = IMAGES) -> tuple[Path, Path]:
    """Both banners as sRGB JPEGs, at full colour detail so the cover's edges stay crisp."""
    paths = folder / YOUTUBE_FILE, folder / FACEBOOK_FILE
    for path, image in zip(paths, (youtube_banner(art, stills), facebook_banner(art, stills))):
        image.save(path, quality=92, subsampling=0)
    return paths


def main() -> None:
    with POSTS.open("rb") as f:
        data = tomllib.load(f)
    stills = []
    for name, path, at in banner_stills(the_post(data), data["videos"]):
        if not path.is_file():
            sys.exit(f"{path} isn't there. It's {name}'s wide video, which the banners take a still from.")
        stills.append((name, grab_still(path, at)))
    with Image.open(ART) as art:
        for path in write_banners(to_srgb(art), stills):
            print(path)


if __name__ == "__main__":
    main()
