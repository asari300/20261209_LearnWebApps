# 第 15 章 UI/UX とアクセシビリティ — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（`spec/wiki/assets/wiki.css` の最小の版、画面の要素の契約 4.4、`app.toml`、`run.py`）、第 1 章（ポータル、`registry.ts` と `content/showcase/` の載せ方、Python の Playwright）。共通の CSS の正（15.2）は横展開（README 6.1 の段階 3）の前に出す
- 見積もり: 節 6 個、セッション 6 回

## 1. ねらい

- 画面ごとに「何を目立たせ、何を引くか」を先に言葉で決め、それを色・大きさ・余白・位置の差に落とせる（型どおりの見た目にしない）。
- デザイントークン（色・余白・文字）を CSS 変数と cascade layers で組み、20 を超える実装に 1 つの正から配れる。
- WCAG 2.2 の AA（特にコントラスト、フォーカス、ターゲットの大きさ、エラーの示し方）を、axe と自前の試験で機械的に確かめられる。
- フォームのエラー、読み込み中・空・エラーの状態、楽観的な更新を、スクリーンリーダーとキーボードでも伝わる形で作れる。
- LCP・INP・CLS のしきい値と、それぞれを悪くする典型の原因を説明できる（測り方と全実装の比較は第 26 章）。
- container queries、`:has()`、入れ子、`@layer`、`light-dark()`、View Transitions を、Baseline の状態を見て使うか決められる。

## 2. 範囲

- やること: 共通の CSS `wiki.css` の正の版と配り方、ポータルの見た目の作り込み、UI のパターン集（ポータルの `/lab/ui-patterns/`）、直す前後を比べる島、axe と Playwright によるアクセシビリティの走査（ポータルと全 Wiki 実装に当てられるもの）、Core Web Vitals の悪い例と直した例、今の CSS と Tailwind の見比べ、国際化の基本（`lang`、`Intl`、論理プロパティ、和文の改行）。
- やらないこと: Core Web Vitals の実測の手順と全実装の比較表（第 26 章）、各フレームワークの画面の実装（第 7〜12 章。この章は CSS と契約の要素の追加の案まで）、デザインツール（Figma など）の操作、ネイティブアプリのアクセシビリティ、画面読み上げソフトの実機での網羅的な検証（ユーザーの確認に回す）、Web フォントの配信。

## 3. 節立て

版は 2026-12-09 に `npm view` と PyPI で、ブラウザの対応は webstatus.dev の Baseline で確かめた（14 章）。

