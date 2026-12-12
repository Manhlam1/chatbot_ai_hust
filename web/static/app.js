/* HUST News RAG - giao diện web (JS thuần, không cần build) */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

const store = {  // localStorage có thể bị chặn (chế độ riêng tư) -> luôn bọc try/catch
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* bỏ qua */ } },
};

const state = {
  status: null,
  provider: store.get("provider", null),
  turns: store.get("turns", []),          // [{question, final}] để hiển thị lại và làm ngữ cảnh
  busy: false,
  articlesPage: 1,
};

const SUGGESTIONS = [
  "Lễ kỷ niệm 70 năm thành lập Đại học Bách khoa Hà Nội diễn ra khi nào?",
  "Những sinh viên nào nhận học bổng gần đây?",
  "Bách khoa Hà Nội đạt thứ hạng nào trong các bảng xếp hạng đại học?",
  "Có thông báo tuyển dụng nào mới nhất không?",
];

// ------------------------------------------------------------------ tiện ích
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fmtDate(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  return d ? `${d}/${m}/${y}` : iso;
}
function fmtDateTime(iso) {
  if (!iso) return "—";
  return `${fmtDate(iso)} ${iso.slice(11, 16)}`;
}
async function api(path, opts = {}) {
  const r = await fetch(path, opts);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch { /* không phải JSON */ }
    throw new Error(msg);
  }
  return r.json();
}

