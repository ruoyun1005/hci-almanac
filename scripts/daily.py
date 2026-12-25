"""每日流程。唯一的額外套件是 pypdf（讀 PDF 全文用，沒裝也能跑）。

python scripts/daily.py run       選一篇論文、寫導讀、更新 wiki（週日加做健檢）
python scripts/daily.py news      每週一出刊電子報
python scripts/daily.py notify    把今天的論文推播到手機（ntfy）
python scripts/daily.py notify-news  推播今天出刊的電子報
python scripts/daily.py reindex   重建 wiki/index.md
python scripts/daily.py lint      健檢 wiki

環境變數：LLM_API_KEY（寫導讀）、NTFY_TOPIC（推播）、S2_API_KEY（選用）
"""
import datetime as dt
import io
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

import news
from wikilib import RAW, ROOT, WIKI, links, pages, raw_papers, read_page, write_page

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
ZONE = ZoneInfo(CFG["timezone"])
SCHEDULED = os.environ.get("GITHUB_EVENT_NAME") == "schedule"


def target_day(now, dates):
    """這次要準備哪一天的論文。排程在前一晚先做好隔天的，因為 GitHub 常常晚好幾個小時才啟動。"""
    if os.environ.get("PAPER_DATE"):  # 同一次執行的前一步已經決定了
        return dt.date.fromisoformat(os.environ["PAPER_DATE"])
    today = now.date()
    if SCHEDULED and now.hour >= 12 and today.isoformat() in dates:
        return today + dt.timedelta(days=1)
    return today


TODAY = target_day(dt.datetime.now(ZONE), {p["date"] for p in raw_papers()})
VENUE_FULL = {  # Semantic Scholar 使用的會議全名
    "CHI": "International Conference on Human Factors in Computing Systems",
    "UIST": "ACM Symposium on User Interface Software and Technology",
}
MAX_CONCEPTS = 4
MAX_LINKS = 3
ENGLISH = WIKI / "english"  # 英文版，一篇一個 JSON
MAX_TEXT = 120_000  # 送給 LLM 的全文字數上限
RELATIONS = ("延伸", "對照", "互補", "方法相近", "應用")


# ---------- 網路 ----------

