# S005 `wiki-reference-stdlib`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s005-wiki-reference-stdlib` |
| worktree | `.git-worktree/s005-wiki-reference-stdlib` |
| 章と節 | 第 0 章 0.4（契約テストと基準実装） |
| セッション記録 | まだ無い（検収のあとにスーパーバイザーが保存する） |

## 依頼

全フレームワークの実装が通す契約テスト（Hurl）と、それを最初に通す Python 標準ライブラリだけの基準実装を作る。`spec/wiki/tests/*.hurl`、`spec/wiki/run.py`（`test <dir>`・`selftest`）、`src/Python/wiki-stdlib/`、`mise.toml` の `hurl` と `wiki:test`、`check` への追加、`app.toml` の形の決定（`spec/wiki/README.md` に節を足す）。契約の動きは変えない。サムネイル・`index`・`apps.json`・`ci_plan.py` は作らない（0.5）。

## 決めたこと

- **`app.toml` の形**（契約の 13）: `id`・`name`・`language`・`framework`・`kind`・`start`・`state` が必須、`build`・`level` が任意。`framework` は `/healthz` と `#fw-name` の文字列で、Hurl の変数 `framework` に渡す（`name` は表示名で別）。`level` は狙うレベル（省略は `L2`）で、`wiki-handmade`（L1 まで）のような実装に、`run.py` がそのレベルまでだけ当てられる。`build` は起動待ちの 60 秒の前に 1 度だけ実行（README 7.2 の `setup` の要望を、名前を `build` にして取り込んだ）。`kind` が `server` でないものは契約テストの対象外（終了コード 2）。理由: 0.4 で要るものだけにし、他の章の鍵（`[check]`・`[bench]`・`css`・`thumb_path` など）は 0.5 以降に足せるように、`run.py` は知らない鍵を読み飛ばす。
- **`run.py` の終了コード**: 0 = 狙うレベルまで通った、1 = 落ちた、2 = 使い方や `app.toml` の誤り・`hurl` が無い。結果の JSON（`results/<id>.json`）は書かない（依頼は「表示と終了コード」。書き出しは 0.5 の `index` と一緒に。プランの 4.7 に注記した）。
- **CSRF の方式**: Cookie（`csrf`、`HttpOnly`、`SameSite=Lax`）とフォームの隠し入力に同じ乱数のトークンを入れ、POST で `hmac.compare_digest` で照合する（double submit cookie）。理由: 標準ライブラリだけで書けて、セッションもログインも要らない（L2 にログインは無い）。既知の限界（兄弟ドメインからの Cookie の差し込み）は `app.py` に `shortcut:` のコメントで残した。L3 でセッションに結びつけた署名つきのトークンにする。
- **JSON の API の守り**: 契約どおり `Content-Type` が `application/json` でなければ 415。
- **`/` の中身**: 契約 8 の表は「`/`・一覧」に必須の要素をまとめているが、L0 は DB を要らない。`/` は検索窓・`/terms` へのリンク・`#new-link` だけの入口にし、一覧（`#term-list`・`#total`）は `/terms` に置いた。L0 の試験は L0 の要素だけを見る。
- **Hurl の版**: 8.1.0（プランと同じ）。レジストリ（`mise ls-remote hurl`）の最新が 8.1.0 だった（確認日 2026-12-10）。`mise.toml` に `hurl = "8.1.0"` を足し、`mise lock` で `mise.lock` に 21 のプラットフォームの行を足した。
- **`schema.sql` と `wiki.css` は実装のフォルダに写した**: 実装のフォルダだけで動く（あとで Docker や別の場所へ移しても足りる）ようにするため。契約（README 2）は CSS の写しを各実装が持つとしている。`schema.sql` の写しは `spec/wiki/schema.sql` と同じ中身にしてある（差を機械では検査していない）。
- **ページ送りの試験**: `zz-01`〜`zz-21` の 21 語を JSON で作り、`q=zz-` で 20 件 + 1 件の 2 ページに分け、`rel="next"` の URL が `q` と `page` を保つことまで見る。終わりに 21 語とも消す。
- **selftest の照合の仕方**: Hurl が配列を直接比べられない（predicate に配列を書けない）ので、`l1_read.hurl` は `[i].slug` を 1 つずつ書く。`selftest` は検索のまとまり（`GET …/api/terms?q=…`）と詳細のまとまりを読み、`total`・`items[i].slug`・`relations.<鍵>` の件数と `[i].slug` を、Python のモデル（ASCII だけ小文字にした部分一致、関係の導出）と照合する。69 件を照合する。

## やったこと