| 節 | 作るもの | 学ぶこと | 技術と版 |
| --- | --- | --- | --- |
| 15.1 意図のあるデザイン | `content/chapters/15-ui-ux/design-brief.md`（Wiki の 5 画面とポータルのトップについて、主役 1 つ・脇役・引くものを表にした設計の覚え書き）、ポータルのトップと用語の詳細の直す前の版の保存（`src/Astro/portal/src/pages/lab/ui-before-after/before/`） | 視覚の階層、強調の予算（目立つ色は 1 画面 1 か所）、近さとそろえ、余白のリズム、文字の大きさの段（比 1.25）、情報の密度 | 素の HTML と CSS |
| 15.2 トークンと共通の CSS | `spec/wiki/assets/wiki.css`（正）、`spec/wiki/assets/sync_css.py`（写しの一致の検査と書き込み）、`spec/wiki/assets/contrast.py`（トークンの組のコントラスト比）、ポータルの `src/styles/wiki.css`（写し）と `global.css` の書き換え | CSS 変数の 3 段（基本の値 → 役割 → 部品）、`@layer reset, tokens, base, layout, components, states;`、`color-scheme` と `light-dark()`、`prefers-reduced-motion`、システムフォントの和文の並び、`clamp()` による流体の文字 | `light-dark()`（Baseline 広く 2026-11）、`@layer`（広く）、`oklch()`・`color-mix()`（広く 2025-11） |
| 15.3 アクセシビリティの走査 | `spec/wiki/a11y/scan.py`（Python の Playwright で axe を注入）、`spec/wiki/a11y/keyboard.py`（Tab の順とフォーカスの見え方）、`mise run a11y <dir>`、ポータルの `tests/test_a11y.py` | WCAG 2.2 の AA の主な基準（1.4.3、1.4.11、2.4.7、2.4.11、2.5.8、3.3.1、3.3.3、4.1.2）、ARIA の第 1 の規則（ネイティブの要素を先に使う）、アクセシビリティツリー、自動で見つかるものと見つからないもの | axe-core 4.14.1（`axe.min.js` をポータルの `node_modules` から読む）、Python の playwright 1.65.3 |
| 15.4 UI のパターン集 | `src/Astro/portal/src/pages/lab/ui-patterns/` の 8 ページ: `form-errors`、`states`（読み込み中・空・エラー）、`optimistic`、`dialog`、`disclosure`、`live-region`、`skip-link`、`theme`。動きの要るものだけ `src/islands/ui-patterns/*.svelte` | エラーの要約とフィールドの横のエラー（`aria-invalid`・`aria-describedby`・送信後に要約へフォーカス）、`:user-invalid`、スケルトンと 0.3 秒の遅延表示、`aria-busy`、`role="status"`、楽観的な更新と失敗時の巻き戻し、`<dialog>` の `showModal()` とフォーカスの戻し、APG のパターン | `<dialog>`（広く）、`popover`（新しく 2025-01）、`:user-invalid`（広く 2026-05）、svelte 5.60.2 |
| 15.5 今の CSS・Tailwind・国際化 | `/lab/ui-patterns/modern-css`（container queries のカード、`:has()` によるフォームの状態、入れ子、`@scope` の比較）、`/lab/ui-patterns/i18n`、`src/CSS/tailwind-compare/`（同じ用語カードを Tailwind と素の CSS で書いた 2 版と、出力の大きさの比較の表） | 対応の状態で採否を決める手順（Baseline の広く・新しく・限定）、Tailwind 4 の `@theme` と CSS 変数、ユーティリティと意味のあるクラスの得失、部品のライブラリ（ヘッドレス型の bits-ui と、スタイル付きの Radix Themes）を選ぶ基準、`lang` と `Intl.DateTimeFormat`・`Intl.Segmenter`、論理プロパティ、和文の `word-break` | container queries（広く 2025-08）、`:has()`（広く 2026-06）、入れ子（広く 2026-06）、`@scope`（新しく 2026-03）、tailwindcss 4.3.5・@tailwindcss/cli 4.3.5、bits-ui 2.24.0、@radix-ui/themes 3.3.0（読むだけ） |
| 15.6 前後の比較と Web Vitals | `src/Astro/portal/src/islands/ui-before-after/`（前と後を切り替えて見せる島）、`/lab/ui-vitals/`（LCP・CLS・INP の悪い例と直した例を 3 組）、View Transitions の例 | LCP の要素と `fetchpriority`、画像の `width`・`height` と CLS、長いタスクの分割と INP、`web-vitals` の `onLCP`・`onCLS`・`onINP`、同じ文書の View Transitions と `prefers-reduced-motion` | web-vitals 6.2.3、View Transitions（同じ文書は新しく 2025-10、文書をまたぐものは限定）、lighthouse 13.7.0（engines は Node `>=22.19`） |

### 3.1 共通の CSS の配り方（決定）

GlobeMode の前例に従い、**正を 1 つ決めて各実装が写す。共有のビルドの仕組みは足さない。**

- 正は `spec/wiki/assets/wiki.css`（第 0 章が置いた最小の版を、この章が引き取って育てる）。1 枚のファイルで `@import` もフォントも持たない。大きさは 12 KB 以下（`sync_css.py --check` が確かめる）。
- 写す理由: 各実装は独立したプロジェクトで、静的ファイルの出し方が違い、外部 CDN を使わない約束がある（第 0 章 4.4）。正の場所を参照すると、実装を単独で動かせなくなる。
- 写しの場所は各実装の `app.toml` に `css = "static/wiki.css"` のように書く（第 0 章への依頼）。写しの 1 行目は `/* wiki.css v3 — 正は spec/wiki/assets/wiki.css。ここを直さない */`。
- `sync_css.py --check` は全 `app.toml` の `css` を読み、正とバイト単位で同じかを確かめる。違えばパスを列挙して 1 で終わる。`--write` は写しを上書きする。mise のタスクは `css:check`・`css:sync`。`css:check` は `mise run check` に入れる。
- 実装ごとの手直しは写しを変えず、層の外（`@layer` に入れない規則）に書いた別のファイルで行う。層の外の規則はどの層よりも強いので、正を壊さずに上書きできる。
- 変数の名前は第 0 章と GlobeMode に合わせ、接頭辞を付けない: 色は `--bg`・`--fg`・`--muted`・`--border`・`--surface`・`--accent`・`--accent-fg`・`--err`・`--ok`・`--focus`、余白は `--space-1`〜`--space-6`（4・8・12・16・24・40 px）、文字は `--text-sm`・`--text-base`・`--text-lg`・`--text-xl`・`--text-2xl`、ほかに `--radius`・`--font-sans`・`--font-mono`・`--measure`（本文の行の長さ 40em）。
- 明暗: 既定は OS に従う（`:root { color-scheme: light dark; }` と `light-dark()`）。手動の切り替えは `<html data-theme="light|dark">` で `color-scheme` を固定するだけにし、切り替えの UI（`localStorage` のキーは `lwa.theme`）はポータルだけに置く。Wiki の実装には JS を求めない。
- 色の値は GlobeMode の確かめ済みの組（明 `#1b1b1b`/`#fff`、暗 `#e6edf3`/`#0d1117`）から始め、`contrast.py` で次を満たす: 本文と `--muted` は背景に対して 4.5 以上、`--border` と `--focus` は 3 以上（1.4.11）、`--accent-fg` は `--accent` の上で 4.5 以上。
- 契約の要素（第 0 章 4.4 の `#term-list`、`#errors li[data-field]`、`ul[data-rel]` など）を ID と属性で選び、クラス名を実装に求めない。

