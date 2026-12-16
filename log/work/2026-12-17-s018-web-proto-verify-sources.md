# S018 `web-proto-verify-sources`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s018-web-proto-verify-sources` |
| worktree | `.git-worktree/s018-web-proto-verify-sources` |
| 章と節 | 第 4 章 4.1〜4.4（【未確認】の見直し） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

第 4 章の解説に残る【未確認】のうち、原文（RFC・仕様・草案）を読めば確かめられるものを、原文で確かめて直す。ブラウザ・Wireshark・実機が要るもの、決めた範囲では行えない通信が要るものは触らない。

## 決めたこと

- 外への通信は文書の取得だけ。RFC の本文は `rfc-editor.org/rfc/rfcNNNN.txt` を取得して節ごとに読み、更新・廃止の状態は RFC の JSON と RFC 一覧で確かめた（`/info/rfcNNNN` のページは状態の欄が JavaScript で組み立てられ、取得した HTML に無かった）。
- 二次情報だけで【未確認】を外さない。NSS の文書は 404 で開けなかったので、一次情報の RFC 9850 を出典にした。
- 動作を変える直しはしない（コード・試験・契約・用語集は変更なし）。

## やったこと

- `content/chapters/04-web-protocols/4-1`〜`4-4`: 【未確認】を外す・直す・残す。出典に確認日 2026-12-17 を付けた（詳細は `doc/research/web-proto-source-check-2026-12-17.md`）。
- `doc/research/web-proto-source-check-2026-12-17.md`: 1 か所 1 行の表と、引用の突き合わせの結果。
- `CLAUDE.md`: 3 章の Hurl の箇条に手元の事情を 1 文、2 章の `doc/research/` の行に新しい文書を足した。
- 数字: 【未確認】の項目（もの単位）25 → 11。(a) 原文で確かめられる 16 → 2（合っていた 11、直した 3、未確認のまま 2）、(b) 6 → 6、(c) 1 → 1、(d) ローカル実験 2 → 2。引用の突き合わせ: 見た節 98、見ていない 13。
- 直した 3 件: RFC 9112 の 2.2（「読み捨ててよい」 → SHOULD）、RFC 9112 の節番号（9.8 → 9.5）、鍵ログの出典（「事実上の標準。ブラウザ・curl・OpenSSL が読む」 → RFC 9850 の「複数の実装が非公式に採ってきた形式」）。このほか、4-1 の表 2 行（要求行の 400 の根拠、obs-fold）を直した。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 全検査 | `mise run check` | ○（`mise run check` 終了コード 0。md:lint の MD060 を 1 件直してから再実行） |
| 漏洩検査 | `git diff --cached` に対する検査（finish-session の 3） | ○（0 件） |
| コード・試験・契約を変えていない | `git diff --stat main` | ○（文書と CLAUDE.md、作業記録だけ） |

## 残したこと

- 【未確認】のまま: ブラウザでの観察（4-3・4-4）、Windows のブラウザから WSL に届くか、Wireshark の復号、Nagle と遅延 ACK が原因か（パケットの観察）、`Access-Control-Max-Age` のブラウザごとの上限、6265bis の RFC 番号（まだ付いていない）、`dig +trace`、ALPN を `h2` にしたときの挙動（4.5）、同時接続の上限（16）。
- 次の機会: HTML Standard の 7.1.1・7.1.1.1（オリジン・サイト）の突き合わせ、RFC 1035 を更新した RFC（7766 など）と 4-4 の記述の突き合わせ。
- 拒まれた操作: なし。
