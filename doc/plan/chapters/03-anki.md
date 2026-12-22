# 第 3 章 Anki — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（リポジトリの土台、mise と uv）、第 2 章（用語の slug。カードの `topics` が参照する）、第 1 章（枚数の表示）
- 見積もり: 節 3 個、セッション 2 回

## 1. ねらい

- `[[答え]]` の穴埋めと、空の `[[]]` の穴埋め選択を原稿に書き、Anki のデッキ（`.apkg` と TSV）にする流れが分かる。
- 数式と □? の箱を、手元の LaTeX ではなく Anki の中の MathJax が描くこと、そして答えを表面の HTML に残さない理由が分かる。
- guid、ノートタイプの ID、デッキの ID を固定しないと学習履歴が切れる理由が分かる。
- 答えを伏せて別のエージェントが解き直し、食い違いを 1 件ずつ裁定して閉じる検証の手順が分かる。
- 隣の別リポジトリ（非公開）exam の生成エンジンを、作り直さずにライブラリとして使う方法が分かる。

## 2. 範囲

やること:

- 全章が使うカードの生成と検証の仕組み（`src/Python/anki-cards/`）と、原稿の書式の規則（`content/cards/README.md`）。
- 第 3 章自身のカード（間隔反復、Anki、MathJax、genanki）20 枚ほどと、解説と小演習。
- `dist/anki/` の出力、ポータル向けの枚数のデータ、取り込みの手順。

やらないこと:

- exam の生成エンジンの改造。exam のリポジトリには何も書かない（下の 3.1）。
- 穴埋めと穴埋め選択のほかの種類のカード（この教材は 2 種類に絞る）。
- AnkiWeb への同期や共有デッキの公開（ユーザーが行う）。Anki のアドオン。
- 他章のカードの原稿（各章のセッションが書く）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（確認日 2026-12-09） |
| --- | --- | --- | --- |
| 3.1 生成エンジンの再利用 | `src/Python/anki-cards/`（uv のプロジェクト、パッケージ名 `webcards`）、`content/cards/deck.yaml` | ライブラリとしての再利用、設定の上書き | exam の生成エンジン、genanki 0.13.1、uv 0.13.6 |
| 3.2 書式と検証 | `content/cards/README.md`、独自の検査 W201〜W205、`content/cards/_verify/` | 穴埋めの記法、コードが答えのカード、裁定 | PyYAML 6.0.4 |
| 3.3 第 3 章のカードと解説 | `content/cards/03-anki/`、`content/chapters/03-anki/` | 間隔反復、Anki の数式、ID の運用 | Anki 26.11（2026-12-09 公開。確認日 2026-12-23） |

### 3.1 生成エンジンを作り直さずに使う（決定）

- カードの生成・検査・突合は、exam の生成エンジン（以下「エンジン」）をライブラリとして読み込んで使う。エンジンの CLI をそのまま呼ぶ形と、この教材の原稿を exam 側に置く形は取らない（前者はこのリポジトリの原稿を読めず、後者は原稿が 2 つのリポジトリに分かれる）。
- 原稿と出力の場所は `webcards` が持つ。exam のリポジトリには何も書かず（`__pycache__` も作らせない）、公開のファイルに中身を写さない。
- 依存先は手元のフォルダ（[README](../README.md) の 7.8）。場所は環境変数 `LWA_EXAM_DIR`（コミットしない手元の設定）で渡す。
- **結び方（2026-12-23、S032 で決定）**: 実行時に `sys.path` へ足して、公開の名前だけを import する。`pyproject.toml` と `uv.lock` に手元の場所が入らない。エンジンが要る依存（`genanki`、`pyyaml`）は `webcards` の側で宣言して固定する。
- `LWA_EXAM_DIR` が無いと、`build`・`pack`・`resolve` は 1 行の説明を出して終了コード 2。`check` は動く。CI では Anki の生成を回さない。
- エンジンを更新したときは `dist/anki/*.tsv` の差分を見て、全カードが書き換わらないかを確かめる。

### 3.2 `webcards` の中身（`check.py`・`build.py`・`cli.py`）