## 4. 共通お題との関係

- 新しい実装は作らない。L0〜L2 の全実装の見た目を `wiki.css` で揃え、アクセシビリティの走査 `mise run a11y <dir>` を当てられるようにする。
- 走査は契約テストとは別の結果にする: `spec/wiki/results/<id>.a11y.json`（`{"id","checked_at","axe":"4.14.1","violations":0,"pages":[...]}`）。見るページは `/`、`/terms`、`/terms/http`、`/terms/new`、検証に失敗した後のフォーム（空の送信）の 5 つ。それぞれ明と暗（`color_scheme` の切り替え）で 2 回。
- 契約の要素に足してほしいもの（第 0 章への依頼。横展開の前に決める）: 入力ごとの `<label for>`、検証の失敗時の `aria-invalid="true"` と `aria-describedby` でエラーの文に結ぶこと、`#errors` に `tabindex="-1"` と見出し、先頭のスキップリンク `<a href="#main">`、`<main id="main">`。どれも数行で、各実装の負担は小さい。

## 5. ポータルへの載せ方

| タイトル | 概要（40〜60 字） | サムネイルに写すもの |
| --- | --- | --- |
| 見た目を直す前と後 | ポータルと Wiki の画面を、意図を決める前と後で切り替え、何を目立たせ何を引いたかを示す | 用語の詳細の前後を左右に並べたもの |
| UI のパターン集 | フォームのエラー、読み込み中と空の状態、楽観的な更新、ダイアログを、キーボードでも試せる見本で集める | `form-errors` のエラーの要約 |
| Web Vitals の悪い例と直し方 | LCP・CLS・INP を悪くする典型の 3 例と直した版を並べ、その場で値を出して見比べる | CLS の例で、ずれる前後の枠 |

- 島 `ui-before-after`（`kind: client`、`client:visible`）: 2 つの `<iframe>`（`/lab/ui-before-after/before/…` と `/lab/ui-before-after/after/…`）を、ラジオボタン 2 個（前・後）か左右並べで見せる。横に 15.1 の設計の覚え書きの要点と、`contrast.py`・axe の数（違反の件数）をビルド時の JSON から出す。スライダーは使わない（キーボードと読み上げで扱いにくいため）。
- `/lab/ui-patterns/` と `/lab/ui-vitals/` は `kind: static` の章のページからリンクする。動きのある部分だけ島にする。

## 6. 用語の候補