def http(url, body=None, headers=None, tries=5, timeout=60, binary=False):
    headers = {"User-Agent": "hci-daily (personal reading site)", **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                return raw if binary else raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == tries - 1:
                raise RuntimeError(f"HTTP {e.code}：{e.read()[:300].decode('utf-8', 'replace')}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if i == tries - 1:
                raise RuntimeError(f"連線失敗：{e}") from None
        time.sleep(5 * 2 ** i)


# ---------- 選文 ----------

def squash(s):
    return re.sub(r"\s+", " ", s or "").strip()


def title_key(title):
    return re.sub(r"[^a-z0-9]", "", title.lower())


def find_venue(*texts):
    """從作者備註或期刊欄位認出會議。投稿中、延伸摘要、工作坊不算。"""
    text = " ".join(t for t in texts if t)
    if re.search(r"submitted|under review|workshop|extended abstract|\bEA\b", text, re.I):
        return None
    names = CFG["venues"] + [v for t in CFG["focus_topics"] + CFG["other_topics"] for v in t.get("venues", [])]
    m = re.search(r"\b(" + "|".join(names) + r")\b", text)
    return m.group(1) if m else None


def parse_arxiv(xml):
    a, x = "{http://www.w3.org/2005/Atom}", "{http://arxiv.org/schemas/atom}"
    out = []
    for e in ET.fromstring(xml).iter(a + "entry"):
        arxiv_id = re.sub(r"v\d+$", "", e.findtext(a + "id", "").split("/abs/")[-1])
        published = e.findtext(a + "published", "")[:10]
        if not arxiv_id or not published:
            continue
        out.append({
            "title": squash(e.findtext(a + "title")),
            "authors": [squash(n.findtext(a + "name")) for n in e.iter(a + "author")],
            "year": int(published[:4]),
            "published": published,
            "venue": find_venue(e.findtext(x + "comment"), e.findtext(x + "journal_ref")),
            "url": f"https://arxiv.org/abs/{arxiv_id}",
            "pdf": f"https://arxiv.org/pdf/{arxiv_id}",
            "doi": e.findtext(x + "doi"),
            "abstract": squash(e.findtext(a + "summary")),
        })
    return out


def find_new(topic, seen):
    """先找 CHI/UIST 的新論文，再找這個主題的專門會議，最後才放寬到所有 cs.HC 新論文。"""
    either = lambda field, words: "(" + " OR ".join(f'{field}:"{w}"' for w in words) + ")"
    base = ["cat:cs.HC"] + [either("abs", topic[k]) for k in ("terms", "with") if topic and k in topic]
    oldest = (TODAY - dt.timedelta(days=CFG["new_within_days"])).isoformat()
    for venues in (CFG["venues"], topic and topic.get("venues"), []):
        if venues is None:
            continue
        place = [f"({either('co', venues)} OR {either('jr', venues)})"] if venues else []
        query = " AND ".join(base + place)
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({
            "search_query": query, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 100})
        for p in parse_arxiv(http(url)):
            if p["published"] >= oldest and title_key(p["title"]) not in seen and (p["venue"] in venues or not venues):
                return p
        time.sleep(3)  # arXiv 要求連續查詢至少間隔 3 秒
    return None


S2_FIELDS = "title,authors,year,venue,abstract,citationCount,externalIds,url,openAccessPdf"


def ask_s2(url):
    key = os.environ.get("S2_API_KEY")
    return json.loads(http(url, headers={"x-api-key": key} if key else None))


def from_s2(r):
    """把 Semantic Scholar 的一筆資料整理成論文紀錄。"""
    doi = (r.get("externalIds") or {}).get("DOI")
    short = {v: k for k, v in VENUE_FULL.items()}
    arxiv = (r.get("externalIds") or {}).get("ArXiv")
    pdf = f"https://arxiv.org/pdf/{arxiv}" if arxiv else (r.get("openAccessPdf") or {}).get("url") or None
    return {
        "title": squash(r["title"]),
        "authors": [a["name"] for a in r.get("authors") or []],
        "year": r.get("year"),
        "published": None,
        "venue": short.get(r.get("venue"), r.get("venue")),
        "url": f"https://doi.org/{doi}" if doi else r["url"],
        "pdf": pdf if pdf and pdf.startswith("https://") else None,
        "doi": doi,
        "abstract": squash(r["abstract"]),
        "citations": r.get("citationCount"),
    }


def find_listed(papers, seen):
    """config.json 的 reading_list 裡下一篇還沒讀的。查不到的先跳過，下次再試。"""
    done = {p.get("list_id") for p in papers}
    for item in CFG.get("reading_list", []):
        if item["id"] in done:
            continue
        try:
            r = ask_s2(f"https://api.semanticscholar.org/graph/v1/paper/{item['id']}?fields={S2_FIELDS}")
        except (RuntimeError, json.JSONDecodeError) as e:
            print(f"::warning::書單 {item['id']} 查詢失敗，先跳過：{e}")
            continue
        if r.get("title") and r.get("abstract") and title_key(r["title"]) not in seen:
            kind = "classic" if (r.get("year") or TODAY.year) <= TODAY.year - CFG["classic_min_age_years"] else "new"
            return {"kind": kind, "topic": item["topic"], "list_id": item["id"], **from_s2(r)}
    return None


def find_classic(topic, seen):
    """CHI/UIST 被引用最多、還沒讀過的前幾篇裡挑一篇。"""
    either = lambda words: "(" + " | ".join(f'"{w}"' for w in words) + ")"
    query = " | ".join("(" + " + ".join(either(t[k]) for k in ("terms", "with") if k in t) + ")"
                       for t in ([topic] if topic else CFG["other_topics"]))
    url = "https://api.semanticscholar.org/graph/v1/paper/search/bulk?" + urllib.parse.urlencode({
        "query": query,
        "venue": ",".join(VENUE_FULL[v] for v in CFG["venues"]),
        "year": f"-{TODAY.year - CFG['classic_min_age_years']}",
        "sort": "citationCount:desc",
        "fields": S2_FIELDS})
    rows = ask_s2(url).get("data") or []
    pool = [r for r in rows if r.get("abstract") and r.get("title") and title_key(r["title"]) not in seen]

    def readable(r):  # 能取得全文的優先。ACM 官網不開放程式讀取
        pdf = (r.get("openAccessPdf") or {}).get("url") or ""
        return bool((r.get("externalIds") or {}).get("ArXiv")) or (pdf.startswith("https://") and "acm.org" not in pdf)
    pool = sorted(pool, key=lambda r: not readable(r))[:CFG["classic_pool"]]  # 同組內仍照引用數排
    if any(map(readable, pool)):
        pool = list(filter(readable, pool))
    if not pool:
        return None
    r = random.Random(TODAY.isoformat()).choice(pool)
    return from_s2(r)


def save_pick(paper):
    slug = re.sub(r"[^a-z0-9]+", "-", paper["title"].lower())[:50].strip("-") or "paper"
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{TODAY}-{slug}.json").write_text(
        json.dumps({"date": TODAY.isoformat(), **paper}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"今天的論文：{paper['title']}")
    return True


def pick():
    """今天還沒選就選一篇。主軸日先讀完 reading_list，再輪流讀 focus_topics。其他日子讀 other_topics。

    兩組各自輪流：同一個主題讀一篇新的、一篇經典，再換下一個。
    """
    papers = raw_papers()
    if any(p["date"] == TODAY.isoformat() for p in papers):
        print("今天已經選過了")
        return False
    seen = {title_key(p["title"]) for p in papers}
    focus = "一二三四五六日"[TODAY.weekday()] in CFG["focus_days"]
    topics = CFG["focus_topics"] if focus else CFG["other_topics"]
    if focus and (paper := find_listed(papers, seen)):
        return save_pick(paper)
    main = {t["id"] for t in CFG["focus_topics"]}
    group = [p for p in papers if (p["topic"] in main) == focus]
    kind = "classic" if group and group[-1]["kind"] == "new" else "new"
    first = len(group) // 2 % len(topics)
    order = topics[first:] + topics[:first] + [None]  # None：這一組都找不到時放寬到全領域
    finders = {"new": find_new, "classic": find_classic}
    other = "new" if kind == "classic" else "classic"
    for k in (kind, other):
        for topic in order:
            try:
                paper = finders[k](topic, seen)
            except (RuntimeError, ET.ParseError, json.JSONDecodeError) as e:
                print(f"::warning::{k} 來源失敗，改試另一個來源：{e}")
                break
            if paper:
                return save_pick({"kind": k, "topic": topic["id"] if topic else "hci", **paper})
    raise SystemExit("兩個來源都找不到論文。通常是來源暫時限流，稍後重跑即可。")


# ---------- LLM ----------

def ask(prompt):
    """呼叫 OpenAI 相容的 API，取回 JSON 物件。"""
    base = CFG["llm"]["base_url"].rstrip("/")
    schema = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    messages = [
        {"role": "system", "content": schema + "\n\n只輸出一個 JSON 物件，不要加任何說明或程式碼框。"},
        {"role": "user", "content": prompt}]
    for _ in range(2):  # 偶爾會回傳壞掉的 JSON，再要一次
        reply = json.loads(http(base + "/chat/completions",
                                {"model": CFG["llm"]["model"], "messages": messages},
                                {"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"}, timeout=300))
        text = reply["choices"][0]["message"]["content"] or ""
        try:
            result = json.loads(text[text.index("{"):text.rindex("}") + 1])
            if isinstance(result, dict):
                # 網站不使用分號，模型漏改時在這裡補上
                return json.loads(json.dumps(result, ensure_ascii=False).replace("；", "。"))
        except ValueError:
            pass
    raise RuntimeError("LLM 沒有回傳可用的 JSON")


class PageText(HTMLParser):
    """從 arXiv 的 HTML 版論文取出內文，略過選單、程式碼與參考文獻。"""
    SKIP = {"script", "style", "nav", "header", "footer", "math", "svg", "button"}
    BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "figcaption", "section", "div"}
    VOID = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "col"}

    def __init__(self):
        super().__init__()
        self.out, self.stack, self.muted = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        attrs = dict(attrs)
        if tag == "math" and not self.muted:
            self.out.append(f" {attrs.get('alttext') or ''} ")
        skip = tag in self.SKIP or "ltx_bibliography" in (attrs.get("class") or "")
        self.stack.append((tag, skip))
        self.muted += skip
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag not in [t for t, _ in self.stack]:
            return
        while self.stack:
            t, skip = self.stack.pop()
            self.muted -= skip
            if t == tag:
                break

    def handle_data(self, data):
        if not self.muted:
            self.out.append(data)


