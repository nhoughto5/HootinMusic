"""Put the release date and the website at the end of every campaign clip, in the timelines already in Resolve.

    python campaign/resolve/end_cards.py add [--dry-run] [--only "R-4 Fri"]    now: "Coming soon" and hootinmusic.com
    python campaign/resolve/end_cards.py date [--dry-run] [--date 2027-03-12]  buffer week: "Coming soon" becomes the date

Resolve has to be running with the "Hootin EP clips" project open. Only the 20 post timelines named
from posts.toml are touched, and each one is copied into "Campaign timelines/Backups" first.

add works over the last 2 seconds of each clip and never moves, trims or deletes anything. It adds
three tracks, "end headline", "end date" and "end website", with Text+ titles in style F:
  no card on screen then          "Muffin Music", "Coming soon" and "hootinmusic.com"
  a card saying "Coming soon"     "hootinmusic.com" under it (its "Coming soon" becomes the date)
  any other card                  "Coming soon" and "hootinmusic.com" under it
On release day and after (R Fri, R+1), the date line reads "Out now". A timeline that already has
the end tracks is skipped, so running add twice changes nothing.

date reads [release] date from posts.toml. Every "Coming soon" in a clip, the artist's own included,
becomes "Coming March 14th"; on the "end date" track, "Out now" becomes "Out March 14th". Running it
again with a new date updates them again. It lists every line it changed, longest first: a date is
longer than "soon", so check those in Resolve before rendering.
"""

import argparse
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import date

from build_timelines import (POSTS, PROJECT, STYLES, TOP, connect, find_clip, find_timeline, style_title, subfolder, timecode,
                             week_label)

BACKUPS = "Backups"

EP = "Muffin Music"
WEBSITE = "hootinmusic.com"
WINDOW = 48  # frames: the last 2 seconds at 24 fps
ROW = 9 / 16  # a Text+ row's height as a share of the frame's height, per unit of Size (Size is relative to the width)
GAP = 0.007  # space between stacked lines, as a share of the frame's height
CARD_MIN_Y = 0.5  # titles centered at or above this are card text; lyric captions sit lower
TRACK_NAMES = ("end headline", "end date", "end website")
HEADLINE_TRACK, DATE_TRACK, WEBSITE_TRACK = TRACK_NAMES

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
_DATE = rf"(?:{'|'.join(MONTHS)}) \d{{1,2}}(?:st|nd|rd|th)"
COMING = re.compile(rf"\b(coming) (?:soon|{_DATE})", re.IGNORECASE)
OUT = re.compile(rf"\b(out) (?:now|{_DATE})", re.IGNORECASE)


@dataclass(frozen=True)
class Card:
    """A title already on screen: its text, its Layout Center height, and its Text+ Size."""
    text: str
    y: float
    size: float

    @property
    def rows(self):
        return self.text.count("\n") + 1

    @property
    def bottom(self):
        return self.y - self.rows * self.size * ROW / 2


@dataclass(frozen=True)
class NewLine:
    """A title to add: the track it goes on, its style in text-styles.toml, its words and its height."""
    track: str
    style: str
    words: str
    y: float


def ordinal_date(day: date) -> str:
    """March 14th."""
    suffix = "th" if 11 <= day.day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day.day % 10, "th")
    return f"{MONTHS[day.month - 1]} {day.day}{suffix}"


def swap_dates(text: str, when: str, out_too: bool = False) -> str:
    """'Coming soon' (or an earlier date) becomes 'Coming <when>'; with out_too, 'Out now' becomes 'Out <when>'."""
    text = COMING.sub(lambda m: f"{m.group(1)} {when}", text)
    return OUT.sub(lambda m: f"{m.group(1)} {when}", text) if out_too else text


def after_release(week: int, day: str) -> bool:
    """Release day (R Fri) or later, when "Coming" would be wrong."""
    return week > 0 or (week == 0 and day == "Fri")


def below(y: float, size: float, rows: int, new_size: float) -> float:
    """Where a one-row title of new_size goes, centered just under a title at y with this size and rows."""
    return y - rows * size * ROW / 2 - GAP - new_size * ROW / 2


