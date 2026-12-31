"use strict";
const $ = (s) => document.querySelector(s);
const token = $('meta[name="relay-token"]').content;
const icons = {
  moon: "M21 13A9 9 0 1 1 11 3 7 7 0 0 0 21 13Z",
  sun: "M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0",
  plus: "M12 5v14M5 12h14",
  search: "M16.5 16.5 21 21 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0",
  panel: "M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2M9 4v16",
  right: "m9 6 6 6-6 6",
  down: "m6 9 6 6 6-6",
  upRight: "M6 18 18 6M7 6h11v11",
  refresh: "M20.5 11A8.5 8.5 0 0 0 6 6L3 9m0-6v6h6M3.5 13A8.5 8.5 0 0 0 18 18l3-3m0 6v-6h-6",
  replay: "M3 11a9 9 0 1 1 2 7M3 4v7h7",
  close: "m6 6 12 12M6 18 18 6",
  pause: "M8 5v14M16 5v14",
  play: "M6 4v16l13-8z",
  check: "m5 12 4.5 4.5L19 7",
  goal: "M20 12A8 8 0 1 1 12 4M16 12a4 4 0 1 1-4-4m0 4 9-9m-4 4V3m0 4h4",
  folder: "M2.5 6a2 2 0 0 1 2-2h5l2.5 3h7.5a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2z",
  demo: "M9 3h6M10 3v6l-6 10q-1 2 2 2h12q3 0 2-2L14 9V3M8 14h8",
  power: "M12 2v10M6.5 5.5a9 9 0 1 0 11 0",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4.5 2.6Q12 12.5 12 14m0 3v.1",
  swap: "M3 8h17l-4-4M21 16H4l4 4",
  clock: "M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0M12 6v6l4 2",
  history: "M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l3 2",
  doc: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h4",
  box: "m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5",
  pin: "M15 3 21 9l-3 1-5 5-1 5-8-8 5-1 5-5zM8 16l-5 5",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3",
  verify: "m12 2 8 3v6c0 5-4 9-8 11-4-2-8-6-8-11V5zM8 12l3 3 5-6",
  copy: "M8 8h12v13H8zM4 16V3h12",
  warn: "M12 8v5m0 4v.1M12 2 1.5 21h21z",
  info: "M12 11v6m0-10v.1M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  edit: "m4 16 13-13 4 4L8 20l-5 1zM14 6l4 4",
  log: "M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1",
  save: "M4 3h13l4 4v14H3V3zM8 3v6h8V3M8 21v-8h8v8",
  bolt: "m13 2-9 12h7l-1 8 10-13h-7z",
};
function ic(name, n = 17) {
  return `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name] || icons.info}"/></svg>`;
}
function logo(k, size = 23) {
  let body =
    k === "claude"
      ? Array.from(
          { length: 12 },
          (_, i) =>
            `<path transform="rotate(${i * 30} 20 20)" d="M18.6 20 17.7 ${i % 2 ? 1 : 3} 21 ${i % 2 ? 1 : 2} 21.5 20Z" fill="#D9744C"/>`,
        ).join("")
      : '<rect x="2" y="2" width="36" height="36" rx="11" fill="#172230"/><path d="m10 13 7 7-7 7M20 27h10" fill="none" stroke="#fff" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round"/>';
  return `<svg width="${size}" height="${size}" viewBox="0 0 40 40" aria-hidden="true">${body}</svg>`;
}
document.querySelectorAll("[data-icon]").forEach((x) => (x.innerHTML = ic(x.dataset.icon, 18)));
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>'"]/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[c],
  );
const names = { claude: "Claude Code", codex: "Codex" },
  other = (k) => (k === "claude" ? "codex" : "claude");
