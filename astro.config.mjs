import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://www.hootinmusic.com',
  // The build tests write their two builds elsewhere, so they never touch dist/
  outDir: process.env.ASTRO_OUT_DIR ?? 'dist',
  build: { format: 'directory' },
  integrations: [sitemap()],
});