def plan_end_card(cards: list[Card], after: bool, styles: dict) -> list[NewLine]:
    """The lines a clip's end gets, given the card text already on screen there."""
    line_size = styles["line"]["size"]
    date_words = "Out now" if after else "Coming soon"
    if not cards:
        date_y = styles["line"]["y"]
        return [NewLine(HEADLINE_TRACK, "headline", EP, styles["headline"]["y"]),
                NewLine(DATE_TRACK, "line", date_words, date_y),
                NewLine(WEBSITE_TRACK, "line", WEBSITE, below(date_y, line_size, 1, line_size))]
    lowest = min(cards, key=lambda c: c.bottom)
    under = below(lowest.y, lowest.size, lowest.rows, line_size)
    if any("coming soon" in c.text.lower() for c in cards):
        return [NewLine(WEBSITE_TRACK, "line", WEBSITE, under)]
    return [NewLine(DATE_TRACK, "line", date_words, under),
            NewLine(WEBSITE_TRACK, "line", WEBSITE, below(under, line_size, 1, line_size))]


def post_timelines(data: dict) -> list[tuple[str, str, bool]]:
    """(label, timeline name, after release) for every post, named as build_timelines.py names them."""
    found = []
    for week in data["week"]:
        for post in week["post"]:
            label = f"{week_label(week['week'])} {post['day']}"
            found.append((label, f"{label} - {post['name']}", after_release(week["week"], post["day"])))
    return found


def pick_posts(data: dict, only: list[str]) -> list[tuple[str, str, bool]]:
    """post_timelines, just the labels in only (all of them if it's empty). An unknown label stops the run."""
    posts = post_timelines(data)
    unknown = [label for label in only if label not in {p[0] for p in posts}]
    if unknown:
        sys.exit(f"No post is labelled {', '.join(map(repr, unknown))}. Labels look like \"R-4 Fri\", with a plain hyphen.")
    return [p for p in posts if not only or p[0] in only]


# ---------------------------------------------------------------- Resolve

def find_post_timelines(project, posts):
    """(label, name, after release, timeline) for each post. Every timeline is looked up before anything
    changes, so a missing one stops the run with nothing half done."""
    found = [(label, name, after, find_timeline(project, name)) for label, name, after in posts]
    missing = [name for _, name, _, timeline in found if not timeline]
    if missing:
        sys.exit("Nothing was changed. No timeline is named " + ", ".join(map(repr, missing)) +
                 ". Rename it in Resolve, or fix the post's name in posts.toml.")
    return found


def template(item):
    """A Text+ title's "Template" tool, or None for anything else (a transition, a video clip)."""
    if not item.GetFusionCompCount():
        return None
    comp = item.GetFusionCompByIndex(1)
    return comp.FindTool("Template") if comp else None


def cards_in_window(timeline, first, last):
    """The card text on screen at any point in [first, last): Text+ titles centered at CARD_MIN_Y or above.
    Titles on the "caption" track never count, even moved to the top: they're lyrics or speech, not a card."""
    cards = []
    for track in range(1, timeline.GetTrackCount("video") + 1):
        if timeline.GetTrackName("video", track) == "caption":
            continue
        for item in timeline.GetItemListInTrack("video", track) or []:
            if item.GetStart() >= last or item.GetEnd() <= first:
                continue
            tool = template(item)
            if tool and tool.GetInput("Center")[2] >= CARD_MIN_Y:
                cards.append(Card(tool.GetInput("StyledText"), tool.GetInput("Center")[2], tool.GetInput("Size")))
    return cards


