# S021 `portal-harden`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s021-portal-harden` |
| worktree | `.git-worktree/s021-portal-harden` |
| 章と節 | 第 1 章・第 2 章（ポータルと用語の検査の見直し） |
| セッション記録 | スーパーバイザーが保存したら書く |

## 依頼

監査で見つかった問題のうち、ポータル `src/Astro/portal/` と用語の検査の分を、最小の変更で根本から直す（8 項目）。依存は足さない。

## 決めたこと

- 項目 2（日付）: Astro の frontmatter の読み取りは `yaml` を `customTags: ["timestamp"]` で呼ぶので、引用符なしの `2026-02-31` は 03-03 の `Date` になり、検査に届かない。手元でビルドして確かめた（読み直しを外すと、`checked: 2026-02-31` の原稿でビルドが 0 で終わる）。直し方は、README の書き方（引用符なし）を変えず、`content.config.ts` の `parseData` で、ファイルの frontmatter を同じ YAML の timestamp なし（core スキーマ）で読み直して渡す。原稿 91 枚を直さずに済み、並行して語を足す別のセッションの原稿も落ちない。引用符つきに変える案は、全原稿の書き換えと、他セッションとの食い違いが出るので採らなかった。検査を通った出力（`Date`）を再検査にかけるので、`schema.ts` は `Date` を文字列に戻してから日付を見る。
- 項目 3（ストア）: 手順どおりに再現しなかったので、直しは入れない（下の「残したこと」）。
- 項目 4（`</script>`）: 属性値の中の `<` はタグとして読まれない（`<meta name="description" content="…">` に生の `</script><img …>` が出るが無害）。試験は属性値を除いた HTML で見る。
- 項目 5: 上限 24 は `neighborhood.ts` の `MAX_NEIGHBORS`。判定は純関数 `canDraw`。実際の最大は `http` の 16。
- 項目 6: `cmp` は `relations.ts` に置き、`seed.ts` が読み込む。
- 項目 7: 分類の IRI を `<site>/glossary/#category-<id>` にした。`doc/plan/chapters/02-glossary-ontology.md` の 151 行目の「IRI は引いても何も返らないまま」は古くなった（触ってよい範囲の外なので直していない）。
- 項目 8: `TermLink` に `fallbackLang` を足し、`TermList` が `by="en"` のとき `en` を渡す。`abcLetter` は NFKC をやめて NFKD（`Étude` は `E`）。`neighborhood.ts` の `Node` は他で使われていないので export を外した（`grep` で確認）。

## やったこと

- `validate.ts`: `alternative` も `broader` と重ならない検査に入れた（`related-overlaps-broader`、メッセージに種類が出る）。
- `schema.ts`: 実在しない日、`chapters` の重複、`sources[].title` の空白だけ、`ja`・`en`・別名・`definition` の途中の改行を落とす。`yomi` は正規表現が改行を落とす（試験だけ足した）。
- `content.config.ts`: 上記の読み直し。
- `[slug].astro` ・`neighborhood.ts`: 図は `canDraw` のときだけ。
- `jsonld.ts` と `content/chapters/02-glossary-ontology/2-4-export.md`: 分類の IRI。
- `content/glossary/README.md`: `alternative` の規則、frontmatter の規則、日付の説明。
- 試験の fixture: `bad-alternative-broader`、`bad-date-unquoted`、`bad-fields/` に 8 枚、`xss-script-close`。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 全体の検査 | `mise run check` | ○（終了コード 0） |
| ポータルの試験の数 | `pnpm test` | 54 → 62 件、すべて通る |
| 既存の 91 語が新しい検査に落ちない | `pnpm build` | ○（落ちた語 0） |
| `spec/wiki/seed.json` が原稿からの出力と一致 | `portal:check` の中の試験 | ○（`seed.json` は変わらない） |
| 引用符なしの `2026-02-31` を、Astro の読み取りのままだと通す | 読み直しを外して `glossary-build.test.mjs` | 試験が落ちる（確認した） |
| `</script>` の escape を消すと試験が落ちる | `[slug].astro` の `.replace(/</g, …)` を外して試験 | 落ちる（確認した）。戻すと通る |
| 項目 3 の再現 | 下 | 再現しなかった |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- 項目 3 は直していない。手順（分類に無い `category` の語でビルド → `categories.json` に足して、その語を変えずにビルド）を一時の `GLOSSARY_DIR` で行ったところ、1 回目は終了コード 1、2 回目は 0 で、その語のページ・`seed.json` は正しかった（`aliases: []` と分類の画面を確認）。理由: ローダーが落ちたビルドは `node_modules/.astro/data-store.json` を書かない（`astro sync` でも同じ）。ストアに生のまま入るのは、ビルドが落ちるときだけ。`astro dev` は永続のストアを作らなかった。dev の同じプロセスの中では、原稿を壊した直後の語が生のままストアに入る（`content.config.ts` の shortcut の注記のとおり。再起動で直る）。
- `doc/plan/chapters/02-glossary-ontology.md` の 151 行目を直す（分類の IRI の記述）。
- `site` が `localhost` のままなのは、公開先が決まるまで触らない。