1. `content/cards/deck.yaml` を読む。中身はデッキの根の名前 `LearnWebApps`、ファイル名の接頭辞 `lwa`、ノートタイプ名の接頭辞 `LWA`、guid の名前空間 `learnwebapps`、2 つのノートタイプの ID と種類の名前。値は凍結する。章の一覧は持たない（章のセッションが並行しても衝突しないように、章の名前はフォルダ名から作る）。
2. `content/cards/<NN-slug>/cloze.yaml` と `select.yaml`（どちらも `cards:` の配列）を全章ぶん集め、エンジンの公開の関数でフィールドを作り、TSV と `.apkg` に書く。デッキの並びは `LearnWebApps::03 Anki::穴埋め`（章が先）。中間の原稿は作らない。
3. 記法の変換を包む。`\$` はただの `$`、`` `…` `` は `<span class="code">…</span>` にする。**`<code>` は使わない**（MathJax が `code` と `pre` の中を描かないので、□? が生の TeX になる）。カードの CSS に `.code` を足す。
4. 生成のあと、エンジンの TSV の検査と独自の検査の結果を `dist/anki/reports/validate_report.md` に書き、`dist/anki/counts.json`（章ごとの枚数）と `COUNTS.md`、`IMPORT.md` を置く。

コマンド（リポジトリの根で）:

```bash
mise run cards:check                                      # 原稿の検査だけ（check に入る）
mise run cards:build                                      # 生成と検査。ERROR があれば exit 1
uv run --project src/Python/anki-cards webcards check --record   # 新しい ID を台帳に足す
uv run --project src/Python/anki-cards webcards pack      # .cache/anki/resolve/pack.md（答えを伏せる）
uv run --project src/Python/anki-cards webcards resolve   # _verify/*.yaml と突合し dist/anki/reports/resolve_report.md
```

独自の検査（`check.py`。エンジンに頼らない純粋な検査で、違反は全件並べる。ERROR は exit 1）:

| ID | 重さ | 条件 |
| --- | --- | --- |
| W200 | ERROR | 原稿の形が違う（項目、空欄、選択肢 4 個、`answer`、`explanation`、ID の重複、知らないファイル、コードブロック内の空欄） |
| W201 | ERROR | `topics` の slug に `content/glossary/<slug>.md` が無い |
| W202 | ERROR | ID が `W<NN>-Z-<3桁>`（穴埋め）・`W<NN>-S-<3桁>`（穴埋め選択）でない、または `<NN>` がフォルダの章番号と違う |
| W203 | ERROR | `[[…]]` の中に `$`、`` ` ``、`**`、`[`、`]` がある（数式、強調、空欄の正規表現と衝突する） |
| W204 | WARN | 答えの幅が箱の幅の上限（10em。半角で約 18 文字）を超える（箱が答えより短くなる） |
| W205 | ERROR | `content/cards/_verify/ids.txt`（使った ID の台帳）の ID が原稿に無い、または原稿の ID が台帳に無い。削除したカードの ID は再利用しない |
| W206 | ERROR | コミット済みの `dist/anki/counts.json` が、原稿の枚数（章ごと・種類ごと）と違う（作り直し忘れ）。`check` コマンドだけが見る。枚数が変わらない直しは分からない |

### 3.3 ID と guid の運用

- guid は `genanki.guid_for(名前空間, ID)`。**本文を直しても ID が同じなら学習履歴は続く**。ID を変える・使い回すのは禁止。
- デッキの ID はデッキ名の crc32 から決まる。章のフォルダ名（`03-anki` → `03 Anki`）を変えるとデッキが別物になるので、変えない。
- guid の名前空間、ノートタイプの ID、デッキの根の名前、ノートタイプ名の接頭辞、ノートタイプのフィールド名は凍結する（`deck.yaml` にコメントで書く）。

### 3.4 コードやコマンドが答えのカード

- 等幅にしたいときは空欄の**外**をバッククォートで囲む: `` `[[useState]]` ``。表は `<span class="code">□?</span>`、裏は `<span class="code"><b>useState</b></span>` になり、突合する答えは `useState` のまま。
- 大文字と小文字は区別する（突合の正規化は NFKC と空白だけ）。HTTP のヘッダ名のように仕様で区別しないものは `[[Content-Type|content-type]]` と別表記で宣言する。
- 数式 `$…$` の**中**には空欄を置けない（箱の TeX が壊れ、エンジンの TSV の検査が落とす。2026-12-23、S033）。
- `$`（Svelte の `$state`、シェルの `$HOME`、PHP の変数）、`|`、`||`、`[[`（TOML の `[[bin]]`、bash の `[[ ]]`）を含む答えは穴埋めにできない。本文の `$` は `\$` と書き、答えに含むものは穴埋め選択にする（選択肢は空欄の正規表現を通らない）。
- 箱の幅は半角 0.55em で数える。等幅の実際の字幅（約 0.6em）より少し狭いが、手がかりとしては十分なので直さない。

## 4. 共通お題との関係

共通お題の実装は作らない。代わりにカードの生成と検証の仕組みを作り、全章の「カード: 検証の ERROR が 0 件」（README 2.5）を機械で判定できるようにする。`dist/anki/counts.json` は、marimo と Streamlit の学習ダッシュボード（第 8 章）の「カードの枚数」の入力にもなる。

## 5. ポータルへの載せ方

- カード: タイトル「Anki — 穴埋めで覚える」、概要「全章の用語とコマンドを、□? の穴埋めと穴埋め選択で覚えるデッキ。取り込み手順と枚数つき」、サムネイルは穴埋めカードの表と裏を並べた画面。
- 章ページの「Anki n 枚」は `dist/anki/counts.json` から出す。`/anki` のページに枚数の表、`IMPORT.md` の手順、`.apkg` へのリンクを置く。
- 島の案: カードの見本を 1 枚めくれる小さな島（表と裏を切り替えるだけ。数式は MathJax を読み込む）。作るのは第 1 章。

## 6. 用語の候補

`spaced-repetition`（間隔反復）、`active-recall`（想起練習）、`testing-effect`（テスト効果）、`forgetting-curve`（忘却曲線）、`cloze-deletion`（穴埋め）、`multiple-choice`（多肢選択）、`distractor`（誤答の選択肢）、`flashcard`（フラッシュカード）、`leitner-system`（ライトナー方式）、`sm-2`（SM-2）、`fsrs`（FSRS）、`anki`（Anki）、`anki-deck`（デッキ）、`anki-note-type`（ノートタイプ）、`anki-note`（ノート）、`guid`（GUID）、`apkg`（apkg）、`genanki`（genanki）、`mathjax`（MathJax）、`latex`（LaTeX）、`tsv`（TSV）、`yaml`（YAML）、`idempotency`（冪等性）、`content-hash`（内容ハッシュ）、`crc32`（CRC-32）、`adjudication`（裁定）、`single-source-of-truth`（信頼できる唯一の情報源）

第 3 章のセッション（S033）で足したのは `spaced-repetition`・`anki`・`anki-note-type`・`cloze-deletion`・`fsrs`・`mathjax`・`guid`・`genanki` の 8 語。残りは候補のまま。

関係の例:

- `fsrs` 代替 `sm-2`
- `cloze-deletion` 上位 `active-recall`
- `spaced-repetition` 前提 `forgetting-curve`
- `apkg` 関連 `genanki`
- `mathjax` 代替 `latex`

## 7. Anki のカードの例

目標: 第 3 章は 20 枚（穴埋め 14、穴埋め選択 6）。全章の目安は 1 章 30〜60 枚、穴埋めと穴埋め選択がおよそ 7 対 3。全体で 1,000 枚前後。

`content/cards/03-anki/cloze.yaml`:

```yaml
cards:
  - id: W03-Z-001
    importance: A
    topics: [mathjax]
    text: exam の方式では、□? の箱を手元の LaTeX ではなく、復習の画面で [[MathJax]] が描く。
    note: 区切りは \( \) と \[ \]。$ は Anki では数式にならない。
  - id: W03-Z-002
    importance: A
    topics: [guid]
    text: genanki でノートの同一性を決める値は [[guid|GUID]] で、これが変わると学習履歴が切れる。
  - id: W03-Z-003
    importance: B
    topics: [genanki]
    text: genanki で Package を .apkg に書き出すメソッドは `[[write_to_file]]` である。
```

`content/cards/03-anki/select.yaml`:

```yaml
cards:
  - id: W03-S-001
    importance: A
    topics: [spaced-repetition]
    question: 忘れかけた頃に復習し、間隔を少しずつ広げていく学習法を[[]]という。
    choices: [間隔反復, 集中学習, 交互学習, 精緻化リハーサル]
    answer: 1
    explanation: 集中学習は短期間にまとめて繰り返す方法で、長期の保持では間隔反復に劣る。
  - id: W03-S-002
    importance: B
    topics: [fsrs]
    question: Anki で SM-2 の代わりに選べる、記憶のモデルから復習の間隔を決めるスケジューラは[[]]である。
    choices: [FSRS, Leitner, SM-17, LRU]
    answer: 1
    explanation: SM-17 は SuperMemo の方式で Anki には無い。LRU はキャッシュの置き換え方式。
```

品質の基準（`content/cards/README.md` に書く）: 1 枚の空欄は 1〜3 か所。答えは一意に決まる短い語句か数値。空欄の直後に語を続けない。穴埋め選択の誤答は「よくある取り違え」から作り、`explanation` で誤答ごとに理由を書く。版や日付が答えのカードは作らない（すぐ古くなる）。

## 8. 小演習の案

1. 第 3 章の穴埋めを 1 枚足し、`webcards build` を通す。`dist/anki/COUNTS.md` の枚数が 1 増えることを確かめる。
2. わざと `topics` に存在しない slug を書き、W201 が出ることを確かめてから直す。
3. 既存カードの本文だけを直して再生成し、`lwa_cloze.tsv` の ID 列と guid が変わらないことを確かめる（`python -c` で .apkg の SQLite の `notes.guid` を読む）。
4. 別表記のあるカード（`W03-Z-004`）から別表記を外し、`webcards resolve` の一致数がどう変わるかを見る。
5. コマンドが答えのカードを 1 枚作り、バッククォートの位置を空欄の内と外で入れ替えて W203 を確かめる。

解答例は `content/chapters/03-anki/exercises/` に置く。

## 9. 前提と環境

- 要るもの: uv（ある）、Python 3.12 以上（uv が入れる）、git、手元の隣の exam のフォルダ。lualatex は**使わない**（数式は Anki の中の MathJax が描く）。
- RAM 7 GB での注意: 生成は数秒で終わる。エンジン本体は入れずに読み込むので、`webcards` の `uv sync` で入るのは `genanki`・`PyYAML` とその依存だけ。
- エージェントができること: `webcards` の実装、原稿、`check`・`build`・`pack`・`resolve` の実行、.apkg の中身の検査（zip の中の SQLite を読む）、伏せた再解答（別のサブエージェント）と裁定の記入。
- ユーザーが行うこと: Anki（デスクトップ、AnkiDroid、AnkiMobile）への取り込みと見た目の確認、AnkiWeb の同期。

## 10. セッション分割

| 順 | `<topic>` の候補 | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `anki-kit` | 3.1 と 3.2。`deck.yaml`、`webcards`、`content/cards/README.md`、取り込み手順の原稿、`.gitignore` の例外、見本のカード 5 枚 | 第 2 章の初期用語と並行できる（W201 は第 2 章の slug が入ってから通す） |
| 2 | `anki-ch03` | 3.3。第 3 章のカード 20 枚、解説、小演習、伏せた再解答と裁定 | 1 の後。他章のカード作りと並行できる |

各章のカードは、その章のセッションが `content/cards/<NN-slug>/` に書き、`webcards build` と `resolve` を通す。

## 11. 完了の定義

- `uv run --project src/Python/anki-cards webcards build` が exit 0（`LWA_EXAM_DIR` がある手元で。エンジンの検査と W200〜W206 の ERROR が 0 件）。CI では `cards:check` と `cards:test` だけを回す。
- `dist/anki/` に `lwa_cloze.tsv`、`lwa_mcq.tsv`、`LearnWebApps.apkg`、`COUNTS.md`、`IMPORT.md`、`counts.json`、`reports/validate_report.md` がある。
- .apkg の `notes` の件数が TSV の行数の合計と一致し、`notes.guid` が `genanki.guid_for("learnwebapps", ID)` と一致する（小さな assert のテストを `src/Python/anki-cards/tests/` に置く）。
- `webcards resolve` が exit 0（未解決の不一致 0、未解答 0。裁定には理由がある）。
- 第 3 章のカードが 20 枚以上。markdownlint の警告が 0 件。

## 12. 他章との分担と依頼

- `.gitignore`（S032 で済み）: 根の `dist/anki/` だけを追跡し、`dist/anki/*.apkg` は無視する（.apkg は作るたびにバイナリが変わるため。TSV と報告はコミットする）。`.cache/` を無視する。
- 第 1 章へ: `dist/anki/counts.json`（`{"03-anki": {"cloze": 14, "select": 6}, …}`）を読んで章ページに枚数を出す。`/anki` のページと、カードをめくる島。
- 第 2 章へ: slug の規則（英小文字とハイフン）と `content/glossary/<slug>.md` の置き場を固定してもらう。第 3 章の用語（6 章）を初期の用語に入れてほしい。
- 全章へ: カードは `content/cards/<NN-slug>/{cloze,select}.yaml`、ID は `W<NN>-Z-…`・`W<NN>-S-…`、`topics` は用語の slug。第 8 章（marimo・Streamlit）は `counts.json` を読む。

## 13. リスクと未決事項

- エンジンの公開の名前が変わると `webcards` が壊れる。更新したときに試験と TSV の差分で確かめる。
- 記法の変換と CSS の追加は、エンジンのモジュールの関数と定数を実行時に差し替える。壊れたら `webcards` の側を合わせる（エンジンのコードは写さない）。
- `\boxed` と `\hspace` の描画は exam で運用中だが、AnkiDroid と AnkiMobile での見た目は手元で確かめていない。
- ユーザーに聞くこと:
  1. `.apkg` をコミットするか（既定案はしない。TSV と報告だけコミットする。S032 はこの形で作った）。
  2. デッキの並びを「LearnWebApps::章::種類」（章が先）にしてよいか。

## 14. 出典

- exam の実装（非公開の別リポジトリ。読み取り、確認日 2026-12-09）
- genanki 0.13.1（2023-11-12 公開、最新）: <https://pypi.org/pypi/genanki/json>（確認日 2026-12-09）
- PyYAML 6.0.4（2026-11-20 公開）: <https://pypi.org/pypi/pyyaml/json>（確認日 2026-12-09。`webcards` の `uv.lock` は 2026-12-23 に 6.0.5 を解決した）
- Anki 26.09.5（2026-12-02 公開）: <https://github.com/ankitects/anki/releases/latest>（確認日 2026-12-09）
- Anki の数式（MathJax は `\(` `\)` と `\[` `\]`、追加のソフト不要、AnkiMobile と AnkiDroid 2.9 以降で表示。LaTeX は手元で画像を作る別方式）: <https://docs.ankiweb.net/math.html>（確認日 2026-12-09）
- uv の `[tool.uv.sources]`（path の `editable`）: <https://docs.astral.sh/uv/concepts/projects/dependencies/>（確認日 2026-12-09）
- uv 0.13.6: 手元の `uv --version`（確認日 2026-12-09）
- MathJax の `skipHtmlTags` の既定値（`code`・`pre` を含む）: <https://docs.mathjax.org/en/latest/options/document.html>（確認日 2026-12-23）
- Anki の MathJax の設定（`skipHtmlTags` を上書きしていない）: <https://github.com/ankitects/anki/blob/main/ts/mathjax/index.ts>（確認日 2026-12-23）
- 【未確認】Anki 26.09 が同梱する MathJax の版。実機の Anki でのカードの見た目（取り込みはユーザーが行う）。
