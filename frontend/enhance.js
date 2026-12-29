/* Add-on features. Loads after app.js and reuses its globals. */
(() => {
const KEY = "retailiq-history";
const mk = (tag, cls, text) => Object.assign(document.createElement(tag), { className: cls || "", textContent: text || "" });
const button = (label, fn, cls = "btn x-btn") => { const b = mk("button", cls, label); b.type = "button"; b.onclick = fn; return b; };
const save = (name, text) => { const a = mk("a"); a.href = URL.createObjectURL(new Blob(["\ufeff" + text], { type: "text/plain" })); a.download = name; a.click(); URL.revokeObjectURL(a.href); };
const csvCell = t => `"${(/^[=+@\t\r]/.test(t) ? "'" + t : t).replaceAll('"', '""')}"`;

try { const old = JSON.parse(localStorage.getItem(KEY) || "[]"); if (Array.isArray(old)) state.history = old; } catch {}

/* Safe mini-markdown: escape first, then format */
const md = text => esc(text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^#{1,4} (.*)$/gm, "<b>$1</b>").replace(/^\s*[*-] /gm, "• ");

function sortable(table) {
  table.querySelectorAll("th").forEach((th, i) => {
    th.tabIndex = 0; th.title = "Sort";
    th.onkeydown = e => { if (e.key === "Enter") th.click(); };
    th.onclick = () => {
      const dir = th.dataset.dir === "1" ? -1 : 1; th.dataset.dir = dir;
      const body = table.tBodies[0];
      [...body.rows].sort((a, b) => dir * a.cells[i].innerText.localeCompare(b.cells[i].innerText, undefined, { numeric: true })).forEach(r => body.append(r));
    };
  });
}

function enhance() {
  document.querySelectorAll("#page table:not([data-x])").forEach(t => {
    t.dataset.x = 1; sortable(t);
    t.parentElement.before(button("Export table (CSV)", () => save("table.csv", [...t.rows].map(r => [...r.cells].map(c => csvCell(c.innerText)).join(",")).join("\n"))));
  });
  const apply = $("#applyFilters");
  if (apply && !apply.dataset.x) {
    apply.dataset.x = 1;
    const end = state.lastDashboard?.options?.end;
    if (end) [30, 90].forEach(days => $("#resetFilters").after(button(`Last ${days} days`, () => {
      const d = new Date(end); d.setUTCDate(d.getUTCDate() - days + 1);
      $("#startDate").value = d.toISOString().slice(0, 10); $("#endDate").value = end; apply.click();
    })));
  }
  document.querySelectorAll("#page .chart:not([data-x])").forEach(c => {
    c.dataset.x = 1;
    c.before(button("⤢ Expand", () => c.requestFullscreen?.().then(() => window.Plotly?.Plots?.resize(c))));
  });
  document.querySelectorAll(".chat-bubble.assistant:not([data-x]):not(#pendingReply)").forEach((b, i) => {
    b.dataset.x = 1;
    const node = b.firstChild; if (node?.nodeType !== 3) return;
    const raw = node.textContent, box = mk("div", "x-md"); box.innerHTML = md(raw); node.replaceWith(box);
    b.append(button("Copy", () => navigator.clipboard.writeText(raw).then(() => toast("Answer copied"), () => toast("Could not copy"))));
  });
  const chat = $("#chatMessages"), Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (chat && !chat.dataset.x) {
    chat.dataset.x = 1;
    const bar = mk("div", "x-bar");
    bar.append(button("Export chat", () => state.history.length ? save("conversation.md", state.history.map(h => `## ${h.question}\n\n${h.answer}`).join("\n\n")) : toast("No conversation yet")));
    if (Speech) bar.append(button("🎤 Speak", () => { const r = new Speech(); r.onresult = e => { $("#chatQuestion").value = e.results[0][0].transcript; }; r.onerror = () => toast("Voice input unavailable"); r.start(); }));
    chat.before(bar);
  }
  try { localStorage.setItem(KEY, JSON.stringify(state.history.slice(-20))); } catch {}
}
new MutationObserver(enhance).observe($("#page"), { childList: true, subtree: true });

/* Command palette */
const dialog = mk("dialog", "x-palette"), input = mk("input"), list = mk("div");
input.placeholder = "Jump to a page, run an action, or type a question…"; input.setAttribute("aria-label", "Command palette");
dialog.append(input, list); document.body.append(dialog);
const ask = q => { location.hash = "copilot"; setTimeout(() => sendQuestion(q), 200); };
const actions = () => [
  ...Object.entries(pages).map(([k, p]) => ["Go to " + p.title, () => location.hash = k]),
  ["Toggle light / dark theme", toggleTheme],
  ["Print or save page as PDF", () => window.print()],
  ["Toggle presentation mode", focus],
  ["Ask: Which products should management investigate first?", () => ask("Which products should management investigate first?")]
];
function draw() {
  const q = input.value.trim();
  const found = actions().filter(([n]) => n.toLowerCase().includes(q.toLowerCase()));
  if (q) found.push([`Ask AI: ${q}`, () => ask(q)]);
  list.replaceChildren(...found.map(([n, f]) => button(n, () => { dialog.close(); f(); }, "x-item")));
}
const open = () => { input.value = ""; draw(); dialog.showModal(); };
input.oninput = draw;
input.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); list.firstChild?.click(); } };
document.addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); e.stopImmediatePropagation(); if (!dialog.open) open(); } }, true);

function focus() { document.body.classList.toggle("x-focus"); window.dispatchEvent(new Event("resize")); }
const actionsBar = $(".top-actions");
actionsBar.prepend(button("⌘K", open, "icon-btn"), button("⛶", focus, "icon-btn"), button("⎙", () => window.print(), "icon-btn"));
["Command palette", "Presentation mode", "Print or save as PDF"].forEach((label, i) => { actionsBar.children[i].title = label; actionsBar.children[i].setAttribute("aria-label", label); });

const top = button("↑", () => scrollTo({ top: 0, behavior: "smooth" }), "x-top"); top.setAttribute("aria-label", "Back to top");
document.body.append(top); addEventListener("scroll", () => top.classList.toggle("show", scrollY > 500));
addEventListener("offline", () => toast("You are offline")); addEventListener("online", () => toast("Back online"));
enhance();
if (state.history.length) render();
})();
