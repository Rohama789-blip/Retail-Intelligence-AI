const $ = s => document.querySelector(s);
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const get = async u => { const r = await fetch(u); if (!r.ok) throw Error("Server returned " + r.status); return r.json(); };
const money = v => "PKR " + Math.round(v).toLocaleString();
const COLORS = ["#4453c9", "#0f9d8a", "#e0902f", "#7c6fd6", "#c2506a"];
const history_ = [];
let filters = {};

const cards = items => `<div class="grid">${items.map(([l, v, n]) => `<div class="card"><small>${esc(l)}</small><span class="val">${esc(v)}</span><small>${esc(n)}</small></div>`).join("")}</div>`;
const table = rows => rows.length ? `<div class="table"><table><tr>${Object.keys(rows[0]).map(k => `<th>${esc(k.replaceAll("_", " "))}</th>`).join("")}</tr>${rows.map(r => `<tr>${Object.values(r).map(v => `<td>${esc(typeof v === "number" ? +v.toFixed(2) : v)}</td>`).join("")}</tr>`).join("")}</table></div>` : `<p>Nothing to show yet.</p>`;
const boxes = (ids, wide) => `<div class="grid ${wide ? "wide" : ""}">${ids.map(i => `<div class="chart" id="${i}"></div>`).join("")}</div>`;
const plot = (id, traces, title, extra = {}) => Plotly.newPlot(id, traces, { title, colorway: COLORS, margin: { l: 90, r: 20, t: 50, b: 40 }, ...extra }, { responsive: true, displaylogo: false });
const bar = (id, rows, x, y, title, h) => plot(id, [{ type: "bar", orientation: h ? "h" : "v", x: rows.map(r => r[x]), y: rows.map(r => r[y]) }], title, h ? { yaxis: { autorange: "reversed" } } : {});
const donut = (id, names, values, title) => plot(id, [{ type: "pie", hole: .6, labels: names, values }], title);
const sources = list => list.length ? `<details><summary>Policy sources (${list.length})</summary>${list.map(h => `<p><b>${esc(h.source)}</b>, passage ${esc(h.chunk)}<br>${esc(h.text)}</p>`).join("")}</details>` : "";

function filterBar(o) {
  const select = (k, all) => `<select name="${k}" aria-label="${k}"><option value="">${all}</option>${o[k].map(v => `<option ${filters[k] === v ? "selected" : ""}>${esc(v)}</option>`).join("")}</select>`;
  return `<form class="row" id="filters"><input type="date" name="start" aria-label="Start date" value="${filters.start || o.start}"><input type="date" name="end" aria-label="End date" value="${filters.end || o.end}">${select("category", "All categories")}${select("city", "All cities")}</form>`;
}
const wireFilters = () => $("#filters").onchange = e => { filters = Object.fromEntries(new FormData(e.currentTarget)); render(); };

function revenue(d) {
  plot("monthly", ["gross", "net"].map(k => ({ name: k, x: d.monthly.map(m => m.month), y: d.monthly.map(m => m[k]) })), "Monthly revenue before and after discounts", { xaxis: { type: "category" } });
  bar("products", d.products, "net", "product_name", "Net revenue by product", true);
  donut("categories", d.categories.map(c => c.category), d.categories.map(c => c.net), "Net revenue by category");
  bar("cities", d.cities, "city", "net", "Net revenue by city");
}
const revenueBoxes = () => boxes(["monthly"], true) + boxes(["products", "categories", "cities"]);

async function analytics(el, isDash) {
  const d = await get("/api/dashboard?" + new URLSearchParams(filters));
  el.innerHTML = filterBar(d.options);
  wireFilters();
  if (d.empty) return el.insertAdjacentHTML("beforeend", "<p>No completed orders match. Widen the dates or clear a filter.</p>");
  const k = d.kpis, total = d.reviews, share = n => (100 * (d.labels[n] || 0) / total).toFixed(1) + "%";
  if (!isDash) {
    el.insertAdjacentHTML("beforeend", revenueBoxes() + boxes(["status", "discount"]) + table(d.products));
    revenue(d);
    plot("status", ["Completed", "Returned", "Cancelled"].map(s => { const r = d.status.filter(x => x.status === s); return { type: "bar", name: s, x: r.map(x => x.month), y: r.map(x => x.size) }; }), "Orders by month and status", { barmode: "stack", xaxis: { type: "category" } });
    return bar("discount", d.discount, "discount_pct", "units", "Average units per order by discount %");
  }
  const m = d.monthly, change = m.length > 1 ? `${m.at(-1).month}: ${((m.at(-1).net / m.at(-2).net - 1) * 100).toFixed(1)}% vs previous month` : "After discounts";
  const issues = Object.entries(d.labels).filter(([n]) => n !== "Positive Feedback").sort((a, b) => b[1] - a[1])[0];
  el.insertAdjacentHTML("beforeend", cards([["Net revenue", money(k.net_revenue), change], ["Total orders", k.orders.toLocaleString(), k.completed_orders.toLocaleString() + " completed"], ["Average order value", money(k.net_revenue / k.completed_orders), "Net, completed orders"], ["Customer reviews", total.toLocaleString(), "All dates"], ["Positive feedback", share("Positive Feedback"), "Share of reviews"], ["Defect complaint rate", share("Product Defect"), "Share of reviews"]]) +
    `<h3>What needs attention</h3><div class="grid"><div class="card alert"><b>${esc(d.products[0].product_name)}</b> leads revenue with ${money(d.products[0].net)}.</div><div class="card alert"><b>${esc(d.defects[0].product_name)}</b> has the highest defect rate: ${d.defects[0].defect_rate}%.</div><div class="card alert"><b>${esc(issues[0])}</b> is the most common complaint (${issues[1]} reviews).</div></div>` +
    revenueBoxes() + boxes(["labels", "rates"]) + `<h3>Recent activity</h3><p>${d.report.raw_orders.toLocaleString()} order rows processed, ${d.report.duplicates_removed} duplicates removed.</p>${history_.slice(-3).map(h => `<p>Asked: ${esc(h.question)}</p>`).join("")}`);
  revenue(d);
  donut("labels", Object.keys(d.labels), Object.values(d.labels), "Feedback categories");
  bar("rates", d.defects.slice(0, 6), "defect_rate", "product_name", "Highest defect rates (%)", true);
}