`design-token`（デザイントークン）、`visual-hierarchy`（視覚の階層）、`typographic-scale`（文字の大きさの段）、`contrast-ratio`（コントラスト比）、`color-scheme`（color-scheme）、`dark-mode`（ダークモード）、`responsive-design`（レスポンシブデザイン）、`container-queries`（コンテナクエリ）、`has-selector`（`:has()`）、`css-nesting`（CSS の入れ子）、`cascade-layers`（カスケードレイヤー）、`css-custom-properties`（CSS 変数）、`baseline-web-features`（Baseline）、`tailwind-css`（Tailwind CSS）、`utility-first-css`（ユーティリティファースト）、`headless-ui`（ヘッドレス UI）、`wcag`（WCAG）、`wcag-2-2`（WCAG 2.2）、`wai-aria`（WAI-ARIA）、`aria-live-region`（ライブリージョン）、`accessibility-tree`（アクセシビリティツリー）、`screen-reader`（スクリーンリーダー）、`focus-management`（フォーカスの管理）、`skip-link`（スキップリンク）、`target-size`（ターゲットの大きさ）、`axe-core`（axe-core）、`lighthouse`（Lighthouse）、`core-web-vitals`（Core Web Vitals）、`lcp`（LCP）、`inp`（INP）、`cls`（CLS）、`view-transitions-api`（第 1 章と共有）、`optimistic-update`（楽観的な更新）、`skeleton-screen`（スケルトン）、`empty-state`（空の状態）、`form-validation-ux`（フォームの検証の UX）、`prefers-reduced-motion`、`internationalization`（国際化）、`logical-properties`（論理プロパティ）

関係の例:

- `wcag-2-2` 上位 `wcag`
- `aria-live-region` 上位 `wai-aria`
- `inp` 上位 `core-web-vitals`
- `container-queries` 上位 `responsive-design`
- `tailwind-css` 代替 `css-custom-properties`、`design-token` 前提 `css-custom-properties`

## 7. Anki のカードの例

目標 45 枚（穴埋め 30、穴埋め選択 15）。原稿は `content/cards/15-ui-ux/`。記法の細部（`answer` を値で書くか番号で書くか）は第 3 章の検証器に合わせる。

```yaml
- text: WCAG 2.2 の AA で、通常の大きさの文字に求められるコントラスト比は [[4.5]]:1 以上である。
- text: WCAG 2.2 の 2.5.8 で、ポインタのターゲットに求められる最小の大きさは [[24]] CSS ピクセル四方である。
- text: Core Web Vitals で、INP が良いとされるのは [[200]] ミリ秒以下である。
- question: Core Web Vitals で、レイアウトのずれを表す指標は [[]] である。
  choices: ["CLS", "LCP", "INP", "TTFB"]
  answer: "CLS"
- question: 明と暗の 2 つの値を、要素の color-scheme に応じて切り替える CSS の関数は [[]] である。
  choices: ["light-dark()", "color-mix()", "prefers-color-scheme()", "env()"]
  answer: "light-dark()"
```

## 8. 小演習の案

1. `wiki.css` の `--muted` を明で `#999` に変え、`mise run css:check` は通るが `contrast.py` と `mise run a11y` が落ちることを確かめ、4.5 を満たす最も薄い灰色を求めて戻す。
2. `wiki-stdlib` のフォームから `aria-describedby` を外し、axe では検出されず `keyboard.py` の「エラーの文が読み上げの名前か説明に入る」検査だけが落ちることを確かめる（自動の検査の限界）。
3. `/lab/ui-vitals/` の CLS の悪い例で、画像に `width`・`height` を足すか `aspect-ratio` を付けて、表示される CLS が 0.1 以下になるようにする。
4. 用語カードを media queries から container queries に書き換え、ポータルの細い列と広い列の両方で 2 段組みが正しく切り替わることを Playwright で確かめる。
5. `optimistic` の例で、サーバの失敗（擬似的に 50% で 500）のときに表示を巻き戻し、`role="status"` で失敗を知らせる処理を足す。

## 9. 前提と環境

- ツール: 追加の導入は無し。axe-core と web-vitals はポータルの devDependencies として `pnpm add -D` で入れる。Python 側は新しい依存を足さず、`page.add_script_tag(path=…/axe-core/axe.min.js)` で注入する（`axe-playwright-python` 0.1.10 は使わない。axe の版をポータルと揃えるため）。Tailwind は `src/CSS/tailwind-compare/` の中だけで `@tailwindcss/cli` を使う。
- Lighthouse は `pnpm dlx lighthouse@13.7.0` に `CHROME_PATH` で Playwright の Chromium を渡す。動かなければこの章では使わず、第 26 章に回す【未確認】。
- RAM 7 GB: 走査は実装を 1 個ずつ起こし、Chromium は 1 つのブラウザで 1 ページずつ。`astro preview` と Wiki の実装 1 個の 2 つまで。
- **エージェントができること**: CSS・検査のスクリプト・パターン集・島の実装、`mise run a11y` と `css:check` の実行、写しの同期、解説とカードの原稿。
- **ユーザーが行うこと**: スクリーンリーダー（Windows の NVDA かナレーター）での読み上げの確認（Windows 側の操作）、実機のスマートフォンでの見え方とタップの確認、色の最終的な好みの判断、sudo の要る Chromium の依存ライブラリの導入。

