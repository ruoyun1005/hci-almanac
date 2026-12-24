"""讀寫 wiki 頁面的共用工具。只用 Python 標準函式庫。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw" / "papers"
WIKI = ROOT / "wiki"
LINK = re.compile(r"\[\[([a-z]+/[A-Za-z0-9._-]+)(?:\|([^\]]+))?\]\]")


def read_page(path):
    """回傳 (frontmatter dict, 內文)。"""
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---\n"):
        head, _, text = text[4:].partition("\n---\n")
        for line in head.splitlines():
            key, sep, value = line.partition(":")
            if not sep:
                continue
            try:
                meta[key.strip()] = json.loads(value)
            except json.JSONDecodeError:  # 手動編輯時可能忘記加引號
                meta[key.strip()] = value.strip()
    return meta, text.strip()


def write_page(path, meta, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    head = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items())
    path.write_text(f"---\n{head}\n---\n\n{body.strip()}\n", encoding="utf-8")


def raw_papers():
    """所有收錄過的論文，舊的在前。"""
    return [dict(json.loads(p.read_text(encoding="utf-8")), key=p.stem)
            for p in sorted(RAW.glob("*.json"))]


def pages(kind):
    """回傳 {slug: (meta, body)}，kind 是 'papers' 或 'concepts'。"""
    return {p.stem: read_page(p) for p in sorted((WIKI / kind).glob("*.md"))}


def links(body):
    return {m.group(1) for m in LINK.finditer(body)}