def tidy(text):
    text = re.sub(r"[^\S\n]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def full_text(paper):
    """盡力取得全文。拿不到就回傳 None，導讀改以摘要為準。全文只在執行時使用，不存進 repo。"""
    pdf = paper.get("pdf") or ""
    m = re.match(r"https://arxiv\.org/pdf/(.+)", pdf)
    if m:
        try:
            parser = PageText()
            parser.feed(http(f"https://arxiv.org/html/{m.group(1)}", tries=2))
            text = tidy("".join(parser.out))
            if len(text) > 8000:
                return text[:MAX_TEXT]
        except RuntimeError as e:
            print(f"沒有 HTML 版，改讀 PDF：{e}")
    if pdf:
        try:
            from pypdf import PdfReader
            pages_ = PdfReader(io.BytesIO(http(pdf, tries=2, binary=True))).pages
            text = tidy("\n".join(p.extract_text() or "" for p in pages_))
            cut = max(text.rfind("\nReferences"), text.rfind("\nREFERENCES"))
            text = text[:cut] if cut > len(text) // 2 else text
            if len(text) > 8000:
                return text[:MAX_TEXT]
        except Exception as e:  # PDF 壞法很多種，任何一種都退回摘要
            print(f"PDF 讀取失敗，改用摘要：{e}")
    return None


def read_source(item):
    """取得電子報項目的原文，回傳 (文字, 依據)。讀不到就回傳 (None, None)。"""
    url = item["url"]
    try:
        if m := re.match(r"https://arxiv\.org/abs/(.+)", url):
            return (full_text({"pdf": f"https://arxiv.org/pdf/{m.group(1)}"}) or "")[:50_000] or None, "論文全文"
        if m := re.match(r"https://github\.com/([\w.-]+/[\w.-]+)", url):
            token = os.environ.get("GITHUB_TOKEN")
            text = http(f"https://api.github.com/repos/{m.group(1)}/readme", tries=2, headers={
                "Accept": "application/vnd.github.raw+json", **({"Authorization": f"Bearer {token}"} if token else {})})
            return text[:25_000] or None, "GitHub 說明文件"
        parser = PageText()
        parser.feed(http(url, tries=2, timeout=30)[:1_000_000])
        text = tidy("".join(parser.out))
        basis = "Hacker News 貼文" if url.startswith("https://news.ycombinator.com/") else "官方網站"
        return (text[:15_000], basis) if len(text) > 400 else (None, None)
    except Exception as e:  # 外部網站什麼狀況都有，讀不到就只留短介紹
        print(f"讀取失敗 {url}：{e}")
        return None, None


SECTIONS = (("摘要", "summary"), ("研究背景與問題", "background"), ("研究方法", "method"),
            ("研究結果", "results"), ("討論與限制", "discussion"), ("對設計實務的意涵", "implications"))
FIELDS = ("title_zh", "question", "contribution") + tuple(f for _, f in SECTIONS)


def ingest(paper):
    """寫論文導讀、更新概念頁、串接先前的論文。全部成功才寫檔。"""
    concepts, notes = pages("concepts"), pages("papers")
    known = "\n".join(f"- {s}：{m.get('title')}，{m.get('summary')}" for s, (m, _) in concepts.items()) or "（還沒有）"
    earlier = {p["key"]: p for p in raw_papers() if p["date"] < paper["date"] and p["key"] in notes}
    shelf = "\n".join(
        f"- {k}：{notes[k][0].get('title_zh')}。{notes[k][0].get('contribution')}（{'、'.join(notes[k][0].get('concepts', []))}）"
        for k in earlier) or "（還沒有）"
    text = full_text(paper)
    basis = "全文" if text else "摘要"
    source = json.dumps({k: paper.get(k) for k in ("title", "authors", "year", "venue", "abstract")}, ensure_ascii=False)
    length = ("以下六節合計 1800 到 2500 字。方法與結果要寫出樣本數、條件、測量方式與具體數據。" if text else
              "你只讀得到摘要，六節合計不超過 700 字。摘要沒說的方法、樣本數與數據，直接寫「摘要未說明」。")
    note = ask(f"""收錄第一步：為這篇論文撰寫導讀。{length}

<論文資料>
{source}
</論文資料>

<論文全文>
{text or "（無法取得）"}
</論文全文>

現有概念：
{known}

先前收錄的論文：
{shelf}

輸出 JSON：
{{
 "title_zh": "中文標題",
 "question": "研究問題，一句，60 字內",
 "contribution": "主要貢獻，一到兩句，90 字內，含最關鍵的結果",
 "summary": "", "background": "", "method": "", "results": "", "discussion": "", "implications": "",
 "terms": [{{"zh": "術語", "en": "英文", "definition": "一句定義"}}],
 "concepts": [{{"slug": "現有 slug 或新 slug", "title": "中文名", "title_en": "英文名"}}],
 "candidates": ["可能有實質關聯的先前論文代號，最多 {MAX_LINKS} 個，沒有就給空陣列"]
}}
六節的值是 markdown，可用段落與清單，不要加標題。""")

    missing = [f for f in FIELDS if not isinstance(note.get(f), str) or not note[f].strip()]
    picked = []
    for c in note.get("concepts") or []:
        slug = str(c.get("slug", "")).removeprefix("concepts/")
        if re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", slug) and slug not in [p["slug"] for p in picked]:
            picked.append({**c, "slug": slug})
    picked = picked[:MAX_CONCEPTS]
    if missing or not picked:
        raise RuntimeError(f"導讀缺少欄位：{missing or 'concepts'}")
    # 內文的 ## 會打亂頁面結構，降成粗體
    note.update({f: re.sub(r"^#+\s*(.+)$", r"**\1**", note[f].strip(), flags=re.M) for f in FIELDS})
    draft = json.dumps({f: note[f] for f in FIELDS}, ensure_ascii=False)

    writes = update_concepts(paper, draft, picked, concepts)
    candidates = [k for k in dict.fromkeys(str(c).removeprefix("papers/") for c in note.get("candidates") or []) if k in earlier]
    related, ideas = connect(paper, draft, candidates[:MAX_LINKS], earlier, notes)

    parts = [f"## {h}\n\n{note[f]}" for h, f in SECTIONS]
    parts.append("## 與先前論文的串接\n\n" + ("\n\n".join(
        f"**{r['relation']}** [[papers/{r['paper']}]]\n\n{r['point']}" for r in related) or "目前收錄的論文中，沒有與本篇有實質關聯者。"))
    if ideas:
        parts.append("## 研究發想\n\n" + "\n\n".join(
            f"### {i['title']}\n\n- **問題**：{i['question']}\n- **可行做法**：{i['approach']}\n- **待釐清**：{i['risk']}\n"
            f"- **依據**：" + "、".join(f"[[papers/{k}]]" for k in i["papers"]) for i in ideas))
    terms = [t for t in note.get("terms") or [] if isinstance(t, dict) and t.get("zh") and t.get("definition")]
    if terms:
        parts.append("## 關鍵術語\n\n" + "\n".join(
            f"- **{squash(t['zh'])}**（{squash(t.get('en'))}）：{squash(t['definition'])}" for t in terms[:6]))

    for w in writes:
        write_page(*w)
    write_page(WIKI / "papers" / f"{paper['key']}.md",
               {**{f: note[f] for f in ("title_zh", "question", "contribution")}, "basis": basis,
                "concepts": [c["slug"] for c in picked],
                "related": [{"paper": r["paper"], "relation": r["relation"]} for r in related],
                "ideas": [{k: i[k] for k in ("title", "question", "papers")} for i in ideas]},
               "\n\n".join(parts))
    log("收錄", f"{paper['title']}（依據{basis}，{len(picked)} 個概念，串接 {len(related)} 篇）")


def update_concepts(paper, draft, picked, concepts):
    """回傳要寫入的概念頁，不直接寫檔。"""
    current = [{**c, "existing_body": concepts.get(c["slug"], ({}, ""))[1] or None} for c in picked]
    me = f"papers/{paper['key']}"
    update = ask(f"""收錄第二步：把新論文整合進概念頁。這篇論文的連結是 [[{me}]]。

<導讀>
{draft}
</導讀>

<要更新的概念頁>
{json.dumps(current, ensure_ascii=False)}
</要更新的概念頁>

已有內容的頁面要改寫整合，保留舊有論文的說法與連結。existing_body 是 null 的就新建。
只能連到這些概念：{", ".join(sorted(set(concepts) | {c['slug'] for c in picked}))}

輸出 JSON：{{"pages": [{{"slug": "", "title": "", "title_en": "", "summary": "一句話", "body": "照規則四個小節的 markdown，不含 frontmatter"}}]}}""")
    new_pages = {p.get("slug"): p for p in update.get("pages") or [] if isinstance(p, dict)}
    writes = []
    for c in picked:
        page = new_pages.get(c["slug"])
        old_meta, old_body = concepts.get(c["slug"], ({}, ""))
        if not page or not str(page.get("body", "")).strip():
            raise RuntimeError(f"概念頁 {c['slug']} 沒有內容")
        body = page["body"].strip()
        # 防止改寫時弄丟來源：漏掉的論文連結補回去
        lost = sorted(({t for t in links(old_body) if t.startswith("papers/")} | {me}) - links(body))
        if lost:
            body += "\n\n## 其他來源\n\n" + "\n".join(f"- [[{t}]]" for t in lost)
        meta = {k: page.get(k) or old_meta.get(k) or c.get(k) or c["slug"] for k in ("title", "title_en", "summary")}
        writes.append((WIKI / "concepts" / f"{c['slug']}.md", {**meta, "updated": TODAY.isoformat()}, body))
    return writes


def connect(paper, draft, candidates, earlier, notes):
    """重讀候選論文的完整導讀，寫出關聯與研究發想。回傳 (related, ideas)。"""
    if not candidates:
        return [], []
    olds = "\n\n".join(f"### {k}\n{earlier[k]['title']}\n{notes[k][1]}" for k in candidates)
    r = ask(f"""收錄第三步：把今天的論文與先前的論文串接起來。今天這篇的代號是 {paper['key']}。

<今天的導讀>
{draft}
</今天的導讀>

<先前論文的導讀>
{olds}
</先前論文的導讀>

輸出 JSON：
{{
 "links": [{{"paper": "先前論文的代號", "relation": "{'／'.join(RELATIONS)} 擇一", "point": "120 到 220 字：具體說明哪個發現、方法或主張彼此相關，以及兩篇合讀能看出什麼單讀看不出的事"}}],
 "ideas": [{{"title": "發想名稱", "question": "可研究的問題", "approach": "可行做法，含比較條件與測量方式", "risk": "最需要先釐清的假設或困難", "papers": ["依據的論文代號，至少兩篇"]}}]
}}
沒有實質關聯的論文不要列。發想最多 2 個，沒有值得做的就給空陣列。""")
    allowed = {*candidates, paper["key"]}
    related = [{"paper": x["paper"], "relation": x["relation"], "point": squash(x["point"])}
               for x in r.get("links") or []
               if isinstance(x, dict) and x.get("paper") in candidates and x.get("relation") in RELATIONS and x.get("point")]
    ideas = []
    for i in r.get("ideas") or []:
        if isinstance(i, dict) and all(isinstance(i.get(k), str) and i[k].strip() for k in ("title", "question", "approach", "risk")):
            refs = [k for k in dict.fromkeys(i.get("papers") or []) if k in allowed]
            if len(refs) >= 2:
                ideas.append({**{k: squash(i[k]) for k in ("title", "question", "approach", "risk")}, "papers": refs})
    return related, ideas[:2]


def write_english(paper):
    """把導讀的每一段完整翻成好讀的英文。與導讀分開存，失敗不影響導讀。"""
    _, body = read_page(WIKI / "papers" / f"{paper['key']}.md")
    parts = {}
    for chunk in re.split(r"^## ", body, flags=re.M)[1:]:
        head, _, text = chunk.partition("\n")
        if head.strip() != "關鍵術語":  # 術語由網站的 Key words 顯示
            parts[head.strip()] = [x.strip() for x in text.split("\n") if x.strip()]
    prompt = f"""把這篇論文的中文導讀完整翻譯成英文。遵守「英文版」一節的規則。

<論文標題>
{paper['title']}
</論文標題>

<中文導讀>
{json.dumps(parts, ensure_ascii=False)}
</中文導讀>

輸出 JSON。sections 的鍵維持中文標題，每個陣列的項目數與中文相同，一項對一項：
{{
 "words": [{{"en": "單字或詞組", "zh": "在這篇裡的意思"}}],
 "sections": {{"摘要": ["第一段的完整英文翻譯"]}}
}}"""
    text = lambda x: isinstance(x, str) and x.strip()
    for _ in range(2):  # 有漏翻的段落就再要一次
        r = ask(prompt)
        words = [{"en": squash(w["en"]), "zh": squash(w["zh"])} for w in r.get("words") or []
                 if isinstance(w, dict) and text(w.get("en")) and text(w.get("zh"))]
        sections, missing = {}, []
        for head, zh in parts.items():
            lines = [squash(x).replace(";", ",") for x in (r.get("sections") or {}).get(head) or [] if text(x)]
            if len(lines) < len(zh):
                missing.append(head)
            sections[head] = "\n".join(lines)
        if not missing and len(words) >= 4:
            break
    else:
        raise RuntimeError(f"英文版不完整：{'、'.join(missing) or '單字太少'}")
    ENGLISH.mkdir(parents=True, exist_ok=True)
    (ENGLISH / f"{paper['key']}.json").write_text(
        json.dumps({"words": words[:10], "sections": sections}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------- wiki 維護 ----------

def log(action, title):
    f = WIKI / "log.md"
    old = f.read_text(encoding="utf-8") if f.exists() else "# 紀錄\n"
    f.write_text(f"{old.rstrip()}\n\n## [{TODAY}] {action} | {title}\n", encoding="utf-8")


def reindex():
    notes = pages("papers")
    lines = ["# 目錄", "", "由程式產生，請勿手改。", "", "## 概念", ""]
    for slug, (m, _) in pages("concepts").items():
        lines.append(f"- [[concepts/{slug}|{m.get('title', slug)}]]：{m.get('summary', '')}")
    lines += ["", "## 論文", ""]
    for p in reversed(raw_papers()):
        m = notes.get(p["key"], ({}, ""))[0]
        lines.append(f"- {p['date']} [[papers/{p['key']}|{p['title']}]]：{m.get('contribution', '（還沒有導讀）')}")
    letters = news.issues()
    if letters:
        lines += ["", "## 電子報", ""] + [f"- {n['date']} {n['title']}（`wiki/news/{n['date']}.json`）" for n in reversed(letters)]
    (WIKI / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def lint():
    papers, concepts = pages("papers"), pages("concepts")
    exists = {f"papers/{k}" for k in papers} | {f"concepts/{k}" for k in concepts}
    exists |= {f"papers/{p['key']}" for p in raw_papers()}
    broken, linked = [], set()
    for kind, group in (("papers", papers), ("concepts", concepts)):
        for slug, (meta, body) in group.items():
            out = links(body) | {f"concepts/{c}" for c in meta.get("concepts", [])}
            linked |= out - {f"{kind}/{slug}"}
            broken += [f"- {kind}/{slug} 連到不存在的 {t}" for t in sorted(out - exists)]
    orphans = [f"- [[concepts/{c}]]" for c in concepts if f"concepts/{c}" not in linked]
    pending = [f"- {p['title']}" for p in raw_papers() if p["key"] not in papers]
    out = [f"# 健檢（{TODAY}）"]
    for title, items in (("失效連結", broken), ("沒有人連到的概念", orphans), ("還沒有導讀的論文", pending)):
        out += [f"## {title}", "\n".join(items) or "沒有。"]
    if os.environ.get("LLM_API_KEY") and concepts:
        dump = "\n\n".join(f"### concepts/{s}（{m.get('title')}）\n{b}" for s, (m, b) in concepts.items())
        try:
            r = ask(f"""健檢這個 wiki 的概念頁，只指出問題，不改頁面。

<概念頁>
{dump}
</概念頁>

輸出 JSON，每個值都是字串陣列，沒有就給空陣列：
{{"contradictions": ["互相矛盾或說太滿的地方"], "merge": ["應該合併或拆開的概念"], "next": ["接下來值得找的論文方向或問題，最多 5 個"]}}""")
            for title, k in (("矛盾或說太滿", "contradictions"), ("建議合併或拆開", "merge"), ("接下來可以讀什麼", "next")):
                out += [f"## {title}", "\n".join(f"- {squash(str(i))}" for i in r.get(k) or []) or "沒有。"]
        except (RuntimeError, KeyError, ValueError) as e:
            print(f"::warning::LLM 健檢失敗：{e}")
    (WIKI / "lint.md").write_text("\n\n".join(out) + "\n", encoding="utf-8")
    log("健檢", f"失效連結 {len(broken)}、孤立概念 {len(orphans)}")


# ---------- 指令 ----------

def output(key, value):
    """把結果交給 GitHub Actions 的下一步。"""
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"{key}={str(value).lower()}\n")


def newsletter():
    if not os.environ.get("LLM_API_KEY"):
        print("::warning::沒有設定 LLM_API_KEY，略過電子報")
        return
    try:
        issue = news.publish(CFG, TODAY, http, parse_arxiv, ask, read_source)
    except (RuntimeError, KeyError, ValueError, TypeError, AttributeError, ET.ParseError) as e:
        print(f"::warning::電子報出刊失敗，明天會再試：{e}")
        return
    if issue:
        output("issued", True)
        log("電子報", issue["title"])
        reindex()


def run():
    if os.environ.get("GITHUB_ENV"):
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as f:
            f.write(f"PAPER_DATE={TODAY}\n")
    picked = pick()
    output("picked", picked)
    if os.environ.get("LLM_API_KEY"):
        done = pages("papers")
        # 最新的優先，順便補之前失敗或沒設金鑰時漏掉的，一次最多 3 篇
        for p in [p for p in reversed(raw_papers()) if p["key"] not in done][:3]:
            try:
                ingest(p)
            except (RuntimeError, KeyError, ValueError, TypeError, AttributeError) as e:
                print(f"::warning::「{p['title']}」導讀失敗，明天會再試：{e}")
        done = pages("papers")
        for p in [p for p in reversed(raw_papers()) if p["key"] in done and not (ENGLISH / f"{p['key']}.json").exists()][:2]:
            try:
                write_english(p)
            except (RuntimeError, KeyError, ValueError, TypeError, AttributeError) as e:
                print(f"::warning::「{p['title']}」英文版失敗，明天會再試：{e}")
    else:
        print("::warning::沒有設定 LLM_API_KEY，今天只有論文資料和英文摘要")
    if picked and TODAY.weekday() == 6:
        lint()
    reindex()


def push(msg):
    """送到 ntfy。排程執行時交給 ntfy 在指定時間送達，手動執行或已經過了時間就立刻送。"""
    now = dt.datetime.now(ZONE)
    at = dt.datetime.combine(TODAY, dt.time.fromisoformat(CFG["push_at"]), ZONE)
    if SCHEDULED and at - now > dt.timedelta(minutes=1):
        msg["delay"] = str(int(at.timestamp()))
    http("https://ntfy.sh/", msg)
    print(f"已交給 ntfy，{at:%m/%d %H:%M} 送達" if "delay" in msg else "已推播")


def notify():
    topic = os.environ.get("NTFY_TOPIC")
    today = [p for p in raw_papers() if p["date"] == TODAY.isoformat()]
    if not topic or not today:
        print("沒有設定 NTFY_TOPIC 或今天沒有論文，略過推播")
        return
    p = today[-1]
    f = WIKI / "papers" / f"{p['key']}.md"
    note = read_page(f)[0] if f.exists() else {}
    msg = {"topic": topic, "title": note.get("title_zh") or p["title"], "message": note.get("contribution") or p["title"]}
    if note.get("related"):
        msg["message"] += f"\n與 {len(note['related'])} 篇先前論文相關"
    if os.environ.get("SITE_URL"):
        msg["click"] = f"{os.environ['SITE_URL'].rstrip('/')}/#/{p['date']}"
    push(msg)


def notify_news():
    topic = os.environ.get("NTFY_TOPIC")
    today = [n for n in news.issues() if n["date"] == TODAY.isoformat()]
    if not topic or not today:
        print("沒有設定 NTFY_TOPIC 或今天沒有出刊，略過推播")
        return
    n = today[-1]
    msg = {"topic": topic, "title": f"HCI 電子報：{n['title']}", "message": f"{n['items'][0]['title']}\n本期 {len(n['items'])} 則"}
    if os.environ.get("SITE_URL"):
        msg["click"] = f"{os.environ['SITE_URL'].rstrip('/')}/#/news/{n['date']}"
    push(msg)


if __name__ == "__main__":
    commands = {"run": run, "news": newsletter, "notify": notify, "notify-news": notify_news, "reindex": reindex, "lint": lint}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[sys.argv[1]]()
