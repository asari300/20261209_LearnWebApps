---
chapter: 1
section: 1
name: 骨組み
state: wip
apps: [portal]
---

# 1.1 骨組み（下書き）

状態: 下書き（S006、2026-12-10）。用語とカードは、置き場と記法が決まってから足す。

## この節で学ぶこと

- ページとレイアウト（`src/pages/` と `src/layouts/`）
- `Astro.props` で値を受け取る
- スロット `<slot />` で中身を差し込む
- 静的なエンドポイント（`/healthz`）
- Astro 7 の Rust コンパイラが、不正な HTML をエラーにすること

作ったコードは [src/Astro/portal/](../../../src/Astro/portal/) にある。

## ページ

`src/pages/` に置いたファイルが、そのまま URL になる。[index.astro](../../../src/Astro/portal/src/pages/index.astro) は `/` になる。`output: 'static'`（[astro.config.mjs](../../../src/Astro/portal/astro.config.mjs)）では、`astro build` のときに全ページが HTML になって `dist/` に出る。

## レイアウトと `Astro.props`、スロット

[Base.astro](../../../src/Astro/portal/src/layouts/Base.astro) は、`<html lang="ja">`・ヘッダ・フッタを持つ枠。ページごとに変わるのは 2 つ。

- `title`・`description`: ページが渡す値。レイアウトは `const { title, description } = Astro.props;` で受ける。`interface Props` を書くと、渡し忘れや型違いを `astro check` が見つける（`title` は必須、`description` は省略できる）。
- 本文: `<slot />` の場所に、レイアウトの子として書いた内容が入る。

ページ側は、レイアウトで本文を包む（[index.astro](../../../src/Astro/portal/src/pages/index.astro)）。

```astro
<Base title="LearnWebApps">
  <h1>LearnWebApps</h1>
</Base>
```

出典: Astro の文書「Layouts」。`Astro.props` でページの値を受け、`<slot />` でページの内容を差し込む。<https://docs.astro.build/en/basics/layouts/>（確認日 2026-12-10）

## 静的なエンドポイント

`src/pages/` の `.ts` に `GET` を書くと、HTML 以外のものも出せる。[healthz.ts](../../../src/Astro/portal/src/pages/healthz.ts) は、ビルドのときに 1 度だけ実行され、結果が `dist/healthz` というファイルになる。拡張子 `.ts` は出力の名前から外れる。要求のたびに動くのではない（それは 1.6 の SSR）。

出力は `{"status":"ok","framework":"astro"}`。共通お題の L0 の約束（`/healthz`）に近い形だが、ポータルは共通お題の実装ではなく、契約テストの対象でもない（`app.toml` は `kind = "static"`）。

出典: Astro の文書「Endpoints」。`.js` か `.ts` を `src/pages/` に置き、拡張子はビルドで外れる。<https://docs.astro.build/en/guides/endpoints/>（確認日 2026-12-10）。`healthz` というファイルになることは、手元の `astro build` で `dist/healthz` を確かめた（2026-12-10）。

## 不正な HTML はエラーになる

Astro 7 の Rust コンパイラは、不正な HTML に厳しい。閉じていないタグなどで、ビルドが止まる。手元では、`<div><p>x` だけの `.astro` を置くと `astro build` が `CompilerError: Unexpected token` で失敗した（2026-12-10、astro 7.4.14）。

出典: Astro の v7 への移行の文書。<https://docs.astro.build/en/guides/upgrade-to/v7/>（確認日 2026-12-10）

## 試してみる

1. `src/pages/about.astro` を作り、`Base` で包んで `/about` を出す。
2. `Base` の `description` を渡さないページと渡すページで、`<meta name="description">` を見比べる。
3. `title` を渡さずに `pnpm check` を実行し、エラーの出方を見る。
4. 閉じていないタグを書き、`pnpm build` が止まることを確かめてから直す。
