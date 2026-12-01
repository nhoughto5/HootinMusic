import releaseData from '../data/releases.json';
import { coverFiles } from './covers';
import { latestRelease, validateReleases, visibleReleases, type Release } from './releases';

// SITE_NOW and PREVIEW_DRAFTS exist for previews and tests: they show the site as it will look
// on a given day, with draft releases given a date. Real builds use neither.
export const now: Date = new Date(process.env.SITE_NOW ?? Date.now());
export const releases: Release[] = visibleReleases(validateReleases(releaseData, coverFiles), process.env.PREVIEW_DRAFTS || undefined);
export const latest: Release = latestRelease(releases);
