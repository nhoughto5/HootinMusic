"""Render every post's clip from Resolve into GoogleDriveSync, ready for Metricool.

    python campaign/resolve/render_clips.py [--dry-run] [--only "R-4 Fri"]

Resolve has to be running with the "Hootin EP clips" project open. For each post's timeline:
  1. Resolve renders the whole timeline to videos/renders/ (never committed, never synced): 1080x1920,
     24 fps, H.264 at Resolve's own quality setting, which its scripting can't change.
  2. ffmpeg copies the picture untouched and re-encodes only the sound, to AAC at 120 kb/s, because
     Instagram rejects anything over 128 and Resolve's scripting can't set the AAC bitrate (it renders 320). It also moves
     the file's index to the front, which Meta's publishing API asks for.
  3. ffprobe checks the result against Meta's limits and the timeline's length.
  4. It's written into GoogleDriveSync/ as "<timeline name>.mp4". A clip already there is overwritten
     in place, never deleted first, so its Drive share link, and the clip_url in posts.toml, keeps working.
A clip that fails a check isn't put in GoogleDriveSync; the run names it and what's wrong.
Re-render a clip after changing it with --only. Nothing in the project's timelines changes.
"""

import argparse
import glob
import json
import shutil
import struct
import subprocess
import sys
import time
import tomllib
from pathlib import Path

from build_timelines import CAMPAIGN, FPS, POSTS, PROJECT, VIDEOS, connect
from end_cards import find_post_timelines, pick_posts

RENDERS = VIDEOS / "renders"
DRIVE = CAMPAIGN / "GoogleDriveSync"
SIZE = (1080, 1920)
VIDEO_LIMIT = 25_000_000  # Meta's limit. Resolve's own H.264 quality gave R Mon 13.9 Mb/s (2026-12-07).
AUDIO_LIMIT = 128_000
AUDIO_TARGET = "120k"  # ffmpeg's AAC overshoots: 128k gave R Mon 130.9 kb/s; 120k gave the 20 clips 120-127
SYNC = 0.045  # seconds: the sound may start up to about a frame away from the picture


def drive_name(timeline_name: str) -> str:
    return f"{timeline_name}.mp4"


def render_settings(target: Path, name: str) -> dict:
    """No VideoQuality: Resolve 21's scripting refuses every value for it, so the picture gets Resolve's own
    H.264 quality, and problems() holds it to Meta's limit."""
    return {"SelectAllFrames": True, "TargetDir": str(target), "CustomName": name, "UseUniqueFilenames": False,
            "ExportVideo": True, "ExportAudio": True, "FormatWidth": SIZE[0], "FormatHeight": SIZE[1],
            "FrameRate": float(FPS), "AudioCodec": "aac", "AudioSampleRate": 48000, "AudioBitDepth": 16}


def audio_command(source: Path, target: Path) -> list[str]:
    return ["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", str(source), "-map", "0:v:0", "-map", "0:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", AUDIO_TARGET, "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", "-write_tmcd", "0", str(target)]  # no timecode track


def problems(probe: dict, frames: int) -> list[str]:
    """What's wrong with a finished clip, from ffprobe's streams, for Metricool and this timeline's length."""
    video = [s for s in probe["streams"] if s.get("codec_type") == "video"]
    audio = [s for s in probe["streams"] if s.get("codec_type") == "audio"]
    if len(video) != 1 or len(audio) != 1 or len(probe["streams"]) != 2:
        return [f"{len(probe['streams'])} streams ({len(video)} picture, {len(audio)} sound), not one of each and nothing else"]
    v, a = video[0], audio[0]
    found = []
    if v.get("codec_name") != "h264":
        found.append(f"picture is {v.get('codec_name')}, not H.264")
    if (v.get("width"), v.get("height")) != SIZE:
        found.append(f"picture is {v.get('width')}x{v.get('height')}, not {SIZE[0]}x{SIZE[1]}")
    if v.get("pix_fmt") != "yuv420p":
        found.append(f"picture is {v.get('pix_fmt')}, not 8-bit 4:2:0")
    if v.get("avg_frame_rate") != f"{FPS}/1":
        found.append(f"frame rate is {v.get('avg_frame_rate')}, not {FPS}")
    if int(v.get("nb_frames") or 0) != frames:
        found.append(f"{v.get('nb_frames')} frames, but the timeline has {frames}")
    if int(v.get("bit_rate") or 0) > VIDEO_LIMIT:
        found.append(f"picture is {int(v['bit_rate']) // 1000} kb/s, over Meta's {VIDEO_LIMIT // 1000}")
    if a.get("codec_name") != "aac":
        found.append(f"sound is {a.get('codec_name')}, not AAC")
    if not 0 < int(a.get("bit_rate") or 0) <= AUDIO_LIMIT:
        found.append(f"sound is {a.get('bit_rate')} b/s, not {AUDIO_LIMIT // 1000} kb/s or less")
    if str(a.get("sample_rate")) != "48000":
        found.append(f"sound is {a.get('sample_rate')} Hz, not 48000")
    if int(a.get("channels") or 0) > 2:
        found.append(f"sound has {a.get('channels')} channels, more than stereo")
    if abs(float(v.get("start_time") or 0) - float(a.get("start_time") or 0)) > SYNC:
        found.append(f"sound starts at {a.get('start_time')} s and the picture at {v.get('start_time')} s")
    return found


