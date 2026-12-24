"""每週電子報：蒐集新研究、新工具與開源專案，交給 LLM 篩選成一期。

由 python scripts/daily.py news 執行。每週一出刊，失敗的話隔天自動補。
網址、星數與來源一律取自原始資料，LLM 只負責挑選與撰寫，不能自己填網址。
"""
import datetime as dt
import html
import json
import os
import re
import time
import urllib.parse

from wikilib import WIKI, pages, raw_papers

NEWS = WIKI / "news"
ANGLES = ("use", "research", "related", "caution")


def issues():
    """所有期數，舊的在前。"""
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(NEWS.glob("*.json"))]


def is_due(today, done):
    """這週（週一起算）還沒出刊就該出。"""
    monday = today - dt.timedelta(days=today.weekday())
    return not done or done[-1]["date"] < monday.isoformat()


def plain(text, limit):
    text = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def collect(cfg, since, seen, http, parse_arxiv):
    """回傳 {代號: 候選}。單一來源失敗不影響其他來源。"""
    out, urls = {}, set(seen)

    def add(prefix, item):
        if item["url"].startswith("https://") and item["url"] not in urls:
            urls.add(item["url"])
            out[f"{prefix}{sum(k.startswith(prefix) for k in out) + 1}"] = item

    def fetch(url, **kw):
        try:
            return http(url, tries=3, **kw)
        except RuntimeError as e:
            print(f"::warning::電子報來源略過：{e}")

    xml = fetch("https://export.arxiv.org/api/query?" + urllib.parse.urlencode({
        "search_query": "cat:cs.HC", "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 200}))
    for p in parse_arxiv(xml) if xml else []:
        if p["published"] >= since.isoformat():
            add("R", {"kind": "research", "title": p["title"], "url": p["url"], "source": p["venue"] or "arXiv",
                      "about": plain(p["abstract"], 700)})

    stamp = int(dt.datetime.combine(since, dt.time(), dt.timezone.utc).timestamp())
    for q in cfg["hn_queries"]:
        data = fetch("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode({
            "query": q, "tags": "show_hn", "hitsPerPage": 20,
            "numericFilters": f"created_at_i>{stamp},points>{cfg['hn_min_points']}"}))
        for h in json.loads(data)["hits"] if data else []:
            add("T", {"kind": "tool", "title": re.sub(r"^Show HN:\s*", "", h.get("title") or ""),
                      "url": h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}",
                      "source": "Hacker News", "about": plain(h.get("story_text"), 400)})
        time.sleep(1)

    token = os.environ.get("GITHUB_TOKEN")
    made = since - dt.timedelta(days=cfg["github_max_age_days"] - 7)
    for topic in cfg["github_topics"]:
        data = fetch("https://api.github.com/search/repositories?" + urllib.parse.urlencode({
            "q": f"topic:{topic} created:>{made} stars:>{cfg['github_min_stars']}", "sort": "stars", "per_page": 8}),
            headers={"Authorization": f"Bearer {token}"} if token else None)
        for r in json.loads(data)["items"] if data else []:
            add("G", {"kind": "repo", "title": r["full_name"], "url": r["html_url"], "source": "GitHub",
                      "stars": r["stargazers_count"], "lang": r.get("language"), "about": plain(r.get("description"), 300)})
        time.sleep(2.5)  # GitHub 搜尋每分鐘上限 30 次
    return out


def check(reply, cand, themes, papers):
    """把 LLM 的回覆換成可發佈的內容，不合格的項目直接剔除。"""
    items, used = [], set()
    for x in [reply.get("lead"), *(reply.get("items") or [])]:
        if not isinstance(x, dict) or x.get("id") not in cand or x["id"] in used:
            continue
        what = str(x.get("what") or "").strip()
        if x.get("theme") not in themes or not what:
            continue
        notes = []
        for n in x.get("notes") or []:
            if not isinstance(n, dict) or n.get("angle") not in ANGLES or not str(n.get("text") or "").strip():
                continue
            note = {"angle": n["angle"], "text": str(n["text"]).strip()}
            if n["angle"] == "related":
                key = str(n.get("paper") or "").removeprefix("papers/")
                if key not in papers:
                    continue
                note["paper"] = key
            notes.append(note)
        used.add(x["id"])
        c = {k: v for k, v in cand[x["id"]].items() if k != "about" and v is not None}
        if c["kind"] == "repo" and x.get("kind") == "tool":  # GitHub 專案也可以當成工具介紹
            c["kind"] = "tool"
        if c["kind"] != "repo" and str(x.get("title") or "").strip():
            c["title"] = str(x["title"]).strip()
        items.append({**c, "theme": x["theme"], "what": what, "notes": notes})
    if len(items) < 4 or not items[0]["notes"]:
        raise RuntimeError(f"可用的項目只有 {len(items)} 則")
    return items[:8]


def publish(cfg, today, http, parse_arxiv, ask):
    """出刊並回傳這一期。還沒到時間就回傳 None。"""
    done = issues()
    if not is_due(today, done):
        print("本週電子報已經出刊")
        return None
    last = dt.date.fromisoformat(done[-1]["date"]) if done else today - dt.timedelta(days=7)
    since = min(max(last, today - dt.timedelta(days=14)), today - dt.timedelta(days=7))
    raws = raw_papers()
    seen = {i["url"] for n in done for i in n["items"]} | {p["url"] for p in raws}
    news = cfg["news"]
    cand = collect(news, since, seen, http, parse_arxiv)
    if len(cand) < 8:
        raise RuntimeError(f"候選只有 {len(cand)} 則，多半是來源暫時連不上")
    notes = pages("papers")
    shelf = "\n".join(f"- {k}：{m.get('title_zh')}。{m.get('contribution')}" for k, (m, _) in notes.items())
    themes = {t["id"]: t["label"] for t in news["themes"]}
    listing = json.dumps({k: {f: c[f] for f in ("title", "source", "stars", "lang", "about") if c.get(f)}
                          for k, c in cand.items()}, ensure_ascii=False)
    reply = ask(f"""撰寫本週電子報。遵守「電子報」一節的規則。

<候選>
{listing}
</候選>

主題代號：{json.dumps(themes, ensure_ascii=False)}

讀者讀過的論文：
{shelf or "（還沒有）"}

從候選挑 6 到 8 則：1 則重點、1 到 3 則新研究、2 到 3 則新工具、2 則熱門開源專案。盡量涵蓋不同主題。

輸出 JSON：
{{
 "title": "本期標題，16 字內，說出本期最值得注意的一件事",
 "lead": {{"id": "候選代號", "kind": "research／tool／repo", "theme": "主題代號", "title": "中文標題或工具名", "what": "2 到 3 句", "notes": [{{"angle": "use／research／related／caution", "text": "", "paper": "angle 是 related 時填論文代號"}}]}},
 "items": [同樣格式。what 1 到 2 句，notes 1 到 2 個]
}}
lead 的 notes 寫 3 到 4 個。""")
    items = check(reply, cand, themes, notes)
    issue = {"date": today.isoformat(), "title": str(reply.get("title") or items[0]["title"]).strip(), "items": items}
    NEWS.mkdir(parents=True, exist_ok=True)
    (NEWS / f"{today}.json").write_text(json.dumps(issue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"電子報出刊：{issue['title']}（{len(items)} 則）")
    return issue