## 10. セッション分割

| 順 | `<topic>` の候補 | 節 | 並行 |
| --- | --- | --- | --- |
| 1 | `ui-tokens` | 15.1・15.2 | 第 0 章の `wiki-reference-stdlib` と第 1 章の `astro-portal-gallery` の後。横展開の前に単独で |
| 2 | `ui-a11y-scan` | 15.3 | 1 の後。3 と並行できる |
| 3 | `ui-patterns` | 15.4 | 1 の後。2 と並行できる（触るのは `lab/ui-patterns/` と `islands/ui-patterns/` だけ） |
| 4 | `ui-modern-css` | 15.5 | 3 の後（パターン集の枠を使う） |
| 5 | `ui-before-after-vitals` | 15.6 | 2 と 3 の後（axe の数を島に出す） |
| 6 | `ui-lesson` | 解説・小演習・用語・カード | 5 の後 |

各セッションは自分の節の解説の下書き（`content/chapters/15-ui-ux/<節>.md`）まで書き、6 で通して整える。写しの同期（`css:sync`）は、正を変えたセッションが同じコミットで行う。

## 11. 完了の定義

- 15.2: `mise run css:check` が終了コード 0（全 `app.toml` の写しが正と一致し、正は 12 KB 以下）。`uv run spec/wiki/assets/contrast.py` が明暗の全組で基準（4.5 か 3）を満たし、組と比を表で出す。`contrast.py --selftest` が `#767676` と `#fff` で 4.54 を返す。
- 15.3: `mise run a11y src/Python/wiki-stdlib` が 5 ページ × 明暗で axe の違反 0 件（タグ `wcag2a`・`wcag2aa`・`wcag21a`・`wcag21aa`・`wcag22aa`）。`keyboard.py` が次を確かめる: 最初の Tab でスキップリンクにフォーカス、フォーカスのある要素の `outline` が `none` でない、検証の失敗の後に `#errors` にフォーカスが移る、エラーの文が `aria-describedby` で入力に結ばれる。わざと壊した fixture（`spec/wiki/a11y/fixtures/broken.html`）では 0 以外で終わる。
- 15.4〜15.6: ポータルで `pnpm check && pnpm build` が 0、`uv run pytest tests/test_a11y.py` が `/`、`/wiki/http/`、`/lab/ui-patterns/` の全ページ、`/lab/ui-vitals/`、`/lab/ui-before-after/` を明暗で走査して違反 0 件。`dialog` のページで Esc で閉じ、フォーカスが開いたボタンに戻る試験がある。`prefers-reduced-motion: reduce` を模した実行で View Transitions とアニメーションの時間が 0 になる。
- 15.5: `src/CSS/tailwind-compare/` で `pnpm build` が 0、比較の表（出力 CSS のバイト数と gzip 後）が `README.md` にある。
- 全節: markdownlint が `content/chapters/15-ui-ux/` で警告 0 件。カードの検証の ERROR が 0 件。`content/showcase/` の 3 枚がビルドに載る。

## 12. 他章との分担と依頼

- **第 0 章へ**: 4.4 の画面の要素に、`<label for>`、`aria-invalid`・`aria-describedby`、`#errors` の `tabindex="-1"`、スキップリンクと `<main id="main">` を足してほしい（第 4 節）。`app.toml` に `css`（写しのパス）を足してほしい。`wiki.css` の変数の名前は `--bg`・`--fg`・`--accent`・`--err` をそのまま使い、足す。
- **第 1 章へ**: CSS 変数の名前は `--color-bg` ではなく第 0 章の `--bg` 系に揃えてほしい。ポータルは `src/styles/wiki.css` を写しとして持ち、`global.css` はそれを読み込む。カードの DOM とクラス名は第 1 章が決め、この章は `<style>` と `global.css` だけを差し替える。
- **第 7〜12 章へ**: 各実装は `wiki.css` を写し（`mise run css:sync`）、手直しは層の外の別ファイルで行う。`mise run a11y <dir>` の違反 0 件を、完了条件に入れるかどうかはスーパーバイザーが決める（下の質問 1）。
- **第 17 章へ**: `css:check` と `a11y` を CI の差分検査に載せてほしい。Playwright の共通の起動部分は 17 章と共有する。
- **第 26 章へ**: `/lab/ui-vitals/` の例と `web-vitals` の組み込みを、実測と比較表の題材に渡す。CWV の測り方（フィールドとラボ、CrUX）はそちらで扱う。
- **第 2 章へ**: 6 章の用語の slug と、`view-transitions-api` が第 1 章と重なることの調整。

