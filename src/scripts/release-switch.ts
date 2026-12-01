import { isOnOrAfter } from '../lib/dates';

// A backup for release day: the site rebuilds hourly and switches "Pre-save" to "Listen" itself,
// but if that day's builds run late, the page makes the same switch in the visitor's browser,
// by the same rule (midnight in Vancouver).
const hero = document.querySelector<HTMLElement>('.hero[data-release-date]');
if (hero && isOnOrAfter(hero.dataset.releaseDate as string, new Date())) {
  const meta = hero.querySelector('[data-meta]');
  if (meta) meta.textContent = hero.dataset.outMeta ?? meta.textContent;
  const button = hero.querySelector('[data-button]');
  if (button) button.textContent = hero.dataset.outButton ?? button.textContent;
  const stamp = hero.querySelector('[data-stamp]');
  if (stamp) {
    if (hero.dataset.outStamp) stamp.textContent = hero.dataset.outStamp;
    else stamp.remove();
  }
}
