import { defineConfig } from 'astro/config';

// 全ページを事前に HTML にする。要求時に描くページ（SSR）は 1.6 でアダプタと一緒に足す。
export default defineConfig({
  output: 'static',
  devToolbar: { enabled: false },
});
