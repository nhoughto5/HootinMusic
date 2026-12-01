"""Level the self-recorded sound to -14 LUFS, for the clips to use instead of each video's own.

    python campaign/resolve/level_sound.py

Phone recordings come in far quieter than the songs (TheStory measures about -32 LUFS), and
Resolve won't raise them past their peaks. Here each file is raised to its target and run
through a limiter that holds the louder moments (a clap, a strum, a laugh) under -1.5 dB,
re-measuring and nudging the gain until it lands within half a dB. Speech aims for -16 LUFS,
the spoken-word standard: pushing it to the songs' -14 would take heavy limiting that sounds
squashed. The 2022 song aims for -14, YouTube's loudness standard. The limiter compensates for
its own delay, so the sound stays in sync with the picture.

Writes campaign/videos/SelfRecorded/Levelled/<name>.wav (git ignores campaign/videos/), which
posts.toml's [sound] uses. Run it again only if a recording changes.
"""

import json
import re
import subprocess
from pathlib import Path

SELF = Path(__file__).resolve().parent.parent / "videos" / "SelfRecorded"
FILES = {"TheStory.mp4": -16.0, "Thankyou.mp4": -16.0, "oldInstagram.MP4": -14.0}  # target LUFS
CEILING = -1.5  # dB


def measure(path):
    """Integrated loudness (LUFS) and true peak (dBTP)."""
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                             "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    found = json.loads(re.findall(r"\{[^{}]*\}", result.stderr)[-1])
    return float(found["input_i"]), float(found["input_tp"])


limiter = f"alimiter=limit={10 ** (CEILING / 20):.3f}:attack=5:release=50:level=0:latency=1"
for name, aim in FILES.items():
    source = SELF / name
    target = SELF / "Levelled" / f"{source.stem}.wav"
    target.parent.mkdir(exist_ok=True)
    loudness, peak = measure(source)
    gain = aim - loudness
    for _ in range(4):  # the limiter takes some loudness back, so nudge the gain until it lands
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", str(source), "-vn", "-af",
                        f"volume={gain:.2f}dB,{limiter}", "-ar", "48000", "-c:a", "pcm_s24le", "-y", str(target)],
                       check=True)
        after, after_peak = measure(target)
        if abs(after - aim) <= 0.5:
            break
        gain += aim - after
    print(f"{name}: {loudness:.1f} LUFS -> {after:.1f} LUFS (+{gain:.1f} dB), true peak {peak:.1f} -> {after_peak:.1f} dBTP")
