"""原稿を手元の生成エンジンに渡して Anki の出力を作る。突合（pack・resolve）もここ。

エンジンは非公開の別リポジトリ。場所は環境変数 LWA_EXAM_DIR だけで受け取り、
このリポジトリのファイル（uv.lock を含む）には書かない。
"""

import functools
import json
import os
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

from .check import read_yaml

KINDS = {"cloze": "穴埋め", "mcq": "穴埋め選択"}
DOLLAR = "\ue000"
CODE_SPAN = re.compile(r"`([^`]+)`")
# <code> と <pre> の中は MathJax が描かないので、□? を囲めるように span にする。
CODE_CSS = '.code{font-family:ui-monospace,"Cascadia Code",monospace;background:#f3f4f6;padding:0 .2em}\n'


class EngineMissing(Exception):
    pass


@functools.cache
def load_engine():
    home = os.environ.get("LWA_EXAM_DIR", "")
    if not home or not (Path(home) / "src").is_dir():
        raise EngineMissing("生成エンジンがありません。環境変数 LWA_EXAM_DIR に手元の場所を指定してください"
                            "（webcards check は無しで動きます）")
    sys.dont_write_bytecode = True  # エンジン側に __pycache__ を作らない
    sys.path.append(str(Path(home) / "src"))
    try:
        from examkit import anki, cloze, config
        from examkit.steps.validate import Validator
    except ImportError as e:
        raise EngineMissing(f"生成エンジンを読み込めません（{e.name}）") from None

    original = anki.to_anki_html

    def to_anki_html(src: str) -> str:
        r"""`\$` はただの $、`…` は等幅にする。"""
        html = original(src.replace("\\$", DOLLAR)).replace(DOLLAR, "$")
        return CODE_SPAN.sub(r'<span class="code">\1</span>', html)

    anki.to_anki_html = to_anki_html
    anki.CARD_CSS += CODE_CSS
    return SimpleNamespace(anki=anki, cloze=cloze, config=config, Validator=Validator)


def chapter_label(folder: str) -> str:
    """`03-anki` -> `03 Anki`。デッキ名（デッキの ID）になるので、この規則は変えない。"""
    number, _, rest = folder.partition("-")
    return f"{number} {rest.replace('-', ' ').capitalize()}"


def to_notes(engine, cards: list[dict], deck: dict) -> dict[str, list[dict]]:
    cloze, tag = engine.cloze, engine.anki.tag
    groups = {kind: [] for kind in KINDS}
    for c in cards:
        kind = c["kind"]
        chapter = chapter_label(c["chapter"])
        if kind == "cloze":
            front, back, extra = cloze.front(c["text"]), cloze.back(c["text"]), c.get("note")
        else:
            choices = [str(x) for x in c["choices"]]
            front = cloze.select_front(c["question"], choices) + "\n" + "\n".join(
                f"({i}) {x}" for i, x in enumerate(choices, 1))
            back = f"**正答 ({c['answer']})** {choices[c['answer'] - 1]}"
            extra = c["explanation"]
        groups[kind].append({
            "id": c["id"],
            "deck": f"{deck['deck_root']}::{chapter}::{KINDS[kind]}",
            "front": front, "back": back, "extra": extra or "",
            "tags": [tag("章", chapter), tag("形式", KINDS[kind]), tag("重要度", c.get("importance", "B"))]
                    + [tag("論点", t) for t in c.get("topics") or []],
        })
    return groups


