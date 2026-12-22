---
chapter: 1
section: 3
name: ギャラリーと達成度
state: wip
apps: [portal]
---

# 1.3 ギャラリーと達成度（下書き）

状態: 下書き（S027、2026-12-23）。用語とカードは、1.7 で足す。ブラウザでの見た目【未確認: ブラウザでの観察はユーザーが行う】。

## この節で学ぶこと

- 静的な HTML だけで、実装のカードを並べる
- ビルド時に集計して、進み具合を出す
- `image()` スキーマと `<Image />` で、画像を最適化して出す

## 静的な一覧

トップの [index.astro](../../../src/Astro/portal/src/pages/index.astro) は、`loadCatalog()` で読んだ `showcase` を [Card.astro](../../../src/Astro/portal/src/components/Card.astro) に 1 件ずつ渡す。frontmatter（`---` の間）のコードはビルドのときに動き、この節の時点では、出力は HTML と CSS だけで、トップに `<script>` は無い。1.4 で島が入り、今のトップは JavaScript を読む。

状態と目標レベルは [StatusBadge.astro](../../../src/Astro/portal/src/components/StatusBadge.astro) が文字で出す。枠の線の形と画像の濃さは補助で、色や濃さだけでは区別しない。レベルは `app.toml` の `level`（狙うレベル）で、契約テストを通った結果ではない。

## ビルド時の集計

集計は Astro に依存しない [catalog/progress.ts](../../../src/Astro/portal/src/catalog/progress.ts) に置き、Node の単体試験で読む。表示は [Progress.astro](../../../src/Astro/portal/src/components/Progress.astro)。

| 章のマス | 条件 |
| --- | --- |
| 解説なし | その章の原稿が 1 本も無い |
| 完成 | 原稿の節と、節の `apps` に挙げた実装が、すべて `done` |
| 予定 | 同じものが、すべて `planned` |
| 作成中 | それ以外 |

章と実装の対応は、原稿の frontmatter の `apps` に書く。無い id を書くと、1.2 の参照の検査でビルドが落ちる。

## `image()` と `<Image />`

コレクションのスキーマを関数にすると、`image()` を受け取れる。

> The `image` helper for the content collections schema lets you validate and import the image.

出典: <https://docs.astro.build/en/guides/images/>（確認日 2026-12-23）

`app.toml` に画像の鍵は無い。[content.config.ts](../../../src/Astro/portal/src/content.config.ts) は、`src/assets/thumbs/<id>.png` があれば、`app.toml` からの相対パスを `thumbnail` として足す。無ければ、カードは「画像はまだ無い」を出し、ビルドは落ちない。

`glob` ローダーは、ファイルの中身が同じなら前回の読み込みの結果を使う（手元の astro 7.4.14 の `dist/content/loaders/glob.js` で確かめた）。画像を足しても `app.toml` は変わらないので、`showcase` だけは毎回 store を空にしてから読む。

画像は `<Image />` で出す。文書は次のように書く。

> The `<Image />` component optimizes for CLS by automatically setting the correct `width` and `height` for your images.

`src/` の画像は変換され、`public/` の画像はそのまま写される。

> We recommend that local images are kept in `src/` when possible so that Astro can transform, optimize, and bundle them.

出典: <https://docs.astro.build/en/guides/images/>。既定の出力が WebP で `alt` が必須なことは <https://docs.astro.build/en/reference/modules/astro-assets/>（どちらも確認日 2026-12-23）

手元のビルドでは、640×400 の PNG が WebP になった（ポータル 30 kB → 16 kB、Wiki の 2 つは 7 kB → 2 kB）。

## サムネイルの撮影

```bash
uv run --locked --group thumbs playwright install chromium   # 初回だけ
mise run portal:thumbs
```

[scripts/shoot.py](../../../src/Astro/portal/scripts/shoot.py) が、各実装の `/` を 1280×800・倍率 0.5 で撮り、`src/assets/thumbs/<id>.png`（640×400）に書く。`static` は `build` の出力 `dist/` を配り、ほかは `start` で起動する。撮った画像はコミットし、CI では撮らない。起動できないものは飛ばして、最後に一覧を出す。

- 手元（WSL2、Ubuntu 26.04、Playwright 1.65.3）では sudo なしで動いた。ただし `--disable-gpu` と `--disable-software-rasterizer` を付けないと、`screenshot` がタイムアウトした。
- ブラウザの共有ライブラリが足りないと出る環境では、ユーザーが `sudo uv run --group thumbs playwright install-deps chromium` を実行する（エージェントは行わない）。
- ポータルの画像には、撮った時点のトップが写る。見た目を変えたら撮り直してコミットする。

## 試してみる

1. `src/Astro/portal/app.toml` の `state` を `done` にすると、第 1 章のマスがどうなるかを予想してから `pnpm build` で確かめる。
2. `src/assets/thumbs/portal.png` を一時的に動かしてビルドし、カードの代わりの表示を読む。
3. `pnpm build` のあと `dist/index.html` の `<img>` を探し、`width`・`height`・`loading` を読む。
