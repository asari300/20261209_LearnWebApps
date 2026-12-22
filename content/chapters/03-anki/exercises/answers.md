---
chapter: 3
section: 3
name: 第 3 章の小演習の解答例
state: wip
---

# 第 3 章の小演習の解答例

コマンドはリポジトリの根で実行する。1・3・4 は `LWA_EXAM_DIR`（生成エンジン）が要る。`webcards …` は `uv run --project src/Python/anki-cards webcards …` の略。

## 1. 1 枚足す

`content/cards/03-anki/cloze.yaml` の末尾に足す。

```yaml
  - id: W03-Z-015
    topics: [anki]
    text: Anki で、カードのまとまりを [[デッキ|deck]] という。
```

`webcards check --record`、`mise run cards:build` の順に実行すると、`COUNTS.md` の「03 Anki」の穴埋めが 14 から 15 になる。

## 2. 無い slug

`topics: [ankii]` にして `mise run cards:check` を実行すると、`ERROR W201 W03-Z-015: topics の ankii が content/glossary/ に無い` が出る。

## 3. 本文を直す

本文を直して `mise run cards:build` を実行し、`git diff dist/anki/lwa_cloze.tsv` で、変わった行の ID の列が同じことを見る。GUID は次で確かめる。直す前も後も、同じ値と `True` が出る。

```bash
uv run --project src/Python/anki-cards python - <<'PY'
import genanki, sqlite3, tempfile, zipfile
with tempfile.TemporaryDirectory() as d:
    path = zipfile.ZipFile("dist/anki/LearnWebApps.apkg").extract("collection.anki2", d)
    db = sqlite3.connect(path)
    guids = {row[0] for row in db.execute("select guid from notes")}
    db.close()
guid = genanki.guid_for("learnwebapps", "W03-Z-001")
print(guid, guid in guids)
PY
```

## 4. 別表記

`content/cards/_verify/03-anki.yaml` の `W03-Z-004` の 1 つ目の解答を `Desired Retention` にして `webcards resolve` を実行する。別表記があれば一致する。外すと、大文字と小文字の違いで不一致になり、一致の数が 1 減る。

## 5. バッククォートの位置

空欄の外（`` `[[git status]]` ``）は通る。空欄の内（``[[`git status`]]``）は `ERROR W203` になる。
