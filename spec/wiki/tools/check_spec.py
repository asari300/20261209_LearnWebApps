"""契約のデータの整合を確かめる（`mise run spec:check`）。

1. seed.test.json が seed.schema.json に合う
2. 参照が閉じている（関係の先が語の中にある、分類が 11 個のどれか、対称の関係は from < to）
3. 分類の 11 個が、schema.sql・seed.schema.json・openapi.yaml で同じ
4. schema.sql が SQLite で通り、seed.test.json を読み込んで外部キーの違反が 0 件
5. 実装のフォルダ（src/*/*/）にある schema.sql・wiki.css の写しが、正（spec/wiki/）と同じ内容
6. 用語集の原稿の分類（content/glossary/categories.json）が、seed.test.json の categories と同じ（id・ja・en・順）で、id が 11 個と一致
7. 契約の版が、openapi.yaml の info.version・Health.contract の const・README.md の見出しで同じ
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


def check_seed(name: str, seed: dict, schema: dict, sql: str, errors: list[str]) -> tuple[int, int]:
    """1 つの seed（seed.test.json か seed.json）の検査。語数と外部キーの違反数を返す。"""
    for e in Draft202012Validator(schema).iter_errors(seed):
        errors.append(f"{name}: {'/'.join(map(str, e.absolute_path))}: {e.message}")

    slugs = [t["slug"] for t in seed["terms"]]
    if len(slugs) != len(set(slugs)):
        errors.append(f"{name}: slug が重複している")
    if slugs != sorted(slugs):
        errors.append(f"{name}: terms が slug の昇順でない")
    for t in seed["terms"]:
        if t["category"] not in CATEGORIES:
            errors.append(f"{name}: {t['slug']}: 分類 {t['category']} が 11 個に無い")
    for r in seed["relations"]:
        for end in (r["from"], r["to"]):
            if end not in slugs:
                errors.append(f"{name}: 関係 {r}: {end} が語の中に無い")
        if r["from"] == r["to"]:
            errors.append(f"{name}: 関係 {r}: 自分自身を指している")
        if r["type"] in SYMMETRIC and not r["from"] < r["to"]:
            errors.append(f"{name}: 関係 {r}: 対称の関係は from < to に揃える")
    keys = [(r["from"], r["type"], r["to"]) for r in seed["relations"]]
    if len(keys) != len(set(keys)):
        errors.append(f"{name}: 関係が重複している")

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
        errors.append(f"{name}: SQLite への読み込みに失敗: {e}")
    if violations:
        errors.append(f"{name}: 外部キーの違反 {len(violations)} 件")
    return len(seed["terms"]), len(violations)


def main() -> list[str]:
    errors: list[str] = []
    seed = json.loads((WIKI / "seed.test.json").read_text())
    schema = json.loads((WIKI / "seed.schema.json").read_text())
    sql = (WIKI / "schema.sql").read_text()
    openapi = yaml.safe_load((WIKI / "openapi.yaml").read_text())

    Draft202012Validator.check_schema(schema)
    terms, fk = check_seed("seed.test.json", seed, schema, sql, errors)
    full = WIKI / "seed.json"  # 第 2 章の出力（ポータルのビルドの写し）。あれば同じ検査をかける
    full_seed = json.loads(full.read_text()) if full.exists() else None
    if full_seed:
        full_terms, full_fk = check_seed("seed.json", full_seed, schema, sql, errors)

    in_sql = set(re.search(r"category IN \((.*?)\)\)", sql, re.S).group(1).replace("'", "").replace("\n", "").replace(" ", "").split(","))
    in_schema = set(schema["$defs"]["category"]["enum"])
    in_api = set(openapi["components"]["schemas"]["Category"]["enum"])
    for name, found in (("schema.sql", in_sql), ("seed.schema.json", in_schema), ("openapi.yaml", in_api)):
        if found != CATEGORIES:
            errors.append(f"{name}: 分類の 11 個が違う（差 {sorted(found ^ CATEGORIES)}）")

    # 原稿の分類（第 2 章）が契約と同じか。契約を変えたら原稿の側も直す
    manuscript = json.loads((WIKI.parent.parent / "content" / "glossary" / "categories.json").read_text())
    if manuscript != seed["categories"]:
        errors.append("content/glossary/categories.json が seed.test.json の categories と違う（id・ja・en・順）")
    if {c["id"] for c in manuscript} != CATEGORIES:
        errors.append("content/glossary/categories.json の id が分類の 11 個と違う")
    ver = openapi["info"]["version"]
    const = openapi["components"]["schemas"]["Health"]["properties"]["contract"]["const"]
    head = (WIKI / "README.md").read_text().splitlines()[0]
    if not (const == ver and f"契約の版 {ver}）" in head):
        errors.append(f"契約の版が揃っていない（info.version={ver}、Health.contract={const}、README の見出し={head!r}）")
    # 写しの取り忘れを見つける。実装のフォルダの名前は、正の名前（schema.sql、assets/wiki.css）の末尾と同じ
    for src in (WIKI / "schema.sql", WIKI / "assets" / "wiki.css"):
        for copy in sorted((WIKI.parent.parent / "src").glob(f"*/*/{src.name}")):
            if copy.read_bytes() != src.read_bytes():
                errors.append(f"{copy.relative_to(WIKI.parent.parent)}: {src.relative_to(WIKI.parent.parent)} の写しと違う")
    print(f"seed.test.json: terms={terms} relations={len(seed['relations'])} fk_violations={fk}")
    if full_seed:
        print(f"seed.json: terms={full_terms} relations={len(full_seed['relations'])} fk_violations={full_fk}")
    return errors


if __name__ == "__main__":
    problems = main()
    for p in problems:
        print("NG:", p, file=sys.stderr)
    sys.exit(1 if problems else 0)
