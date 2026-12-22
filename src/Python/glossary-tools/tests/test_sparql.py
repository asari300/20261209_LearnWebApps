"""queries/ の問い合わせを、小さな fixture（本物の buildJsonLd で作った JSON-LD）で突き合わせる。

本物の出力の試験は、ポータルをビルドしてあるときだけ走る（語が増えても変わらない性質だけ見る）。
"""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import sparql  # noqa: E402

FIXTURE = HERE / "fixture.jsonld"
QUERIES = {p.name: p.read_text(encoding="utf-8") for p in sorted((HERE.parent / "queries").glob("*.rq"))}
EXPECTED = {
    "1-broader.rq": [["http"], ["http-header"]],
    "2-requires-closure.rq": [["iri"], ["rdf"], ["uri"]],
    "3-count-by-category.rq": [["意味とオントロジー", "6"], ["プロトコルと通信", "5"]],
    "4-related-both-ways.rq": [["knowledge-graph"], ["owl"], ["skos"]],
    "5-skos-integrity.rq": [["false"]],
}


class Fixture(unittest.TestCase):
    def test_queries(self):
        self.assertEqual(set(QUERIES), set(EXPECTED))
        store = sparql.load(FIXTURE)
        for name, query in QUERIES.items():
            with self.subTest(name):
                self.assertEqual(sparql.run(store, query)[1], EXPECTED[name])

    def test_integrity_query_finds_violation(self):
        doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
        etag = next(n for n in doc["@graph"] if n.get("termCode") == "etag")
        etag["lwa:alternative"] = {"@id": "http://localhost:4321/glossary/http/"}
        store = sparql.ox.Store()
        store.load(json.dumps(doc), format=sparql.ox.RdfFormat.JSON_LD)
        self.assertEqual(sparql.run(store, QUERIES["5-skos-integrity.rq"])[1], [["true"]])

    def test_rejects_service(self):
        with self.assertRaises(ValueError):
            sparql.run(sparql.ox.Store(), "SELECT * { service <http://127.0.0.1:1/> { ?s ?p ?o } }")

    def test_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sparql.main(["--data", str(FIXTURE), str(HERE.parent / "queries/1-broader.rq")])
        self.assertEqual(out.getvalue(), "# 1-broader.rq\nslug\nhttp\nhttp-header\n")


@unittest.skipUnless(sparql.DATA.is_file(), "ポータルをビルドしていない")
class Built(unittest.TestCase):
    def test_real_data(self):
        store = sparql.load(sparql.DATA)
        rows = {name: sparql.run(store, query)[1] for name, query in QUERIES.items()}
        for name, result in rows.items():
            self.assertTrue(result, name)
        self.assertEqual(rows["5-skos-integrity.rq"], [["false"]])
        graph = json.loads(sparql.DATA.read_text(encoding="utf-8"))["@graph"]
        total = sum(int(n) for _, n in rows["3-count-by-category.rq"])
        self.assertEqual(total, sum("termCode" in node for node in graph))


if __name__ == "__main__":
    unittest.main()
