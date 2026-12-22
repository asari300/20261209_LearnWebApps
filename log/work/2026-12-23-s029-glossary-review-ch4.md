# S029 `glossary-review-ch4`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s029-glossary-review-ch4` |
| worktree | `.git-worktree/s029-glossary-review-ch4` |
| 章と節 | 第 2 章 2.2（第 4 章で足した用語の見直し） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

第 4 章のセッションが足した用語 35 語を、書き手とは別の目で 1 語ずつ見直して直す。出典の該当の節を開いて突き合わせる。`src/`・`content/chapters/`・`doc/plan/`・`mise.toml` は触らない。語の追加・削除・slug の変更はしない。

## 決めたこと

- 「誤り」は定義の言い切りが出典と食い違うもの、限定の抜け・規則違反・抜けた関係は「必ず直す」に分けた。
- 拡張や形式（`alpn`・`sni`・`hpack`・`qpack`）の `broader` への付け替えは、どちらとも読めるので見送った。
- `checked` の日付は、出典を足した所（`alt-svc`・`forward-proxy`）だけ更新した。

## やったこと

- 原稿 22 ファイルを直した（対象の語 21 と、関係を直した `same-origin-policy`）。
- `spec/wiki/seed.json` を `mise run glossary:seed` で作り直した。
- 見直しの記録 `doc/research/glossary-review-2026-12-23.md` を新設し、`CLAUDE.md` の 2 章の表に足した。
- 指摘: 誤り 4（直した 4）、必ず直す 13（直した 13）、好み 18（直した 8、直さない 10）。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 検査が通る（main を取り込んだあと） | `mise run check` | ○（終了コード 0。seed.json は 98 語） |

- ステージした差分の漏洩検査: 0 件

## 残したこと

- 解説 `content/chapters/04-*` の表記と用語集の表記の違い（`Secure` の条件、「客」「単純要求」）は直していない。
- `content/glossary/tls.md`（S009 の語）の出典は RFC 8446 で、RFC 9846 に廃止されている。今回の対象外。
