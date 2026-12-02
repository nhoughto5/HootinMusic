import { readFile } from 'node:fs/promises';
import { Resvg } from '@resvg/resvg-js';
import satori from 'satori';
import sharp from 'sharp';

// The picture shown when the site's link is shared: the latest cover as a print on paper,
// with its title and when it's out. Satori lays it out; resvg turns it into a PNG.
const WIDTH = 1200;
const HEIGHT = 630;
const FONTS = [
  { name: 'Fraunces', file: 'node_modules/@fontsource/fraunces/files/fraunces-latin-600-normal.woff', weight: 600 as const },
  { name: 'Courier Prime', file: 'node_modules/@fontsource/courier-prime/files/courier-prime-latin-400-normal.woff', weight: 400 as const },
];

type Node = { type: string; props: Record<string, unknown> };
const el = (type: string, style: Record<string, unknown>, children?: unknown, extra: Record<string, unknown> = {}): Node =>
  ({ type, props: { style, children, ...extra } });

export async function renderOgImage(input: { title: string; line: string; coverPath: string }): Promise<Buffer> {
  const fonts = await Promise.all(FONTS.map(async f => ({ name: f.name, data: await readFile(f.file), weight: f.weight, style: 'normal' as const })));
  const cover = await sharp(input.coverPath).resize(440, 440, { fit: 'cover' }).jpeg({ quality: 88 }).toBuffer();

  const tree = el('div', {
    width: WIDTH, height: HEIGHT, display: 'flex', alignItems: 'center', padding: '0 80px', gap: 64,
    backgroundColor: '#f2ead9', fontFamily: 'Courier Prime', color: '#2b2520',
  }, [
    el('div', {
      display: 'flex', padding: 16, backgroundColor: '#ffffff', transform: 'rotate(-2deg)',
      boxShadow: '0 12px 30px rgba(60, 40, 20, 0.28)',
    }, el('img', { width: 440, height: 440 }, undefined, { src: `data:image/jpeg;base64,${cover.toString('base64')}`, width: 440, height: 440 })),
    el('div', { display: 'flex', flexDirection: 'column', flex: 1 }, [
      el('div', { fontSize: 26, letterSpacing: 4, textTransform: 'uppercase', color: '#6b5f52' }, 'Hootin'),
      el('div', { fontFamily: 'Fraunces', fontWeight: 600, fontSize: 76, lineHeight: 1.05, marginTop: 14 }, input.title),
      el('div', { fontSize: 34, letterSpacing: 2, textTransform: 'uppercase', color: '#b64223', marginTop: 26 }, input.line),
    ]),
  ]);

  const svg = await satori(tree as unknown as Parameters<typeof satori>[0], { width: WIDTH, height: HEIGHT, fonts });
  return new Resvg(svg, { fitTo: { mode: 'width', value: WIDTH } }).render().asPng();
}