def backup(project, timeline, note):
    """A copy of the timeline, named "<name> (<note>)", in Campaign timelines/Backups. An existing copy is kept,
    not made again. Resolve duplicates a timeline into its own folder, so the copy is moved to Backups after."""
    name = f"{timeline.GetName()} ({note})"
    media_pool = project.GetMediaPool()
    backups = subfolder(media_pool, subfolder(media_pool, media_pool.GetRootFolder(), TOP), BACKUPS)
    if not find_timeline(project, name) and not timeline.DuplicateTimeline(name):
        sys.exit(f"Resolve wouldn't back up {timeline.GetName()!r}, so nothing in it was changed.")
    if name not in [clip.GetName() for clip in backups.GetClipList()]:
        copy = find_clip(media_pool.GetRootFolder(), name)
        if not copy or not media_pool.MoveClips([copy], backups):
            sys.exit(f"Resolve made the backup {name!r} but wouldn't move it to {TOP}/{BACKUPS}. Nothing was changed.")


def snapshot(timeline, video_tracks=None):
    """(kind, track, start, end, name) for every item on every track; video_tracks limits it to the first n video tracks."""
    rows = []
    for kind in ("video", "audio"):
        count = video_tracks if kind == "video" and video_tracks is not None else timeline.GetTrackCount(kind)
        for track in range(1, count + 1):
            rows += [(kind, track, i.GetStart(), i.GetEnd(), i.GetName()) for i in timeline.GetItemListInTrack(kind, track) or []]
    return rows


def refocus(project, timeline):
    """Make the timeline current afresh. After one title insert, Resolve refuses the next one, on any track,
    until the timeline has been made current again."""
    other = next(t for t in (project.GetTimelineByIndex(i) for i in range(1, project.GetTimelineCount() + 1))
                 if t.GetName() != timeline.GetName())
    project.SetCurrentTimeline(other)
    project.SetCurrentTimeline(timeline)


def insert_title(timeline, track, first, last):
    """A Text+ title over [first, last) on an empty track. Every other track is locked meanwhile, so the insert
    can't ripple or cut into anything; each track's lock goes back to how it was."""
    locks = {(kind, n): timeline.GetIsTrackLocked(kind, n)
             for kind in ("video", "audio") for n in range(1, timeline.GetTrackCount(kind) + 1)}
    title = None
    try:
        for kind, n in locks:
            timeline.SetTrackLock(kind, n, not (kind == "video" and n == track))
        timeline.SetMarkInOut(first, last - 1)
        timeline.SetCurrentTimecode(timecode(first))
        title = timeline.InsertFusionTitleIntoTimeline("Text+")
    finally:
        timeline.ClearMarkInOut()
        for (kind, n), locked in locks.items():
            timeline.SetTrackLock(kind, n, locked)
    if title and (title.GetTrackTypeAndIndex()[1] != track or title.GetStart() != first):
        title.SetPosition({"trackIndex": track, "startFrame": first})
    return title


def add_end_cards(project, data, styles, only, dry_run):
    changed, skipped = [], []
    for label, name, after, timeline in find_post_timelines(project, pick_posts(data, only)):
        video = timeline.GetTrackCount("video")
        if any(timeline.GetTrackName("video", n) == DATE_TRACK for n in range(1, video + 1)):
            skipped.append(label)
            print(f"{label}: already has end tracks, left as it is")
            continue
        last = timeline.GetEndFrame()
        first = last - WINDOW
        lines = plan_end_card(cards_in_window(timeline, first, last), after, styles)
        print(f"{label}: " + "  |  ".join(f"{line.words} @ {line.y:.3f}" for line in lines))
        if dry_run:
            continue

        backup(project, timeline, "before end cards")
        before = snapshot(timeline)
        for track_name in TRACK_NAMES:
            timeline.AddTrack("video")
            timeline.SetTrackName("video", timeline.GetTrackCount("video"), track_name)
        for line in lines:
            refocus(project, timeline)
            title = insert_title(timeline, video + 1 + TRACK_NAMES.index(line.track), first, last)
            if not title:
                sys.exit(f"{label}: Resolve wouldn't insert {line.words!r}. Its backup is in {TOP}/{BACKUPS}.")
            style_title(title, line.words, styles[line.style], y=line.y)
        if snapshot(timeline, video) != before:
            sys.exit(f"{label}: something already in {name!r} moved. Its backup is in {TOP}/{BACKUPS}.")
        changed.append(label)
    return changed, skipped


