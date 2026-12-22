"""用語集の JSON-LD（ポータルのビルドの出力）を手元で読み込み、SPARQL を投げる。網には出ない。

uv run --locked --group sparql python -I src/Python/glossary-tools/sparql.py [問い合わせ.rq ...]

引数が無ければ queries/ の全部。結果はタブ区切り（ASK は true か false）。
"""

import argparse
import re
from pathlib import Path

import pyoxigraph as ox

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "Astro/portal/dist/glossary/terms.jsonld"


def load(path):
    store = ox.Store()
    store.load(path=path, format=ox.RdfFormat.JSON_LD)
    return store


def run(store, query):
    """(見出しの列, 行の列) を返す。SELECT と ASK だけ。"""
    # shortcut: SERVICE は pyoxigraph が HTTP で取りに行くので拒む。語の一致で見る（変数名や文字列、\u の書き方も拒む）
    if re.search(r"\bservice\b|\\u", query, re.IGNORECASE):
        raise ValueError("SERVICE と \\u は使えない（手元のファイルにだけ問い合わせる）")
    result = store.query(query)
    if isinstance(result, ox.QueryBoolean):
        return ["ask"], [["true" if result else "false"]]
    if not isinstance(result, ox.QuerySolutions):
        raise ValueError("SELECT か ASK を書く")
    names = [v.value for v in result.variables]
    return names, [["" if term is None else term.value for term in row] for row in result]


def main(argv=None):
    parser = argparse.ArgumentParser(description="用語集の JSON-LD に SPARQL を投げる")
    parser.add_argument("queries", nargs="*", type=Path, help="問い合わせのファイル（無ければ queries/ の全部）")
    parser.add_argument("--data", type=Path, default=DATA, help="読み込む JSON-LD")
    args = parser.parse_args(argv)
    if not args.data.is_file():
        parser.error(f"{args.data.name} が無い。先に mise run portal:check でポータルをビルドする")
    store = load(args.data)
    for path in args.queries or sorted((HERE / "queries").glob("*.rq")):
        names, rows = run(store, path.read_text(encoding="utf-8"))
        print(f"# {path.name}")
        for row in [names, *rows]:
            print("\t".join(row))


if __name__ == "__main__":
    main()
