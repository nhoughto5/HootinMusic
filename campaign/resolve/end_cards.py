"""Put the release date and the website at the end of every campaign clip, in the timelines already in Resolve.

    python campaign/resolve/end_cards.py add [--dry-run] [--only "R-4 Fri"]    now: "Coming soon" and www.hootinmusic.com
    python campaign/resolve/end_cards.py date [--dry-run] [--date 2027-03-12]  buffer week: "Coming soon" becomes the date
    python campaign/resolve/end_cards.py cover [--dry-run] [--only "R-4 Fri"]  the cover art under the end card
    python campaign/resolve/end_cards.py www [--dry-run] [--only "R-4 Fri"]    "hootinmusic.com" becomes "www.hootinmusic.com"

Resolve has to be running with the "Hootin EP clips" project open. Only the 20 post timelines named
from posts.toml are touched (photo posts have none), and each one is copied into "Campaign timelines/Backups"
first.

add works over the last 2 seconds of each clip and never moves, trims or deletes anything. It adds
three tracks, "end headline", "end date" and "end website", with Text+ titles in style F:
  no card on screen then          "Muffin Music", "Coming soon" and "www.hootinmusic.com"
  a card saying "Coming soon"     "www.hootinmusic.com" under it (its "Coming soon" becomes the date)
  any other card                  "Coming soon" and "www.hootinmusic.com" under it
On release day and after (R Fri, R+1), the date line reads "Out now". A timeline that already has
the end tracks is skipped, so running add twice changes nothing.

date reads [release] date from posts.toml. Every "Coming soon" in a clip, the artist's own included,
becomes "Coming March 14th"; on the "end date" track, "Out now" becomes "Out March 14th". Running it
again with a new date updates them again. It lists every line it changed, longest first: a date is
longer than "soon", so check those in Resolve before rendering.

cover puts the cover art under the end card's words for the same last 2 seconds: the blurred cover on a
"cover background" track and the cover itself on a "cover" track, both right above the highest track with
footage then. To make room, every item from that track up moves two tracks higher, with its track's name,
lock and enabled state; nothing changes time. The cover is the same size and in the same place in every
clip (COVER_ZOOM and COVER_TILT, in the Inspector). A timeline that already ends on the cover is skipped. A
timeline with a "cover" track but not the cover, or one that no longer matches its "(before cover)" backup (a
run that stopped part way, or a clip rebuilt since), stops the run with how to restore it.
Run cover_media.py first; it makes the two clips in campaign/images/.

www puts "www." in front of every "hootinmusic.com" in a clip's titles that doesn't have it yet, the artist's own
lines included ("WWW." if the address is in capitals), and leaves the rest of each line as it is. Only a clip that
changes is backed up first, as "(before www)". It lists every change, longest first, then the clips that were
already right, and names any clip with no address at all, to check in Resolve.
"""

import argparse
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import date

from build_timelines import (POSTS, PROJECT, STYLES, TOP, connect, find_clip, find_timeline, is_photo, style_title, subfolder,
                             timecode, week_label)
from cover_media import BACKGROUND_CLIP, COVER_CLIP, IMAGES

BACKUPS = "Backups"

EP = "Muffin Music"
WEBSITE = "www.hootinmusic.com"
WINDOW = 48  # frames: the last 2 seconds at 24 fps
ROW = 9 / 16  # a Text+ row's height as a share of the frame's height, per unit of Size (Size is relative to the width)
GAP = 0.007  # space between stacked lines, as a share of the frame's height
CARD_MIN_Y = 0.5  # titles centered at or above this are card text; lyric captions sit lower
TRACK_NAMES = ("end headline", "end date", "end website")
HEADLINE_TRACK, DATE_TRACK, WEBSITE_TRACK = TRACK_NAMES
COVER_TRACKS = ("cover background", "cover")  # right above the footage, under every word
BACKGROUND_TRACK, COVER_TRACK = COVER_TRACKS
# The cover, 1080 px square, zoomed to 864 px and moved 240 px down: it spans 0.15-0.60 of the frame's height
# from the bottom, under the lowest end-card line in any clip (R-4 Fri's, at 0.619), and the same in every clip.
# On this 1080x1920 timeline Resolve moves an item by Tilt x 1080/1920 px (measured: -240 moved it 135 px).
COVER_ZOOM = 0.8
COVER_TILT = -240.0 * 1920 / 1080
IMAGES_BIN = "images"
COVER_NOTE = "before cover"
RESTORE = (f'To restore it from its backup in Resolve: delete the timeline, rename its "({COVER_NOTE})" backup in '
           f"{TOP}/{BACKUPS} to the timeline's name, move that back to its week folder, and run cover again.")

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
    """(label, timeline name, after release) for every post with a clip, named as build_timelines.py names them.
    Photo posts have no timeline, so they're left out."""
    found = []
    for week in data["week"]:
        for post in week["post"]:
            if is_photo(post):
                continue
            label = f"{week_label(week['week'])} {post['day']}"
            found.append((label, f"{label} - {post['name']}", after_release(week["week"], post["day"])))
    return found


