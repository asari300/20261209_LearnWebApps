# S020 `handmade-harden`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s020-handmade-harden` |
| worktree | `.git-worktree/s020-handmade-harden` |
| 章と節 | 第 4 章 4.1〜4.4（`src/Python/wiki-handmade/` の監査の指摘の修正） |
| セッション記録 | `log/local/` に手元だけ（push しない。CLAUDE.md の 7 章） |

## 依頼

監査で見つかった問題のうち、自作サーバ `src/Python/wiki-handmade/` の 9 件を、最小の変更で根本から直す。標準ライブラリだけ。契約 L1 の動作と、`handmade/app.py` の契約の版の文字列は変えない（別のセッションが直す）。

## 決めたこと

- 1（本物のパーサの試験）は、`tests/test_steps.py` の `ParseTests`・`ChunkedTests` の対象に `handmade.http` を足す形にした。別の試験を書き写さない。理由で見分けないと「別の検査が先に 400 にする」形（折り返し行など）が通ってしまうので、`assertRejects` に `message` を足した。
- 「検査を消すと試験が落ちる」は、検査の置き換え（`if False:`）を 17 通り、作業用の写しで行った。試験は `mise run check` に入れない（変異の道具は `/tmp` 側の scratchpad で、リポジトリには置かない）。
- プロキシ（2）は、上流へつなぐ前に頭を確かめる形にした（`build_forward`）。つないでから断ると、上流に接続だけは届く。
- 2 で、頼まれた 2 つのほかに、同じ種類（枠の食い違い）で直す量が数行の 3 つを足した: 折り返し行・名前が不正な行（`Content-Length : 5` のような空白つき）を 400 にする、`Content-Length` を超えて続く余分なバイトを上流へ送らない（上流の次の要求として読まれるのを防ぐ）。
- 6（鍵ログ）は、前からあるファイルも `0600` にする（`fchmod`）。鍵の秘密が入るため。
- 8（408）は、`Reader.started`（この要求の最初のバイトを受けたか）で見る。`steps/03` も同じ不具合だったので同じ直し（`steps/04` は指示どおり）。
- 7 の `steps/04_keepalive.py` は単純さを優先して bytes のまま。限界は `shortcut:` のコメントと 4-1 の表に書いた。
- 9（先頭の空行）は `handmade/http.py` だけ。`steps/` は直さない（4-1 の表に「段 3・4 は許さない」と書いた）。
- 4-3 の「`Origin` 無し: `Vary` も付かない」は、動きが変わったので直した。`transcripts/10` は出力を取り直さず、注記を足した。

## やったこと

| # | 内容 | 結果 |
| --- | --- | --- |
| 1 | 本物のパーサに試験を当てた。足した試験: 値の途中の LF・CR、折り返しの理由、Host の個数、密輸の形、対象の制御文字（`\x00`・`\x01`・`\t`・`\x7f`）、5000 桁の `Content-Length`、`chunked` の合計の上限、サイズ 9 桁、`chunked, chunked` | 直した（下の表） |
| 2 | `lab/proxy.py`: `build_forward` を足し、単独の CR・LF、折り返し、不正なヘッダ名、`Content-Length` の重複・不正を 400。ホップごとのヘッダの除去の試験、隠した `Transfer-Encoding` が上流に届かない試験、本文の余りを送らない試験 | 直した |
| 3 | `tunnel`: 閉じた側を `unregister` し、相手へ `shutdown(SHUT_WR)`、両方が閉じるまで続ける。試験 1 件（ソケットペア） | 直した |
| 4 | `int_arg`: 文字数で数えず `int()` の `ValueError` を拾い、絶対値が `2**62` を超えたら範囲外（422 `out_of_range`）。`offset=0000000000000000000005` は 5。20 桁・5000 桁の試験 | 直した |
| 5 | `cors`: 許可するオリジンの設定があり `*` でないとき、`Origin` の無い要求にも `Vary: Origin`。`test_no_origin_header_is_not_a_cors_request` を合わせた（`*` では付かない確認も） | 直した |
| 6 | `make_tls_context`: `keylog_filename` の前にファイルを `0600` で作る。試験 1 件（新規と、`0644` で前からあるファイル。umask `022` の下） | 直した |
| 7 | `Reader.buf` と `read_chunked` の本文を `bytearray` に。`steps/04` は `shortcut:` | 直した（時間は下） |
| 8 | 408: 頭だけで本文が 0 バイトでも 408。持続接続の待ち時間切れは黙って閉じる確認も | 直した |
| 9 | 先頭の空行を 1 つだけ読み捨てる（2 つ以上は 400） | 直した |

### 1 の変異（`handmade/http.py` の検査を 1 つずつ消す）

作業用の写しに `handmade/http.py` の 1 か所の置き換えをして、`unittest discover` を実行した。「前の試験」は、このセッションの前の試験（HEAD の `tests/`。ただし `test_no_origin_header_is_not_a_cors_request` は 5 で直したのでどの変異でも落ちる。それを除く）。