const stages = {
  draft: "草稿",
  running: "执行中",
  stopping: "停止中",
  waiting: "等待重置",
  paused: "已暂停",
  check: "待验收",
  done: "已完成",
};
const states = {
  ready: "已登录",
  login: "未登录",
  checking: "检查中",
  missing: "未安装",
  unknown: "状态未知",
  offline: "模拟",
};
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('[data-do="theme"]').innerHTML = ic(theme === "dark" ? "sun" : "moon", 18);
}
setTheme(localStorage.getItem("relay-theme") || "light");
const outcomes = {
  running: "执行中",
  quota: "额度用尽",
  stopped: "已停止",
  note: "新增决定",
  rate: "临时限流",
  ok: "已返回",
  incomplete: "无最终答复",
  auth: "登录失效",
  network: "网络中断",
  permission: "权限不足",
  timeout: "超时",
  interrupted: "意外退出",
  error: "客户端错误",
  isolation: "启动失败",
};
const scenarios = {
  quota: "额度耗尽后接力",
  both: "双方额度耗尽",
  crash: "进程突然中断",
  rate: "临时限流",
};
const fmt = (ts, date = false) =>
  new Date(ts * 1000).toLocaleString("zh-CN", {
    ...(date ? { month: "2-digit", day: "2-digit" } : {}),
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
const btn = (op, label, icon = "", cls = "btn", attr = "") =>
  `<button type="button" data-do="${op}" class="${cls}" ${attr}>${icon ? ic(icon) : ""}${label}</button>`;
let current = location.hash.slice(1),
  state,
  version = "",
  tab = "overview",
  modal = "",
  busy = false,
  polling = 0,
  stopped = false,
  toastTimer;
const dialog = $("#modal");
function toast(message) {
  (dialog.open ? dialog : document.body).appendChild($("#toast"));
  clearTimeout(toastTimer);
  $("#toast").hidden = false;
  $("#toast").textContent = message;
  toastTimer = setTimeout(() => ($("#toast").hidden = true), 4300);
}
async function api(op, params = {}) {
  const r = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Relay": token },
    body: JSON.stringify({ op, id: current, ...params }),
  });
  const d = await r.json();
  if (!r.ok) throw Error(d.error || "本地请求失败");
  return d;
}
function selectTask(id) {
  current = id;
  version = "";
  tab = "overview";
  history.replaceState(null, "", "#" + id);
  document.body.classList.remove("menu");
  window.scrollTo(0, 0);
}
async function update(force = false) {
  if (stopped) return;
  const req = ++polling;
  try {
    const data = await api("state", { version: force ? "" : version });
    if (req !== polling) return;
    $("#connect").textContent = "本地服务在线";
    $(".connection").classList.remove("offline");
    if (data.same) return;
    state = data;
    version = data.version;
    if (current !== data.task.id) selectTask(data.task.id);
    renderTasks();
    showProviders();
    render();
    if (modal === "clients") clients();
  } catch (e) {
    if (req !== polling) return;
    $("#connect").textContent = "连接中断";
    $(".connection").classList.add("offline");
    if (!state) $("#page").textContent = "连接失败，请重新打开接力台并刷新。";
    if (force) toast(e.message);
  }
}
function renderTasks() {
  const q = $("#search").value.trim().toLowerCase();
  $("#tasks").innerHTML =
    state.items
      .filter((t) => t.title.toLowerCase().includes(q))
      .map(
        (t) => `
 <button data-do="task" data-id="${t.id}" class="task ${t.id === current ? "selected" : ""}" title="${esc(t.title)}">
 ${ic(t.demo ? "demo" : "folder", 18)}<span>${esc(t.title)}</span>${t.demo ? "<small>演练</small>" : `<i class="dot ${t.stage}"></i>`}</button>`,
      )
      .join("") || '<p class="muted">未找到任务</p>';
}
function showProviders() {
  if (state.offline) {
    const createButton = $("aside .new");
    createButton.dataset.do = "scenarios";
    createButton.innerHTML = ic("demo", 18) + "选择演练";
    $('.connections [data-do="refresh"]').hidden = true;
  }
  $('.connections [data-do="refresh"]').classList.toggle("spin", state.probing);
  $("#providers").innerHTML = Object.entries(state.clients)
    .map(
      ([k, c]) =>
        `<button data-do="clients" class="client">${logo(k)}${names[k]}<small class="${c.state}"><i class="dot"></i>${states[c.state]}</small></button>`,
    )
    .join("");
}
function flow(t) {
  const recent = state.runs.slice(0, t.attempts);
  let first = recent.at(-1)?.provider || t.first;
  const last = (k) => recent.find((r) => r.provider === k);
  function node(k) {
    const r = last(k);
    let s = r
      ? r.role === "review" && r.outcome === "ok"
        ? "已复核"
        : outcomes[r.outcome] || "已停止"
      : k === first
        ? "首选模型"
        : t.auto
          ? "备用模型"
          : "手动接手";
    let tone = r?.outcome || "";
    if (k === t.active && t.stage === "stopping") s = "正在停止";
    if (k === (t.wait_for || t.active) && t.stage === "waiting") s = "等待重置";
    if (!t.demo && !r && state.clients[k].state !== "ready") s = states[state.clients[k].state];
    return `<div class="model ${tone}"><div class="avatar ${k}">${logo(k, 34)}</div><div><strong>${names[k]}</strong><div class="modelStatus"><i class="dot"></i>${s}</div></div></div>`;
  }
  const switched = t.swaps > 0,
    review = t.role === "review";
  let text = review
    ? "交叉复核"
    : switched
      ? `已接力 ${t.swaps} 次`
      : t.auto
        ? "自动接力"
        : "手动接力";
  let reversed = (review || switched) && t.active === first;
  return `<section class="card flow">
   <div class="card-head"><h3>${ic("swap", 19)}模型接力</h3>${state.runs.length ? btn("package", "查看交接包" + ic("upRight", 15), "", "link") : '<span class="muted">等待启动</span>'}</div>
   <div class="diagram ${t.stage === "running" ? "moving" : ""}">${node(first)}
    <div class="bridge ${reversed ? "reverse" : ""} ${switched || review ? "linked" : ""}"><div class="line"></div><div class="bridgeIcon">${ic(review ? "verify" : "arrow", 18)}</div><span>${text}</span></div>
    ${node(other(first))}</div>
   <div class="flowBottom">${ic("lock", 15)}<span>${t.sent === t.rev ? "已传入目标、约束和验收条件" : t.sent ? "新决定等待传入" : "原始目标已保存"}</span><small>版本 ${t.rev}</small><span class="grow"></span><span>${t.attempts} 轮执行</span></div>
 </section>`;
}
function timeline(t, all = false) {
  const types = {
    goal: "pin",
    start: "play",
    point: "save",
    quota: "bolt",
    swap: "swap",
    ok: "check",
    pause: "pause",
    clock: "clock",
  };
  return `<div class="events">${t.events
    .slice(all ? 0 : -7)
    .reverse()
    .map(
      (e) => `<div class="event ${e.kind}"><div class="stamp">${ic(types[e.kind], 14)}</div>
 <div><div class="evtTop"><b>${esc(e.title)}</b><time>${fmt(e.at, all)}</time></div><p>${esc(e.info)}</p></div></div>`,
    )
    .join("")}</div>`;
}
function parts(sets) {
  return sets
    .map(([a, b]) => `<div class="part"><span>${a}</span><p>${esc(b || "未设置")}</p></div>`)
    .join("");
}
function overview(t) {
  const progress = t.point;
  const result = t.result
    ? `<div class="delivery"><h4>${ic("check", 17)}${t.stage === "check" || t.stage === "done" ? "交付结果" : "上次答复"}<small>${names[t.author]}</small></h4><p>${esc(t.result)}</p></div>`
    : "";
  const review = t.review
    ? `<div class="delivery"><h4>${ic("verify")}复核意见 · ${names[t.reviewer]}</h4><p>${esc(t.review)}</p></div>`
    : "";
  const notes = t.changes
    .map(
      (note) =>
        `<div class="decision"><b>版本 ${note.version} · ${note.version > t.sent ? "待传入" : "已传入"}</b><p>${esc(note.text)}</p></div>`,
    )
    .join("");
  return `${result}${review}<div class="goal-list">${parts([
    ["原始目标", t.goal],
    ["约束条件", t.limits],
    ["验收标准", t.accept],
  ])}${notes}</div>`;
}
function progress(t) {
  return `<div class="goal-list">${parts([
    ["已完成", t.point.done],
    ["下一步", t.point.next],
    ["依据", t.point.evidence],
    ["涉及文件", t.files.join("\n") || "暂无文件记录"],
    ["工具调用", t.tools + " 次已结束"],
  ])}</div><p class="hint">进度来自模型主动报告。已记录的文件可能尚未写完，接手前需要核实。</p>`;
}
function records() {
  return (
    state.runs
      .map(
        (r) => `<button class="run" data-do="history" data-run="${r.id}">${logo(r.provider, 26)}
 <div><b>${names[r.provider]} · ${r.role === "review" ? "复核" : "执行"}</b><small>${fmt(r.started, true)} · 版本 ${r.rev}${r.delivered ? "" : " · 未确认送达"}</small></div>
 <span>${outcomes[r.outcome] || "异常"}</span>${ic("right", 15)}</button>`,
      )
      .join("") || '<div class="blank">暂无执行记录</div>'
  );
}
function controls(t) {
  if (["running", "waiting", "stopping"].includes(t.stage))
    return btn(
      "stop",
      t.stage === "stopping" ? "正在停止" : t.stage === "waiting" ? "取消等待" : "暂停执行",
      "pause",
      "btn",
      t.stage === "stopping" ? "disabled" : "",
    );
  const accept =
    t.stage === "check" ? btn("complete", "确认完成", "check", t.demo ? "btn" : "btn primary") : "";
  if (t.demo)
    return `${accept}<div class="split">${btn("replay", "重新演练", "replay", "btn primary")}${btn("scenarios", ic("down", 16), "", "btn primary", 'title="选择演练场景" aria-label="选择演练场景"')}</div>`;
  if (t.stage === "done") return "";
  if (t.stage === "check")
    return btn("preview", "继续执行", "play") + btn("review", "交叉复核", "verify") + accept;
  return btn("preview", t.stage === "draft" ? "预览并启动" : "核对后继续", "play", "btn primary");
}
function render() {
  const t = state.task;
  $("#bread").textContent = t.title;
  document.title = t.title + " · Relay Desk";
  let sub = t.demo ? "离线演练 · 模拟进程，不消耗模型额度" : esc(t.root);
  let warning = ["paused", "waiting"].includes(t.stage)
    ? `<div class="alert">${ic("info", 18)}<span>${esc(t.reason)}${t.wake ? " 预计 " + fmt(t.wake, true) : ""}</span></div>`
    : "";
  const tabs = [
    ["overview", "任务概览"],
    ["progress", "进度与证据"],
    ["runs", "执行记录"],
  ];
  $("#page").innerHTML =
    `<div class="pageHead"><div class="titleBlock"><div class="titleLine"><h1>${esc(t.title)}</h1><span class="badge ${t.stage}"><i class="dot"></i>${t.stage === "running" && t.role === "review" ? "复核中" : stages[t.stage]}</span></div>
 <div class="sub">${ic(t.demo ? "demo" : "folder", 15)}${sub}${t.demo ? "" : ` · ${t.write ? "允许编辑" : "只读"}`}</div></div>
 <div class="actions">${controls(t)}</div></div>${warning}
 <div class="columns"><section class="primaryCol">${flow(t)}
 <section class="card details"><div class="tabs">${tabs.map(([key, label]) => btn("tab", label, "", tab === key ? "tab active" : "tab", `data-tab="${key}"`)).join("")}
 ${t.demo || t.stage === "done" ? "" : btn("note", "追加决定", "plus", "link")}</div>
 <div class="detailBody">${tab === "overview" ? overview(t) : tab === "progress" ? progress(t) : records()}</div></section></section>
 <section class="card timepanel"><div class="card-head"><h3>${ic("history", 18)}接力时间线</h3>${btn("timeline", "全部" + ic("right", 14), "", "link")}</div>${timeline(t)}</section></div>`;
}