const PAGES = {
  dashboard: ["Executive Dashboard", "Sales and customer health at a glance.", el => analytics(el, true)],
  sales: ["Sales Analytics", "Revenue counts completed orders only.", el => analytics(el, false)],
  feedback: ["Customer Feedback", "Every review in one of five categories.", async el => {
    const rows = await get("/api/reviews"), names = ["Delivery", "Product Defect", "Billing", "Order Fulfillment", "Positive Feedback"];
    const count = n => rows.filter(r => r.label === n).length;
    el.innerHTML = cards(names.map(n => [n, count(n), (100 * count(n) / rows.length).toFixed(1) + "% of reviews"])) + boxes(["dist"], true) +
      `<div class="row"><select id="cat" aria-label="Category"><option value="">All categories</option>${names.map(n => `<option>${n}</option>`).join("")}</select><input id="q" class="grow" placeholder="Search review text" aria-label="Search review text"><a class="button" href="/api/reviews.csv">Download CSV</a></div><div id="list"></div>`;
    donut("dist", names, names.map(count), "Category distribution");
    const show = () => $("#list").innerHTML = table(rows.filter(r => (!$("#cat").value || r.label === $("#cat").value) && r.review_text.toLowerCase().includes($("#q").value.toLowerCase())));
    $("#cat").onchange = $("#q").oninput = show; show();
  }],
  products: ["Product Intelligence", "Compare what sells with what draws complaints.", async el => {
    const { defects: d } = await get("/api/dashboard");
    el.innerHTML = boxes(["scatter", "rank", "rate"], true) + "<h3>Products to investigate</h3>" + table(d.filter(x => x.investigate).map(({ product_name, defects, reviews, defect_rate, net }) => ({ product_name, defects, reviews, defect_rate, net })));
    plot("scatter", [{ mode: "markers+text", type: "scatter", x: d.map(x => x.net), y: d.map(x => x.defect_rate), text: d.map(x => x.product_name), textposition: "top center", marker: { size: 14, color: d.map(x => x.investigate ? COLORS[4] : COLORS[0]) } }], "Net revenue against defect rate (%)");
    bar("rank", [...d].sort((a, b) => b.net - a.net), "net", "product_name", "Revenue ranking", true);
    bar("rate", d, "product_name", "defect_rate", "Defect complaint rate (%)");
  }],
  knowledge: ["Knowledge Base", "Search company policies and see the source passages.", async el => {
    const docs = await get("/api/documents");
    el.innerHTML = cards(docs.map(d => ["Document", d.name.replace(".txt", "").replaceAll("_", " "), d.words + " words"])) + `<form class="row" id="search"><input name="q" class="grow" placeholder="Ask a policy question" aria-label="Policy question" required><select name="source" aria-label="Document"><option value="">All documents</option>${docs.map(d => `<option>${esc(d.name)}</option>`).join("")}</select><button>Search</button><button type="button" id="refresh">Refresh index</button></form><div id="out"></div>`;
    $("#refresh").onclick = async () => { $("#out").textContent = "Indexing…"; $("#out").textContent = (await (await fetch("/api/refresh", { method: "POST" })).json()).message; };
    $("#search").onsubmit = async e => {
      e.preventDefault(); const params = new URLSearchParams(new FormData(e.target)); $("#out").textContent = "Searching…";
      try {
        const r = await get("/api/search?" + params);
        $("#out").innerHTML = r.hits.length ? `<div class="card msg">${esc(r.answer || `Written answer unavailable (${r.error}). Closest passages are below.`)}</div><small>Search mode: ${esc(r.mode)}</small>${sources(r.hits)}` : "<p>The company documents do not contain enough information to answer this.</p>";
      } catch (err) { $("#out").textContent = err.message; }
    };
  }],
  assistant: ["AI Command Center", "The Manager Agent picks which specialists to involve.", el => {
    const groups = { Sales: ["Which product generated the highest revenue?", "What are the monthly sales trends?", "Which city generates the most revenue?"], Customers: ["Which product has the highest defect complaints?", "What are the most common customer complaints?", "Analyze customer feedback."], Policies: ["What is the company's refund policy?", "Can a customer replace defective earbuds after five days?", "What is the delivery policy?"], Recommendations: ["Which products should the company investigate?", "Analyze customer complaints and recommend improvements based on company policies.", "What actions should management take to improve customer satisfaction?"] };
    el.innerHTML = `<div class="grid suggest">${Object.entries(groups).map(([g, qs]) => `<div class="card"><b>${g}</b>${qs.map(q => `<button>${esc(q)}</button>`).join("")}</div>`).join("")}</div><div id="chat"></div><p id="steps" role="status"></p><form class="row" id="ask"><input class="grow" name="q" maxlength="500" placeholder="Ask a business question" aria-label="Question" required><button>Send</button><button type="button" id="clear">Clear</button></form>`;
    const draw = () => $("#chat").innerHTML = history_.map(h => `<div class="card msg me">${esc(h.question)}</div><div class="card msg">${esc(h.answer)}<br><small>Agents used: Manager, ${esc(h.plan.join(", "))}</small>${sources(h.sources)}</div>`).join("") || "<p>Welcome. Choose a suggested question or type your own.</p>";
    let busy = false;
    const send = async question => {
      if (busy) return; busy = true; const steps = $("#steps"); steps.textContent = "Agents working…";
      try {
        const res = await fetch("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
        if (!res.ok) throw Error("Server returned " + res.status);
        const reader = res.body.pipeThrough(new TextDecoderStream()).getReader(); let buffer = "";
        for (;;) {
          const { value, done } = await reader.read(); if (done) break;
          buffer += value; const lines = buffer.split("\n"); buffer = lines.pop();
          for (const line of lines) {
            const msg = JSON.parse(line);
            if (msg.error) throw Error(msg.error);
            if (msg.step) steps.textContent += ` ${msg.step.agent}: ${msg.step.task || msg.step.status}.`;
            if (msg.done) { history_.push(msg.done); steps.textContent = ""; }
          }
        }
        if (steps.isConnected) draw();
      } catch (err) { steps.textContent = "The request failed: " + err.message; }
      busy = false;
    };
    el.querySelectorAll(".suggest button").forEach(b => b.onclick = () => send(b.textContent));
    $("#ask").onsubmit = e => { e.preventDefault(); send(e.target.q.value); e.target.reset(); };
    $("#clear").onclick = () => { history_.length = 0; draw(); };
    draw();
  }],
  agents: ["Agent Operations", "What each agent actually did in this session.", el => {
    const roles = { manager: "Routes questions and writes the final answer", analyst: "Revenue, product, city and monthly figures", classification: "Complaint categories and defect rates", knowledge: "Retrieves policy passages", recommendation: "Turns findings into actions" };
    el.innerHTML = `<div class="card msg"><b>Workflow:</b> Question → Manager → selected specialists, one after another (Data Analyst, Classification, Knowledge, Recommendation) → Manager writes the answer.</div>` + Object.entries(roles).map(([key, role]) => {
      const runs = history_.flatMap(h => h.log.filter(l => l.agent === key).map(l => ({ question: h.question, status: l.status, task: l.task || "", seconds: l.seconds ?? "" })));
      const last = history_.findLast(h => h.results[key]);
      return `<div class="card msg"><b>${key[0].toUpperCase() + key.slice(1)} Agent</b><br><small>${role}. ${runs.length ? "Last run: " + esc(runs.at(-1).status) : "Not run yet"}</small>${runs.length ? table(runs) : ""}${last ? `<details><summary>Last output</summary>${esc(JSON.stringify(last.results[key]))}</details>` : ""}</div>`;
    }).join("");
  }],
};

async function render() {
  const id = location.hash.slice(1) in PAGES ? location.hash.slice(1) : "dashboard", [title, sub, draw] = PAGES[id];
  $("#title").textContent = title; $("#subtitle").textContent = sub;
  $("#menu").innerHTML = Object.entries(PAGES).map(([k, p]) => `<a href="#${k}" class="${k === id ? "on" : ""}">${p[0]}</a>`).join("");
  const el = document.createElement("div"); el.textContent = "Loading…"; $("#page").replaceChildren(el);
  try { await draw(el); } catch (err) { if (el.isConnected) el.textContent = "Could not load this page: " + err.message + ". Check that the backend is running."; }
}
onhashchange = render; render();