- `spec/wiki/tests/{l0_health,l1_read,l2_write,l2_errors}.hurl`（契約テスト。L0 は 2 要求、L1 は 46、L2 は 100 + 102）
- `spec/wiki/run.py`（`test <dir>`・`selftest`。標準ライブラリだけ、`python3 -I`）
- `src/Python/wiki-stdlib/{app.py,app.toml,README.md,schema.sql,wiki.css,.gitignore}`（基準実装）
- `mise.toml`（`hurl`、`wiki:test`、`wiki:selftest`、`check` への追加）、`mise.lock`
- `spec/wiki/README.md`（13 を追記。ファイル表と 2・English summary の「あとで作る」を直した。契約の版は 1.0.0 のまま）
- `CLAUDE.md`（2 章の表、3 章、4 章）、`doc/plan/chapters/00-foundation.md`（結果の JSON は 0.5、`app.toml` の形は README の 13 が正、の注記）

## 完了の定義の結果

| 条件 | コマンドなど | 結果 |
| --- | --- | --- |
| `wiki:test` が L2 まで通る | `mise run wiki:test src/Python/wiki-stdlib` → 終了コード 0、`reached L2 (target L2)`。Hurl の要求は 250（L0 2、L1 46、L2 202）、実行 1.2 秒 | ○ |
| `selftest` が通る | `python3 -I spec/wiki/run.py selftest` → 終了コード 0、69 件の期待値がモデルと一致 | ○ |
| selftest が効いている | 一時的に `l1_read.hurl` の件数を 5 → 4 に書き換えた写しで実行 → 終了コード 1（「Hurl は 4 件、モデルは 5 件」） | ○ |
| 終了後にポートで待つプロセスが残らない | `mise run check` の前後の `ss -ltn` を比べて差が無い（`run.py` は空きポートを使い、プロセスグループごと SIGTERM する） | ○ |
| 試験が効いている（壊して落ちるか） | 実装の写しを壊して `run.py test` を当てた（下の表） | ○ |
| `mise run check` | 終了コード 0（6.8 秒。`wiki:test` を含む） | ○ |

壊して確かめた結果（実装の写しを作業用の場所に置き、`app.py` の 1 か所を直して実行。元の `src/Python/wiki-stdlib/` は触っていない）:

| 壊し方 | 結果 |
| --- | --- |
| LIKE のエスケープを外す（`like_pattern` が `"%" + q + "%"` を返す） | L1 で落ちる（`q=%25` が 12 件、期待は 0）。`reached L0`、終了コード 1 |
| HTML のエスケープを外す（`esc` が値をそのまま返す） | L2 で落ちる（`l2_write.hurl` の `&lt;script&gt;x&lt;/script&gt;` の検査）。`reached L1`、終了コード 1 |
| CSRF の検査を外す（`csrf_ok` が常に真） | L2 で落ちる（`l2_errors.hurl`、トークン無しの POST が 403 でなく 422）。`reached L1`、終了コード 1 |

- ステージした差分の漏洩検査: 下の「締め」に書く。

## 環境の問題（ユーザーに伝える）

- この WSL は Ubuntu 26.04 で、`libxml2.so.2` が無い（`libxml2.so.16` だけ）。mise が入れる Hurl 8.1.0 のバイナリ（gnu 版。配布はこれだけ）は起動時に `libxml2.so.2` を要し、素のままでは `hurl --version` も動かない。sudo の導入はしない決まりなので、作業用の場所（リポジトリの外）に `libxml2.so.16` への symlink `libxml2.so.2` を置き、`LD_LIBRARY_PATH` で指して回した（stderr に「no version information」の警告が出るが、動く）。リポジトリには入れていない。恒久的な直し方（ユーザーの判断）: (a) 同じ symlink を `LD_LIBRARY_PATH` で常設する、(b) `libxml2.so.2` を提供するパッケージを入れる（sudo が要る）、(c) Hurl を `cargo:hurl` で源から作る（時間がかかる）。CI の ubuntu-24.04 は `libxml2.so.2` があるので影響しない【CI での実行は未確認】。

## 残したこと

- `spec/wiki/schema.sql`・`assets/wiki.css` と、実装の写しの同一性を機械では検査していない。実装が増えるなら、`check` に `diff` か `spec:check` の項目を足すとよい。
- `/` が一覧の要素（`#term-list` など）を持つかは、契約 8 の表の書き方があいまい（上の「決めたこと」）。
- 結果の JSON（`spec/wiki/results/<id>.json`）、`thumb`、`index`、`apps.json` は 0.5。
- 契約の `q` と `page` を保つ URL は、`q=zz-` の 1 通りだけ確かめた。
