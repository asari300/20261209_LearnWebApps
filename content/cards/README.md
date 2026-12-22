# Anki のカードの原稿

全章のカードの原稿を置く。`webcards`（[src/Python/anki-cards/](../../src/Python/anki-cards/)）が検査して、`dist/anki/` にデッキを作る。取り込み方は [IMPORT.md](IMPORT.md)【未確認: Anki への取り込みはユーザーが行う】。

## 置き方

- 章ごとに `content/cards/<NN-slug>/` を作り、`cloze.yaml`（穴埋め）と `select.yaml`（穴埋め選択）だけを置く。どちらも最上位は `cards:` の配列。
- フォルダ名がデッキ名になる（`03-anki` → `LearnWebApps::03 Anki::穴埋め`）。**一度作ったら変えない。**
- `deck.yaml` の値は凍結する。
- `_verify/ids.txt` は使った ID の台帳。`_verify/<NN-slug>.yaml` は再解答と裁定。

## ID

- 穴埋めは `W<NN>-Z-<3 桁>`、穴埋め選択は `W<NN>-S-<3 桁>`。`<NN>` は章のフォルダの番号。
- ID が同じなら、本文を直しても学習履歴が続く。**ID は変えない、消さない、使い回さない。**
- 新しいカードを足したら `uv run --project src/Python/anki-cards webcards check --record` で台帳に足し、台帳もコミットする。

## 書き方

穴埋め（`cloze.yaml`）。`text` の `[[答え]]` が、表では □?、裏では太字の答えになる。

```yaml
cards:
  - id: W04-Z-002
    importance: A          # 省略は B。A・B・C
    topics: [cookie]       # 用語の slug（content/glossary/<slug>.md）
    text: 属性 `[[HttpOnly]]` を付けた Cookie は、JavaScript から読めない。
    note: 裏面の補足（省略できる）
```

穴埋め選択（`select.yaml`）。`question` に空の `[[]]` を 1 つ、`choices` は 4 個、`answer` は正しい選択肢の番号（1 始まり）。

```yaml
cards:
  - id: W04-S-002
    topics: [sni]
    question: 接続したいホスト名をサーバーに伝える TLS の拡張は[[]]である。
    choices: [ALPN, HSTS, SNI, OCSP]
    answer: 3
    explanation: ALPN はプロトコルの合意、HSTS は HTTPS の強制、OCSP は失効の確認。
```

記法:

- 別表記は `[[Content-Type|content-type]]`。先頭が正式名。大文字と小文字を区別しない名前（HTTP のヘッダー名など）にだけ使う。
- 等幅は `` `…` ``。空欄を等幅にするときは、空欄の**外**を囲む（`` `[[useState]]` ``）。
- 数式は `$…$`（Anki の中の MathJax が描く）。ただの `$` は `\$` と書く。`**強調**` も使える。
- `[[…]]` の中に `$`、`` ` ``、`**`、`[`、`]` は書けない。これらを含む答えは穴埋め選択にする。
- 数式 `$…$` の中にも空欄は置けない（箱の TeX が壊れ、`cards:build` のエンジンの検査が ERROR にする。`cards:check` では分からない）。数式は外に書き、答えは数式の外で聞く。
- ```` ``` ```` のブロックの中に空欄は置けない（MathJax はコードブロックの中を描かない）。
- YAML の注意: 値が `[`、`` ` ``、`*` で始まるときや、`:` と空白を含むときは、全体を引用符で囲む。

品質の基準:

- 1 枚の空欄は 1〜3 か所。答えは一意に決まる短い語句か数値（半角で約 18 文字まで）。
- 空欄の直後に語を続けすぎない（助詞で切れる形にする）。
- 穴埋め選択の誤答は「よくある取り違え」から作り、`explanation` に誤答ごとの理由を書く。正しい番号は 1 に偏らせない。
- 版や日付が答えのカードは作らない（すぐ古くなる）。

## 検査

```bash
mise run cards:check   # 原稿の検査だけ。生成エンジンは要らない（CI でも回る）
mise run cards:build   # 検査、生成、エンジンの TSV の検査。LWA_EXAM_DIR が要る
```

| ID | 重さ | 条件 |
| --- | --- | --- |
| W200 | ERROR | 形が違う（項目、空欄、選択肢、`answer`、ID の重複、知らないファイル） |
| W201 | ERROR | `topics` の slug に `content/glossary/<slug>.md` が無い |
| W202 | ERROR | ID の形が違う、または章番号がフォルダと違う |
| W203 | ERROR | `[[…]]` の中に `$`、`` ` ``、`**`、`[`、`]` がある |
| W204 | WARN | 穴埋めの空欄の答え（別表記は見ない）か、穴埋め選択の選択肢（全部）の幅が、箱の上限（10em。半角で約 18 文字）を超える |
| W205 | ERROR | 台帳の ID が原稿に無い、または原稿の ID が台帳に無い |
| W206 | ERROR | `dist/anki/counts.json` が原稿の枚数（章ごと・種類ごと）と違う。`check` だけが見る |

原稿を直したら `mise run cards:build` で `dist/anki/` を作り直してコミットする。枚数が変わらない直し（本文だけ）は W206 では分からない。

## 伏せた再解答と裁定

生成エンジンが要る。

1. `uv run --project src/Python/anki-cards webcards pack` が、答えを伏せた `.cache/anki/resolve/pack.md` を作る。
2. 別のエージェントに、このパックだけを渡して解かせ、`_verify/<NN-slug>.yaml` に書く。
3. `uv run --project src/Python/anki-cards webcards resolve` が突き合わせ、`dist/anki/reports/resolve_report.md` に結果を書く。
4. 不一致は 1 件ずつ、原稿を直すか、`rulings` に理由を書いて閉じる。

```yaml
answers:
  W04-Z-001: [If-None-Match, "304"]
  W04-S-002: 3
rulings:
  W04-Z-003: 解き手の読み違い。本文はかたまりの長さを聞いている。
```

## Summary (English)

Card sources for the whole course: `<NN-slug>/cloze.yaml` (`[[answer]]` blanks) and `<NN-slug>/select.yaml` (one empty `[[]]`, four choices, 1-based answer). Card IDs are permanent and recorded in `_verify/ids.txt`. `mise run cards:check` validates sources without any external dependency; `mise run cards:build` generates the Anki deck with a private local engine located by the `LWA_EXAM_DIR` environment variable, so it does not run in CI. Importing into Anki is done by the user and has not been verified.
