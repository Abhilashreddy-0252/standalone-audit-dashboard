const $ = (s) => document.querySelector(s),
  main = $("main"),
  modal = $("dialog"),
  source = $("#dataset");
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (k) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        k
      ],
  );
const role = document.body.dataset.role,
  edit = role != "Viewer",
  admin = role == "Administrator";
const icon = (n) => '<i class="bi bi-' + n + '"></i>',
  btn = (txt, code, cl = "") =>
    '<button type="button" class="' +
    cl +
    '" onclick="' +
    code +
    '">' +
    txt +
    "</button>";
const opt = (x, v = x) =>
    '<option value="' + esc(v) + '">' + esc(x) + "</option>",
  options = (xs) => xs.map((x) => opt(x)).join("");
const tabs = {
  home: ["grid-1x2", "Dashboard"],
  queue: ["list-check", "Review queue"],
  analytics: ["bar-chart-line", "Analytics"],
  map: ["grid-3x3", "Posture map"],
  pcs: ["pc-display", "Computers"],
  issues: ["check2-square", "Resolutions"],
  ...(edit ? { upload: ["cloud-arrow-up", "Import audits"] } : {}),
  reports: ["file-earmark-bar-graph", "Reports"],
  ...(edit ? { letters: ["envelope-paper", "Prepare letters"] } : {}),
  ...(admin ? { settings: ["sliders", "Settings"] } : {}),
};
const colors = {
  Low: "#149e82",
  Moderate: "#f5af35",
  High: "#f37843",
  Critical: "#e34861",
  Incomplete: "#9caec4",
};
const labels = {
  hit: "Open",
  resolved: "Resolved",
  unknown: "Unknown",
  pass: "Clear",
};
const short = [
  "Phone 180d",
  "Phone 365d",
  "Antivirus",
  "Remote tools",
  "Wi-Fi connected",
  "Wi-Fi idle",
  "Local admins",
  "Connected interfaces",
  "Idle interfaces",
  "USB traces",
  "License",
  "Password length",
  "Lockout",
  "Wireless services",
  "Open shares",
  "Remote desktop",
  "AutoPlay",
];
let data,
  rows,
  params,
  units,
  view,
  filter = {},
  page = 0,
  charts = [],
  noticeTimer,
  order = "risk",
  reverse = false;
