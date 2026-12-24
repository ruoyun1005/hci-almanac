"""把 site/ 和 wiki 組成可以發佈的 _site/。

本機預覽：python scripts/build.py && python -m http.server -d _site
"""
import hashlib
import json
import shutil

from news import issues
from wikilib import ROOT, WIKI, links, pages, raw_papers

OUT = ROOT / "_site"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "site", OUT)

    notes = pages("papers")
    papers = []
    for p in raw_papers():
        meta, body = notes.get(p["key"], ({}, ""))
        f = WIKI / "english" / f"{p['key']}.json"
        english = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        papers.append({**p, "note": meta or None, "body": body, "english": english})

    concepts = []
    for slug, (meta, body) in pages("concepts").items():
        concepts.append({"slug": slug, **meta, "body": body})

    # 反向連結：誰提到了這一頁
    back = {}
    for p in papers:
        targets = links(p["body"]) | {f"concepts/{c}" for c in (p["note"] or {}).get("concepts", [])}
        for t in targets:
            back.setdefault(t, []).append(f"papers/{p['key']}")
    for c in concepts:
        for t in links(c["body"]):
            back.setdefault(t, []).append(f"concepts/{c['slug']}")

    def text(name):
        f = WIKI / name
        return f.read_text(encoding="utf-8") if f.exists() else ""

    data = {"papers": papers, "concepts": concepts, "backlinks": back,
            "news": issues(), "themes": json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["news"]["themes"],
            "log": text("log.md"), "lint": text("lint.md")}
    (OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    # 檔案內容一變就換網址，避免瀏覽器拿舊的樣式配新的頁面
    page = (OUT / "index.html").read_text(encoding="utf-8")
    for name in ("fonts/fonts.css", "style.css", "app.js"):
        tag = hashlib.md5((OUT / name).read_bytes()).hexdigest()[:8]
        assert f'"{name}"' in page, f"index.html 找不到 {name}"
        page = page.replace(f'"{name}"', f'"{name}?v={tag}"')
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"_site 完成：{len(papers)} 篇論文、{len(concepts)} 個概念")


if __name__ == "__main__":
    main()
