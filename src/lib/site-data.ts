import { readFileSync } from 'node:fs';
import releaseData from '../data/releases.json';
import { coverFiles } from './covers';
import { latestRelease, validateReleases, visibleReleases, type Release } from './releases';

// SITE_NOW and PREVIEW_DRAFTS exist for previews and tests: they show the site as it will look
// on a given day, with draft releases given a date. RELEASES_FILE lets the build tests use their own
// copy of the release data, so editing the real file (as on kickoff day) never breaks them.
// Real builds use none of these.
const data: unknown = process.env.RELEASES_FILE ? JSON.parse(readFileSync(process.env.RELEASES_FILE, 'utf8')) : releaseData;

export const now: Date = new Date(process.env.SITE_NOW ?? Date.now());
export const releases: Release[] = visibleReleases(validateReleases(data, coverFiles), process.env.PREVIEW_DRAFTS || undefined);
export const latest: Release = latestRelease(releases);
