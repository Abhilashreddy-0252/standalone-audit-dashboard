const changes = ["New", "Repeat", "Cleared", "Unknown", "Unconfirmed"];
const changeHints = [
  "Previously clear",
  "Detected again",
  "Passed on recheck",
  "Evidence gaps",
];
const mark = (name, style = name) =>
  `<span class="signal ${style}">${esc(name)}</span>`;
const printBrief = () => api("brief", { kind: "Brief", format: "pdf" }, true);
const byId = () => new Map(rows.map((r) => [r.id, r]));
function overview() {
  const demo = source.value === "1",
    total = rows.length;
  head(
    "Audit overview",
    total
      ? `${demo ? "Sample" : "Imported"} data   ·   ${total} computers   ·   ${data.audits} audits   ·   Latest report ${rows[0].stamp.slice(0, 10)}`
      : "This workspace has no reports.",
    (demo && rows.some(r => r.unit === "Demo cases")
      ? btn(icon("folder2-open") + " Demo cases", "go('pcs',{unit:'Demo cases'})")
      : "") + (total
      ? btn(icon("file-earmark-pdf") + " Management brief", "printBrief()")
      : "") + importBtn,
  );
  if (!total) {
    main.innerHTML += `<div class="panel stack"><h2>${demo ? "No samples loaded" : "Ready for your first audit"}</h2><p>${demo ? "Use the seed-demo command in the setup guide." : "Import JSON or a folder of CSV files. Choose Sample data above to explore the demonstration."}</p></div>`;
    return;
  }
  const n = total - (data.distribution.Incomplete || 0);
  const p1 = data.review.filter((x) => x.priority === "P1");
  const months = [...new Set(data.timeline.map((x) => x.stamp.slice(0, 7)))]
    .slice(0, 6)
    .reverse();
  const scores = months
    .map((m) => mean(data.timeline.filter((x) => x.stamp.startsWith(m))))
    .map((n) => (n === "—" ? null : +n));
  main.innerHTML += `
 <div class="snapshot">
 <section class="hero3">
 <div class="heroTitle"><span>${icon("shield-check")} &nbsp; MEAN AUDIT SCORE</span>${btn("Analytics " + icon("arrow-up-right"), "go('analytics')")}</div>
 <div class="scoreRow"><strong>${data.average?.toFixed(1) ?? "—"}</strong><span>/ 100</span></div>
 <p>${n} of ${total} computers scored &nbsp; · &nbsp; 17 weighted checks</p>
 <div class="spark"><canvas id="spark" aria-label="Mean score of complete reports in each month"></canvas></div></section>
 <section class="panel risk3"><div class="line"><h2>Risk distribution</h2>${btn(icon("arrow-up-right") + " Map", "go('map')", "link")}</div>
 <div class="riskbar">${Object.entries(colors)
   .map(
     ([risk, v]) =>
       `<i style="background:${v};flex:${data.distribution[risk] || 0}"></i>`,
   )
   .join("")}</div>
 ${Object.entries(colors)
   .map(
     ([key, col]) =>
       `<div class="riskline"><i style="background:${col}"></i><span>${key}</span><b>${data.distribution[key] || 0}</b><small>${Math.round(((data.distribution[key] || 0) * 100) / total)}%</small></div>`,
   )
   .join("")}</section></div>
 <div class="cards move3">${changes
   .slice(0, 4)
   .map((name, i) =>
     btn(
       `<span>${name}</span>${icon(["plus-circle", "arrow-repeat", "check-circle", "question-circle"][i])}<b>${data.review.filter((x) => x.change === name).length}</b><small>${changeHints[i]}</small>`,
       `go('queue',{change:'${name}'})`,
       "panel " + name,
     ),
   )
   .join("")}</div>
 <section class="panel flush"><div class="line"><div><h2>Priority review</h2><p>${p1.length} P1 findings &nbsp; · &nbsp; Includes 8 proposed, unscored checks</p></div>${btn("Full queue " + icon("arrow-right"), "go('queue')", "link")}</div>
 ${reviewTable(
   data.review
     .filter((x) => x.priority)
     .sort(
       (x, y) =>
         x.priority.localeCompare(y.priority) ||
         Number(!!x.task) - Number(!!y.task),
     )
     .slice(0, 5),
 )}</section>
 <p>Changes compare each computer with its previous audit. ${data.review.filter((x) => x.change === "Unconfirmed").length} detections lack a comparable baseline. Review results against the approved local policy.</p>`;
  charts.push(
    new Chart($("#spark"), {
      type: "line",
      data: {
        labels: months.map((m) =>
          new Date(m + "-01T12:00:00").toLocaleString("en", {
            month: "short",
            year: "2-digit",
          }),
        ),
        datasets: [
          {
            label: "Monthly audit mean",
            data: scores,
            borderColor: "#59e3d0",
            backgroundColor: "#42c5b322",
            pointBackgroundColor: "#72efdd",
            pointBorderColor: "#133560",
            pointRadius: 4,
            borderWidth: 2.5,
            tension: 0.26,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: "#c7dbf9", font: { size: 11 } },
          },
          y: {
            suggestedMin: Math.max(
              0,
              Math.min(...scores.filter((x) => x != null)) - 4,
            ),
            suggestedMax: Math.min(
              100,
              Math.max(...scores.filter((x) => x != null)) + 4,
            ),
            grid: { color: "#ffffff1f" },
            ticks: { color: "#c7dbf9", maxTicksLimit: 4 },
          },
        },
      },
    }),
  );
}
function reviewTable(items) {
  const machines = byId();
  return table(
    ["Priority", "Computer", "Check", "Change", "Follow-up", ""],
    items.map((x) => {
      const r = machines.get(x.aid),
        t = x.task;
      return [
        x.priority ? mark(x.priority) : "—",
        pc(r) + `<p>${esc(r.unit)}</p>`,
        `<div class="checkText">${esc(x.title)}</div><p>${x.extra ? "Proposed" : "Scored"}${x.resolved ? " · Marked resolved" : ""}</p>`,
        mark(x.change),
        t
          ? `${esc(t.stage)}<p>${esc(t.owner)} · ${esc(t.due)} ${overdue(t) ? mark("Overdue", "P1") : ""}</p>`
          : x.priority
            ? "Unassigned"
            : "—",
        btn("Review", `reviewItem(${data.review.indexOf(x)})`),
      ];
    }),
  );
}
function overdue(t) {
  const now = new Date();
  return (
    t.due <
    new Date(now.getTime() - now.getTimezoneOffset() * 60000)
      .toISOString()
      .slice(0, 10)
  );
}
function worklist() {
  head(
    "Review queue",
    "Compare evidence across reports. A manual resolution leaves the detection visible.",
    btn(icon("file-earmark-pdf") + " Management brief", "printBrief()"),
  );
  const selects = {
    change: ["Change", changes],
    unit: ["Directorate", [...new Set(rows.map((x) => x.unit))].sort()],
    priority: ["Priority", ["P1", "P2", "P3"]],
    scope: ["Check type", ["Scored", "Proposed"]],
    stage: [
      "Follow-up",
      ["Unassigned", "Assigned", "In progress", "Awaiting recheck", "Overdue"],
    ],
  };
  main.innerHTML += `<div class="panel stack"><div class="actions"><input id="search3" type="search" placeholder="Computer, check or owner" aria-label="Search reviews">${Object.entries(
    selects,
  )
    .map(
      ([key, [label, values]]) =>
        `<select aria-label="${label}" id="q_${key}">${opt(label, "") + options(values)}</select>`,
    )
    .join(
      "",
    )}${btn("Reset", "go('queue')", "link")}</div><p>Proposed priorities &nbsp; · &nbsp; P1 high weight or recurring medium &nbsp; · &nbsp; P2 medium &nbsp; · &nbsp; P3 low</p></div><section class="panel flush" id="queueRows"></section>`;
  for (const key of Object.keys(selects)) {
    const el = $("#q_" + key);
    el.value = filter[key] || "";
    el.onchange = () => {
      filter[key] = el.value;
      page = 0;
      queueRows();
    };
  }
  $("#search3").value = filter.text || "";
  $("#search3").oninput = (e) => {
    filter.text = e.target.value;
    page = 0;
    queueRows();
  };
  queueRows();
}
function queueRows() {
  const machines = byId();
  const items = data.review.filter((x) => {
    const r = machines.get(x.aid),
      t = x.task;
    return (
      (!filter.change || filter.change === x.change) &&
      (!filter.priority || filter.priority === x.priority) &&
      (!filter.unit || filter.unit === r.unit) &&
      (!filter.scope || filter.scope === (x.extra ? "Proposed" : "Scored")) &&
      (!filter.stage ||
        (filter.stage === "Overdue"
          ? t && overdue(t)
          : filter.stage === (t?.stage || (x.priority ? "Unassigned" : "")))) &&
      [r.hostname, x.title, t?.owner]
        .join(" ")
        .toLowerCase()
        .includes((filter.text || "").trim().toLowerCase())
    );
  });
  const max = Math.max(1, Math.ceil(items.length / 15));
  page = Math.min(page, max - 1);
  $("#queueRows").innerHTML =
    `<div class="line"><h2>${items.length} results</h2><div class="actions">${page ? btn("Previous", "page--;queueRows()") : ""}${page + 1} / ${max}${page + 1 < max ? btn("Next", "page++;queueRows()") : ""}</div></div>` +
    reviewTable(items.slice(page * 15, page * 15 + 15));
}
function actionHistory(list) {
  return list.length
    ? `<h2>Follow-up history</h2>` +
        list
          .map(
            (x) =>
              `<div class="action3"><b>${esc(x.stage)} · ${esc(x.owner)}</b> &nbsp; Due ${esc(x.due)}<div>${esc(x.note)}</div><p>${esc(x.code)} · ${esc(x.actor)} · ${esc(x.stamp.slice(0, 19).replace("T", " "))} UTC</p></div>`,
          )
          .join("")
    : "";
}
async function reviewItem(index) {
  const x = data.review[index],
    r = byId().get(x.aid);
  const [now, old] = await Promise.all([
    api("report/" + r.id),
    r.prior_id ? api("report/" + r.prior_id) : null,
  ]);
  if (x !== data.review[index]) return;
  const evidence = (report) => {
    if (!report) return "<p>No comparable prior audit</p>";
    const y = (x.extra ? report.extra : report.checks)[x.code];
    return `<p>${esc(report.stamp.slice(0, 10))}</p><b>${y ? { pass: "Clear", hit: "Detected", unknown: "Unknown" }[y.result] : "Unavailable"}</b><div>${esc(y?.evidence)}</div>`;
  };
  const task = x.task;
  popup(
    r.hostname + " · " + x.title,
    `<div class="stack"><div class="actions">${mark(x.change)}${x.priority ? mark(x.priority) : ""}${x.extra ? "Proposed · unscored" : "Reference check"}${btn("Full report", "modal.close();go('pc/" + r.id + "')", "link")}</div>
 <div class="compare3"><div>${evidence(old)}</div><div>${evidence(now)}</div></div>
 <p>${x.change === "Unknown" ? "Collect the missing evidence before drawing conclusions." : x.change === "Cleared" ? "The later report passed this check. Confirm the change against the supporting evidence." : esc(x.fix)}</p>
 ${
   edit && x.priority
     ? `<form id="assign3" class="stack"><div class="actions"><label>Owner<input name="owner" required maxlength="80" value="${esc(task?.owner)}"></label><label>Due date<input name="due" type="date" required value="${esc(task?.due)}"></label><label>Stage<select name="stage">${options(["Assigned", "In progress", "Awaiting recheck"])}</select></label></div>
 <label>Review note<textarea name="note" required maxlength="800" rows="2" placeholder="What should be checked on the next audit?"></textarea></label><button class="primary">Save follow-up</button></form>`
     : ""
 }
 ${actionHistory(now.actions.filter((a) => a.code === x.code))}${old?.actions.some((a) => a.code === x.code) ? "<b>Previous audit</b>" + actionHistory(old.actions.filter((a) => a.code === x.code)) : ""}</div>`,
  );
  const form = $("#assign3");
  if (form) {
    form.elements.stage.value = task?.stage || "Assigned";
    form.onsubmit = async (e) => {
      e.preventDefault();
      const b = form.querySelector("button");
      b.disabled = true;
      try {
        await api("actions", {
          aid: r.id,
          code: x.code,
          ...Object.fromEntries(new FormData(form)),
        });
        await reload();
        toast("Follow-up saved");
      } finally {
        b.disabled = false;
      }
    };
  }
}
function extendedTable(r) {
  return (
    `<section class="panel flush"><div class="line"><h2>Proposed checks</h2><p>Review only · Excluded from score</p></div>` +
    table(
      ["Check", "Result", "Evidence"],
      Object.entries(r.extra).map(([key, x]) => [
        esc(r.indicator_names[key]),
        mark(
          x.result === "hit" ? "Detected" : labels[x.result],
          x.result === "hit"
            ? "P2"
            : x.result === "pass"
              ? "Cleared"
              : "Unknown",
        ),
        esc(x.evidence),
      ]),
    ) +
    "</section>" +
    (r.actions.length
      ? `<section class="panel stack">${actionHistory(r.actions)}</section>`
      : "")
  );
}