def build(root: Path, cards: list[dict], findings: list, out: Path) -> int:
    """out（dist/anki）に出力を作り、エンジンの検査の ERROR があれば 1 を返す。"""
    engine = load_engine()
    deck = read_yaml(root / "content/cards/deck.yaml")
    exam = engine.config.Exam(slug=deck["file_prefix"], cfg={"anki": deck}, root=root)
    groups = to_notes(engine, cards, deck)
    (out / "reports").mkdir(parents=True, exist_ok=True)

    validator = engine.Validator(exam)
    for kind, notes in groups.items():
        path = out / exam.tsv_name(kind)
        engine.anki.write_tsv(path, exam.notetype(kind), notes)
        validator.check_tsv(path)
    engine.anki.build_apkg(exam, groups, out / f"{deck['deck_root']}.apkg")
    findings = findings + [(f["check"], f["severity"], f["where"], f["message"]) for f in validator.findings]

    counts: dict[str, dict[str, int]] = {}
    for c in cards:
        counts.setdefault(c["chapter"], {"cloze": 0, "select": 0})["cloze" if c["kind"] == "cloze" else "select"] += 1
    (out / "counts.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")
    table = ["# カード枚数", "", "| 章 | 穴埋め | 穴埋め選択 |", "| --- | ---: | ---: |"]
    table += [f"| {chapter_label(k)} | {v['cloze']} | {v['select']} |" for k, v in counts.items()]
    table += [f"| 合計 | {len(groups['cloze'])} | {len(groups['mcq'])} |"]
    (out / "COUNTS.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    shutil.copyfile(root / "content/cards/IMPORT.md", out / "IMPORT.md")

    errors = sum(1 for f in findings if f[1] == "ERROR")
    report = ["# カードの検査の結果", "", f"ERROR {errors} 件、WARN {len(findings) - errors} 件（{len(cards)} 枚）。"]
    if findings:
        report += [""] + [f"- `{code}` {severity} {where}: `{message.replace('`', chr(39))}`"
                          for code, severity, where, message in findings]
    (out / "reports/validate_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    print(f"穴埋め {len(groups['cloze'])} 枚、穴埋め選択 {len(groups['mcq'])} 枚。ERROR {errors} 件")
    for code, severity, where, message in findings:
        print(f"  {severity} {code} {where}: {message}")
    return 1 if errors else 0


def pack(cards: list[dict], out: Path) -> Path:
    """答えを伏せた再解答パック。topics と解説は答えの手がかりになるので入れない。"""
    cloze = load_engine().cloze
    lines = ["# 再解答パック", "",
             "content/cards と dist を読まずに解く。答えは content/cards/_verify/<NN-slug>.yaml の",
             "answers に、穴埋めは語の配列、穴埋め選択は番号で書く。"]
    for c in cards:
        lines += ["", f"## {c['id']}", ""]
        if c["kind"] == "cloze":
            lines.append(" ".join(cloze.masked(c["text"]).split()))
        else:
            lines += [" ".join(c["question"].replace("[[]]", "［____］").split()), ""]
            lines += [f"{i}. {x}" for i, x in enumerate(c["choices"], 1)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def resolve(cards: list[dict], verify: Path, report: Path) -> int:
    """再解答と原稿を突き合わせる。未解答か、裁定の無い不一致があれば 1。"""
    cloze = load_engine().cloze
    answers, rulings = {}, {}
    for path in sorted(verify.glob("*.yaml")):
        data = read_yaml(path) or {}
        answers.update(data.get("answers") or {})
        rulings.update(data.get("rulings") or {})
    lines, matched, open_count = [], 0, 0
    for c in cards:
        got = answers.get(c["id"])
        if got is None:
            lines.append(f"- {c['id']}: 未解答")
            open_count += 1
            continue
        if c["kind"] == "cloze":
            got = got if isinstance(got, list) else [got]
            want = cloze.accepted(c["text"])
            ok = len(got) == len(want) and all(
                cloze.normalize(g) in map(cloze.normalize, w) for g, w in zip(got, want))
        else:
            want, ok = c["answer"], got == c["answer"]
        if ok:
            matched += 1
        elif str(rulings.get(c["id"]) or "").strip():
            lines.append(f"- {c['id']}: 裁定済み。{rulings[c['id']]}")
        else:
            lines.append(f"- {c['id']}: 不一致。原稿 `{want}`、解答 `{got}`")
            open_count += 1
    head = ["# 突合の結果", "", f"{len(cards)} 枚中、一致 {matched} 枚、未解決 {open_count} 枚。"]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(head + ([""] + lines if lines else [])) + "\n", encoding="utf-8")
    print(head[2])
    return 1 if open_count else 0