def swap_timeline(timeline, when, dry_run):
    """Every "Coming soon" (or earlier date) in the timeline's titles becomes "Coming <when>", and on the
    "end date" track "Out now" becomes "Out <when>". Returns (old, new) for each title that changes."""
    changes = []
    for track in range(1, timeline.GetTrackCount("video") + 1):
        out_too = timeline.GetTrackName("video", track) == DATE_TRACK
        for item in timeline.GetItemListInTrack("video", track) or []:
            tool = template(item)
            if not tool:
                continue
            old = tool.GetInput("StyledText")
            new = swap_dates(old, when, out_too)
            if new != old:
                changes.append((old, new))
                if not dry_run:
                    tool.SetInput("StyledText", new)
                    if tool.GetInput("StyledText") != new:
                        sys.exit(f"{timeline.GetName()}: Resolve didn't keep {new!r}. The project wasn't saved; "
                                 f"the timeline's backup is in {TOP}/{BACKUPS}.")
    return changes


def release_date(data, override, dry_run):
    """The release Friday: [release] date in posts.toml, or --date for a dry run."""
    if override and not dry_run:
        sys.exit("--date only works with --dry-run. The real date goes in [release] date in posts.toml.")
    text = override or str(data["release"].get("date", "")).strip()
    if not text:
        sys.exit("Fill in [release] date in posts.toml first, written as 2027-03-12.")
    try:
        day = date.fromisoformat(text)
    except ValueError:
        sys.exit(f"{text!r} isn't a date. Write it as 2027-03-12.")
    if day.weekday() != 4:
        sys.exit(f"{day} is a {day:%A}. Release day must be a Friday.")
    return day


def put_in_date(project, data, day, only, dry_run):
    when, found = ordinal_date(day), []
    for label, name, _, timeline in find_post_timelines(project, pick_posts(data, only)):
        if not dry_run:
            backup(project, timeline, "before the date")
            refocus(project, timeline)
        found += [(label, old, new) for old, new in swap_timeline(timeline, when, dry_run)]
    found.sort(key=lambda change: max(len(row) for row in change[2].split("\n")), reverse=True)
    for label, old, new in found:
        print(f"{label}: {old!r} -> {new!r}")
    print(f"\n{len(found)} lines {'would change' if dry_run else 'changed'}, longest first. "
          "Check the longest lines in Resolve before rendering.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help='add "Coming soon" and the website to the end of every clip')
    add.add_argument("--dry-run", action="store_true", help="say what each clip would get, and change nothing")
    add.add_argument("--only", action="append", default=[], metavar="LABEL", help='just this post, like "R-4 Fri" (repeatable)')
    when = commands.add_parser("date", help='turn every "Coming soon" into the date in posts.toml')
    when.add_argument("--dry-run", action="store_true", help="list what would change, and change nothing")
    when.add_argument("--date", metavar="YYYY-MM-DD", help="try another date (only with --dry-run)")
    when.add_argument("--only", action="append", default=[], metavar="LABEL", help='just this post, like "R-5 Mon" (repeatable)')
    args = parser.parse_args()

    with POSTS.open("rb") as f:
        data = tomllib.load(f)
    with STYLES.open("rb") as f:
        styles = tomllib.load(f)
    day = release_date(data, args.date, args.dry_run) if args.command == "date" else None
    resolve = connect()
    project = resolve.GetProjectManager().GetCurrentProject()
    if not project or project.GetName() != PROJECT:
        sys.exit(f"Open the {PROJECT!r} project in Resolve first. This script never touches any other project.")
    resolve.OpenPage("edit")

    if args.command == "date":
        put_in_date(project, data, day, args.only, args.dry_run)
    else:
        changed, skipped = add_end_cards(project, data, styles, args.only, args.dry_run)
    if args.dry_run:
        print("\nDry run: nothing was changed.")
        return
    resolve.GetProjectManager().SaveProject()
    if args.command == "add":
        print(f"\n{len(changed)} changed, {len(skipped)} left as they were. Backups are in {TOP}/{BACKUPS}.")


if __name__ == "__main__":
    main()
