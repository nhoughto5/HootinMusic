import type { APIRoute } from 'astro';
import { coverPath } from '../lib/covers';
import { renderOgImage } from '../lib/og';
import { heroText } from '../lib/releases';
import { latest, now } from '../lib/site-data';

// "Out Friday, January 15" before release, "Out now" for a while after, then just the month and year
export const GET: APIRoute = async () => {
  const when = heroText(latest, now).meta.split(' · ').pop() as string;
  const png = await renderOgImage({ title: latest.title, line: when, coverPath: coverPath(latest.cover) });
  return new Response(new Uint8Array(png), { headers: { 'Content-Type': 'image/png' } });
};
