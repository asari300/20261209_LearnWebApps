# 第 3 章 Anki — プラン

- 状態: 立案（2026-12-09、S001、Opus/Medium）
- 依存する章: 第 0 章（リポジトリの土台、mise と uv）、第 2 章（用語の slug。カードの `topics` が参照する）、第 1 章（枚数の表示）
- 見積もり: 節 3 個、セッション 2 回

## 1. ねらい

- `[[答え]]` の穴埋めと、空の `[[]]` の穴埋め選択を原稿に書き、Anki のデッキ（`.apkg` と TSV）にする流れが分かる。
- 数式と □? の箱を、手元の LaTeX ではなく Anki の中の MathJax が描くこと、そして答えを表面の HTML に残さない理由が分かる。
- guid、ノートタイプの ID、デッキの ID を固定しないと学習履歴が切れる理由が分かる。
- 答えを伏せて別のエージェントが解き直し、食い違いを 1 件ずつ裁定して閉じる検証の手順が分かる。
- 隣のリポジトリのエンジン（examkit）を、作り直さずにライブラリとして使う方法が分かる。

## 2. 範囲

やること:

- 全章が使うカードの生成と検証の仕組み（`src/Python/anki-cards/`）と、原稿の書式の規則（`content/cards/README.md`）。
- 第 3 章自身のカード（間隔反復、Anki、MathJax、genanki）20 枚ほどと、解説と小演習。
- `dist/anki/` の出力、ポータル向けの枚数のデータ、取り込みの手順。

やらないこと:

- examkit の改造。exam のリポジトリには何も書かない（下の 3.1）。
- 理論カード・公式カード・四肢択二（exam にはあるが、この教材の 2 種類に絞る）。
- AnkiWeb への同期や共有デッキの公開（ユーザーが行う）。Anki のアドオン。
- 他章のカードの原稿（各章のセッションが書く）。

## 3. 節立て

| 節 | 作るもの | 学ぶこと | 技術と版（確認日 2026-12-09） |
| --- | --- | --- | --- |
| 3.1 examkit の再利用 | `src/Python/anki-cards/`（uv のプロジェクト、パッケージ名 `webcards`）、`content/cards/deck.yaml` | ライブラリとしての再利用、設定の上書き | examkit（exam の `3f02cfd`）、genanki 0.13.1、uv 0.13.6 |
| 3.2 書式と検証 | `content/cards/README.md`、独自の検査 W201〜W205、`content/cards/_verify/` | 穴埋めの記法、コードが答えのカード、裁定 | PyYAML 6.0.4 |
| 3.3 第 3 章のカードと解説 | `content/cards/03-anki/`、`content/chapters/03-anki/` | 間隔反復、Anki の数式、ID の運用 | Anki 26.09.5（2026-12-02 公開） |

### 3.1 examkit を作り直さずに使う（決定）

exam の実装を読んだ結果:

- `config.repo_root()` は `Path(__file__).parents[2]`、`load_exam()` は `repo_root()/exams/<slug>/exam.yaml` だけを読む。CLI（`examkit build`）は**パッケージが置かれた場所の `exams/` しか見ない**ので、`uvx --from` や `uv run examkit` をこのリポジトリから呼んでも、この教材の原稿は読めない。
- 一方で `Exam` は `Exam(slug, cfg, root)` の frozen dataclass で、入出力の場所はすべてプロパティ（`cards_dir`、`dist_dir`、`reports_dir`、`verify_dir`、`cache_dir`、`formulas`、`content_dir`）。`steps.cards.main(exam)`、`steps.validate.main(exam)`、`steps.resolve.main(exam, pack=)` は渡された `exam` だけを見る。
- 依存は genanki と PyYAML だけで閉じる（`cards`・`validate`・`resolve`・`anki`・`cloze`・`symbols`・`calc` は pymupdf と numpy を import しない）。

候補の比較:

| 案 | 判断 |
| --- | --- |
| A. `exams/<slug>/` をこのリポジトリに置いて examkit の CLI を呼ぶ | 不可。CLI は自分の `repo_root()` を見る。置き場所も README 2.2 と食い違う |
| B. exam 側に slug を足す | 不採用。教材の原稿が別リポジトリに分かれ、exam の `build` に巻き込まれる |
| C. `uvx --from` | 不可。A と同じ理由 |
| D. uv の git 依存でライブラリとして import し、`Exam` を継承して場所を差し替える | **採用** |
| E. `cloze.py` と `anki.py` を写す | 予備案。D が使えないとき（exam を取得できない）だけ。写すのはこの 2 ファイルと `validate.py` の TSV 検査に限る |