/* Bảng Markdown (| a | b |) -> <table>. lines: các dòng bảng; inline: hàm định dạng chữ trong ô */
function renderTable(lines, inline = esc) {
  const cells = l => l.replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim());
  const rows = lines.filter(l => !/^\|[\s|:-]+\|$/.test(l)).map(cells);  // bỏ dòng |---|
  if (!rows.length) return "";
  const [head, ...body] = rows;
  return `<div class="md-table-wrap"><table class="md-table"><thead><tr>${head.map(c => `<th>${inline(c)}</th>`).join("")}</tr></thead>`
    + `<tbody>${body.map(r => `<tr>${r.map(c => `<td>${inline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

/* Markdown tối giản: đoạn văn, danh sách, bảng, **đậm**, và số trích dẫn [n] -> nút bấm */
function renderAnswer(text, chunks) {
  const titles = {};
  (chunks || []).forEach(c => { titles[c.n] = `${c.title} (${fmtDate(c.date)})`; });
  const inline = s => esc(s)
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/\[(\d+(?:\s*[,;]\s*\d+)*)\]/g, (_, nums) => nums.split(/\s*[,;]\s*/)
      .map(n => `<button class="cite" data-n="${n}" title="${esc(titles[n] || "Đoạn " + n)}">${n}</button>`).join(""));
  const out = [];
  let list = null, table = null;
  const flush = () => {
    if (list) { out.push(`<ul>${list.join("")}</ul>`); list = null; }
    if (table) { out.push(renderTable(table, inline)); table = null; }
  };
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (line.startsWith("|") && line.endsWith("|") && line.length > 2) {
      if (list) { out.push(`<ul>${list.join("")}</ul>`); list = null; }
      (table ??= []).push(line); continue;
    }
    if (table) { out.push(renderTable(table, inline)); table = null; }
    const m = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)$/);
    if (m) { (list ??= []).push(`<li>${inline(m[1])}</li>`); continue; }
    flush();
    if (line) out.push(`<p>${inline(line)}</p>`);
  }
  flush();
  return out.join("");
}

/* Nội dung 1 đoạn tài liệu: đoạn bảng hiển thị thành bảng, đoạn chữ giữ nguyên */
function renderSnippet(c) {
  if (c.kind !== "table") return `<div class="chunk-text">${esc(c.snippet)}…</div>`;
  const lines = c.snippet.split("\n");
  const cap = lines.filter(l => !l.startsWith("|"));
  const rows = lines.filter(l => l.startsWith("|") && l.trim().endsWith("|"));  // bỏ hàng cuối bị cắt dở
  return `<div class="chunk-text">${cap.length ? `<div class="chunk-caption">${esc(cap.join("\n"))}</div>` : ""}${renderTable(rows)}</div>`;
}
const KIND_LABEL = { table: "Bảng", attachment: "Tệp đính kèm" };

// ------------------------------------------------------------------ giao diện chung
function setTheme(t) {
  if (t) document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme;
  store.set("theme", t);
}
$("#btn-theme").onclick = () => {
  const dark = document.documentElement.dataset.theme
    ? document.documentElement.dataset.theme === "dark"
    : matchMedia("(prefers-color-scheme: dark)").matches;
  setTheme(dark ? "light" : "dark");
};
setTheme(store.get("theme", null));

$$(".tab").forEach(b => b.onclick = () => showTab(b.dataset.tab));
function showTab(name) {
  $$(".tab").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  $$(".view").forEach(v => v.classList.toggle("active", v.id === "view-" + name));
  if (name === "articles") loadArticles();
  if (name === "system") loadSystem();
  store.set("tab", name);
}
const toggleSidebar = open => { $("#sidebar").classList.toggle("open", open); $("#scrim").classList.toggle("open", open); };
$("#btn-menu").onclick = () => toggleSidebar(true);
$("#scrim").onclick = () => toggleSidebar(false);

// ------------------------------------------------------------------ trạng thái + sidebar
async function loadStatus() {
  try { state.status = await api("/api/status"); }
  catch (e) { $("#data-card").innerHTML = `<span class="error">Không kết nối được server: ${esc(e.message)}</span>`; return; }
  const s = state.status;
  renderProviders();
  const opts = (s.categories || []).map(c => `<option value="${esc(c.name)}">${esc(c.name)} (${c.count})</option>`).join("");
  for (const id of ["#f-category", "#a-category"]) {
    const sel = $(id), cur = sel.value;
    sel.innerHTML = `<option value="">Tất cả chuyên mục</option>` + opts;
    sel.value = cur;
  }
  if (!state.optsInit) {
    $("#o-decompose").checked = s.config.decompose;
    $("#o-verify").checked = s.config.verify;
    $("#o-k").value = s.config.top_k; $("#o-k-val").textContent = s.config.top_k;
    state.optsInit = true;
  }
  renderDataCard();
}

function renderProviders() {
  const s = state.status;
  if (!state.provider || !s.providers.find(p => p.id === state.provider && p.available)) state.provider = s.default_provider;
  $("#provider-list").innerHTML = s.providers.map(p => `
    <label class="provider ${p.id === state.provider ? "selected" : ""} ${p.available ? "" : "disabled"}" title="${esc(p.note)}">
      <input type="radio" name="provider" value="${p.id}" ${p.id === state.provider ? "checked" : ""} ${p.available ? "" : "disabled"}>
      <span><b>${esc(p.label)}</b><small>${esc(p.note)}</small></span>
    </label>`).join("");
  $$("#provider-list input").forEach(i => i.onchange = () => {
    state.provider = i.value; store.set("provider", i.value); renderProviders(); updateHint();
  });
  updateHint();
}

function renderDataCard() {
  const s = state.status, st = s.stats, u = s.update || {}, last = u.last;
  if (!st) { $("#data-card").innerHTML = `<span class="dot err"></span>${esc(s.message || "Chưa có dữ liệu")}`; return; }
  const dot = u.running ? "busy" : (last && last.status === "lỗi" ? "err" : "");
  $("#data-card").innerHTML = `
    <div><span class="dot ${dot}"></span><b>${st.articles.toLocaleString("vi")}</b> bài · <b>${st.chunks.toLocaleString("vi")}</b> đoạn</div>
    <div>Bài mới nhất: ${fmtDate(st.date_max)}</div>
    <div>${u.running ? "Đang cập nhật dữ liệu…" : "Cập nhật lần cuối: " + fmtDateTime(last && last.finished_at)}</div>
    ${s.scheduler.enabled ? `<div>Tự động lúc ${esc(s.scheduler.time)} hằng ngày</div>` : ""}`;
}

function updateHint() {
  const p = state.status && state.status.providers.find(x => x.id === state.provider);
  const f = filters();
  const parts = [p ? `Đang dùng: ${p.label}` : ""];
  if (f.category) parts.push(`chuyên mục “${f.category}”`);
  if (f.date_from || f.date_to) parts.push(`từ ${fmtDate(f.date_from) || "…"} đến ${fmtDate(f.date_to) || "…"}`);
  $("#composer-hint").textContent = parts.filter(Boolean).join(" · ");
}

function filters() {
  return { category: $("#f-category").value || null, date_from: $("#f-from").value || null, date_to: $("#f-to").value || null };
}
["#f-category", "#f-from", "#f-to"].forEach(id => $(id).onchange = updateHint);
$("#btn-clear-filter").onclick = () => { $("#f-category").value = ""; $("#f-from").value = ""; $("#f-to").value = ""; updateHint(); };
$("#o-k").oninput = () => { $("#o-k-val").textContent = $("#o-k").value; };

// ------------------------------------------------------------------ chat
const input = $("#input");
input.addEventListener("input", () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 180) + "px"; });
input.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("#composer").requestSubmit(); }
});
$("#composer").onsubmit = e => { e.preventDefault(); const q = input.value.trim(); if (q) ask(q); };
$("#suggestions").innerHTML = SUGGESTIONS.map(q => `<button class="suggestion">${esc(q)}</button>`).join("");
$$(".suggestion").forEach(b => b.onclick = () => ask(b.textContent));
$("#btn-new-chat").onclick = () => {
  state.turns = []; store.set("turns", []);
  $$("#messages .msg").forEach(m => m.remove()); $("#empty").hidden = false; toggleSidebar(false); input.focus();
};

function addUserMsg(q) {
  $("#empty").hidden = true;
  const el = document.createElement("div");
  el.className = "msg user";
  el.innerHTML = `<div class="bubble">${esc(q)}</div>`;
  $("#messages").appendChild(el);
}

function addBotMsg() {
  const el = document.createElement("div");
  el.className = "msg bot";
  el.innerHTML = `<div class="bubble">
      <div class="note" hidden></div>
      <div class="status-line"><span class="spinner"></span><span class="status-text">Đang xử lý…</span></div>
      <div class="answer"></div>
      <div class="sources" hidden></div>
      <details class="chunks" hidden><summary></summary><div class="chunk-list"></div></details>
    </div><div class="msg-foot"></div>`;
  $("#messages").appendChild(el);
  el.addEventListener("click", e => {  // bấm [n] -> mở và làm nổi đoạn tài liệu tương ứng
    const b = e.target.closest(".cite"); if (!b) return;
    const det = $(".chunks", el), ch = $(`.chunk[data-n="${b.dataset.n}"]`, el);
    if (!ch) return;
    det.open = true; ch.scrollIntoView({ behavior: "smooth", block: "nearest" });
    ch.classList.add("flash"); setTimeout(() => ch.classList.remove("flash"), 1200);
  });
  return el;
}

function scrollBottom() { const m = $("#messages"); m.scrollTop = m.scrollHeight; }

function renderChunks(el, chunks) {
  if (!chunks || !chunks.length) return;
  const det = $(".chunks", el);
  det.hidden = false;
  $("summary", det).textContent = `Các đoạn tài liệu đã dùng (${chunks.length})`;
  $(".chunk-list", det).innerHTML = chunks.map(c => `
    <div class="chunk" data-n="${c.n}">
      <div class="chunk-head"><a href="${esc(c.url)}" target="_blank" rel="noopener">[${c.n}] ${KIND_LABEL[c.kind] ? `<span class="kind">${KIND_LABEL[c.kind]}</span>` : ""}${esc(c.title)}</a><span class="muted">${fmtDate(c.date)}</span></div>
      ${c.source_url ? `<div class="chunk-file">📎 <a href="${esc(c.source_url)}" target="_blank" rel="noopener">${esc(c.source_name)}</a></div>` : ""}
      <div class="chunk-scores">điểm ${c.score.toFixed(3)} · hybrid ${c.hybrid.toFixed(3)}${c.rerank !== null ? ` · rerank ${c.rerank.toFixed(2)}` : ""} · vector ${c.vector.toFixed(3)} · bm25 ${c.bm25.toFixed(2)}${c.recency_boost ? ` · +mới ${c.recency_boost.toFixed(3)}` : ""}${c.sub_query ? ` · câu hỏi con: “${esc(c.sub_query)}”` : ""}</div>
      ${renderSnippet(c)}
    </div>`).join("");
}

function renderFinal(el, f) {
  $(".status-line", el).remove();
  const ans = $(".answer", el);
  ans.classList.toggle("refused", f.refused);
  ans.innerHTML = renderAnswer(f.answer_body, f.chunks);
  if (f.standalone && f.standalone !== f.question) {
    const n = $(".note", el); n.hidden = false; n.textContent = `Hiểu câu hỏi là: “${f.standalone}”`;
  }
  if (f.sources && f.sources.length) {
    const s = $(".sources", el); s.hidden = false;
    s.innerHTML = `<div class="sources-title">Nguồn</div>` + f.sources.map(x => `
      <div class="source"><span class="n">[${x.n}]</span><span><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a> <span class="date">· ${fmtDate(x.date)}</span>${(x.files || []).map(f => `<span class="source-files">📎 <a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.name)}</a></span>`).join("")}</span></div>`).join("");
  }
  renderChunks(el, f.chunks);
  const t = f.timings || {};
  $(".msg-foot", el).innerHTML = `<span>${esc(f.llm)}</span><span>${t.total ?? "?"}s (tìm ${t.retrieve ?? "?"}s · viết ${t.generate ?? "?"}s${t.verify ? ` · soát ${t.verify}s` : ""})</span>${f.revised ? "<span>đã soát và sửa</span>" : ""}`;
}

/* Đọc luồng Server-Sent Events từ POST /api/chat */
async function* sse(resp) {
  const reader = resp.body.getReader(), dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i;
    while ((i = buf.indexOf("\n\n")) >= 0) {
      const block = buf.slice(0, i); buf = buf.slice(i + 2);
      let ev = "message", data = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event: ")) ev = line.slice(7);
        else if (line.startsWith("data: ")) data += line.slice(6);
      }
      if (data) yield [ev, JSON.parse(data)];
    }
  }
}

async function ask(q) {
  if (state.busy) return;
  state.busy = true; $("#btn-send").disabled = true;
  input.value = ""; input.style.height = "auto"; toggleSidebar(false);
  addUserMsg(q);
  const el = addBotMsg();
  scrollBottom();
  const history = state.turns.slice(-3).map(t => ({ question: t.final.standalone || t.question, answer: t.final.answer_body }));
  const body = {
    question: q, provider: state.provider, history, ...filters(),
    k: +$("#o-k").value, decompose: $("#o-decompose").checked, verify: $("#o-verify").checked,
  };
  let text = "", chunks = [], raf = 0;
  try {
    const resp = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!resp.ok) { let m = resp.statusText; try { m = (await resp.json()).detail; } catch { /* */ } throw new Error(m); }
    for await (const [ev, data] of sse(resp)) {
      if (ev === "status") $(".status-text", el).textContent = data;
      else if (ev === "rewritten") { const n = $(".note", el); n.hidden = false; n.textContent = `Hiểu câu hỏi là: “${data}”`; }
      else if (ev === "queries") { const n = $(".note", el); n.hidden = false; n.textContent += (n.textContent ? " · " : "") + `Tách thành: ${data.map(x => `“${x}”`).join(", ")}`; }
      else if (ev === "chunks") { chunks = data; renderChunks(el, chunks); }
      else if (ev === "delta") {
        text += data;
        if (!raf) raf = requestAnimationFrame(() => { raf = 0; $(".answer", el).innerHTML = renderAnswer(text, chunks); scrollBottom(); });
      } else if (ev === "final") {
        cancelAnimationFrame(raf); raf = 0;
        renderFinal(el, data);
        state.turns.push({ question: q, final: data });
        state.turns = state.turns.slice(-30);
        store.set("turns", state.turns);
      } else if (ev === "error") throw new Error(data.message);
    }
  } catch (e) {
    const sl = $(".status-line", el); if (sl) sl.remove();
    $(".answer", el).innerHTML += `<p class="error">Lỗi: ${esc(e.message)}</p>`;
  } finally {
    state.busy = false; $("#btn-send").disabled = false; scrollBottom(); input.focus();
  }
}

function restoreChat() {
  if (!state.turns.length) return;
  for (const t of state.turns) { addUserMsg(t.question); renderFinal(addBotMsg(), t.final); }
  scrollBottom();
}

// ------------------------------------------------------------------ bài viết
let aTimer = 0;
$("#a-q").oninput = () => { clearTimeout(aTimer); aTimer = setTimeout(() => { state.articlesPage = 1; loadArticles(); }, 300); };
$("#a-category").onchange = () => { state.articlesPage = 1; loadArticles(); };

async function loadArticles() {
  const p = new URLSearchParams({ page: state.articlesPage, page_size: 20 });
  if ($("#a-q").value.trim()) p.set("q", $("#a-q").value.trim());
  if ($("#a-category").value) p.set("category", $("#a-category").value);
  let d;
  try { d = await api("/api/articles?" + p); } catch (e) { $("#a-list").innerHTML = `<p class="error">${esc(e.message)}</p>`; return; }
  $("#a-total").textContent = `${d.total.toLocaleString("vi")} bài`;
  $("#a-list").innerHTML = d.items.map(a => `
    <div class="article" data-id="${esc(a.id)}">
      <h4>${esc(a.title)}</h4>
      <div class="meta"><span>${fmtDate(a.date)}</span>${a.categories.map(c => `<span class="tag">${esc(c)}</span>`).join("")}</div>
      <p>${esc(a.snippet)}</p>
    </div>`).join("") || `<p class="muted">Không có bài nào.</p>`;
  $$("#a-list .article").forEach(el => el.onclick = () => openArticle(el.dataset.id));
  const pages = Math.max(1, Math.ceil(d.total / d.page_size));
  $("#a-pager").innerHTML = `<button class="btn" id="pg-prev" ${d.page <= 1 ? "disabled" : ""}>‹ Trước</button>
    <span>Trang ${d.page}/${pages}</span><button class="btn" id="pg-next" ${d.page >= pages ? "disabled" : ""}>Sau ›</button>`;
  $("#pg-prev").onclick = () => { state.articlesPage--; loadArticles(); };
  $("#pg-next").onclick = () => { state.articlesPage++; loadArticles(); };
}

async function openArticle(id) {
  const a = await api("/api/articles/" + encodeURIComponent(id));
  $("#d-title").textContent = a.title;
  $("#d-meta").textContent = `${fmtDate(a.date)} · ${a.categories.join(", ")} · ${a.n_chunks} đoạn`;
  // Thân bài: giữ xuống dòng, bảng Markdown hiển thị thành bảng
  const parts = [], lines = a.text.split("\n");
  for (let i = 0; i < lines.length;) {
    if (lines[i].startsWith("|")) { const t = []; while (i < lines.length && lines[i].startsWith("|")) t.push(lines[i++]); parts.push(renderTable(t)); }
    else { const p = []; while (i < lines.length && !lines[i].startsWith("|")) p.push(lines[i++]); parts.push(`<div>${esc(p.join("\n"))}</div>`); }
  }
  const files = a.attachment_files || [];
  if (files.length) {
    parts.push(`<div class="att-list"><h4>File đính kèm (${files.length})</h4>` + files.map(f => `
      <div class="att"><span class="st ${esc(f.status)}">${esc(ATT_STATUS[f.status] || f.status)}</span>
        <a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.name)}</a>
        <span class="muted">${f.status === "ok" ? `${f.pages ? f.pages + " trang · " : ""}${(f.n_chars || 0).toLocaleString("vi")} ký tự` : esc(f.error || "")}</span></div>`).join("") + `</div>`);
  }
  $("#d-body").innerHTML = parts.join("");
  $("#d-link").href = a.url;
  $("#article-dialog").showModal();
}
const ATT_STATUS = { ok: "đã đọc", no_text: "bản scan", unsupported: "chưa hỗ trợ", too_large: "quá lớn",
  skipped: "bỏ qua", error: "lỗi", pending: "chưa xử lý" };
$("#d-close").onclick = () => $("#article-dialog").close();
$("#article-dialog").addEventListener("click", e => { if (e.target.id === "article-dialog") e.target.close(); });

// ------------------------------------------------------------------ hệ thống
let sysTimer = 0;
async function loadSystem() {
  await loadStatus();
  const s = state.status; if (!s) return;
  const st = s.stats || {}, att = st.attachments || {}, kinds = st.chunks_by_kind || {};
  const card = (label, value, sub = "") => `<div class="card"><div class="label">${label}</div><div class="value">${value}</div><div class="sub">${sub}</div></div>`;
  $("#sys-cards").innerHTML = [
    card("Bài viết", (st.articles ?? 0).toLocaleString("vi"), `${fmtDate(st.date_min)} → ${fmtDate(st.date_max)}`),
    card("Đoạn (chunk)", (st.chunks ?? 0).toLocaleString("vi"), `${(st.embedded ?? 0).toLocaleString("vi")} đã embed`),
    card("Chuyên mục", (s.categories || []).length, "theo categories.json"),
    card("File đính kèm", `${(att.by_status?.ok ?? 0).toLocaleString("vi")}/${(att.total ?? 0).toLocaleString("vi")}`,
      `đã đọc được · ${att.by_status?.no_text ?? 0} bản scan · ${att.by_status?.unsupported ?? 0} chưa hỗ trợ`),
    card("Đoạn bảng / tệp", `${(kinds.table ?? 0).toLocaleString("vi")} / ${(kinds.attachment ?? 0).toLocaleString("vi")}`,
      "đoạn bảng · đoạn từ file đính kèm"),
    card("Phiên bản chỉ mục", st.index_version ?? 0, "tăng sau mỗi lần có dữ liệu mới"),
  ].join("");
  const c = s.config;
  $("#sys-config").innerHTML = [
    ["Tìm kiếm", s.retrieval || `${c.retrieval_mode} (${c.fusion})`],
    ["Embedding", c.embed_model], ["Rerank", c.rerank ? "bật" : "tắt"], ["Top-k mặc định", c.top_k],
    ["LLM mặc định", s.default_provider],
  ].map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("");
  $("#admin-token").hidden = !s.admin_token_required;
  await loadUpdate();
}

async function loadUpdate() {
  clearTimeout(sysTimer);
  let u;
  try { u = await api("/api/update"); } catch { return; }
  const last = u.last;
  $("#sched-info").textContent = u.scheduler.enabled
    ? `Tự động crawl bài mới lúc ${u.scheduler.time} hằng ngày · lần tới: ${fmtDateTime(u.scheduler.next_run)}`
    : "Lịch tự động trong server đang tắt (SCHEDULER_ENABLED=false). Có thể dùng Task Scheduler / cron với update.py.";
  $("#btn-update").disabled = u.running;
  $("#update-state").innerHTML = u.running
    ? `<span class="dot busy"></span>Đang cập nhật (${esc(u.trigger || "")})…`
    : last ? `<span class="dot ${last.status === "lỗi" ? "err" : ""}"></span>Lần cuối: ${fmtDateTime(last.finished_at)} · <b>${esc(last.status)}</b>`
      + (last.new_articles != null ? ` · ${last.new_articles} bài mới · ${last.secs ?? "?"}s` : "") + (last.error ? ` · <span class="error">${esc(last.error)}</span>` : "")
    : "Chưa cập nhật lần nào.";
  if (u.log.length) { const lg = $("#update-log"); lg.textContent = u.log.join("\n"); lg.scrollTop = lg.scrollHeight; }
  if (u.running) sysTimer = setTimeout(loadUpdate, 2000);
  else if (state.wasRunning) { loadStatus(); }
  state.wasRunning = u.running;
}

$("#btn-update").onclick = async () => {
  const headers = {};
  if (!$("#admin-token").hidden) headers["X-Admin-Token"] = $("#admin-token").value;
  try { await api("/api/update", { method: "POST", headers }); }
  catch (e) { $("#update-state").innerHTML = `<span class="error">${esc(e.message)}</span>`; return; }
  $("#update-log").textContent = "Đang bắt đầu…";
  setTimeout(loadUpdate, 500);
};

// ------------------------------------------------------------------ khởi động
loadStatus().then(() => { restoreChat(); });
setInterval(() => { if (!state.busy) loadStatus(); }, 60000);
const startTab = store.get("tab", "chat");
if (startTab !== "chat") showTab(startTab);
input.focus();