const cancel = () => btn("close", "取消");
function show(key, title, html, foot = "", kind = "") {
  modal = key;
  $("#modalTitle").textContent = title;
  $("#modalBody").innerHTML = html;
  $("#modalFoot").innerHTML = foot;
  dialog.className = kind;
  if (!dialog.open) dialog.showModal();
  $("#modalBody").scrollTop = 0;
}
function close() {
  document.body.appendChild($("#toast"));
  dialog.close();
  modal = "";
  $("#modalBody").replaceChildren();
}
dialog.addEventListener("cancel", (e) => {
  e.preventDefault();
  close();
});
function clients() {
  if (state.offline)
    return show(
      "clients",
      "离线演练",
      "<p>此窗口只使用两个本地模拟进程，关闭服务后临时记录将被清除。要使用真实模型，请在另一个终端运行 <code>python app.py --open</code>。</p>",
      btn("close", "知道了", "", "btn primary"),
    );
  const list = Object.entries(state.clients)
    .map(
      ([
        k,
        v,
      ]) => `<div class="clientLine">${logo(k, 30)}<div><b>${names[k]}</b><small>${v.version ? "v" + esc(v.version) + " · " : ""}${states[v.state]}</small></div>
 ${["login", "unknown"].includes(v.state) ? btn("login", "登录" + ic("upRight", 15), "", "btn", `data-provider="${k}"`) : ""}</div>`,
    )
    .join("");
  show(
    "clients",
    "模型接入",
    `${list}<p class="hint">使用本机的官方命令行客户端。登录会打开官方流程，完成后点下方刷新。客户端登录状态与剩余额度分别判断，未能读取的额度视为未知。</p>
 <p class="hint">只管理从这里启动的任务。已有的桌面对话、网页会话和正在运行的其他程序不会被自动接管。</p>`,
    btn(
      "refresh",
      state.probing ? "检查中" : "刷新状态",
      "refresh",
      "btn",
      state.probing ? "disabled" : "",
    ) + btn("close", "知道了", "", "btn primary"),
  );
}
function options(first) {
  return [first, other(first)]
    .map((k) => `<option value="${k}">${names[k]} · ${states[state.clients[k].state]}</option>`)
    .join("");
}
function create() {
  show(
    "create",
    "新建任务",
    `<form id="newTask">
 <label>任务名称<input name="title" required maxlength="80" placeholder="例如  整理版本发布清单" autofocus></label>
 <label>项目目录<div class="fileInput"><input name="root" required maxlength="600" placeholder="选择本机可信项目文件夹">${btn("folder", "浏览", "folder")}</div></label>
 <label>原始目标<textarea name="goal" rows="3" required maxlength="12000" placeholder="最终要解决什么问题？保存后会原样保留。"></textarea></label>
 <label>约束条件<textarea name="limits" rows="2" maxlength="12000" placeholder="哪些文件不能改，在哪一步需要停下？"></textarea></label>
 <label>验收标准<textarea name="accept" rows="2" required maxlength="12000" placeholder="怎样判断这项任务已经完成？"></textarea></label>
 <div class="formRow"><label>首选模型<select name="first">${options(state.clients.codex.state === "ready" ? "codex" : "claude")}</select></label>
 <label>执行权限<select name="access"><option value="read">只读分析</option><option value="write">允许编辑项目</option></select></label></div>
 <label class="checkline"><input type="checkbox" name="auto" checked>确认额度耗尽后，自动交给另一模型</label>
 <label class="checkline"><input type="checkbox" name="retry">双方都耗尽时，按明确的重置时间自动再试一次</label>
 <label class="checkline"><input type="checkbox" name="include_brief">附上项目根目录的 HANDOFF.md 交接说明</label>
 <div class="hint">先创建本地草稿。启动前可查看将发送的完整内容。请勿填写密码、令牌或密钥。</div>
 </form>`,
    cancel() + btn("save", "保存草稿", "save", "btn primary"),
    "wide",
  );
  $("#newTask").onsubmit = (e) => {
    e.preventDefault();
    $('#modalFoot [data-do="save"]').click();
  };
  $('#newTask [name="auto"]').onchange = (e) => {
    const el = $('#newTask [name="retry"]');
    el.disabled = !e.target.checked;
    if (el.disabled) el.checked = false;
  };
}
let prepared = null;
async function preview(role, who) {
  const t = state.task;
  const p = await api("preview", { role, provider: who });
  prepared = { id: t.id, provider: who, role, digest: p.digest };
  const allowBoth = t.auto && role === "execute";
  const blocked = t.blocked[who] * 1000 > Date.now();
  const ready = state.clients[who].state === "ready" && !blocked;
  const warning = blocked
    ? "该模型的额度预计在 " + fmt(t.blocked[who], true) + " 重置。"
    : !ready
      ? "该客户端未就绪。请先在侧栏“模型接入”中登录或刷新状态。"
      : allowBoth && state.clients[other(who)].state !== "ready"
        ? names[other(who)] + " 暂时未就绪。若首选模型用尽额度，任务会暂停，登录后可继续。"
        : "";
  const write = role === "execute" && t.write;
  show(
    "preview",
    role === "review" ? "只读交叉复核" : "核对本轮任务",
    `
 <div class="formRow"><label>本轮模型<select id="chosen" ${role === "review" ? "disabled" : ""}>${options(who)}</select></label>
 <label>本轮权限<input readonly value="${write ? "项目内编辑" : "只读"}"></label></div>
 <div class="hint">${esc(t.root)}<br>版本 ${t.rev} · ${allowBoth ? "额度耗尽时可自动转给 " + names[other(who)] : "仅本轮指定模型"}${allowBoth && t.retry ? " · 允许重置后自动再试一次" : ""}</div>
 <details><summary>查看完整交接内容</summary><pre>${esc(p.prompt)}</pre></details>
 ${warning ? '<div class="alert">' + esc(warning) + "</div>" : ""}
 <p class="hint">启动会消耗真实额度。${allowBoth ? "两家" : "所选"}模型服务可接收目标、约束、决定、项目状态和相关进度，客户端可进一步读取项目资料。请仅选择可信目录，先移出敏感文件。${write ? "允许修改文件，请确认已备份。" : ""}</p>
 <label class="checkline"><input id="agree" type="checkbox">我授权 ${allowBoth ? "Codex 和 Claude Code" : names[who]} 处理本任务及相关项目资料</label>`,
    cancel() +
      btn("start", role === "review" ? "开始复核" : "启动任务", "play", "btn primary", "disabled"),
    "wide",
  );
  $("#agree").onchange = (e) =>
    ($('#modalFoot [data-do="start"]').disabled = !e.target.checked || !ready);
  $("#chosen").onchange = async (e) => {
    $('#modalFoot [data-do="start"]').disabled = true;
    try {
      await preview(role, e.target.value);
    } catch (err) {
      close();
      toast(err.message);
    }
  };
}
function note() {
  show(
    "note",
    "追加用户决定",
    `<label>版本 ${state.task.rev + 1}<textarea id="note" rows="5" required maxlength="4000" placeholder="例如  保留原始结果，撤销此前覆盖文件的要求。"></textarea></label>
 <p class="hint">原始目标始终保留，冲突时优先执行最新决定。保存会中止正在执行的轮次并取消定时续跑，下一轮将带上全部决定。</p>`,
    cancel() + btn("addNote", "保存决定", "plus", "btn primary"),
  );
}
async function showRun(id) {
  const r = state.runs.find((x) => x.id === id);
  const history = await api("history", { run: id });
  show(
    "package",
    names[r.provider] + " · 交接包",
    `<div class="hint">${fmt(r.started, true)} · 版本 ${r.rev} · ${history.delivered ? "已写入进程输入" : "未确认送达"} · ${outcomes[r.outcome] || "异常"}</div>
 ${history.answer ? `<details><summary>查看本轮答复</summary><pre>${esc(history.answer)}</pre></details>` : ""}
 <h4>本轮实际输入</h4><pre id="payload">${esc(history.prompt)}</pre>`,
    btn("copy", "复制输入", "copy") + btn("close", "关闭", "", "btn primary"),
    "wide",
  );
}
function help() {
  show(
    "help",
    "使用接力台",
    `<article>
 <h4>1　建立任务</h4><p>新建任务，选一个本地项目文件夹，填写目标、约束和验收条件。首次可用只读模式。演练任务的下拉菜单可测试四种中断情形。</p>
 <h4>2　核对并启动</h4><p>客户端需单独登录。选择模型，核对交接内容后再授权。开启自动接力会允许第二家服务使用这个项目的相关资料。关闭页面不会停止服务。</p>
 <h4>3　跟进和接手</h4><p>进度由模型上报，接手时重新读取 STATE.md。明确额度耗尽才会切换。普通限流、进程中断或写入未确认会暂停。核实磁盘上的文件后再选本轮模型继续。</p>
 <h4>4　验收</h4><p>可以让另一模型只读复核，也可以补充决定后重新执行。只有你能确认完成。标准模式的输入和答复保存在本机用户数据目录，未加密，请妥善保管。</p>
 <p>本程序无法接管其他会话。停止本地执行不会撤销已完成的写入。退出服务请用侧栏底部的电源按钮。</p><div class="credit"><img src="/mark.svg" width="34" height="34" alt=""><div><b>Relay Desk · MIT</b><br><a href="https://github.com/nsdd6666-crypt/relay-desk" target="_blank" rel="noreferrer noopener">项目作者 @nsdd6666-crypt ↗</a></div></div></article>`,
    btn("close", "明白了", "", "btn primary"),
  );
}