## 13. リスクと未決事項

- 写す方式は、正を変えたときに 20 を超える写しが同じコミットで動く。`css:sync` で機械的に揃えられるが、差分が大きく見える。代わりに各実装が正を参照する（シンボリックリンクやビルド時の複写）案は、実装の独立を崩すので採らない。
- `light-dark()` は広く使える基準に入ってまだ 1 か月（2026-11-13）。古いブラウザでは色が付かないので、`:root` に明の値を先に書いた上で上書きする。
- axe の自動の検査で見つかるのは問題の一部で、WCAG 2.2 で増えた基準のうち axe の `wcag22aa` タグの規則は `target-size` の 1 つだけ。フォーカスの隠れ（2.4.11）やエラーの示し方は `keyboard.py` と人の確認で補う。
- フレームワークの部品（Django の forms、Rails の form helpers など）が出すエラーの HTML は形がまちまちで、`aria-describedby` を足す手間が実装によって大きく違う。
- WCAG 3 は作業草案の段階（2026-09 に更新）で、この章では紹介だけにする。

ユーザーに聞くこと:

1. 各 Wiki 実装の完了条件に「axe の違反 0 件」を入れるか（入れると第 7〜12 章の作業が少し増える）。
2. 色の方向（アクセントの色相、落ち着いた色か鮮やかな色か）に好みがあるか。無ければ GlobeMode の配色から始める。
3. スクリーンリーダーでの確認を、Windows の NVDA とナレーターのどちらで行うか（ユーザーの作業になる）。

## 14. 出典

確認日はすべて 2026-12-09。

- WCAG 2.2（W3C 勧告、2024-12-12 版。追加の 9 基準、4.1.1 の削除、1.4.3 の 4.5:1 と 3:1）: <https://www.w3.org/TR/WCAG22/>
- 2.5.8 Target Size (Minimum) の 24 CSS ピクセルと間隔の例外: <https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html>
- WCAG 3 の状態（2026-09 に草案の更新、ページの更新は 2026-11-16）: <https://www.w3.org/WAI/standards-guidelines/wcag/wcag3-intro/>
- WAI-ARIA 1.2（W3C 勧告、2023-06-06）: <https://www.w3.org/TR/wai-aria/>
- Core Web Vitals の 3 指標と 75 パーセンタイル（ページの更新 2024-10-31）: <https://web.dev/articles/vitals>
- LCP 2.5 秒・4.0 秒（更新 2025-09-04）: <https://web.dev/articles/lcp>。INP 200・500 ミリ秒（更新 2025-09-02）: <https://web.dev/articles/inp>。CLS 0.1・0.25: <https://web.dev/articles/cls>
- Baseline の状態（container-queries、has、nesting、cascade-layers、light-dark、scope、view-transitions、cross-document-view-transitions、color-mix、oklab、popover、dialog、user-pseudos、text-wrap-balance、word-break-auto-phrase）: <https://webstatus.dev/>（API `https://api.webstatus.dev/v1/features/<id>`）
- axe-core 4.14.1 と @axe-core/playwright 4.14.1（`npm view`）: <https://www.npmjs.com/package/axe-core>。タグ `wcag22aa` の規則: <https://github.com/dequelabs/axe-core/blob/v4.14.1/doc/rule-descriptions.md>
- lighthouse 13.7.0 と engines、web-vitals 6.2.3、tailwindcss 4.3.5、@tailwindcss/cli 4.3.5、bits-ui 2.24.0、@radix-ui/themes 3.3.0（`npm view`）: <https://www.npmjs.com/package/lighthouse>
- Python の playwright 1.65.3、axe-playwright-python 0.1.10: <https://pypi.org/project/playwright/>
- 手本: GlobeMode の `doc/web-apps.md` 2.1（配色の変数の正を 1 つにして各アプリに写す、明・暗・OS の 3 択、コントラスト比の実測値）
- 【未確認】axe-core 4.14.1・lighthouse 13.7.0・web-vitals 6.2.3 の公開日（`npm view <pkg> time.<版>` が値を返さなかった）、Lighthouse が Playwright の Chromium で動くこと、CLS のページの更新日、WAI-ARIA 1.3 の現在の段階、APG の現行の版
