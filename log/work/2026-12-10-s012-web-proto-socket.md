# S012 `web-proto-socket`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s012-web-proto-socket` |
| worktree | `.git-worktree/s012-web-proto-socket` |
| 章と節 | 第 4 章 4.1 |
| セッション記録 | `log/sessions/2026-12-10-<セッションID>.md`（サブエージェントの分は `-agent-<id>.md`）。スーパーバイザーが保存したら書く |

## 依頼

生のソケットから HTTP/1.1 のサーバを 4 段階（エコー → 固定の応答 → 要求の解析 → keep-alive と chunked）で作る学習用のコード、試験、解説、観察の出力（transcripts）、用語 5〜8 語。4.2 以降（ミニフレームワーク、L0・L1、CORS、TLS、DNS、h2・h3）と Anki のカードは範囲外。

## 決めたこと

- **プロジェクトの形**: `src/Python/wiki-handmade/` に `pyproject.toml`（`dependencies = []`、`package = false`、`requires-python >= 3.14`）と `uv.lock` を置いた。`app.toml` は置いていない（4.2 から）。依頼どおり。
- **試験の道具は標準の `unittest`**。依存を 1 つも足さなかった（pytest と ruff は、プランでは dev に入れる予定。ruff の設定は第 0 章が決めるので、4.1 では足さない）。`handmade:test` は `uv run --locked python -I -W error::ResourceWarning -m unittest discover -s tests`（`ResourceWarning` を落とすのは、試験でソケットを閉じ忘れないため）。
- **ファイル名**: `01_echo.py`・`02_fixed_response.py`・`03_parse.py`・`04_keepalive.py`。各ファイルは単独で動く。03 と 04 は解析の部分が同じ（04 は 03 に chunked・持続接続・スレッドを足した形）で、重複は教材として意図したもの（`diff` で差が読める）。
- **ポート**: 引数、無ければ環境変数 `PORT`、無ければ段ごとの既定（8001〜8004）。`0` で OS が空きを選び、起動時に `listening on 127.0.0.1:<ポート>` を標準出力に出す（試験はここから読む）。`HOST` は `127.0.0.1` に固定（環境変数でも変えられない）。
- **上限の値**（RFC が決めているのは「8000 オクテット以上を扱うことの推奨」だけ。値は教材用）: 要求行 8192 バイト（超えたら 414）、要求の頭の全体 16384 バイト（431）、本文 1 MiB（413）、要求を読み切るまでの合計 10 秒（408）、持続接続で次の要求を待つ 5 秒（黙って閉じる）、スレッド 16 本。
- **両方ある要求（`Content-Length` と `Transfer-Encoding`）は 400 で拒み、接続を閉じる**（RFC 9112 の 6.1 は拒んでよい。通すなら閉じるのが MUST）。通す版は演習 3 で観察する（transcripts に残した）。
- **読み込みのタイムアウトは「recv 1 回ごと」でなく「要求の合計」**（`Reader.deadline`）。1 バイトずつ送る客に占められないため。
- **行末は CRLF だけ**（LF だけ・CR だけの行は 400）。`nc` で手打ちすると LF になるので、解説では `printf` と組む形にした。
- **`Content-Length` の値**は `[0-9]+` の形を先に確かめる（`int()` は `+5` を受ける）。chunked のサイズも `[0-9A-Fa-f]{1,8}` を先に確かめる（`int(x, 16)` は `0x5`・`5_0` を受ける）。
- **HEAD** を扱う（GET と HEAD は汎用のサーバが扱うべきだが、RFC 9110 の 9 章の本文は開けていない。【未確認】）。HTTP/1.0 の客には、keep-alive も chunked も使わない。
- **用語を 7 語足した**: `socket`（ソケット）、`http-1-1`（HTTP/1.1）、`persistent-connection`（持続的接続。MDN ja の「持続的なコネクション」に合わせ、「持続接続」「キープアライブ接続」は別名）、`chunked-transfer-coding`（チャンク転送符号化）、`content-length`、`request-smuggling`（ja は定着した訳語が無いので英語名のまま。別名に「要求の密輸」）、`request-line`（リクエスト行。MDN ja の訳に合わせた）。関係は、`http-1-1` → `http`（broader）、持続接続・chunked・リクエスト行 → `http-1-1`（broader）、`content-length` → `http-header`（broader）、`request-smuggling` → `http-1-1`（requires）と `content-length`・chunked（related）、`socket` ↔ `tcp`（related）。第 4 章のプランの用語の候補（`http-2`、`http-3` など）のうち、この節で出ないものは足していない。
- **出典の確かめ方**: URL は WebFetch で開き、定義と合う箇所を引いた。RFC 9110・9112 は、取得できた範囲（9110 は 100000〜200000 字目と 390000〜490000 字目、9112 は先頭 100000 字と 85000 字目以降）で確かめた。確かめられなかったものは解説に【未確認】と書いた。

## やったこと