def pick_posts(data: dict, only: list[str]) -> list[tuple[str, str, bool]]:
    """post_timelines, just the labels in only (all of them if it's empty). A photo post's label, or an unknown
    one, stops the run."""
    photos = {f"{week_label(week['week'])} {post['day']}" for week in data["week"] for post in week["post"] if is_photo(post)}
    named = [label for label in only if label in photos]
    if named:
        sys.exit(f"{', '.join(named)} {'is a photo post' if len(named) == 1 else 'are photo posts'}, with no clip in "
                 "Resolve. Nothing was changed.")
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


ADDRESS = re.compile(r"\bhootinmusic\.com", re.IGNORECASE)
WWW_BEFORE = re.compile(r"www\.\s*$", re.IGNORECASE)  # "www." just before, even with a space or line break between


def add_www(text: str) -> str:
    """Every "hootinmusic.com" without "www." in front (in any capitals, even with a space or line break between)
    gets it: "WWW." if the address is in capitals. An email address (…@hootinmusic.com) is left alone."""
    def fix(m):
        before = text[:m.start()]
        if WWW_BEFORE.search(before) or before.endswith("@"):
            return m.group()
        return ("WWW." if m.group().isupper() else "www.") + m.group()
    return ADDRESS.sub(fix, text)


def titles(timeline):
    """(item, its Text+ tool) for every title on every video track."""
    for track in range(1, timeline.GetTrackCount("video") + 1):
        for item in timeline.GetItemListInTrack("video", track) or []:
            tool = template(item)
            if tool:
                yield item, tool


def has_address(timeline) -> bool:
    return any("hootinmusic.com" in str(tool.GetInput("StyledText")).lower() for _, tool in titles(timeline))


def www_timeline(timeline, dry_run: bool) -> list[tuple[str, str]]:
    """add_www on every title in the timeline. Returns (old, new) for each title that changes."""
    changes = []
    for _, tool in titles(timeline):
        old = tool.GetInput("StyledText")
        if not isinstance(old, str):
            continue
        new = add_www(old)
        if new != old:
            changes.append((old, new))
            if not dry_run:
                tool.SetInput("StyledText", new)
                if tool.GetInput("StyledText") != new:
                    sys.exit(f"{timeline.GetName()}: Resolve didn't keep {new!r}. The project wasn't saved. Its backup "
                             f"is \"{timeline.GetName()} (before www)\" in {TOP}/{BACKUPS}. Fix that line by hand, or "
                             "restore the backup, then run www again: it skips whatever already has www.")
    return changes


def put_in_www(project, data, only, dry_run):
    """www over the post timelines. Returns the labels (changed, already right, with no address)."""
    found, changed, right, missing = [], [], [], []
    for label, name, _, timeline in find_post_timelines(project, pick_posts(data, only)):
        if not www_timeline(timeline, dry_run=True):
            (right if has_address(timeline) else missing).append(label)
            continue
        if not dry_run:
            backup(project, timeline, "before www")
            refocus(project, timeline)
        found += [(label, old, new) for old, new in www_timeline(timeline, dry_run)]
        changed.append(label)
    found.sort(key=lambda change: max(len(row) for row in change[2].split("\n")), reverse=True)
    for label, old, new in found:
        print(f"{label}: {old!r} -> {new!r}")
    def count(n, word):
        return f"{n} {word}{'' if n == 1 else 's'}"

    print(f"\n{count(len(found), 'line')} in {count(len(changed), 'clip')} {'would change' if dry_run else 'changed'}, "
          "longest first.")
    if right:
        print(f"Already had www: {', '.join(right)}.")
    if missing:
        print(f"No address at all, so check these in Resolve: {', '.join(missing)}.")
    return changed, right, missing


def cover_slot(timeline, first, last):
    """The track the cover background goes on: one above the highest video track with footage in [first, last)."""
    found = [n for n in range(1, timeline.GetTrackCount("video") + 1)
             if any(item.GetMediaPoolItem() and item.GetStart() < last and item.GetEnd() > first
                    for item in timeline.GetItemListInTrack("video", n) or [])]
    if not found:
        sys.exit(f"{timeline.GetName()}: there's no footage in the last 2 seconds to put the cover over. Nothing was changed.")
    return max(found) + 1


