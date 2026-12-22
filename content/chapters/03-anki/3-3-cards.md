---
chapter: 3
section: 3
name: 間隔反復と Anki の運用
state: wip
terms: [spaced-repetition, anki, anki-note-type, fsrs, guid]
---

# 3.3 間隔反復と Anki の運用（下書き）

状態: 下書き（S033、2026-12-23）。カードは 20 枚（[content/cards/03-anki/](../../cards/03-anki/)）。

## この節で学ぶこと

- 思い出すことと間隔反復が、暗記に効く理由
- Anki のノート、カード、ノートタイプ、デッキ
- 学習の履歴を切らないための ID の運用

## 想起と間隔反復

Anki のマニュアルは、土台に 2 つの考えを挙げる。

- アクティブリコール: 読み返すのではなく、答えを見る前に自分で思い出そうとする。
- 間隔反復: 忘れかけた頃に復習し、思い出せたカードほど間隔を延ばす。時間を空けて復習するほうが覚えやすいこと（間隔効果）は、1885 年にエビングハウスが報告した。

次の復習日を決めるのがスケジューラーで、Anki では従来の SM-2 の代わりに FSRS を選べる。FSRS のいちばん大事な設定は desired retention（期限が来たときに思い出せるカードの割合の目標）で、既定は 90%。上げると間隔が短くなり、復習が増える。答えのあとのボタンは Again・Hard・Good・Easy の 4 つで、思い出せなかったら Again を押す。

## ノート、カード、デッキ

| 語 | 意味 |
| --- | --- |
| ノート | ひとまとまりの情報。フィールド（項目）を持つ |
| カードタイプ | どのフィールドを表と裏に出すかの設計図 |
| ノートタイプ | フィールドの組と、1 つ以上のカードタイプ |
| デッキ | カードのまとまり。名前の `::` で階層になる |

この教材のノートタイプは `LWA穴埋め` と `LWA穴埋め選択` の 2 つ。デッキは `LearnWebApps::<章>::<種類>` で、章の名前はフォルダ名から作る（`03-anki` → `03 Anki`）。

## ID の運用

- カードの ID は `W<章>-Z-<3 桁>`（穴埋め）と `W<章>-S-<3 桁>`（穴埋め選択）。GUID はこの ID から作るので、本文を直しても ID が同じなら同じノートのままになる。
- ID は変えない、消さない、使い回さない。使った ID は `content/cards/_verify/ids.txt` に残り、原稿と食い違うと `cards:check` が落ちる。
- デッキの ID はデッキ名から決まる。章のフォルダ名、`deck.yaml` の値、ノートタイプのフィールド名は変えない。
- `.apkg` の取り込みでは、前に取り込んだノートよりファイル側が新しいときに、既定で内容が更新される。ノートタイプを変えた（フィールドを足したなど）あとは、この更新がふつうはできない。
- テキスト（TSV）の取り込みは、既定では同じノートタイプの 1 番目のフィールドで重複を見る。この教材の 1 番目のフィールドは ID。

## 取り込み

手順は [content/cards/IMPORT.md](../../cards/IMPORT.md)。【未確認: Anki への取り込みはユーザーが行う。実機の Anki での見た目と、取り込み直しで履歴が続くことは確かめていない】

## 小演習

終わったら `git status` で変わったファイルを確かめ、原稿と台帳と `dist/anki/` を `git restore` で戻す（足した ID を台帳に残さない）。解答例は [exercises/answers.md](exercises/answers.md)。

1. 第 3 章の穴埋めを 1 枚足し、`mise run cards:build` を通す。`dist/anki/COUNTS.md` の枚数が 1 増えることを確かめる。
2. わざと `topics` に無い slug を書き、W201 が出ることを確かめてから直す。
3. 既存のカードの本文だけを直して作り直し、`lwa_cloze.tsv` の ID の列と、`.apkg` の中の `notes.guid` が変わらないことを確かめる。
4. `W03-Z-004` の `[[desired retention|Desired Retention]]` から別表記を外し、解答が `Desired Retention` のときの `webcards resolve` の一致の数を比べる。
5. コマンドが答えのカードを 1 枚作り、バッククォートを空欄の外と内で入れ替えて W203 を確かめる。

## 出典

確認日はすべて 2026-12-23。Anki の最新の版は 26.11（2026-12-09 公開、<https://github.com/ankitects/anki/releases/latest>）。

- 想起、間隔反復、間隔効果、SM-2 と FSRS: <https://docs.ankiweb.net/manual/background.html>
- FSRS と desired retention: <https://docs.ankiweb.net/manual/deck-options.html#fsrs>
- 回答ボタン: <https://docs.ankiweb.net/manual/studying.html#answer-buttons>
- ノート、カードタイプ、ノートタイプ、デッキ: <https://docs.ankiweb.net/manual/getting-started.html>
- `.apkg` の更新: <https://docs.ankiweb.net/manual/importing/packaged-decks.html>
- テキストの取り込みと重複: <https://docs.ankiweb.net/manual/importing/text-files.html>