| 変異 | 前の試験 | 今の試験で落ちたもの（`step='handmade.http'`） |
| --- | --- | --- |
| bare CR/LF の検査を消す（122） | 生き残った | `ParseTests.test_bad_lines_and_headers`、`test_smuggling_shapes_are_rejected` |
| 行の折り返し（148） | 生き残った | `test_bad_lines_and_headers`（理由 `line folding` を見る。名前の検査も折り返し行を落とすので、動きは変わらず、理由で見分ける） |
| NUL（152） | 生き残った | `test_bad_lines_and_headers` |
| Host の個数: 検査ごと消す（155） | 生き残った | `test_bad_lines_and_headers` |
| Host の個数: `!= 1` を `> 1` | 生き残った | `test_bad_lines_and_headers` |
| Host の個数: `!= 1` を `== 0` | 生き残った | `test_bad_lines_and_headers` |
| CL と TE の併用（161） | 生き残った | `test_content_length_with_transfer_encoding_is_rejected`、`test_smuggling_shapes_are_rejected` |
| chunked 以外の TE（168） | 生き残った | `ChunkedTests.test_unsupported_codings`（`gzip`・`gzip, chunked`・`identity`・`chunked, chunked`） |
| TE があって HTTP/1.0 | 生き残った | `test_smuggling_shapes_are_rejected` |
| 要求対象の制御文字（141） | 生き残った | `test_bad_request_line`（`\x00`・`\x01`・`\t`・`\x7f` の 4 件） |
| CL の上限: 桁数（`len(n) > 15`）を消す（178） | 生き残った | `test_limits`（5000 桁で ValueError） |
| CL の上限: `int(n) > MAX_BODY` を消す（178） | 生き残った | `test_limits` |
| chunk のサイズの形式: 検査ごと消す（203） | 生き残った | `ChunkedTests.test_decode_errors`（`+5`・`0x5`・`zz`・空行） |
| chunk のサイズの形式: `{1,8}` を `+` | 生き残った | `test_decode_errors`（9 桁） |
| chunk の合計の上限: 1 つ分の比較に変える（208） | 生き残った | `test_decode_errors`（576 KiB を 2 つ） |
| chunk の合計の上限: 消す（208） | 生き残った | `test_decode_errors` |
| 先頭の空行の読み捨て（9 で足したもの）を消す | （前は無い） | `test_leading_blank_line_is_ignored_once_by_handmade_only` |

17 通りとも落ちた。前の試験では 16 通りが生き残った（`handmade.http` に当たる解析の試験が `test_handmade.py` に 1 件しか無かった）。

### 試験の数

`handmade:test`: 136 → 147（+11）。内訳: `test_steps` に 2（`test_smuggling_shapes_are_rejected`、`test_leading_blank_line_is_ignored_once_by_handmade_only`）、`test_handmade` に 4（408、持続接続の待ち時間切れ、小さな chunked、整数引数）、`test_tls_dns_proxy` に 5（ホップごとのヘッダ、不正な要求が上流へ届かない、本文の切り詰め、半閉じ、鍵ログの権限）。既存の試験にも、`handmade.http` を対象に足した（`ParseTests`・`ChunkedTests`・408）。

### 7 の時間（1 MiB の chunked の本文を `read_request` で読む。ソケットペア、同じ機械）

| チャンクの大きさ × 数 | 前 | 後 |
| --- | --- | --- |
| 1 バイト × 1,048,576 | 23.92 秒（10 秒の制限を超える） | 3.22 秒 |
| 16 バイト × 65,536 | 1.83 秒 | 0.19 秒 |
| 4096 バイト × 256 | 0.01 秒 | 0.00 秒 |
| `Content-Length` で 1 MiB | 0.00 秒 | 0.00 秒 |

### 解説を直した所

- `4-1-socket-http1.md`: 408 の説明、先頭の空行（表と出典の覚え書き。段 3・4 は許さず、`handmade` は 1 つ読み捨てる）、`Reader.buf` の表の 1 行、試験の説明（`handmade/http.py` にも当てた）。
- `4-3-origin-cookie-cors.md`: 「`Origin` 無し」の観察の記述（`Vary: Origin` が付く）。`transcripts/10-cors-simple-preflight.txt` に注記。
- `4-4-tls-dns-proxy.md`: トンネルの半閉じ、転送前の頭の検査、鍵ログの `0600`、`proxy` の `shortcut:` の行（`Connection` に挙げられたヘッダは消さない）、試験の説明。
- `src/Python/wiki-handmade/README.md`・`lab/README.md`: 鍵ログの権限。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 全検査 | `mise run check` | ○（終了コード 0。`handmade:test` 147 件、`wiki-handmade: reached L1`、`md:lint` 0 件、`portal:check` 0 errors） |
| 変異ごとに試験が落ちる | 上の表（17 通り） | ○ |
| 新しい試験が、直す前のコードで落ちる | HEAD のソースに今の `tests/` を当てた | ○（408 の 3 件、整数引数、先頭の空行、半閉じ、プロキシの不正な要求 2 件、鍵ログの権限、`Vary`。小さな chunked だけは、旧コードで 10 秒の制限に当たって落ちる形に直した） |
| 漏洩検査 | `git diff --cached` に対する検査（finish-session の 3） | 下に記す |

## 残したこと

- `proxy` の `Connection` ヘッダに挙げられた名前のヘッダ（RFC 9110 の 7.6.1）は消さない（`shortcut:` に書いた）。`TE`・`Upgrade` も区間ごとだが、除去の一覧に入れていない。
- 基準実装（`src/Python/wiki-stdlib/`）の `int_arg`、契約の版の文字列は、別のセッションが直す。
- 拒まれた操作: なし。