def open_tracks(timeline, slot):
    """Free tracks slot and slot+1 for the cover: every item from track slot up moves two tracks up, top track
    first, and each track's name, lock and enabled state go with it. The timeline must be current: Resolve reports
    every track of any other timeline as off."""
    top, shift = timeline.GetTrackCount("video"), len(COVER_TRACKS)
    states = {n: (timeline.GetTrackName("video", n), timeline.GetIsTrackLocked("video", n),
                  timeline.GetIsTrackEnabled("video", n)) for n in range(1, top + 1)}
    if not any(enabled for _, _, enabled in states.values()):
        sys.exit(f"{timeline.GetName()}: Resolve reported every track as off, so nothing was changed. "
                 "Is it the current timeline?")
    for _ in range(shift):
        timeline.AddTrack("video")
    for n in range(1, top + shift + 1):
        timeline.SetTrackLock("video", n, False)
    for n in range(top, slot - 1, -1):
        # A track's items move together, transitions included: moved one by one, Resolve drops a dissolve that
        # joins two of them (R-1 Wed), and it won't move a transition on its own (R-4 Mon).
        items = timeline.GetItemListInTrack("video", n) or []
        if items and not timeline.MoveItems(items, {"trackIndex": n + shift,
                                                    "startFrame": min(i.GetStart() for i in items)}, False):
            sys.exit(f"{timeline.GetName()}: Resolve wouldn't move V{n}'s items to V{n + shift}. "
                     f"Its backup is in {TOP}/{BACKUPS}.")
        if timeline.GetItemListInTrack("video", n):
            sys.exit(f"{timeline.GetName()}: Resolve left items behind on V{n}. Its backup is in {TOP}/{BACKUPS}.")
        name, locked, enabled = states[n]
        timeline.SetTrackName("video", n + shift, name)
        timeline.SetTrackEnable("video", n + shift, enabled)
        timeline.SetTrackLock("video", n + shift, locked)
    for n, name in enumerate(COVER_TRACKS, slot):
        timeline.SetTrackName("video", n, name)
        timeline.SetTrackEnable("video", n, True)
    for n in range(1, slot):
        timeline.SetTrackLock("video", n, states[n][1])


def moved_as_expected(before, after, slot):
    """True if after (a snapshot) is before with every video item from track slot up two tracks higher, plus
    whatever is on the two cover tracks."""
    shift = len(COVER_TRACKS)
    want = sorted((kind, track + shift if kind == "video" and track >= slot else track, start, end, name)
                  for kind, track, start, end, name in before)
    got = sorted(row for row in after if not (row[0] == "video" and slot <= row[1] < slot + shift))
    return got == want


def cover_clips(media_pool, dry_run=False):
    """(background, cover) media pool clips, imported from campaign/images into an "images" bin if they aren't in
    the pool yet. A missing file stops everything first. A dry run only checks; it imports nothing."""
    root = media_pool.GetRootFolder()
    names = (BACKGROUND_CLIP, COVER_CLIP)
    found = {name: find_clip(root, name) for name in names}
    missing = [name for name in names if not found[name] and not (IMAGES / name).exists()]
    if missing:
        sys.exit(f"{', '.join(missing)} isn't in {IMAGES}, so nothing was changed. "
                 "Run python campaign/resolve/cover_media.py first.")
    if dry_run:
        return found[BACKGROUND_CLIP], found[COVER_CLIP]
    for name in names:
        if not found[name]:
            media_pool.SetCurrentFolder(subfolder(media_pool, root, IMAGES_BIN))
            imported = media_pool.ImportMedia([str(IMAGES / name)])
            if not imported:
                sys.exit(f"Resolve couldn't import {name}, so nothing was changed.")
            found[name] = imported[0]
    return found[BACKGROUND_CLIP], found[COVER_CLIP]


def place_cover(media_pool, timeline, clips, slot, first, last):
    """The background on track slot and the cover on slot+1, over [first, last), video only; then the cover is
    sized and placed. The timeline must be current: Resolve appends to the current timeline."""
    for clip, track, track_name in zip(clips, (slot, slot + 1), COVER_TRACKS):
        got = media_pool.AppendToTimeline([{"mediaPoolItem": clip, "startFrame": 0, "endFrame": last - first,
                                            "mediaType": 1, "trackIndex": track, "recordFrame": first}])
        item = got[0] if got else None
        if not item or item.GetTrackTypeAndIndex()[1] != track or (item.GetStart(), item.GetEnd()) != (first, last):
            sys.exit(f"{timeline.GetName()}: Resolve didn't put the {track_name} clip on V{track} over the last "
                     f"2 seconds. Its backup is in {TOP}/{BACKUPS}.")
    for key, value in (("ZoomX", COVER_ZOOM), ("ZoomY", COVER_ZOOM), ("Tilt", COVER_TILT)):
        item.SetProperty(key, value)


