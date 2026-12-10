"""契約のデータの整合を確かめる（`mise run spec:check`）。

1. seed.test.json が seed.schema.json に合う
2. 参照が閉じている（関係の先が語の中にある、分類が 11 個のどれか、対称の関係は from < to）
3. 分類の 11 個が、schema.sql・seed.schema.json・openapi.yaml で同じ
4. schema.sql が SQLite で通り、seed.test.json を読み込んで外部キーの違反が 0 件
5. 実装のフォルダ（src/*/*/）にある schema.sql・wiki.css の写しが、正（spec/wiki/）と同じ内容
6. 用語集の原稿の分類（content/glossary/categories.json）が、seed.test.json の categories と同じ（id・ja・en・順）で、id が 11 個と一致
"""

import json
import re
import sqlite3
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

WIKI = Path(__file__).resolve().parent.parent
CATEGORIES = {"protocol", "rendering", "data-api", "framework", "security", "ui-ux",
              "dev-process", "infrastructure", "hardware", "ai", "semantics"}
SYMMETRIC = {"related", "alternative"}


def main() -> list[str]:
    errors: list[str] = []
    seed = json.loads((WIKI / "seed.test.json").read_text())
    schema = json.loads((WIKI / "seed.schema.json").read_text())
    sql = (WIKI / "schema.sql").read_text()
    openapi = yaml.safe_load((WIKI / "openapi.yaml").read_text())

    Draft202012Validator.check_schema(schema)
    for e in Draft202012Validator(schema).iter_errors(seed):
        errors.append(f"seed.test.json: {'/'.join(map(str, e.absolute_path))}: {e.message}")

    slugs = [t["slug"] for t in seed["terms"]]
    if len(slugs) != len(set(slugs)):
        errors.append("seed.test.json: slug が重複している")
    if slugs != sorted(slugs):
        errors.append("seed.test.json: terms が slug の昇順でない")
    for t in seed["terms"]:
        if t["category"] not in CATEGORIES:
            errors.append(f"{t['slug']}: 分類 {t['category']} が 11 個に無い")
    for r in seed["relations"]:
        for end in (r["from"], r["to"]):
            if end not in slugs:
                errors.append(f"関係 {r}: {end} が語の中に無い")
        if r["from"] == r["to"]:
            errors.append(f"関係 {r}: 自分自身を指している")
        if r["type"] in SYMMETRIC and not r["from"] < r["to"]:
            errors.append(f"関係 {r}: 対称の関係は from < to に揃える")
    keys = [(r["from"], r["type"], r["to"]) for r in seed["relations"]]
    if len(keys) != len(set(keys)):
        errors.append("seed.test.json: 関係が重複している")

    in_sql = set(re.search(r"category IN \((.*?)\)\)", sql, re.S).group(1).replace("'", "").replace("\n", "").replace(" ", "").split(","))
    in_schema = set(schema["$defs"]["category"]["enum"])
    in_api = set(openapi["components"]["schemas"]["Category"]["enum"])
    for name, found in (("schema.sql", in_sql), ("seed.schema.json", in_schema), ("openapi.yaml", in_api)):
        if found != CATEGORIES:
            errors.append(f"{name}: 分類の 11 個が違う（差 {sorted(found ^ CATEGORIES)}）")

    db = sqlite3.connect(":memory:")
    db.executescript(sql)
    db.execute("PRAGMA foreign_keys = ON")
    violations = []
    try:
        with db:
            db.executemany("INSERT INTO terms VALUES (?,?,?,?,?,?)",
                           [(t["slug"], t["ja"], t["en"], t["yomi"], t["definition"], t["category"]) for t in seed["terms"]])
            db.executemany("INSERT INTO aliases VALUES (?,?)", [(t["slug"], a) for t in seed["terms"] for a in t["aliases"]])
            db.executemany("INSERT INTO relations VALUES (?,?,?)", [(r["from"], r["type"], r["to"]) for r in seed["relations"]])
        violations = db.execute("PRAGMA foreign_key_check").fetchall()
    except (sqlite3.Error, KeyError) as e:  # 制約違反は、読み込めなかった理由として報告する
        errors.append(f"SQLite への読み込みに失敗: {e}")
    if violations:
        errors.append(f"外部キーの違反 {len(violations)} 件")
    # 原稿の分類（第 2 章）が契約と同じか。契約を変えたら原稿の側も直す
    manuscript = json.loads((WIKI.parent.parent / "content" / "glossary" / "categories.json").read_text())
    if manuscript != seed["categories"]:
        errors.append("content/glossary/categories.json が seed.test.json の categories と違う（id・ja・en・順）")
    if {c["id"] for c in manuscript} != CATEGORIES:
        errors.append("content/glossary/categories.json の id が分類の 11 個と違う")
    # 写しの取り忘れを見つける。実装のフォルダの名前は、正の名前（schema.sql、assets/wiki.css）の末尾と同じ
    for src in (WIKI / "schema.sql", WIKI / "assets" / "wiki.css"):
        for copy in sorted((WIKI.parent.parent / "src").glob(f"*/*/{src.name}")):
            if copy.read_bytes() != src.read_bytes():
                errors.append(f"{copy.relative_to(WIKI.parent.parent)}: {src.relative_to(WIKI.parent.parent)} の写しと違う")
    print(f"terms={len(seed['terms'])} relations={len(seed['relations'])} fk_violations={len(violations)}")
    return errors


if __name__ == "__main__":
    problems = main()
    for p in problems:
        print("NG:", p, file=sys.stderr)
    sys.exit(1 if problems else 0)