def moov_first(path: Path) -> bool:
    """Whether the file's index (moov) comes before its media (mdat): "fast start"."""
    with path.open("rb") as f:
        while header := f.read(8):
            if len(header) < 8:
                return False
            size, kind = struct.unpack(">I4s", header)
            if kind == b"moov":
                return True
            if kind == b"mdat" or size == 0:
                return False
            if size == 1:
                size = struct.unpack(">Q", f.read(8))[0] - 8
            f.seek(size - 8, 1)
    return False


def deliver(source: Path, final: Path) -> None:
    """Write source's bytes into final, overwriting it in place if it's there (same file, so Drive keeps its link)."""
    with source.open("rb") as src, final.open("wb") as dst:
        shutil.copyfileobj(src, dst, 1 << 20)


def probe(path: Path) -> dict:
    done = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
                          capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"ffprobe couldn't read {path}: {done.stderr.strip()}")
    return json.loads(done.stdout)


def render(resolve, project, picked) -> dict:
    """Render each timeline into RENDERS. Returns {label: (timeline name, rendered file, frames)}."""
    RENDERS.mkdir(parents=True, exist_ok=True)
    resolve.OpenPage("deliver")
    jobs = {}
    for label, name, _, timeline in picked:
        for old in RENDERS.glob(glob.escape(name) + ".*"):  # this script's own earlier render of it
            old.unlink()
        project.SetCurrentTimeline(timeline)
        if not project.SetCurrentRenderFormatAndCodec("mp4", "H264") or not project.SetCurrentRenderMode(1):
            sys.exit("Resolve wouldn't set MP4 / H.264. Nothing was rendered.")
        if not project.SetRenderSettings(render_settings(RENDERS, name)):
            sys.exit(f"Resolve wouldn't take the render settings for {name!r}. Nothing was rendered.")
        job = project.AddRenderJob()
        if not job:
            sys.exit(f"Resolve wouldn't add a render job for {name!r}. Nothing was rendered.")
        jobs[job] = (label, name, timeline.GetEndFrame() - timeline.GetStartFrame())
    print(f"Rendering {len(jobs)} clips in Resolve...")
    if not project.StartRendering(list(jobs)):
        sys.exit("Resolve wouldn't start rendering.")
    while project.IsRenderingInProgress():
        time.sleep(3)
    listed = {job["JobId"]: job for job in project.GetRenderJobList()}
    done, failed = {}, []
    for job, (label, name, frames) in jobs.items():
        status = project.GetRenderJobStatus(job)
        path = Path(listed[job]["TargetDir"]) / listed[job]["OutputFilename"]
        if status.get("JobStatus") == "Complete" and path.exists():
            done[label] = (name, path, frames)
        else:
            failed.append(f"{label}: {status}")
        project.DeleteRenderJob(job)
    resolve.OpenPage("edit")
    if failed:
        sys.exit("Resolve didn't finish every render, so nothing went into GoogleDriveSync:\n  " + "\n  ".join(failed))
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="list what would be rendered, and render nothing")
    parser.add_argument("--only", action="append", default=[], metavar="LABEL", help='just this post, like "R-5 Mon" (repeatable)')
    args = parser.parse_args()

    with POSTS.open("rb") as f:
        data = tomllib.load(f)
    resolve = connect()
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project or project.GetName() != PROJECT:
        sys.exit(f"Open the {PROJECT!r} project in Resolve first. This script never touches any other project.")
    picked = find_post_timelines(project, pick_posts(data, args.only))
    for label, name, _, _ in picked:
        final = DRIVE / drive_name(name)
        print(f"{label}: {final.name}{' (replaces the one there)' if final.exists() else ''}")
    if args.dry_run:
        print("\nDry run: nothing was rendered.")
        return
    missing = [tool for tool in ("ffmpeg", "ffprobe") if not shutil.which(tool)]
    if missing:
        sys.exit(f"{' and '.join(missing)} isn't on the PATH. Install ffmpeg (choco install ffmpeg) and run this again.")

    was = project.GetCurrentTimeline()
    try:
        rendered = render(resolve, project, picked)
    finally:
        if was:
            project.SetCurrentTimeline(was)
    delivered, bad = [], []
    for label, (name, path, frames) in rendered.items():
        ready = RENDERS / f"{name} (128k).mp4"
        done = subprocess.run(audio_command(path, ready), capture_output=True, text=True)
        if done.returncode:
            bad.append(f"{label}: ffmpeg failed: {done.stderr.strip()}")
            continue
        issues = problems(probe(ready), frames) + ([] if moov_first(ready) else ["the index isn't at the front"])
        if issues:
            bad.append(f"{label}: " + "; ".join(issues))
            continue
        deliver(ready, DRIVE / drive_name(name))
        delivered.append(label)
    print(f"\n{len(delivered)} clips are in {DRIVE.name}/.")
    if bad:
        sys.exit(f"{len(bad)} weren't put there:\n  " + "\n  ".join(bad))


if __name__ == "__main__":
    main()