依存の書き方（`src/Python/anki-cards/pyproject.toml`）:

```toml
[project]
name = "webcards"
requires-python = ">=3.12"
dependencies = ["examkit", "pyyaml>=6.0.4"]

[project.scripts]
webcards = "webcards.cli:main"

[tool.uv.sources]
examkit = { git = "<exam の git remote get-url origin>", rev = "3f02cfd" }
```

- パス依存（`path = "../20260816_exam"`）は使わない。worktree（`.git-worktree/sNNN-*/`）と本体で相対の深さが変わり、絶対パスは手元のパスをコミットすることになる。
- `rev` は固定する。上げるときは `dist/anki/*.tsv` の差分を見て、`to_anki_html` の変更で全カードが書き換わらないかを確かめる。
- examkit は pymupdf と numpy も入れる（重いが、import はしない）。

### 3.2 `webcards` の中身（目安 200 行、`build.py` と `cli.py` の 2 ファイル）

1. `content/cards/deck.yaml` を読む。中身は exam.yaml と同じ形で、`years: []`、`sections: {}`、`scoring: {}`、`fields:`（章の一覧。`{name: "03 Anki"}`）、`anki:`（`deck_root: LearnWebApps`、`file_prefix: lwa`、`notetype_prefix: LWA`、`guid_namespace: learnwebapps`、`model_ids: {cloze: …, mcq: …}`、`decks: {cloze: {label: 穴埋め, sub: field}, mcq: {label: 穴埋め選択, sub: field, choice_label: letter}}`）。`model_ids` は 1 回だけ `python -c "import random; print(random.randrange(1<<30, 1<<31))"` で作って書き、二度と変えない。
2. `content/cards/<NN-slug>/cloze.yaml` と `select.yaml`（どちらも `cards:` の配列）を全章ぶん集め、`field` を章のフォルダ名から付けて `.cache/anki/cards/cloze_cards.yaml` と `mcq_cards.yaml` に書く。原稿に `field` は書かない（**入力の形は README 2.2 に合わせ、examkit の 1 ファイルの形は生成側で作る**。章ごとに原稿が閉じるので、章のセッションが並行しても衝突しない）。空の公式集 `.cache/anki/formulas.yaml`（`formulas: []`、`constants: []`）も書く（`validate.check_sources` が無条件に読むため）。
3. `class WebExam(Exam)` でプロパティを上書きする: `cards_dir`→`.cache/anki/cards`、`formulas`→`.cache/anki/formulas.yaml`、`content_dir`→`content/cards`（`anki-import.md` が `IMPORT.md` として写る）、`dist_dir`→`dist/anki`、`reports_dir`→`dist/anki/reports`、`verify_dir`→`content/cards/_verify`、`cache_dir`→`.cache/anki`、`theory_dir`・`expl_dir`・`questions_dir`→存在しない `.cache/anki/none`。`deck()` も上書きして `LearnWebApps::03 Anki::穴埋め` の順（章が先）にする。
4. `examkit.anki.to_anki_html` を包む（モジュールの属性を差し替える。`write_tsv` と `build_apkg` は呼ぶたびに同じモジュールの名前を引くので効く）。前処理で `\$` を退避し、元の変換の後で `$` に戻し、`` `…` `` を `<code>…</code>` にする。`examkit.anki.CARD_CSS` に `code{font-family:ui-monospace,"Cascadia Code",monospace;background:#f3f4f6;padding:0 .2em}` を足す。`<code>` は validate の許可タグに入っている。
5. `steps.cards.main` → `steps.validate.main` → 独自の検査（下の表）→ `dist/anki/counts.json`（章ごとの穴埋めと穴埋め選択の枚数）の順に走らせる。

コマンド（リポジトリの根で）:

```bash
uv run --project src/Python/anki-cards webcards build     # 生成と検証。ERROR があれば exit 1
uv run --project src/Python/anki-cards webcards pack      # .cache/anki/resolve/ に答えを伏せたパック
uv run --project src/Python/anki-cards webcards resolve   # _verify/ と突合し dist/anki/reports/resolve_report.md
```