def cover_done(timeline, first, last):
    """True if the timeline already ends on the cover, False if it has no "cover" track. A "cover" track without
    both cover clips over [first, last) means an earlier run stopped part way, and that stops the run."""
    tracks = {timeline.GetTrackName("video", n): n for n in range(1, timeline.GetTrackCount("video") + 1)}
    if COVER_TRACK not in tracks:
        return False
    for track_name, clip in zip(COVER_TRACKS, (BACKGROUND_CLIP, COVER_CLIP)):
        items = timeline.GetItemListInTrack("video", tracks[track_name]) or [] if track_name in tracks else []
        if not any(i.GetName() == clip and (i.GetStart(), i.GetEnd()) == (first, last) for i in items):
            sys.exit(f"{timeline.GetName()} has a {COVER_TRACK!r} track but not the cover over its last 2 seconds: "
                     f"an earlier run stopped part way, so it was left as it is. {RESTORE}")
    return True


def add_covers(project, data, only, dry_run):
    """The cover under the end card of every post's clip. Returns (changed, skipped) labels."""
    posts = find_post_timelines(project, pick_posts(data, only))
    media_pool = project.GetMediaPool()
    clips = cover_clips(media_pool, dry_run)
    changed, skipped = [], []
    for label, name, _, timeline in posts:
        top = timeline.GetTrackCount("video")
        last = timeline.GetEndFrame()
        first = last - WINDOW
        if cover_done(timeline, first, last):
            skipped.append(label)
            print(f"{label}: already has the cover, left as it is")
            continue
        old = find_timeline(project, f"{name} ({COVER_NOTE})")
        if old and snapshot(old) != snapshot(timeline):
            sys.exit(f'{label}: {name!r} doesn\'t match its "({COVER_NOTE})" backup, so it was left as it is. '
                     f"If an earlier run stopped part way through it: {RESTORE} If you rebuilt the clip since, delete "
                     "or rename that old backup, then run cover again.")
        slot = cover_slot(timeline, first, last)
        moving = f"V{slot}-V{top} move up {len(COVER_TRACKS)}" if slot <= top else "nothing moves"
        print(f"{label}: the cover goes on V{slot}; {moving}")
        if dry_run:
            continue

        backup(project, timeline, COVER_NOTE)
        refocus(project, timeline)
        before = snapshot(timeline)
        open_tracks(timeline, slot)
        place_cover(media_pool, timeline, clips, slot, first, last)
        if not moved_as_expected(before, snapshot(timeline), slot) or timeline.GetEndFrame() != last:
            sys.exit(f"{label}: something already in {name!r} moved. Its backup is in {TOP}/{BACKUPS}.")
        changed.append(label)
    return changed, skipped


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
    cover = commands.add_parser("cover", help="put the cover under the end card in the last 2 seconds of every clip")
    cover.add_argument("--dry-run", action="store_true", help="say where each clip's cover would go, and change nothing")
    cover.add_argument("--only", action="append", default=[], metavar="LABEL", help='just this post, like "R-5 Mon" (repeatable)')
    www = commands.add_parser("www", help='put "www." in front of every hootinmusic.com in the clips')
    www.add_argument("--dry-run", action="store_true", help="list what would change, and change nothing")
    www.add_argument("--only", action="append", default=[], metavar="LABEL", help='just this post, like "R-5 Mon" (repeatable)')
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
    elif args.command == "www":
        changed, _, _ = put_in_www(project, data, args.only, args.dry_run)
    elif args.command == "cover":
        changed, skipped = add_covers(project, data, args.only, args.dry_run)
    else:
        changed, skipped = add_end_cards(project, data, styles, args.only, args.dry_run)
    if args.dry_run:
        print("\nDry run: nothing was changed.")
        return
    resolve.GetProjectManager().SaveProject()
    if args.command in ("add", "cover"):
        print(f"\n{len(changed)} changed, {len(skipped)} left as they were. Backups are in {TOP}/{BACKUPS}.")
    elif args.command == "www":
        print(f"\nSaved. The {len(changed)} changed clips' backups are in {TOP}/{BACKUPS}, named \"(before www)\".")


if __name__ == "__main__":
    main()
