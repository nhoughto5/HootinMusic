import { existsSync, readFileSync } from 'node:fs';

export type State = 'launch' | 'release';

/** Where a page's HTML lands: '' is the home page, '404' is the not-found page. */
export function pagePath(state: State, path: string): string {
  if (path === '404') return `dist-test/${state}/404.html`;
  return `dist-test/${state}/${path ? `${path}/` : ''}index.html`;
}

export function exists(state: State, path: string): boolean {
  return existsSync(pagePath(state, path));
}

export function page(state: State, path: string): string {
  return readFileSync(pagePath(state, path), 'utf8');
}