独自の検査（examkit の V1xx に足す。ERROR は exit 1）:

| ID | 重さ | 条件 |
| --- | --- | --- |
| W201 | ERROR | `topics` の slug に `content/glossary/<slug>.md` が無い |
| W202 | ERROR | ID が `W<NN>-Z-<3桁>`（穴埋め）・`W<NN>-S-<3桁>`（穴埋め選択）でない、または `<NN>` がフォルダの章番号と違う |
| W203 | ERROR | `[[…]]` の中に `$`、`` ` ``、`**`、`[`、`]` がある（MATH_RE、強調、空欄の正規表現と衝突する） |
| W204 | WARN | 答えの幅が `cloze.MAX_EM`（10em。半角で約 18 文字）を超える（箱が答えより短くなる） |
| W205 | ERROR | `content/cards/_verify/ids.txt`（使った ID の台帳）から消えた ID がある。削除したカードの ID は再利用しない |

### 3.3 ID と guid の運用

- guid は `genanki.guid_for(guid_namespace, ID)`。**本文を直しても ID が同じなら学習履歴は続く**。ID を変える・使い回すのは禁止。
- デッキの ID はデッキ名の crc32 から決まる。章のフォルダ名（`03-anki` → `03 Anki`）を変えるとデッキが別物になるので、変えない。
- `guid_namespace`、`model_ids`、`deck_root`、`notetype_prefix`、ノートタイプのフィールド名は凍結する（`deck.yaml` にコメントで書く）。

### 3.4 コードやコマンドが答えのカード

- 等幅にしたいときは空欄の**外**をバッククォートで囲む: `` `[[useState]]` ``。表は `<code>□?</code>`、裏は `<code><b>useState</b></code>` になり、突合する答えは `useState` のまま。
- 大文字と小文字は区別する（突合の正規化は NFKC と空白だけ）。HTTP のヘッダ名のように仕様で区別しないものは `[[Content-Type|content-type]]` と別表記で宣言する。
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
4. `[[Content-Type]]` のカードに別表記を足し、`webcards resolve` の一致数がどう変わるかを見る。
5. コマンドが答えのカードを 1 枚作り、バッククォートの位置を空欄の内と外で入れ替えて W203 を確かめる。

解答例は `content/chapters/03-anki/exercises/` に置く。

## 9. 前提と環境

- 要るもの: uv（ある）、Python 3.12 以上（uv が入れる）、git（exam を取得する）。lualatex は**使わない**（数式は Anki の中の MathJax が描く）。
- RAM 7 GB での注意: 生成は数秒で終わる。examkit の依存に pymupdf と numpy が入るので、初回の `uv sync` で 100 MB ほど落ちる。
- エージェントができること: `webcards` の実装、原稿、`build`・`pack`・`resolve` の実行、.apkg の中身の検査（zip の中の SQLite を読む）、伏せた再解答（別のサブエージェント）と裁定の記入。
- ユーザーが行うこと: Anki（デスクトップ、AnkiDroid、AnkiMobile）への取り込みと見た目の確認、AnkiWeb の同期。exam を非公開のまま依存させるなら、`gh auth` の資格情報が uv の git 取得に効くことの確認。

## 10. セッション分割

| 順 | `<topic>` の候補 | 中身 | 並行 |
| --- | --- | --- | --- |
| 1 | `anki-kit` | 3.1 と 3.2。`deck.yaml`、`webcards`、`content/cards/README.md`、`anki-import.md`、`.gitignore` の例外、見本のカード 5 枚 | 第 2 章の初期用語と並行できる（W201 は第 2 章の slug が入ってから通す） |
| 2 | `anki-ch03` | 3.3。第 3 章のカード 20 枚、解説、小演習、伏せた再解答と裁定 | 1 の後。他章のカード作りと並行できる |

各章のカードは、その章のセッションが `content/cards/<NN-slug>/` に書き、`webcards build` と `resolve` を通す。

## 11. 完了の定義

- `uv run --project src/Python/anki-cards webcards build` が exit 0（examkit の V1xx と W201〜W205 の ERROR が 0 件）。
- `dist/anki/` に `lwa_cloze.tsv`、`lwa_mcq.tsv`、`LearnWebApps.apkg`、`COUNTS.md`、`IMPORT.md`、`counts.json`、`reports/validate_report.md` がある。
- .apkg の `notes` の件数が TSV の行数の合計と一致し、`notes.guid` が `genanki.guid_for("learnwebapps", ID)` と一致する（小さな assert のテストを `src/Python/anki-cards/tests/` に置く）。
- `webcards resolve` が exit 0（未解決の不一致 0、未解答 0。裁定には理由がある）。
- 第 3 章のカードが 20 枚以上。markdownlint の警告が 0 件。

## 12. 他章との分担と依頼

- 第 0 章へ: `.gitignore` の `dist/` を `dist/*` にして `!dist/anki/` を足し、`dist/anki/*.apkg` は無視する（.apkg は作るたびにバイナリが変わるため。TSV と報告はコミットする）。`.cache/` を無視する。
- 第 1 章へ: `dist/anki/counts.json`（`{"03-anki": {"cloze": 14, "select": 6}, …}`）を読んで章ページに枚数を出す。`/anki` のページと、カードをめくる島。
- 第 2 章へ: slug の規則（英小文字とハイフン）と `content/glossary/<slug>.md` の置き場を固定してもらう。第 3 章の用語（6 章）を初期の用語に入れてほしい。
- 全章へ: カードは `content/cards/<NN-slug>/{cloze,select}.yaml`、ID は `W<NN>-Z-…`・`W<NN>-S-…`、`topics` は用語の slug。第 8 章（marimo・Streamlit）は `counts.json` を読む。

## 13. リスクと未決事項

- exam の `to_anki_html` や `Exam` のプロパティ名が変わると `webcards` が壊れる。`rev` 固定で防ぎ、上げるときに TSV の差分を確かめる。
- `to_anki_html` と `CARD_CSS` の差し替えは examkit の内部に頼る。壊れたら予備案 E（2 ファイルを写す）に切り替える。
- `\boxed` と `\hspace` の描画は exam で運用中だが、AnkiDroid と AnkiMobile での見た目は手元で確かめていない。
- ユーザーに聞くこと:
  1. exam のリポジトリに git 依存（`rev` 固定）してよいか。exam が非公開なら、GitHub Actions から取るには認証が要る。だめなら案 E（写す）にする。
  2. `.apkg` をコミットするか（既定案はしない。TSV と報告だけコミットする）。
  3. デッキの並びを「LearnWebApps::章::種類」（章が先）にしてよいか。exam は「種類::分野」の順。

## 14. 出典

- exam の実装（読み取り）: `src/examkit/config.py`、`cli.py`、`cloze.py`、`anki.py`、`steps/cards.py`、`steps/validate.py`、`steps/resolve.py`、`CLAUDE.md` 6〜7 章、`exams/kihon-joho/exam.yaml`、`exams/shase-setsubishi-kucho/exam.yaml`（コミット `3f02cfd`、確認日 2026-12-09）
- genanki 0.13.1（2023-11-12 公開、最新）: <https://pypi.org/pypi/genanki/json>（確認日 2026-12-09）
- PyYAML 6.0.4（2026-11-20 公開）: <https://pypi.org/pypi/pyyaml/json>（確認日 2026-12-09）
- examkit は PyPI に無い（名前の衝突なし）: <https://pypi.org/pypi/examkit/json>（確認日 2026-12-09）
- Anki 26.09.5（2026-12-02 公開）: <https://github.com/ankitects/anki/releases/latest>（確認日 2026-12-09）
- Anki の数式（MathJax は `\(` `\)` と `\[` `\]`、追加のソフト不要、AnkiMobile と AnkiDroid 2.9 以降で表示。LaTeX は手元で画像を作る別方式）: <https://docs.ankiweb.net/math.html>（確認日 2026-12-09）
- uv の `[tool.uv.sources]`（git の `rev`、path の `editable`）: <https://docs.astral.sh/uv/concepts/projects/dependencies/>（確認日 2026-12-09）
- uv 0.13.6: 手元の `uv --version`（確認日 2026-12-09）
- 【未確認】Anki 26.09 が同梱する MathJax の版。uv の path 依存での環境変数の展開。exam のリポジトリの公開・非公開。