source.value = localStorage.getItem("auditV3Source") || "0";
document.body.classList.toggle("dark", localStorage.getItem("dark") == "1");
function toast(text) {
  let el = $("#toast");
  (modal.open ? modal : document.body).append(el);
  el.textContent = text;
  el.hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => (el.hidden = true), 4600);
}
async function api(path, obj, download = false) {
  let form = obj instanceof FormData;
  let r = await fetch(
    "/api/" + path + "?demo=" + source.value,
    obj
      ? {
          method: "POST",
          headers: {
            "X-CSRFToken": document.body.dataset.token,
            ...(form ? {} : { "Content-Type": "application/json" }),
          },
          body: form ? obj : JSON.stringify(obj),
        }
      : {},
  );
  if (r.status == 401) location.reload();
  if (!r.ok)
    throw Error((await r.json().catch(() => ({}))).error || "Request failed");
  if (download) {
    let a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob());
    a.download = "Audit-" + (obj.kind || "Letter") + "." + obj.format;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    toast("Download prepared");
    return;
  }
  return r.json();
}
window.addEventListener("unhandledrejection", (e) => toast(e.reason.message));
function go(id, by = {}) {
  filter = by;
  page = 0;
  if (location.hash == "#" + id) render();
  else location.hash = id;
}
function head(title, desc, actions = "") {
  main.innerHTML =
    '<div class="heading"><div><h1>' +
    esc(title) +
    "</h1><p>" +
    esc(desc) +
    '</p></div><div class="actions">' +
    actions +
    "</div></div>";
}
function popup(title, html) {
  if (modal.contains($("#toast"))) document.body.append($("#toast"));
  modal.innerHTML =
    '<div class="line"><h2>' +
    esc(title) +
    "</h2>" +
    btn(icon("x-lg"), "modal.close()") +
    "</div>" +
    html;
  if (!modal.open) modal.showModal();
}
function table(cols, body) {
  return (
    '<div class="scroll"><table><thead><tr>' +
    cols.map((x) => "<th>" + x + "</th>").join("") +
    "</tr></thead><tbody>" +
    body
      .map(
        (row) =>
          "<tr>" + row.map((x) => "<td>" + x + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table>" +
    (body.length ? "" : '<p class="empty">No matching records</p>') +
    "</div>"
  );
}
function badge(r) {
  return '<span class="pill" style="--c:' + colors[r] + '">' + r + "</span>";
}
function score(r) {
  return r.score == null
    ? "—"
    : "<b>" +
        r.score.toFixed(1) +
        '</b><span class="track"><i style="width:' +
        r.score +
        "%;background:" +
        colors[r.risk] +
        '"></i></span>';
}
function pc(r) {
  return btn(
    icon("display") + " " + esc(r.hostname),
    "go('pc/" + r.id + "')",
    "link",
  );
}
const count = (r, state) =>
  Object.values(r.checks).filter((x) => x.state == state).length;
const mean = (a) => {
  let vals = a.filter((x) => x.score != null);
  return vals.length
    ? (vals.reduce((v, x) => v + x.score, 0) / vals.length).toFixed(1)
    : "—";
};
function reload() {
  return api("dashboard").then((x) => {
    if (!localStorage.auditV3Source && !x.audits && source.value === "0") {
      source.value = "1";
      return reload();
    }
    data = x;
    rows = x.machines;
    params = x.parameters;
    units = x.units;
    render();
  });
}
function render() {
  if (!data) return;
  modal.close();
  charts.forEach((c) => c.destroy());
  charts = [];
  let [key, id] = location.hash.slice(1).split("/");
  view = key == "pc" ? "pcs" : tabs[key] ? key : "home";
  $("#place").textContent = tabs[view][1];
  $("nav").innerHTML = Object.entries(tabs)
    .map(
      ([k, [i, n]]) =>
        (["home", "upload", "settings"].includes(k)
          ? "<small>" +
            { home: "Overview", upload: "Workspace", settings: "Admin" }[k] +
            "</small>"
          : "") +
        '<a title="' +
        n +
        '" class="' +
        (k == view ? "active" : "") +
        '" href="#' +
        k +
        '" onclick="filter={};page=0;document.body.classList.remove(\'shown\')">' +
        icon(i) +
        "<span>" +
        n +
        "</span></a>",
    )
    .join("");
  if (key == "pc" && Number(id)) return individual(Number(id));
  if (view == "home") overview();
  if (view == "analytics") home();
  if (view == "queue") worklist();
  if (["pcs", "map", "issues"].includes(view)) list();
  if (view == "upload") upload();
  if (view == "reports" || view == "letters") exportsPage();
  if (view == "settings") settings();
}
const importBtn = edit
  ? btn(icon("plus-lg") + " Import audits", "go('upload')", "primary")
  : "";
function home() {
  head(
    "Audit overview",
    rows.length
      ? "Latest audit per computer · " +
          data.audits +
          (data.audits == 1 ? " audit on file" : " audits on file")
      : "Monitor computer security and review findings.",
    btn(icon("download") + " Export", "go('reports')") + importBtn,
  );
  if (!rows.length) {
    main.innerHTML +=
      '<section class="panel empty">' +
      icon("database") +
      "<h2>No audits in this workspace</h2><p>" +
      (source.value == "1"
        ? "Run the seed-demo command to load the example dataset."
        : "Import a JSON or CSV report, or explore the sample workspace.") +
      "</p>" +
      (source.value == "0"
        ? btn("View sample data", "source.value=1;source.onchange()", "primary")
        : "") +
      "</section>";
    return;
  }
  let total = (s) => rows.reduce((v, x) => v + count(x, s), 0),
    high = rows.filter((x) => ["Critical", "High"].includes(x.risk)).length;
  let cards = [
    [
      "Computers",
      rows.length,
      "pc-display",
      "pcs",
      "Across " + new Set(rows.map((x) => x.unit)).size + " directorates",
    ],
    [
      "Average score",
      mean(rows),
      "speedometer2",
      "pcs",
      rows.filter((x) => x.score != null).length + " complete assessments",
    ],
    [
      "High & critical",
      high,
      "exclamation-triangle",
      "pcs",
      Math.round((100 * high) / rows.length) + "% of computers",
    ],
    [
      "Open findings",
      total("hit"),
      "flag",
      "issues",
      total("resolved") + " marked resolved",
    ],
  ];
  main.innerHTML +=
    '<div class="cards">' +
    cards
      .map(
        ([k, v, i, t, d], n) =>
          '<button class="panel metric" onclick="go(\'' +
          t +
          "'," +
          (n == 2
            ? "{risk:'High + critical'}"
            : n == 1
              ? "{risk:'Complete'}"
              : n == 3
                ? "{state:'hit'}"
                : "{}") +
          ')"><span>' +
          k +
          "</span>" +
          icon(i) +
          "<strong>" +
          v +
          (n == 1 ? "<small> / 100</small>" : "") +
          "</strong><p>" +
          d +
          "</p></button>",
      )
      .join("") +
    "</div>" +
    '<div class="charts"><section class="panel"><div class="line"><h2>Risk distribution</h2>' +
    btn(icon("arrow-up-right"), "go('map')", "plain") +
    '</div><div class="donut"><div><canvas id="risk"></canvas><strong>' +
    rows.length +
    "<small>Computers</small></strong></div><div>" +
    Object.keys(colors)
      .map((k) =>
        btn(
          badge(k) + "<b>" + (data.distribution[k] || 0) + "</b>",
          "go(\'pcs\',{risk:\'" + k + "\'})",
          "legend",
        ),
      )
      .join("") +
    "</div></div></section>" +
    '<section class="panel"><div class="line"><h2 id="charttitle">Top findings</h2><select id="mode" aria-label="Chart">' +
    options([
      "Open findings",
      "Monthly trend",
      "Directorates",
      "Score ranges",
      "Operating systems",
      "Resolutions",
      "Issue exposure",
    ]) +
    '</select></div><div class="plot"><canvas id="detail"></canvas></div></section></div>' +
    '<section class="panel flush"><div class="line"><h2>Computers to review</h2>' +
    btn("View all " + icon("arrow-right"), "go('pcs')", "link") +
    "</div>" +
    machineTable(
      [...rows].sort((a, b) => count(b, "hit") - count(a, "hit")).slice(0, 6),
    ) +
    "</section>";
  charts.push(
    new Chart($("#risk"), {
      type: "doughnut",
      data: {
        labels: Object.keys(colors),
        datasets: [
          {
            data: Object.keys(colors).map((k) => data.distribution[k] || 0),
            backgroundColor: Object.values(colors),
            borderWidth: 2,
            borderColor: getComputedStyle(document.body).getPropertyValue(
              "--paper",
            ),
          },
        ],
      },
      options: {
        cutout: "76%",
        plugins: { legend: { display: false } },
        onClick: (e, a) => {
          if (a.length) go("pcs", { risk: Object.keys(colors)[a[0].index] });
        },
      },
    }),
  );
  $("#mode").onchange = plot;
  plot();
}
function plot() {
  if (charts.length > 1) charts.pop().destroy();
  let m = $("#mode").selectedIndex,
    pairs = [],
    line = m == 1;
  $("#charttitle").textContent = [
    "Top findings",
    "Average score",
    "Average score",
    "Score distribution",
    "Platform mix",
    "Finding status",
    "Exposure (%)",
  ][m];
  if (!m)
    pairs = params
      .map((p, i) => [
        short[i],
        rows.filter((r) => r.checks[p.code].state == "hit").length,
        { issue: p.code, state: "hit" },
      ])
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5);
  if (m == 1)
    pairs = [...new Set(data.timeline.map((x) => x.stamp.slice(0, 7)))]
      .sort()
      .map((k) => [
        k,
        mean(data.timeline.filter((r) => r.stamp.startsWith(k))),
        { month: k },
      ]);
  if (m == 2 || m == 4) {
    let key = m == 2 ? "unit" : "os";
    pairs = [...new Set(rows.map((x) => x[key]))].map((k) => {
      let a = rows.filter((x) => x[key] == k);
      return [k, m == 2 ? mean(a) : a.length, { [key]: k }];
    });
  }
  if (m == 3)
    pairs = [0, 20, 40, 60, 80].map((n) => [
      n + "–" + (n == 80 ? "100" : "<" + (n + 20)),
      rows.filter((r) => r.score != null && r.score >= n && r.score < n + 20)
        .length,
      { range: n },
    ]);
  if (m == 5)
    pairs = ["hit", "resolved"].map((s) => [
      labels[s],
      rows.reduce((v, x) => v + count(x, s), 0),
      { state: s },
    ]);
  if (m == 6)
    pairs = params
      .map((p, i) => {
        let valid = rows.filter((r) => r.checks[p.code].result != "unknown");
        return [
          short[i],
          valid.length
            ? Math.round(
                (1000 *
                  valid.filter((r) => r.checks[p.code].result == "hit")
                    .length) /
                  valid.length,
              ) / 10
            : null,
          { issue: p.code },
        ];
      })
      .filter((x) => x[1] != null)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5);
  let color = getComputedStyle(document.body).getPropertyValue("--muted");
  charts.push(
    new Chart($("#detail"), {
      type: line ? "line" : "bar",
      data: {
        labels: pairs.map((x) => x[0]),
        datasets: [
          {
            data: pairs.map((x) => (x[1] == "—" ? null : x[1])),
            backgroundColor: line ? "#2563eb15" : "#407bf2",
            borderColor: "#2563eb",
            fill: line,
            tension: 0.32,
            borderRadius: 5,
            maxBarThickness: 17,
          },
        ],
      },
      options: {
        indexAxis: line ? "x" : "y",
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            grid: { color: "#95a6bf25" },
            ticks: { color, precision: 0 },
            beginAtZero: true,
          },
          y: { grid: { display: false }, ticks: { color }, beginAtZero: true },
        },
        onClick: (e, a) => {
          if (a.length)
            go(m >= 5 || !m ? "issues" : "pcs", pairs[a[0].index][2]);
        },
      },
    }),
  );
}
function machineTable(a) {
  return table(
    ["Computer", "Directorate", "Audit date", "Score", "Risk", "Open", ""],
    a.map((r) => [
      pc(r),
      esc(r.unit),
      esc(r.stamp.slice(0, 10)),
      score(r),
      badge(r.risk),
      r.checks ? count(r, "hit") : "—",
      btn(icon("chevron-right"), "go('pc/" + r.id + "')", "plain"),
    ]),
  );
}
function list() {
  head(
    tabs[view][1],
    view == "map"
      ? "Select a cell to inspect its evidence."
      : view == "issues"
        ? "Review findings from the latest audits."
        : "Select a computer for its full report and audit history.",
    view == "issues" ? btn("Activity history", "activity()") : importBtn,
  );
  main.innerHTML +=
    '<section class="panel flush"><div class="tools"><input id="search" placeholder="Search name, IP, serial, unit" aria-label="Search computers"><select id="unit">' +
    opt("All directorates", "") +
    options(units) +
    '</select><select id="riskfilter">' +
    opt("All risk levels", "") +
    options([...Object.keys(colors), "High + critical", "Complete"]) +
    '</select><select id="sort">' +
    options([
      "Risk first",
      "Computer name",
      "Latest audit",
      "Score descending",
    ]) +
    "</select>" +
    (view == "issues"
      ? '<select id="state">' +
        opt("All findings", "") +
        opt("Open", "hit") +
        opt("Resolved", "resolved") +
        "</select>"
      : "") +
    btn("Clear", "filter={};page=0;list()") +
    '</div><div id="grid"></div></section>';
  $("#unit").value = filter.unit || "";
  $("#riskfilter").value = filter.risk || "";
  if ($("#state")) $("#state").value = filter.state || "";
  document.querySelectorAll(".tools input,.tools select").forEach(
    (x) =>
      (x.oninput = () => {
        page = 0;
        draw();
      }),
  );
  draw();
}
function draw() {
  let query = $("#search").value.toLowerCase(),
    u = $("#unit").value,
    risk = $("#riskfilter").value,
    sort = $("#sort").selectedIndex;
  let a = (filter.month ? data.timeline : rows).filter(
    (r) =>
      (!filter.month || r.stamp.startsWith(filter.month)) &&
      (!filter.os || r.os == filter.os) &&
      (filter.range == null ||
        (r.score != null &&
          r.score >= filter.range &&
          r.score < filter.range + 20)) &&
      (!u || r.unit == u) &&
      (!risk ||
        risk == r.risk ||
        (risk == "Complete" && r.score != null) ||
        (risk == "High + critical" && ["Critical", "High"].includes(r.risk))) &&
      [r.hostname, r.ip, r.serial, r.unit]
        .join(" ")
        .toLowerCase()
        .includes(query),
  );
  a.sort(
    (x, y) =>
      [
        (x.score ?? 101) - (y.score ?? 101),
        x.hostname.localeCompare(y.hostname),
        y.stamp.localeCompare(x.stamp),
        (y.score ?? -1) - (x.score ?? -1),
      ][sort],
  );
  if (view == "issues")
    a = a.flatMap((r) =>
      params
        .filter(
          (p) =>
            (!filter.issue || filter.issue == p.code) &&
            r.checks[p.code].result == "hit" &&
            (!$("#state").value || $("#state").value == r.checks[p.code].state),
        )
        .map((p) => [r, p, r.checks[p.code]]),
    );
  let subset = a.slice(page * 12, page * 12 + 12),
    html = "";
  if (view == "pcs") html = machineTable(subset);
  if (view == "map")
    html =
      '<div class="key"> ' +
      Object.keys(labels)
        .map((s) => '<span class="tag ' + s + '">' + labels[s] + "</span>")
        .join(" ") +
      "</div>" +
      table(
        [
          "Computer",
          "Score",
          ...params.map(
            (p, i) =>
              '<abbr title="' +
              esc(p.title) +
              " · " +
              a.filter((r) => r.checks[p.code].state == "hit").length +
              ' open">' +
              [
                "P180",
                "P365",
                "AV",
                "Rmt",
                "WiC",
                "WiE",
                "Adm",
                "IfC",
                "IfI",
                "USB",
                "Lic",
                "Pwd",
                "Lck",
                "Svc",
                "Shr",
                "RDP",
                "AP",
              ][i] +
              "</abbr>",
          ),
          "IP",
          "Serial",
          "Directorate",
          "Audit date",
        ],
        subset.map((r) => [
          pc(r),
          r.score ?? "—",
          ...params.map((p) => {
            let v = r.checks[p.code];
            return (
              '<button class="cell ' +
              v.state +
              '" title="' +
              esc(p.title) +
              " · " +
              labels[v.state] +
              '" onclick="inspect(' +
              r.id +
              ",'" +
              p.code +
              "')\">" +
              { hit: "!", pass: "✓", resolved: "R", unknown: "?" }[v.state] +
              "</button>"
            );
          }),
          esc(r.ip),
          esc(r.serial),
          esc(r.unit),
          esc(r.stamp),
        ]),
      );
  if (view == "issues")
    html = table(
      ["Computer", "Finding", "Weight", "Status", ""],
      subset.map(([r, p, v]) => [
        pc(r),
        esc(p.title),
        v.weight,
        '<span class="tag ' + v.state + '">' + labels[v.state] + "</span>",
        btn("Review", "inspect(" + r.id + ",'" + p.code + "')"),
      ]),
    );
  $("#grid").innerHTML =
    (filter.month || filter.issue || filter.os || filter.range != null
      ? '<p class="key">Filtered by ' +
        esc(
          filter.month ||
            filter.issue ||
            filter.os ||
            "scores from " + filter.range,
        ) +
        "</p>"
      : "") +
    html +
    '<div class="line"><p>' +
    a.length +
    " results · Page " +
    (page + 1) +
    " of " +
    Math.max(1, Math.ceil(a.length / 12)) +
    "</p><div>" +
    (page ? btn("Previous", "page--;draw()") : "") +
    (a.length > (page + 1) * 12 ? btn("Next", "page++;draw()") : "") +
    "</div></div>";
}
async function activity() {
  let h = await api("resolutions");
  popup(
    "Resolution history",
    table(
      ["Date", "Computer", "Check", "User", "Action", "Note"],
      h.map((x) => [
        esc(x.stamp),
        esc(x.hostname),
        esc(x.code),
        esc(x.name),
        x.resolved ? "Resolved" : "Reopened",
        esc(x.note),
      ]),
    ),
  );
}
async function inspect(id, k) {
  let r = await api("report/" + id),
    x = r.checks[k],
    p = params.find((q) => q.code == k);
  popup(
    p.title,
    '<div class="stack"><p>' +
      esc(r.hostname) +
      " · " +
      r.stamp +
      " · Weight " +
      x.weight +
      " · " +
      labels[x.state] +
      '</p><div class="well">' +
      esc(x.evidence) +
      "</div><p>" +
      esc(p.fix) +
      "</p>" +
      r.history
        .filter((v) => v.code == k)
        .map(
          (v) =>
            "<div>" +
            esc(v.name) +
            " · " +
            esc(v.stamp) +
            " · " +
            (v.resolved ? "Resolved" : "Reopened") +
            "<p>" +
            esc(v.note) +
            "</p></div>",
        )
        .join("") +
      (x.result == "hit" && edit
        ? '<form class="stack" id="resolve"><label>Action taken or reason<textarea name="note" required maxlength="1000"></textarea></label><button class="primary">' +
          (x.resolved ? "Reopen finding" : "Mark resolved") +
          "</button></form>"
        : "") +
      "</div>",
  );
  if ($("#resolve"))
    $("#resolve").onsubmit = async (e) => {
      e.preventDefault();
      await api("resolutions", {
        finding_id: x.id,
        resolved: !x.resolved,
        note: e.target.note.value,
      });
      modal.close();
      await reload();
      toast("Resolution history updated");
    };
}
async function individual(id) {
  let r = await api("report/" + id);
  if (location.hash !== "#pc/" + id) return;
  if (r.demo != (source.value == "1")) return go("pcs");
  let hist = await api("audit-history/" + r.machine_id);
  head(
    r.hostname,
    [r.unit, r.serial, r.ip, r.os].join(" · "),
    btn("Computers", "go('pcs')") +
      btn("Download PDF", "report(" + id + ")", "primary"),
  );
  main.innerHTML +=
    '<section class="panel"><div class="line"><h2>' +
    score(r) +
    " " +
    badge(r.risk) +
    '</h2><select id="history">' +
    hist.map((x) => opt(x.stamp + " · " + x.risk, x.id)).join("") +
    "</select></div><p>" +
    r.coverage +
    "/17 checks evaluated · " +
    r.deducted +
    " of " +
    r.possible +
    " evaluated weight flagged · Policy v" +
    r.snapshot.version +
    " · " +
    r.source +
    '</p></section><section class="panel flush"><div class="line"><h2>Audit checks</h2><p>Open a check for evidence and history</p></div>' +
    table(
      ["Check", "Weight", "State", "Evidence"],
      params.map((p) => {
        let x = r.checks[p.code];
        return [
          btn(esc(p.title), "inspect(" + id + ",'" + p.code + "')", "link"),
          x.weight,
          '<span class="tag ' + x.state + '">' + labels[x.state] + "</span>",
          esc(x.evidence.slice(0, 120)),
        ];
      }),
    ) +
    "</section>" +
    extendedTable(r) +
    '<section class="panel stack"><h2>Collected data</h2><div class="actions"><select id="section">' +
    Object.entries(r.tables)
      .map(([k, v]) => opt(k + " (" + v.length + ")", k))
      .join("") +
    '</select><input id="find" placeholder="Filter rows"></div><div id="records"></div></section>';
  $("#history").value = id;
  $("#history").onchange = (e) => go("pc/" + e.target.value);
  let show = () => {
    let a = r.tables[$("#section").value],
      keys = [...new Set(a.flatMap((x) => Object.keys(x)))];
    $("#records").innerHTML = table(
      keys.map(esc),
      a
        .filter((x) =>
          JSON.stringify(x)
            .toLowerCase()
            .includes($("#find").value.toLowerCase()),
        )
        .map((x) =>
          keys.map((k) =>
            esc(typeof x[k] == "object" ? JSON.stringify(x[k]) : x[k]),
          ),
        ),
    );
  };
  $("#section").onchange = $("#find").oninput = show;
  show();
}
function report(audit) {
  return api(
    "reports/generate",
    { kind: "Individual", audit, format: "pdf" },
    true,
  );
}
function upload() {
  head("Import audits", "New reports are always saved to Imported data.");
  main.innerHTML +=
    '<section class="panel stack"><div class="actions"><select id="kind"><option>JSON</option><option>CSV</option></select><input id="dept" placeholder="Directorate (optional)" list="units"><datalist id="units">' +
    options(units) +
    '</datalist><label>Override audit date <input type="date" id="when"></label></div><label class="drop">' +
    icon("cloud-arrow-up") +
    '<h2>Drop reports here or choose files</h2><p>Up to 12 MB per file and 32 MB per batch. Select one computer and audit period per CSV group.</p><input id="files" type="file" multiple accept=".json"></label><div class="actions">' +
    btn("Preview", "sendFiles(true)") +
    '<button class="primary" id="send" disabled>Import verified selection</button><progress hidden></progress></div><div id="results" aria-live="polite"></div></section>';
  let pick = $("#files"),
    drop = $(".drop");
  $(".panel").oninput = () => ($("#send").disabled = true);
  $("#kind").onchange = (e) => {
    pick.value = "";
    pick.accept = e.target.value == "CSV" ? ".csv" : ".json";
  };
  drop.ondragover = (e) => e.preventDefault();
  drop.ondrop = (e) => {
    e.preventDefault();
    pick.files = e.dataTransfer.files;
    $("#send").disabled = true;
  };
  $("#send").onclick = () => sendFiles(false);
}
async function sendFiles(preview) {
  let form = new FormData(),
    csv = $("#kind").value == "CSV";
  for (let f of $("#files").files) form.append("files", f);
  form.append("directorate", $("#dept").value);
  form.append("audit_date", $("#when").value);
  form.append("preview", preview ? "1" : "0");
  let bar = $("progress");
  bar.hidden = false;
  $("#send").disabled = true;
  try {
    let { results } = await api(csv ? "upload-csv" : "upload", form);
    if (!preview) {
      source.value = "0";
      localStorage.auditV3Source = "0";
      data = await api("dashboard");
      rows = data.machines;
      units = data.units;
      params = data.parameters;
    }
    $("#results").innerHTML =
      "<p>" +
      ["preview", "inserted", "duplicate", "failed"]
        .map((s) => results.filter((x) => x.status == s).length + " " + s)
        .join(" · ") +
      "</p>" +
      table(
        ["File", "Status", "Details"],
        results.map((x) => [
          esc(x.file),
          x.status,
          esc(
            x.message ||
              (x.hostname
                ? x.hostname + " · " + x.stamp + " · " + x.sections.join(", ")
                : x.risk || "Already in database"),
          ),
        ]),
      ) +
      (preview ? "" : btn("Open dashboard", "go('home')", "primary"));
    $("#send").disabled =
      !preview || !results.some((x) => x.status == "preview");
  } finally {
    bar.hidden = true;
  }
}
function exportsPage() {
  let letter = view == "letters",
    eligible = letter
      ? rows.filter((r) => r.checks.phone_180.result == "hit")
      : rows;
  head(
    letter ? "Prepare letters" : "Reports",
    letter
      ? "Review smartphone connections within 180 days. Downloads stay local."
      : "Export the selected workspace as a document or spreadsheet.",
  );
  main.innerHTML +=
    '<form class="panel stack formbox" id="output">' +
    (letter
      ? ""
      : '<label>Report type<select id="kind">' +
        options([
          "Inventory",
          "Directorate",
          "Findings",
          "Resolutions",
          "Review queue",
          "History",
          "Individual",
        ]) +
        "</select></label>") +
    '<label id="unitbox">Directorate<select id="unit">' +
    opt("All directorates", "") +
    options(units) +
    '</select></label><label id="auditbox">Computer and audit date<select id="audit"></select></label>' +
    (letter
      ? '<label>Reference number<input id="reference" maxlength="80" required></label><label>Letter body<textarea id="body" rows="6" maxlength="4000" required>Please review the recorded smartphone connection, confirm whether it was authorized and document any corrective action taken.</textarea></label>'
      : "") +
    '<label>File format<select id="format">' +
    options(letter ? ["PDF", "DOCX"] : ["PDF", "XLSX", "CSV"]) +
    '</select></label><div class="actions">' +
    (letter ? btn("Preview", "previewLetter()") : "") +
    '<button id="export" class="primary">Download</button></div><p id="help"></p></form>';
  function change() {
    let single = letter || $("#kind").value == "Individual",
      u = $("#unit").value;
    $("#auditbox").hidden = !single;
    let a = (
      single ? data.timeline.filter((x) => !letter || x.phone) : eligible
    ).filter((x) => !u || u == x.unit);
    $("#audit").innerHTML = a
      .map((r) => opt(r.hostname + " · " + r.stamp + " · " + r.unit, r.id))
      .join("");
    $("#export").disabled = single && !a.length;
    $("#help").textContent =
      single && !a.length
        ? "No matching computer in this selection."
        : "Individual reports and letters use the selected audit. History includes all audits.";
  }
  $("#unit").onchange = change;
  if (!letter) $("#kind").onchange = change;
  change();
  $("#output").onsubmit = (e) => {
    e.preventDefault();
    api(
      (letter ? "letters" : "reports") + "/generate",
      {
        kind: letter ? "Letter" : $("#kind").value,
        audit: Number($("#audit").value),
        unit: $("#unit").value,
        format: $("#format").value.toLowerCase(),
        reference: $("#reference")?.value,
        text: $("#body")?.value,
      },
      true,
    );
  };
}
async function previewLetter() {
  if (!$("#audit").value) return toast("No eligible report");
  let r = await api("report/" + $("#audit").value);
  popup(
    "Smartphone connection review",
    '<div class="stack">' +
      [
        data.policy.organization,
        "Reference " + $("#reference").value,
        "To the head of " + r.unit,
        r.hostname + " · " + r.serial + " · " + r.stamp,
        r.checks.phone_180.evidence,
        $("#body").value,
        "Authorized signatory",
      ]
        .map((t) => "<div>" + esc(t) + "</div>")
        .join("") +
      "</div>",
  );
}
async function settings() {
  let s = await api("settings"),
    cfg = data.policy,
    roles = ["Administrator", "Auditor", "Viewer"];
  head(
    "Settings",
    "Policy v" +
      cfg.version +
      " · Changes apply to future imports. Existing scores stay unchanged.",
  );
  main.innerHTML +=
    '<form id="policy" class="panel stack"><h2>Scoring and reports</h2><label>Organization<input id="org" value="' +
    esc(cfg.organization) +
    '" required></label><div class="params">' +
    cfg.thresholds
      .map(
        (v, i) =>
          "<label>" +
          ["High", "Moderate", "Low"][i] +
          ' starts at<input type="number" value="' +
          v +
          '" class="cut"></label>',
      )
      .join("") +
    '</div><h2>Rule weights</h2><div class="params">' +
    params
      .map(
        (p, i) =>
          '<label title="' +
          esc(p.title) +
          '">' +
          short[i] +
          '<input type="number" min="1" max="1000" required id="' +
          p.code +
          '" value="' +
          p.weight +
          '"></label>',
      )
      .join("") +
    '</div><button class="primary">Save new policy</button></form>' +
    '<section class="panel stack"><h2>Directorates</h2><p>' +
    units.map(esc).join(" · ") +
    '</p><form class="actions" id="adddir"><input name="unit" required placeholder="New directorate"><button>Add</button></form></section>' +
    '<section class="panel stack"><h2>User access</h2><form class="actions" id="adduser"><input name="username" required placeholder="Username"><input type="password" required minlength="12" name="password" placeholder="12+ characters"><select name="role">' +
    options(roles.slice().reverse()) +
    "</select><button>Create user</button></form>" +
    table(
      ["Name", "Role", "Active", ""],
      s.users.map((x) => [
        esc(x.name),
        '<select id="r' +
          x.id +
          '">' +
          roles
            .map(
              (r) =>
                "<option " +
                (x.role == r ? "selected" : "") +
                ">" +
                r +
                "</option>",
            )
            .join("") +
          "</select>",
        '<input type="checkbox" id="a' +
          x.id +
          '" ' +
          (x.active ? "checked" : "") +
          ">",
        x.id == document.body.dataset.uid
          ? "You"
          : btn("Update", "updateUser(" + x.id + ")"),
      ]),
    ) +
    '</section><section class="panel stack"><h2>Recent activity</h2>' +
    table(
      ["UTC", "Account", "Action", "Details"],
      s.logs.map((x) => [
        esc(x.stamp),
        esc(x.actor),
        esc(x.action),
        esc(JSON.stringify(x.detail)),
      ]),
    ) +
    "</section>";
  $("#policy").onsubmit = (e) => {
    e.preventDefault();
    setting({
      action: "policy",
      organization: $("#org").value,
      thresholds: [...document.querySelectorAll(".cut")].map((x) => +x.value),
      weights: Object.fromEntries(
        params.map((p) => [p.code, +$("#" + p.code).value]),
      ),
    });
  };
  $("#adddir").onsubmit = (e) => {
    e.preventDefault();
    setting({ action: "directory", name: e.target.unit.value });
  };
  $("#adduser").onsubmit = (e) => {
    e.preventDefault();
    setting({
      action: "user",
      name: e.target.username.value,
      password: e.target.password.value,
      role: e.target.role.value,
    });
  };
}
function updateUser(id) {
  setting({
    action: "update",
    id,
    role: $("#r" + id).value,
    active: $("#a" + id).checked,
  });
}
async function setting(obj) {
  await api("settings", obj);
  await reload();
  toast("Settings saved");
}
$("#menu").onclick = () => document.body.classList.toggle("shown");
$("#collapse").onclick = () => document.body.classList.toggle("compact");
$("#theme").onclick = () => {
  localStorage.dark = document.body.classList.toggle("dark") ? "1" : "0";
  if (["home", "analytics"].includes(view)) render();
};
source.onchange = () => {
  localStorage.auditV3Source = source.value;
  filter = {};
  page = 0;
  history.replaceState(null, "", "#home");
  reload();
};
window.onhashchange = () => {
  if (!["#pcs", "#issues", "#map", "#queue"].includes(location.hash))
    filter = {};
  window.scrollTo(0, 0);
  if (data) render();
};
reload();