- 足した: `src/Python/wiki-handmade/`（`steps/01_echo.py`〜`04_keepalive.py`、`tests/test_steps.py`、`pyproject.toml`、`uv.lock`、`README.md`）、`content/chapters/04-web-protocols/4-1-socket-http1.md`、`content/chapters/04-web-protocols/transcripts/`（`01-echo.txt`、`02-fixed-response.txt`、`03-parse.txt`、`04-keepalive.txt`、`05-exercise-no-content-length.txt`、`06-exercise-lenient-cl-te.txt`）、`content/glossary/` の 7 語、この作業記録。
- 直した: `mise.toml`（`handmade:test` を足し、`check` の `depends` に入れた）、`spec/wiki/seed.json`（`mise run glossary:seed` で 63 → 70 語に作り直した。それ以外の手での変更なし）、`CLAUDE.md`（2 章の表、3 章のタスク）、`doc/plan/chapters/04-web-protocols.md`（フォルダの案の注記と、小演習 1 の「steps/03 だけ」を 03・04 の比較に直した）。
- 試験のコードを直した（用語が 63 語から増えたため）: `src/Astro/portal/test/glossary-pages.test.mjs`（`slugs.length` が 63 であるという固定の数の確認を外した。直前の行が、原稿のファイル数と同じことを確かめているので、確認は残る。題の「63 語」の表記も直した）、`glossary-build.test.mjs`（コメントの「63 語とも」）。スキーマと検査（`validate.ts` など）、既存の用語は変えていない。
- 変えていない: `spec/wiki/` の文書・試験・スキーマ（`seed.json` の作り直しだけ）、`.claude/`。
- 観察は、すべて `127.0.0.1` の自作サーバだけ。外のホストへの通信は無い。`transcripts/` を `grep` して、手元のパス・名前が無いことを確かめた。

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| 4 つの段が起動し、curl で期待の応答が返る | 段 1: `nc`（エコー）と `curl --http0.9`。段 2: `curl -v`（200、`hello from step 02`）。段 3: `curl -v /info` と `-d abc /echo`、404・405・HEAD、`nc` で不正な要求 8 種。段 4: `curl -v` で 2 要求・`/chunked`・chunked の要求・`--http2-prior-knowledge`・`-0`。出力は `transcripts/01〜04` | ○ |
| 要求の頭が上限を超えると 414・431、不正は 400、両方ある要求は 400、タイムアウトは 408 | `transcripts/03-parse.txt`（414 と 408 は実測。408 は 10 秒待つ）と `tests/test_steps.py` | ○ |
| 試験が通る | `mise run handmade:test` | ○（30 件。終了コード 0） |
| 標準ライブラリだけ | `StdlibOnlyTests`（`steps/` と `tests/` の import を `sys.stdlib_module_names` と照合。プランの 11 の式と同じ検査）。`pyproject.toml` の `dependencies = []`。`uv.lock` のパッケージは自分自身 1 つ | ○ |
| 終了後に、使ったポートで待つプロセスが残らない | 試験の `test_server_stops_and_releases_the_port`（終了後の接続が失敗する）、記録のあとに `ss -ltn`（8001〜8004）と `ps`（`steps/` のプロセス） | ○（0 件） |
| `spec/wiki/seed.json` が原稿と一致 | `mise run glossary:seed` のあと `portal:check` の試験（一致の確認を含む）、`wiki:seedtest` の `total = 70` | ○ |
| `mise run check` | `LD_LIBRARY_PATH=<Hurl 用の一時の回避> mise run check` | ○（終了コード 0。`md:lint` 0 件、`portal:check` の `astro check` 0 errors・72 ページ・試験 54 件、`handmade:test` 30 件、`wiki:test` の L2 まで通過、`wiki:seedtest` 70 語、記録フックの試験 36 件）。1 回目は、ポータルの試験が語数 63 を固定していて 70 で落ちたので、上のとおり直した |

- ステージした差分の漏洩検査: 0 件（`/finish-session` の 3 のとおり、コミットの前に実行）
- Anki のカード（予定は 12 枚）: **未着手**。カードの仕組みがまだ無いため。解説の先頭に「この節の予定は 12 枚」と書いた。

## 残したこと

- カード 12 枚は未着手。記法が決まったら、`topics` に今回足した用語の slug（`http-1-1`、`persistent-connection`、`chunked-transfer-coding`、`content-length`、`request-line`、`request-smuggling`、`socket`）を使える。
- `shortcut:` で残した所は、解説の「手を抜いた所」の表に一覧がある。4.2 で直すもの: 同じ値の `Content-Length` の重複（今は 400）、1 接続あたりの要求数の上限、`Expect: 100-continue`、パーセントエンコーディングの復元、`chunked` 以外の転送符号化。4.4 で直すもの: `/` で始まらない対象（`*`、絶対形式、`CONNECT`）。
- 4.2 のミニフレームワーク `handmade/` は、`steps/04_keepalive.py` の `Reader`・`read_request`・`read_chunked`・`send_response`・`serve` を切り出す元にできる。`steps/` は単独で動く教材なので、`handmade/` に写して `steps/` は変えない形を勧める（`steps/` を `handmade/` に import させない）。
- 4.2 では `app.toml` と契約テストが要る。`wiki-handmade` の `uv.lock` と `handmade:test` はすでにある。`start` は `uv run python -m handmade --port 8004` の形（プランの 3 章）になる。
- 確かめていないこと: RFC 9110 の 9 章（GET と HEAD）、RFC 9112 の 2.2（先頭の空行）・9.8、HTTP/3 は 4.5 の範囲。Windows 側のブラウザから `127.0.0.1` に届くかは確かめていない。ブラウザでの表示は見ていない。
- 同時接続が上限（16）を超えたときの挙動、長時間の負荷は試していない。
