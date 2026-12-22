import react from '@astrojs/react';
import svelte from '@astrojs/svelte';
import { defineConfig } from 'astro/config';

// 全ページを事前に HTML にする。要求時に描くページ（SSR）は 1.6 でアダプタと一緒に足す。
// site は JSON-LD の @id の元。公開先のドメインが決まるまでは開発サーバーの URL（plan 13 の未決事項）。
export default defineConfig({
  site: 'http://localhost:4321',
  output: 'static',
  devToolbar: { enabled: false },
  integrations: [svelte(), react({ include: ['**/*.tsx'] })],
});
