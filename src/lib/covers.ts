import type { ImageMetadata } from 'astro';

// Every file in src/assets/covers/, by file name, so releases.json can name its cover.
const modules = import.meta.glob<{ default: ImageMetadata }>('../assets/covers/*', { eager: true });
const byName = new Map(Object.entries(modules).map(([path, mod]) => [path.split('/').pop() as string, mod.default]));

export const coverFiles: string[] = [...byName.keys()];

export function coverFor(name: string): ImageMetadata {
  const image = byName.get(name);
  if (!image) throw new Error(`No cover called ${name} in src/assets/covers/`);
  return image;
}

/** The cover's file on disk, for the link preview image (which is drawn outside Astro's image pipeline). */
export function coverPath(name: string): string {
  return `src/assets/covers/${name}`;
}
