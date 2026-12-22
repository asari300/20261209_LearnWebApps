"""カードの原稿の読み込みと検査（W200〜W206）。生成エンジンが無くても動く。"""

import json
import re
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[5]
LEDGER = "content/cards/_verify/ids.txt"
CHAPTER = re.compile(r"(\d\d)-[a-z0-9]+(?:-[a-z0-9]+)*")
BLANK = re.compile(r"\[\[(.+?)\]\]", re.S)
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
# ファイル名 -> (種類, ID の文字, 使える項目)
FILES = {
    "cloze.yaml": ("cloze", "Z", {"id", "importance", "topics", "text", "note"}),
    "select.yaml": ("mcq", "S", {"id", "importance", "topics", "question", "choices", "answer", "explanation"}),
}
MAX_EM = 10.0  # 生成エンジンの箱の幅の上限


def width(answer: str) -> float:
    return sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.55 for c in answer)


def read_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _is_scalar(v) -> bool:
    return isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() != ""


def _format_errors(card: dict, kind: str):
    """W200: 1 枚の形。"""
    if card.get("importance", "B") not in ("A", "B", "C"):
        yield "importance は A・B・C"
    topics = card.get("topics", [])
    if not isinstance(topics, list) or not all(isinstance(t, str) for t in topics):
        yield "topics は slug の配列"
    if kind == "cloze":
        text = card.get("text")
        if not isinstance(text, str) or not BLANK.search(text):
            yield "text に空欄 [[答え]] が無い"
            return
        if text.count("[[") != text.count("]]"):
            yield "[[ と ]] が対応していない"
        if any(not v.strip() for blank in BLANK.findall(text) for v in blank.split("|")):
            yield "空欄の答え（または別表記）が空"
        if any(BLANK.search(block) for block in FENCE.findall(text)):
            yield "``` のブロックの中に空欄は置けない（Anki の MathJax が描かない）"
    else:
        q = card.get("question")
        if not isinstance(q, str) or q.count("[[]]") != 1 or q.count("[[") != 1:
            yield "question には空の [[]] をちょうど 1 つ置く"
        choices = card.get("choices")
        if not (isinstance(choices, list) and len(choices) == 4 and all(map(_is_scalar, choices))
                and len({str(c) for c in choices}) == 4):
            yield "choices は相異なる 4 個"
        answer = card.get("answer")
        if type(answer) is not int or not 1 <= answer <= 4:
            yield "answer は正しい選択肢の番号（1〜4）"
        if not str(card.get("explanation") or "").strip():
            yield "explanation が無い"


def count_by_chapter(cards: list[dict]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for c in cards:
        counts.setdefault(c["chapter"], {"cloze": 0, "select": 0})["cloze" if c["kind"] == "cloze" else "select"] += 1
    return counts


def check_counts(cards: list[dict], path: Path) -> list[tuple]:
    """W206: コミット済みの counts.json が原稿の枚数と同じか（dist/anki/ の作り直し忘れ）。

    check() に入れないのは、古い counts.json があると build で作り直せなくなるため。
    shortcut: 枚数しか見ないので、本文だけの直しは見逃す。要るときは原稿のハッシュを持たせる。
    """
    try:
        built = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        built = None
    if built == count_by_chapter(cards):
        return []
    return [("W206", "ERROR", "dist/anki/counts.json",
             "原稿の枚数と違う（mise run cards:build で作り直してコミットする）")]


def check(root: Path = ROOT, record: bool = False):
    """(cards, findings) を返す。finding は (ID, 重さ, 場所, 説明)。

    record=True なら、台帳に無い ID を台帳に足してから W205 を見る。
    """
    cards_dir = root / "content/cards"
    slugs = {p.stem for p in (root / "content/glossary").glob("*.md") if p.name != "README.md"}
    cards, findings, seen, recordable = [], [], {}, []

    def add(code, where, message, severity="ERROR"):
        findings.append((code, severity, where, message))

    for folder in sorted(p for p in cards_dir.iterdir() if p.is_dir() and not p.name.startswith("_")):
        chapter = CHAPTER.fullmatch(folder.name)
        if not chapter:
            add("W200", folder.name, "章のフォルダ名は <NN>-<slug>")
            continue
        for path in sorted(folder.iterdir()):
            where = f"{folder.name}/{path.name}"
            if path.name not in FILES:
                add("W200", where, "章のフォルダに置けるのは cloze.yaml と select.yaml だけ")
                continue
            kind, letter, keys = FILES[path.name]
            try:
                data = read_yaml(path)
            except (yaml.YAMLError, ValueError) as e:
                add("W200", where, "YAML が読めない: " + " ".join(str(e).split()).replace(str(path), where))
                continue
            if not isinstance(data, dict) or set(data) != {"cards"} or not isinstance(data["cards"], list):
                add("W200", where, "最上位は cards: の配列だけ")
                continue
            for i, card in enumerate(data["cards"], 1):
                if not isinstance(card, dict) or not isinstance(card.get("id"), str):
                    add("W200", f"{where} の {i} 枚目", "id が無い")
                    continue
                cid = card["id"]
                if cid in seen:
                    add("W200", cid, f"ID が重複している（{seen[cid]} と {where}）")
                    continue
                seen[cid] = where
                if re.fullmatch(rf"W{chapter[1]}-{letter}-[0-9]{{3}}", cid):
                    recordable.append(cid)
                else:
                    add("W202", cid, f"{where} の ID は W{chapter[1]}-{letter}-<3 桁>")
                unknown = sorted(map(str, set(card) - keys))
                if unknown:
                    add("W200", cid, f"知らない項目: {', '.join(unknown)}")
                errors = list(_format_errors(card, kind))
                for message in errors:
                    add("W200", cid, message)
                if isinstance(card.get("topics"), list):
                    for topic in card["topics"]:
                        if str(topic) not in slugs:
                            add("W201", cid, f"topics の {topic} が content/glossary/ に無い")
                blanks = BLANK.findall(str(card.get("text", ""))) if kind == "cloze" else []
                for blank in blanks:
                    if any(s in blank for s in ("$", "`", "**", "[", "]")):
                        add("W203", cid, f"空欄の中に $ ` ** [ ] は書けない: {blank}")
                if kind == "cloze":
                    boxes = [b.split("|")[0].strip() for b in blanks]
                else:
                    boxes = [str(c) for c in card.get("choices") or []] if not errors else []
                for answer in boxes:
                    if width(answer) > MAX_EM:
                        add("W204", cid, f"答えが箱の幅の上限（半角で約 18 文字）を超える: {answer}", "WARN")
                if not errors:
                    cards.append({**card, "kind": kind, "chapter": folder.name})

    ledger_path = root / LEDGER
    ledger_text = ledger_path.read_text(encoding="utf-8") if ledger_path.exists() else ""
    ledger = [s.strip() for s in ledger_text.splitlines() if s.strip() and not s.startswith("#")]
    new = [cid for cid in recordable if cid not in ledger]
    if record and new:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        sep = "" if ledger_text.endswith("\n") or not ledger_text else "\n"
        ledger_path.write_text(ledger_text + sep + "".join(f"{c}\n" for c in new), encoding="utf-8")
        new = []
    for cid in ledger:
        if cid not in seen:
            add("W205", cid, "台帳にある ID が原稿に無い（ID は消さない・使い回さない）")
    for cid in new:
        add("W205", cid, f"台帳 {LEDGER} に無い（webcards check --record で足す）")
    return cards, findings