async function act(el) {
  const op = el.dataset.do,
    t = state?.task;
  if (op === "theme") {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    setTheme(theme);
    localStorage.setItem("relay-theme", theme);
    return;
  }
  if (op === "side") {
    document.body.classList.toggle(matchMedia("(max-width: 900px)").matches ? "menu" : "collapsed");
    return;
  }
  if (op === "close") return close();
  if (op === "help") return help();
  if (!t) return;
  if (op === "task") {
    selectTask(el.dataset.id);
    return update(true);
  }
  if (op === "tab") {
    tab = el.dataset.tab;
    return render();
  }
  if (op === "search") {
    let s = $("#search");
    s.hidden = !s.hidden;
    s.value = "";
    renderTasks();
    if (!s.hidden) s.focus();
    return;
  }
  if (op === "create") return create();
  if (op === "folder") {
    const r = await api("folder");
    if (r.folder && modal === "create") $('#newTask [name="root"]').value = r.folder;
    return;
  }
  if (op === "clients") return clients();
  if (op === "note") return note();
  if (op === "preview") return preview("execute", t.active);
  if (op === "review") return preview("review", other(t.author));
  if (op === "package") return showRun(state.runs[0].id);
  if (op === "history") return showRun(Number(el.dataset.run));
  if (op === "copy") {
    await navigator.clipboard.writeText($("#payload").textContent);
    return toast("已复制交接输入");
  }
  if (op === "timeline")
    return show(
      "timeline",
      "接力时间线",
      timeline(t, true),
      btn("close", "关闭", "", "btn primary"),
    );
  if (op === "scenarios")
    return show(
      "scenarios",
      "选择演练场景",
      Object.entries(scenarios)
        .map(([k, title]) =>
          btn("replay", title + ic("right"), "demo", "scenario", `data-scenario="${k}"`),
        )
        .join("") + '<p class="hint">所有场景仅在本机模拟，既往演练可在执行记录中查看。</p>',
    );
  if (op === "complete")
    return show(
      "complete",
      "确认本次交付",
      "<p>已对照验收标准检查结果？确认后将保留本次记录，任务结束。</p>",
      cancel() + btn("accept", "确认完成", "check", "btn primary", `data-run="${t.run_id}"`),
    );
  if (op === "shutdown")
    return show(
      "shutdown",
      "关闭本地服务",
      state.offline
        ? "<p>关闭后将清除本次演练的临时记录。标准模式中的任务不受影响。</p>"
        : "<p>关闭后本地任务及记录将保留。重新启动 Relay Desk 可以继续查看。</p>",
      cancel() + btn("power", "关闭服务", "power", "btn"),
    );
  if (op === "refresh") {
    await api("refresh");
    return update(true);
  }
  if (op === "login") {
    await api("login", { provider: el.dataset.provider });
    toast("请在官方窗口完成登录，然后刷新状态。");
    return;
  }
  if (op === "power") {
    await api("shutdown");
    stopped = true;
    close();
    $("#app").innerHTML =
      '<div class="blank">本地服务已关闭。重新启动 Relay Desk 即可再次打开。</div>';
    return;
  }
  if (op === "save") {
    const form = $("#newTask");
    if (!form.reportValidity()) return;
    const d = Object.fromEntries(new FormData(form));
    const saved = await api("create", {
      ...d,
      write: d.access === "write",
      auto: !!d.auto,
      retry: !!d.retry,
      include_brief: !!d.include_brief,
    });
    selectTask(saved.id);
    toast("已保存草稿，尚未调用模型");
  } else if (op === "replay") {
    await api("demo", { scenario: el.dataset.scenario || "quota" });
    tab = "overview";
  } else if (op === "addNote") {
    if (!$("#note").reportValidity()) return;
    await api("note", { note: $("#note").value });
    tab = "overview";
  } else if (op === "start") {
    if (!$("#agree").checked) return;
    await api("start", prepared);
    tab = "overview";
  } else if (op === "stop") await api("stop");
  else if (op === "accept") await api("complete", { run: Number(el.dataset.run) });
  else return;
  close();
  return update(true);
}
$("#search").oninput = renderTasks;
document.addEventListener("click", async (e) => {
  const el = e.target.closest("[data-do]");
  if (!el || busy || el.disabled) return;
  busy = true;
  try {
    await act(el);
  } catch (err) {
    toast(err.message);
    await update(true);
  } finally {
    busy = false;
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") document.body.classList.remove("menu");
});
window.addEventListener("hashchange", () => {
  close();
  selectTask(location.hash.slice(1));
  update(true);
});
update(true);
setInterval(() => {
  if (!busy) update();
}, 1100);
