---
chapter: 3
section: 1
name: 生成と検査の仕組み
state: wip
terms: [anki, genanki, guid]
---

# 3.1 生成と検査の仕組み（下書き）

状態: 下書き（S033、2026-12-23）。仕組みは S032 で作った。

## この節で学ぶこと

- YAML の原稿が、Anki のデッキ（`.apkg`）と TSV になる流れ
- 手元にしか無い道具を、公開のリポジトリから呼ぶ方法
- エンジンが無い環境（CI）で、何を確かめられるか

## 流れ

```text
content/cards/<NN-slug>/{cloze,select}.yaml
  ──(webcards の検査 W200〜W205)──> 非公開の生成エンジン
  ──> dist/anki/  lwa_cloze.tsv、lwa_mcq.tsv、LearnWebApps.apkg、counts.json、報告
```

- [webcards](../../../src/Python/anki-cards/) は、原稿を検査してから非公開の生成エンジンを呼ぶ。エンジンの場所は環境変数 `LWA_EXAM_DIR` だけで受け取り、リポジトリのファイル（`uv.lock` を含む）には書かない。
- `.apkg` を書くのは [genanki](https://github.com/kerrickstaley/genanki) 0.13.1（確認日 2026-12-23、<https://pypi.org/pypi/genanki/json>）。`.apkg` は、SQLite のデータベースを入れた zip。
- エンジンが無いとき、`build`・`pack`・`resolve` は 1 行の説明を出して終了コード 2 で止まる。`check` は動く。

## コマンド

```bash
mise run cards:check   # 原稿の検査だけ。CI でも回る
mise run cards:test    # webcards の試験（生成の試験はエンジンがあるときだけ）
mise run cards:build   # dist/anki/ を作る。LWA_EXAM_DIR が要る
```

CI ではエンジンが無いので、`dist/anki/` は手元で作ってコミットする。原稿の枚数と `dist/anki/counts.json` が違うと、`cards:check` が W206 で落ちる。本文だけを直したときの作り直し忘れは、この検査では分からない。

## ID と GUID

genanki では、ノートの形（`Model`）の ID とデッキの ID を一度作ったら固定する。ノートの `guid` は、指定しないとすべてのフィールドの値のハッシュになる。そのままだと本文を 1 字直すだけで別のノートになるので、この教材はカードの ID から作る（[3.3](3-3-cards.md)）。

## 出典

確認日はすべて 2026-12-23。

- genanki の README（`Model` と `Deck` の ID、`guid`、`write_to_file`）: <https://github.com/kerrickstaley/genanki>
