---
chapter: 3
section: 2
name: カードの書き方と検証
state: wip
terms: [cloze-deletion, mathjax, anki-note-type]
---

# 3.2 カードの書き方と検証（下書き）

状態: 下書き（S033、2026-12-23）。

## この節で学ぶこと

- 穴埋めと穴埋め選択の原稿の書き方
- 数式と □? の箱を、Anki の中の MathJax が描くこと
- 答えを伏せて解き直し、食い違いを裁定する手順

## 記法

項目の一覧と書き方の規則は [content/cards/README.md](../../cards/README.md) が正典。要点だけを挙げる。

| 書くもの | 意味 |
| --- | --- |
| `[[答え]]` | 表は □? の箱、裏は太字の答え |
| `[[答え\|別表記]]` | 解き直しの突き合わせで、どちらも正解にする |
| `question` の空の `[[]]` と `choices` 4 個 | 穴埋め選択。`answer` は 1 始まりの番号 |
| `` `[[名前]]` `` | 箱と答えを等幅にする。バッククォートは空欄の**外** |
| `$…$` | 数式。Anki の中の MathJax が描く |

`[[…]]` はこの教材の原稿の記法で、Anki の Cloze ノートタイプの `{{c1::答え}}` とは別物。生成の時点で表と裏の HTML を別々に作る。表のフィールドには箱だけが入り、答えの文字列は入らない。

## 数式と箱

Anki の数式は 2 通りある。

- MathJax: 追加のソフトが要らない。Anki 2.1 以降、AnkiMobile、AnkiDroid 2.9 以降で表示できる。区切りは `\(` `\)` と `\[` `\]`。
- LaTeX: 手元に入れた LaTeX を呼んで画像を作る。画像を作れるのはデスクトップ版だけで、この教材は使わない。

□? の箱は MathJax の `\boxed` で描く。MathJax は既定で `code` 要素と `pre` 要素の中を読み飛ばすので、等幅の表示は `<code>` ではなく `<span class="code">` にする。`<code>` の中の箱は、生の TeX の文字列のまま出る。

数式 `$…$` の**中**に空欄を置くと箱の TeX が壊れる。`cards:build` のエンジンの検査が ERROR にするので、空欄は数式の外に置く。

## 解き直しと裁定

原稿を書いた人は、自分の文の曖昧さに気づきにくい。そこで、答えを伏せた問題集を別の解き手に渡し、原稿の答えと突き合わせる。

1. `webcards pack` で、答え・用語・解説を除いた `.cache/anki/resolve/pack.md` を作る。
2. 原稿を見ていない解き手（別のエージェント）が解き、`content/cards/_verify/<NN-slug>.yaml` の `answers` に書く。
3. `webcards resolve` が突き合わせる。大文字と小文字は区別し、NFKC と空白の違いだけをそろえる。
4. 不一致は 1 件ずつ、原稿を直すか、`rulings` に理由を書いて閉じる。結果は `dist/anki/reports/resolve_report.md`。

裁定では、まず事実が正しいかを一次情報で確かめ、次に文が答えを 1 つに決めているかを見る。解き手の表記ゆれは別表記に足し、文が曖昧なら文を直す。一致した問題でも、解き手が指摘した曖昧さは同じように扱う。

## 出典

確認日はすべて 2026-12-23。

- Anki の数式（MathJax と LaTeX、区切り、対応する版）: <https://docs.ankiweb.net/manual/math.html>
- MathJax の `skipHtmlTags` の既定値: <https://docs.mathjax.org/en/latest/options/document.html>
- Anki の Cloze の記法: <https://docs.ankiweb.net/manual/editing.html#cloze-deletion>
