# S039 `glossary-review-ch23`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s039-glossary-review-ch23` |
| worktree | `.git-worktree/s039-glossary-review-ch23` |
| 章と節 | 第 2・3 章（用語の見直し） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

S033 の 8 語、S037 の 7 語、S031 の `udp`（計 16 語）を、書き手とは別の目で一次情報と突き合わせて直す。slug・分類・語の数は変えない。

## 決めたこと

- 区分と表の形は S029（`glossary-review-2026-12-23.md`）に倣う。
- `triple-store` は定義を狭めず、定義を述べている W3C の Linked Data Glossary と SPARQL 1.1 Overview に出典を差し替えた。
- 分類の意見は記録の 5 に書き、`category` は変えていない（ユーザーが決める）。

## やったこと

- `content/glossary/` の 9 語を直し、`mise run glossary:seed` で `spec/wiki/seed.json` を作り直した。
- `doc/research/glossary-review-2026-12-23b.md` を新設し、`CLAUDE.md` の 2 章に 1 行足した。
- 件数: 誤り 0、必ず直す 3（直した 3）、好み 15（直した 7、直さない 8）。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 全体の検査 | `mise run check`（main を取り込んだ後） | ○ 終了コード 0 |
| 出典の該当の節と突き合わせた | 16 語の `sources` の URL を取得 | ○ 開けなかった出典 0 |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- カード `content/cards/03-anki/cloze.yaml` の「同じ GUID の新しいノートを取り込むと…上書き」は genanki の README のとおりだが、Anki の公式のマニュアルは「既定ではファイル側が新しいとき。更新しない設定もある」。カードは範囲外なので直していない。
- 分類（学習の方法と道具の行き先）。
