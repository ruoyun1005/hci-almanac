const main = document.querySelector("#main");
const TONES = ["sun", "", "", "", "", "", "sat"];
let data, papers, concepts, shown, monthShown;

/* ---------- 小工具 ---------- */

// 論文與 LLM 的文字都不可信，插進 HTML 前一律先跳脫
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const safeUrl = (u) => (/^https:\/\//.test(u || "") ? esc(u) : "#/");
const parse = (iso) => new Date(`${iso}T00:00:00`);
const tone = (iso) => TONES[parse(iso).getDay()];
const today = () => new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Taipei" });
const titleOf = (p) => p.note?.title_zh || p.title;

// 中文標題在詞與詞之間才換行
function phrase(s) {
  if (!Intl.Segmenter) return esc(s);
  return [...new Intl.Segmenter("zh-Hant", { granularity: "word" }).segment(s)]
    .map((w, i) => (i && !/^[\s\p{P}]/u.test(w.segment) ? "<wbr>" : "") + esc(w.segment)).join("");
}

function lunar(d) {
  try {
    const parts = new Intl.DateTimeFormat("zh-TW-u-ca-chinese-nu-latn", { month: "long", day: "numeric" }).formatToParts(d);
    const month = parts.find((p) => p.type === "month").value;
    const n = parseInt(parts.find((p) => p.type === "day").value, 10);
    const digit = "十一二三四五六七八九"[n % 10];
    const day = n === 10 ? "初十" : n === 20 ? "二十" : n === 30 ? "三十" : ["初", "十", "廿"][Math.floor(n / 10)] + digit;
    return Number.isNaN(n) ? "" : `農曆${month}${day}`;
  } catch { return ""; }
}

function linkTo(target, label) {
  const [kind, slug] = target.split("/");
  if (kind === "papers") {
    const p = papers.find((x) => x.key === slug);
    if (p) return `<a href="#/${p.date}">${esc(label || titleOf(p))}</a>`;
  } else {
    const c = concepts.find((x) => x.slug === slug);
    if (c) return `<a href="#/concepts/${slug}">${esc(label || c.title)}</a>`;
  }
  return esc(label || slug);
}

const inline = (s) => esc(s)
  .replace(/\[\[([a-z]+\/[\w.-]+)(?:\|([^\]]+))?\]\]/g, (_, t, l) => linkTo(t, l && l.replace(/&#(\d+);/g, (_, n) => String.fromCharCode(n))))
  .replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g, '<a href="$2" rel="noopener">$1</a>')
  .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
  .replace(/`([^`]+)`/g, "<code>$1</code>");

// wiki 用到的 markdown 只有標題、清單和段落
function markdown(src) {
  let html = "", list = false;
  for (const raw of (src || "").split("\n")) {
    const line = raw.trim();
    const item = line.match(/^(?:[-*]|\d+\.)\s+(.*)/);
    if (!item && list) { html += "</ul>"; list = false; }
    if (!line) continue;
    const head = line.match(/^(#{1,4})\s+(.*)/);
    if (item) {
      if (!list) { html += "<ul>"; list = true; }
      html += `<li>${inline(item[1])}</li>`;
    } else if (head) {
      const level = Math.min(head[1].length, 3);
      html += `<h${level}>${inline(head[2])}</h${level}>`;
    } else html += `<p>${inline(line)}</p>`;
  }
  return html + (list ? "</ul>" : "");
}

/* ---------- 今日論文 ---------- */

const paperOf = (key) => papers.find((p) => p.key === key);
const meta = (p) => esc([p.venue, p.year].filter(Boolean).join(" "));
const fact = (k, v) => (v ? `<dt>${k}</dt><dd>${v}</dd>` : "");
const ul = (items) => (items.length ? `<ul>${items.map((x) => `<li>${x}</li>`).join("")}</ul>` : "");
const related = (p) => (p.note?.related || []).filter((r) => paperOf(r.paper));
const laterThan = (p) => papers.filter((x) => related(x).some((r) => r.paper === p.key));

// 每 400 字約一分鐘
const minutes = (p) => Math.max(1, Math.round((p.body || p.abstract || "").replace(/\[\[.*?\]\]|\s/g, "").length / 400));

function guide(p) {
  if (p.note) return markdown(p.body);
  if (p.abstract) return `<h2>英文摘要</h2><p lang="en">${esc(p.abstract)}</p><h2>導讀尚未產生</h2><p>設定 LLM_API_KEY 後，下次更新時會自動補上。</p>`;
  return "<h2>導讀尚未產生</h2><p>請先閱讀原文。</p>";
}

const TERMS = "關鍵術語"; // 這一節不放在導讀裡，改在 Key words 顯示
const ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 8 6 6M4 14l6-6 2-3M2 5h12M7 2h1M22 22l-5-10-5 10M14 18h6"/></svg>';

// 英文段落裡的論文連結顯示英文標題
const englishText = (src) => markdown(src.replace(/\[\[papers\/([\w.-]+)\]\]/g, (m, key) => (paperOf(key) ? `[[papers/${key}|${paperOf(key).title}]]` : m)));

// 把導讀切成一節一節，每節各有中文與英文兩份，用標題旁的圖示切換
function split(p) {
  const [, ...parts] = guide(p).split("<h2>");
  const all = parts.map((x) => { const [title, html] = x.split("</h2>"); return { title, html }; });
  return { sections: all.filter((s) => s.title !== TERMS), terms: all.find((s) => s.title === TERMS)?.html || "" };
}

const section = ({ title, html }, k, english) => {
  const text = english?.sections[title];
  return `<section><h2 id="s${k + 1}" tabindex="-1">${title}${text ? `<button class="swap" aria-pressed="false" aria-label="${title}：英文" title="切換中英文">${ICON}</button>` : ""}</h2>
    <div data-zh>${html}</div>${text ? `<div data-en lang="en" hidden>${englishText(text)}</div>` : ""}</section>`;
};

const keyWords = (words, terms) => `<div class="keys" hidden><h2 id="keys" tabindex="-1">Key words</h2>
  ${words.length ? `<dl class="words">${words.map((w) => `<div><dt lang="en">${esc(w.en)}</dt><dd>${esc(w.zh)}</dd></div>`).join("")}</dl>` : ""}
  ${terms ? `<h2>專有名詞</h2>${terms}` : ""}
  <button class="return" data-keys>回到導讀</button></div>`;

function dayView(p) {
  const d = parse(p.date), n = p.note, i = papers.indexOf(p);
  const rel = related(p);
  const { sections, terms } = split(p);
  const words = p.english?.words || [];
  const hasKeys = words.length || terms;
  return `<article class="sheet">
    <div class="top">
      <div class="date">
        <div class="date-row"><span>${d.getMonth() + 1} 月</span><span>星期${"日一二三四五六"[d.getDay()]}</span></div>
        <div class="num">${d.getDate()}</div>
        <div class="date-row"><span>${d.getFullYear()}</span><span>${lunar(d)}</span></div>
      </div>
      <div class="lead">
        <p class="kind">${meta(p)} ${p.kind === "new" ? "新近論文" : "經典論文"}</p>
        <h1>${phrase(titleOf(p))}</h1>
        ${n?.title_zh ? `<p class="orig" lang="en">${esc(p.title)}</p>` : ""}
        ${n ? `<dl class="brief">
          <dt>研究問題</dt><dd>${esc(n.question)}</dd>
          <dt>主要貢獻</dt><dd>${esc(n.contribution)}</dd>
          ${rel.length ? `<dt>串接論文</dt><dd>${ul(rel.map((r) => `${esc(r.relation)}：${linkTo(`papers/${r.paper}`)}`))}</dd>` : ""}
        </dl>` : ""}
      </div>
    </div>
    <div class="turn">
      <button data-go="${i - 1}" ${i > 0 ? "" : "disabled"}>前一篇</button>
      <button data-go="${i + 1}" ${i < papers.length - 1 ? "" : "disabled"}>後一篇</button>
    </div>
    <div class="read">
      <div class="side">
        <nav class="toc" aria-label="本篇目錄">${hasKeys ? '<button class="to-keys" data-keys>Key words</button>' : ""}<h2>本篇目錄</h2>${ul(sections.map((s, k) => `<button data-jump="s${k + 1}">${s.title}</button>`))}<p>約 ${minutes(p)} 分鐘</p></nav>
        <dl class="facts">
          ${fact("原文", ul([`<a href="${safeUrl(p.url)}" rel="noopener">論文頁面</a>`, ...(p.pdf ? [`<a href="${safeUrl(p.pdf)}" rel="noopener">PDF</a>`] : [])]))}
          ${fact("作者", esc(p.authors.join("、")))}
          ${fact("相關概念", ul((n?.concepts || []).map((c) => linkTo(`concepts/${c}`))))}
          ${fact("後續串接至本篇", ul(laterThan(p).map((x) => linkTo(`papers/${x.key}`))))}
          ${fact("導讀依據", n ? `由 AI 依論文${esc(n.basis || "摘要")}撰寫，引用前請核對原文。` : "")}
        </dl>
      </div>
      <div class="prose"><div class="guide">${sections.map((s, k) => section(s, k, p.english)).join("")}</div>${hasKeys ? keyWords(words, terms) : ""}</div>
    </div>
  </article>`;
}

/* ---------- 電子報 ---------- */

const ANGLES = { use: "可以怎麼用", research: "研究意義", related: "相關論文", caution: "留意" };
const slash = (iso) => iso.replaceAll("-", "/");
const themeOf = (id) => data.themes.find((t) => t.id === id)?.label || "";

const itemUrl = (x) => (x.article ? `href="#/news/${x.date}/${x.no}"` : `href="${safeUrl(x.url)}" target="_blank" rel="noopener"`);

function newsItem(x, { lead = false, date = "" } = {}) {
  const from = [themeOf(x.theme), x.source, x.stars ? `${x.stars.toLocaleString()} 顆星` : "", date && slash(date)].filter(Boolean);
  // 總覽只負責讓人決定要不要點，有全文的項目留一個理由就好
  const notes = (x.article && !lead ? (x.notes || []).slice(0, 1) : x.notes || []).map((n) => {
    const link = n.paper && paperOf(n.paper) ? ` ${linkTo(`papers/${n.paper}`)}` : "";
    return `<div><dt>${ANGLES[n.angle] || ""}</dt><dd>${esc(n.text)}${link}</dd></div>`;
  }).join("");
  return `<article class="item ${lead ? "lead-item" : ""}"><p class="src">${from.map(esc).join("，")}</p>
    <h3><a ${itemUrl(x)}>${esc(x.title)}</a></h3>
    <p>${esc(x.what)}</p>${notes ? `<dl>${notes}</dl>` : ""}
    ${x.article ? `<a class="more" ${itemUrl(x)} aria-label="讀全文：${esc(x.title)}">讀全文</a>` : ""}</article>`;
}

const repoRank = (list) => `<ul class="rank">${list.map((x) => `<li><div><a ${itemUrl(x)}>${esc(x.title)}</a><p>${esc(x.what)}</p>
  ${(x.notes || []).map((n) => `<p class="src"><b>${ANGLES[n.angle] || ""}</b> ${esc(n.text)}</p>`).join("")}</div>
  <span>${x.stars ? `${x.stars.toLocaleString()} 顆星` : ""}${x.lang ? `<br>${esc(x.lang)}` : ""}</span></li>`).join("")}</ul>`;

const FACTS = { venue: "發表", people: "參與者", method: "做法", cost: "費用與授權", needs: "需要什麼", stage: "成熟度", tested: "實測" };

// 一則一頁的完整介紹。論文讀到研究問題為止，工具讀到動手試試為止
function newsArticle(issue, x) {
  const a = x.article, paper = x.kind === "research";
  const paras = (s) => s.split("\n").map((t) => `<p>${esc(t)}</p>`).join("");
  const items = (list, tag) => `<${tag}>${list.map((s) => `<li>${esc(s)}</li>`).join("")}</${tag}>`;
  const from = [themeOf(x.theme), x.source, x.stars ? `${x.stars.toLocaleString()} 顆星` : "", slash(issue.date)].filter(Boolean);
  const near = (x.notes || []).filter((n) => n.paper && paperOf(n.paper));
  const [prev, next] = [issue.items.slice(0, x.no - 1).reverse(), issue.items.slice(x.no)].map((list) => list.find((y) => y.article));
  const step = (y, label) => (y ? `<a href="#/news/${issue.date}/${y.no}"><small>${label}</small>${esc(y.title)}</a>` : "<span></span>");
  return `<article class="full">
    <a class="up" href="#/news/${issue.date}">回到第 ${data.news.indexOf(issue) + 1} 期</a>
    <h1>${phrase(x.title)}</h1><p class="src">${from.map(esc).join("，")}</p>
    <p class="point">${esc(a.point)}</p>
    <dl class="quick">${Object.entries(a.facts).map(([k, v]) => `<div><dt>${FACTS[k] || ""}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>
    <a class="open" href="${safeUrl(x.url)}" target="_blank" rel="noopener">${paper ? "開啟論文" : x.source === "GitHub" ? "開啟 GitHub 專案" : x.url.startsWith("https://news.ycombinator.com/") ? "開啟討論串" : "開啟官網"}</a>
    <h2>${paper ? "想解決什麼" : "它是什麼"}</h2>${paras(a.what)}
    ${paper ? `<h2>發現了什麼</h2>${paras(a.found)}
    <h2>可以信到什麼程度</h2>${paras(a.limit)}
    <h2>對互動設計的啟發</h2>${paras(a.view)}
    <h2>可以接著問的問題</h2>${items(a.questions, "ul")}`
    : `<div class="sides"><section><h2>適合用在</h2>${paras(a.fit)}</section><section><h2>先不要用在</h2>${paras(a.unfit)}</section></div>
    <h2>動手試試</h2>${items(a.steps, "ol")}
    <h2>對互動設計的啟發</h2>${paras(a.view)}`}
    ${near.length ? `<h2>相關論文</h2>${near.map((n) => `<p>${linkTo(`papers/${n.paper}`)}：${esc(n.text)}</p>`).join("")}` : ""}
    <p class="fine">由 AI 依據 ${esc(a.basis)} 整理，未經實測。安裝或引用前請核對原始來源。</p>
    <nav class="steps" aria-label="同一期的其他內容">${step(prev, "上一則")}${step(next, "下一則")}</nav>
  </article>`;
}

function newsView(key, no) {
  data.news.forEach((n) => n.items.forEach((x, i) => Object.assign(x, { date: n.date, no: i + 1 })));
  const all = [...data.news].reverse();
  if (!all.length) return '<section class="sheet page"><h1>電子報</h1><p class="empty">第一期會在下週一出刊。</p></section>';
  const every = all.flatMap((n) => n.items);
  const theme = data.themes.find((t) => t.id === key);
  const issue = all.find((n) => n.date === key) || all[0];
  const mode = theme ? "theme" : key === "repos" || key === "all" ? key : "issue";
  const open = mode === "issue" && issue.items.find((x) => x.article && x.no === +no);
  const here = (on) => (on ? 'aria-current="page"' : "");
  const link = (href, label, count, on) => `<li><a href="#/news${href}" ${here(on)}><b>${label}</b>${count ? `<small>${count}</small>` : ""}</a></li>`;
  const repos = every.filter((x) => x.kind === "repo").sort((a, b) => b.date.localeCompare(a.date) || (b.stars || 0) - (a.stars || 0));

  let body;
  if (mode === "theme") {
    body = `<h1>${esc(theme.label)}</h1>${every.filter((x) => x.theme === key).map((x) => newsItem(x, { date: x.date })).join("") || '<p class="empty">這個主題還沒有內容。</p>'}`;
  } else if (mode === "repos") {
    body = `<h1>開源專案</h1><p class="intro">收錄當時的星數，新的在前。</p>${repoRank(repos)}`;
  } else if (mode === "all") {
    body = `<h1>歷期電子報</h1><ul class="list">${all.map((n) => `<li><a href="#/news/${n.date}">${esc(n.title)}</a><p>第 ${data.news.indexOf(n) + 1} 期，${slash(n.date)}，${n.items.length} 則</p></li>`).join("")}</ul>`;
  } else if (open) {
    body = newsArticle(issue, open);
  } else {
    const [lead, ...rest] = issue.items;
    const hot = rest.filter((x) => x.kind === "repo");
    body = `<div class="issue-head"><h1>${phrase(issue.title)}</h1><p>第 ${data.news.indexOf(issue) + 1} 期<br>${slash(issue.date)}</p></div>
      ${newsItem(lead, { lead: true })}
      <div class="pair">${rest.filter((x) => x.kind !== "repo").map((x) => newsItem(x)).join("")}</div>
      ${hot.length ? `<h2>熱門開源專案</h2>${repoRank(hot)}` : ""}
      <p class="fine">由 AI 依公開資料整理，工具未經實測，安裝前請確認來源。</p>`;
  }
  return `<section class="sheet split news">
    <nav class="terms" aria-label="電子報分類"><div>
      <h2>電子報</h2><ul>${link("", "最新一期", "", mode === "issue" && issue === all[0] && !open)}${link("/all", "歷期", `${all.length} 期`, mode === "all" || (mode === "issue" && issue !== all[0] && !open))}</ul>
      ${mode === "issue" ? `<div class="inside"><h2>${issue === all[0] ? "本期內容" : `第 ${data.news.indexOf(issue) + 1} 期內容`}</h2><ul>${issue.items.filter((x) => x.article).map((x) => link(`/${x.date}/${x.no}`, esc(x.title), "", x === open)).join("")}</ul></div>` : ""}
      <h2>依主題看</h2><ul>${data.themes.map((t) => link(`/${t.id}`, esc(t.label), `${every.filter((x) => x.theme === t.id).length} 則`, theme === t)).join("")}</ul>
      <h2>排行</h2><ul>${link("/repos", "開源專案", `${repos.length} 個`, mode === "repos")}</ul>
    </div></nav>
    <div class="news-main">${body}</div>
  </section>`;
}

/* ---------- 串接 ---------- */

const ROW = 112;

function linksView() {
  const rows = [...papers].reverse();
  const at = (key) => rows.findIndex((p) => p.key === key);
  const edges = rows.flatMap((p) => related(p).map((r) => ({ from: p.key, to: r.paper, relation: r.relation })));
  const W = matchMedia("(max-width: 52rem)").matches ? 52 : 140, X = W - 8; // 手機上弧線收窄
  const y = (i) => i * ROW + ROW / 2;
  const span = Math.max(1, ...edges.map((e) => at(e.to) - at(e.from)));
  const arcs = edges.map((e) => {
    const y1 = y(at(e.from)), y2 = y(at(e.to));
    const w = X * 0.25 + X * 0.68 * Math.sqrt((at(e.to) - at(e.from)) / span);
    return `<path data-a="${esc(e.from)}" data-b="${esc(e.to)}" d="M${X} ${y1} C${X - w * 1.33} ${y1} ${X - w * 1.33} ${y2} ${X} ${y2}"/>`;
  }).join("");
  const ideas = rows.flatMap((p) => (p.note?.ideas || []).map((x) => ({ ...x, on: p })));
  return `<section class="sheet page">
    <h1>論文串接</h1>
    <p class="intro">弧線連接內容有實質關聯的論文。新論文收錄時，會先對照所有先前論文的重點，再細讀最相關的幾篇。</p>
    <div class="arcs" style="--row:${ROW}px">
      <svg width="${W}" height="${rows.length * ROW}" aria-hidden="true">${arcs}${rows.map((p, i) => `<circle data-k="${esc(p.key)}" cx="${X}" cy="${y(i)}" r="6"/>`).join("")}</svg>
      <ol>${rows.map((p) => `<li data-k="${esc(p.key)}"><a href="#/${p.date}">${esc(titleOf(p))}</a>
        <p>${meta(p)}，${p.date.slice(5).replace("-", "/")} 收錄</p>
        ${related(p).length ? `<p class="rel">${related(p).map((r) => `${esc(r.relation)}《${esc(titleOf(paperOf(r.paper)))}》`).join("、")}</p>` : ""}</li>`).join("")}</ol>
    </div>
    <h2>研究發想</h2>
    ${ideas.length ? `<ul class="list ideas">${ideas.map((x) => `<li><h3>${esc(x.title)}</h3><p>${esc(x.question)}</p>
      <p class="from">依據：${x.papers.map((k) => linkTo(`papers/${k}`)).join("、")}。<a href="#/${x.on.date}/ideas">檢視做法</a></p></li>`).join("")}</ul>`
      : '<p class="empty">累積至少兩篇有關聯的論文後，發想會列於此處。</p>'}
  </section>`;
}

/* ---------- 概念 ---------- */

const sources = (slug) => (data.backlinks[`concepts/${slug}`] || []).filter((t) => t.startsWith("papers/"));

// 左側清單，右側內容。手機上分成兩頁：先看清單，點選後看內容
function conceptsView(slug) {
  const list = [...concepts].sort((a, b) => sources(b.slug).length - sources(a.slug).length);
  const c = concepts.find((k) => k.slug === slug) || list[0];
  if (!c) return '<section class="sheet page"><h1>概念</h1><p class="empty">收錄第一篇論文後，概念會列於此處。</p></section>';
  // 內文沒有寫到、但提及此概念的其他概念
  const near = [...new Set(data.backlinks[`concepts/${c.slug}`] || [])]
    .filter((t) => t.startsWith("concepts/") && t !== `concepts/${c.slug}` && !c.body.includes(`[[${t}`));
  return `<section class="sheet split ${slug ? "picked" : ""}">
    <nav class="terms" aria-label="所有概念"><div><h2>概念</h2><ul>${list.map((x) => `<li><a href="#/concepts/${esc(x.slug)}" ${x === c ? 'aria-current="page"' : ""}><b>${esc(x.title)}</b><small>${sources(x.slug).length} 篇論文</small></a></li>`).join("")}</ul></div></nav>
    <article class="prose">
      <a class="back" href="#/concepts">所有概念</a>
      <h1>${esc(c.title)}</h1><p class="orig" lang="en">${esc(c.title_en)}</p>
      ${markdown(c.body)}
      ${near.length ? `<h2>提及此概念的概念</h2>${ul(near.map((t) => linkTo(t)))}` : ""}
      ${c.updated ? `<p class="updated">最近更新 ${esc(c.updated.replaceAll("-", "/"))}</p>` : ""}
    </article>
  </section>
  <section class="sheet page upkeep">
    <details><summary>知識庫檢查結果</summary><div class="prose">${data.lint ? markdown(data.lint) : "<p>每週日檢查一次，結果列於此處。</p>"}</div></details>
    <details><summary>更新紀錄</summary><div class="prose">${markdown(data.log)}</div></details>
  </section>`;
}

/* ---------- 典藏 ---------- */

function calendar() {
  const [y, m] = monthShown;
  const first = new Date(y, m, 1).getDay();
  const days = new Date(y, m + 1, 0).getDate();
  const num = (yy, mm) => yy * 12 + mm;
  const [lo, hi] = [papers[0], papers.at(-1)].map((p) => parse(p.date)).map((d) => num(d.getFullYear(), d.getMonth()));
  const cells = Array(first).fill("<span></span>");
  for (let d = 1; d <= days; d++) {
    const iso = `${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    const p = papers.find((x) => x.date === iso);
    cells.push(p ? `<a class="${tone(iso)}" href="#/${iso}" aria-label="${m + 1} 月 ${d} 日：${esc(titleOf(p))}">${d}</a>` : `<span>${d}</span>`);
  }
  return `<div class="month-head"><button data-month="-1" ${num(y, m) > lo ? "" : "disabled"}>上個月</button><h2>${y} 年 ${m + 1} 月</h2><button data-month="1" ${num(y, m) < hi ? "" : "disabled"}>下個月</button></div>
    <div class="month">${[..."日一二三四五六"].map((w, i) => `<b class="${TONES[i]}">${w}</b>`).join("")}${cells.join("")}</div>`;
}

function archiveList(q) {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const hits = papers.filter((p) => {
    const s = [p.title, titleOf(p), p.authors.join(" "), p.venue, p.year, p.note?.contribution, p.body].join(" ").toLowerCase();
    return words.every((w) => s.includes(w));
  }).reverse();
  return hits.map((p) => `<li><a href="#/${p.date}">${esc(titleOf(p))}</a><p>${meta(p)}，${p.date.replaceAll("-", "/")} 收錄</p>${p.note ? `<p>${esc(p.note.contribution)}</p>` : ""}</li>`).join("")
    || '<li class="empty">查無符合的論文，請更換關鍵字。</li>';
}

const archiveView = () => `<section class="sheet page">
    <h1>典藏</h1>
    <input class="search" type="search" placeholder="以標題、作者、會議或內文搜尋" aria-label="搜尋典藏論文">
    <div class="cols"><ul class="list results">${archiveList("")}</ul><div class="cal">${calendar()}</div></div>
  </section>`;

/* ---------- 路由 ---------- */

function render() {
  const [a, b, c3] = location.hash.replace(/^#\/?/, "").split("/");
  // 隔天的論文前一晚就準備好了，首頁等到當天才換
  const latest = papers.filter((p) => p.date <= today()).at(-1) || papers.at(-1);
  let view, nav = "day", colour = today(), next = null, name;
  if (a === "links") {
    nav = "links"; name = "論文串接"; view = linksView();
  } else if (a === "news") {
    nav = "news";
    const issue = data.news.find((n) => n.date === b), item = issue?.items[c3 - 1];
    name = (item?.article ? item.title : issue?.title) || "電子報"; view = newsView(b, c3);
  } else if (a === "archive") {
    nav = "archive"; name = "典藏"; view = archiveView();
  } else if (a === "concepts") {
    nav = "concepts";
    const c = concepts.find((k) => k.slug === b);
    name = c ? c.title : "概念";
    view = conceptsView(c?.slug);
  } else {
    next = papers.find((p) => p.date === a) || latest;
    colour = next.date; name = titleOf(next); view = dayView(next);
  }

  const old = main.querySelector(".sheet");
  const tearing = shown && next && next.date > shown.date && old;
  main.innerHTML = `<div class="stack">${view}</div>`;
  if (tearing) { // 撕掉舊的一頁，露出下一頁
    const wrap = document.createElement("div");
    wrap.className = "flying";
    wrap.dataset.tone = tone(shown.date) || "week";
    wrap.setAttribute("aria-hidden", "true");
    wrap.inert = true;
    old.querySelector(".read")?.remove();
    wrap.append(old);
    wrap.addEventListener("animationend", () => wrap.remove());
    main.firstChild.append(wrap);
  }
  const first = shown === undefined;
  shown = next;
  document.body.dataset.tone = tone(colour);
  paintBar();
  document.title = `${name}｜每日一篇 HCI`;
  document.querySelectorAll("header nav a").forEach((el) => {
    const on = el.dataset.nav === nav && (nav !== "day" || next === latest);
    on ? el.setAttribute("aria-current", "page") : el.removeAttribute("aria-current");
  });
  scrollTo(0, 0);
  if (!first) (main.querySelector(".picked .terms [aria-current], .news .terms [aria-current]") || main).focus({ preventScroll: true });
  if (next && b === "ideas") jump([...main.querySelectorAll(".prose h2")].find((h) => h.textContent === "研究發想"));
}

function jump(el) {
  if (!el) return;
  el.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  el.focus({ preventScroll: true });
}

// 右欄在導讀與 Key words 之間切換，回來時停在剛才讀的位置
let readAt = 0;
function showKeys(on) {
  const keys = main.querySelector(".keys");
  if (!keys || keys.hidden === !on) return;
  if (on) readAt = scrollY;
  keys.hidden = !on;
  main.querySelector(".guide").hidden = on;
  main.querySelector(".to-keys").textContent = on ? "回到導讀" : "Key words";
  if (on) {
    const h = document.getElementById("keys");
    if (h.getBoundingClientRect().top < 0 || h.getBoundingClientRect().top > innerHeight * 0.6) h.scrollIntoView();
    h.focus({ preventScroll: true });
  } else scrollTo(0, readAt);
}

const go = (i) => { if (papers[i]) location.hash = `#/${papers[i].date}`; };

main.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (b?.dataset.go) go(+b.dataset.go);
  if (b?.dataset.month) {
    const d = new Date(monthShown[0], monthShown[1] + +b.dataset.month, 1);
    monthShown = [d.getFullYear(), d.getMonth()];
    main.querySelector(".cal").innerHTML = calendar();
  }
  if (b?.matches(".swap")) {
    const box = b.closest("section"), on = b.getAttribute("aria-pressed") !== "true";
    b.setAttribute("aria-pressed", on);
    box.querySelector("[data-zh]").hidden = on;
    box.querySelector("[data-en]").hidden = !on;
  }
  if (b && "keys" in b.dataset) showKeys(main.querySelector(".keys").hidden);
  if (b?.dataset.jump) { showKeys(false); jump(document.getElementById(b.dataset.jump)); }
});
// 串接圖：指到一篇論文時，標出與它相連的弧線與論文
const trace = (e) => {
  const box = main.querySelector(".arcs");
  if (!box) return;
  const key = e.target.closest?.(".arcs li")?.dataset.k;
  const near = new Set([key]);
  box.classList.toggle("tracing", !!key);
  box.querySelectorAll("path").forEach((p) => {
    const on = p.dataset.a === key || p.dataset.b === key;
    p.classList.toggle("on", on);
    if (on) near.add(p.dataset.a).add(p.dataset.b);
  });
  box.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("on", near.has(el.dataset.k)));
};
main.addEventListener("pointerover", trace);
main.addEventListener("focusin", trace);
main.addEventListener("input", (e) => {
  if (e.target.matches(".search")) main.querySelector(".results").innerHTML = archiveList(e.target.value);
});
addEventListener("keydown", (e) => {
  if (!shown || e.target.matches("input") || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === "ArrowLeft") go(papers.indexOf(shown) - 1);
  if (e.key === "ArrowRight") go(papers.indexOf(shown) + 1);
});

/* ---------- 深色模式 ---------- */

const themeButton = document.querySelector(".theme");
const system = matchMedia("(prefers-color-scheme: dark)");
const paintBar = () => { document.querySelector('meta[name="theme-color"]').content = getComputedStyle(document.body).getPropertyValue("--ground").trim(); };
function setTheme(name) {
  document.documentElement.dataset.theme = name;
  themeButton.setAttribute("aria-pressed", name === "dark");
  paintBar();
}
const saved = () => { try { return localStorage.getItem("theme"); } catch { return null; } };
themeButton.addEventListener("click", () => {
  const name = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  // 選的和系統一樣就不記，之後繼續跟著系統走
  try { (name === "dark") === system.matches ? localStorage.removeItem("theme") : localStorage.setItem("theme", name); } catch { /* 無法儲存時只影響這一次 */ }
  setTheme(name);
});
system.addEventListener("change", () => saved() || setTheme(system.matches ? "dark" : "light"));
setTheme(document.documentElement.dataset.theme);

fetch("data.json", { cache: "no-cache" })
  .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then((json) => {
    data = json; ({ papers, concepts } = data);
    if (!papers.length) { main.innerHTML = '<p class="loading">尚無論文。請至 GitHub 的 Actions 頁手動執行「每日論文」。</p>'; return; }
    const d = parse(papers.at(-1).date);
    monthShown = [d.getFullYear(), d.getMonth()];
    addEventListener("hashchange", render);
    render();
  })
  .catch(() => { main.innerHTML = '<p class="loading">論文資料讀取失敗，請重新整理頁面。</p>'; });
