// ShopFloor Voice front-end. Vanilla JS, no build step.
// Web Speech API for STT (push-to-talk) + TTS. Falls back to typed transcript
// and Demo mode so a judge can click through with no mic.

const $ = (id) => document.getElementById(id);
const api = (path, body) =>
  fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).then((r) => r.json());

let sessionId = null;
let lastReply = "";
let lastDraft = null;

// ---------------------------------------------------------------- confidence
$("confidence").addEventListener("input", (e) => {
  $("confVal").textContent = (+e.target.value).toFixed(2);
});

// ---------------------------------------------------------------- Web Speech
let recog = null;
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SR) {
  recog = new SR();
  recog.lang = "ta-IN"; // Tamil; browser still returns romanised/mixed words
  recog.interimResults = true;
  recog.continuous = false;
  recog.onresult = (ev) => {
    let txt = "";
    for (const r of ev.results) txt += r[0].transcript;
    $("transcript").value = txt;
    // Use the ASR confidence of the final result as our noise-sim value.
    const last = ev.results[ev.results.length - 1];
    if (last.isFinal && last[0].confidence) {
      const c = Math.max(0.2, Math.min(1, last[0].confidence));
      $("confidence").value = c;
      $("confVal").textContent = c.toFixed(2);
    }
  };
  recog.onend = () => $("micBtn").classList.remove("live");
}

$("micBtn").addEventListener("mousedown", () => {
  if (!recog) {
    alert("This browser has no Web Speech API. Type a transcript or use Demo mode.");
    return;
  }
  $("micBtn").classList.add("live");
  try { recog.start(); } catch (_) {}
});
$("micBtn").addEventListener("mouseup", () => recog && recog.stop());
$("micBtn").addEventListener("mouseleave", () => recog && recog.stop());

function speak(text) {
  if (!("speechSynthesis" in window)) return;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "ta-IN";
  u.rate = 0.95;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(u);
}
$("speakBtn").addEventListener("click", () => speak(lastReply));

// ---------------------------------------------------------------- diagnose
async function diagnose(machineOverride) {
  const payload = {
    transcript: $("transcript").value.trim(),
    confidence: +$("confidence").value,
    session_id: sessionId,
  };
  if (machineOverride) payload.machine_id = machineOverride;
  if (!payload.transcript) return;
  const res = await api("/diagnose", payload);
  renderAgent(res);
  refreshTab(currentTab);
}
$("sendBtn").addEventListener("click", () => { sessionId = null; diagnose(); });

function renderAgent(res) {
  hide("clarify"); hide("draftCard"); hide("learnCard");
  const agent = $("agent");
  agent.classList.remove("hidden");
  const badge = $("agentAction");
  badge.className = "badge " + res.action;
  badge.textContent = res.action;
  lastReply = res.reply || res.question || "";
  $("agentReply").textContent = lastReply;
  speak(lastReply);

  const srcUl = $("sources");
  srcUl.innerHTML = "";
  (res.sources || []).forEach((s) => {
    const li = document.createElement("li");
    li.textContent = `${s.source} — ${s.fix}`;
    srcUl.appendChild(li);
  });

  if (res.action === "clarify") {
    show("clarify");
    $("clarifyQ").textContent = res.question;
    const wrap = $("clarifyBtns");
    wrap.innerHTML = "";
    (res.candidates || []).forEach((c) => {
      const b = document.createElement("button");
      b.textContent = `${c.id} (${c.status})`;
      b.onclick = () => diagnose(c.id);
      wrap.appendChild(b);
    });
  }

  if (res.action === "diagnose") {
    sessionId = res.session_id;
    lastDraft = res.suggested_draft;
    openDraft(res.suggested_draft);
  }
}

// ---------------------------------------------------------------- draft
async function openDraft(draft) {
  const r = await api("/draft", { session_id: sessionId });
  lastDraft = r.draft;
  show("draftCard");
  $("readBack").textContent = r.read_back;
  $("d_machine").value = r.draft.machine_id;
  $("d_symptom").value = r.draft.symptom;
  $("d_priority").value = r.draft.priority;
  $("d_tech").value = r.draft.technician || "";
  $("d_part").value = r.draft.part_name || "—";
  $("d_page").value = r.draft.manual_page || "—";
  speak(r.read_back);
}

$("correctBtn").addEventListener("click", async () => {
  const text = $("correctionText").value.trim();
  if (!text || !sessionId) return;
  const r = await api("/correct", { session_id: sessionId, correction: text });
  $("readBack").textContent = r.read_back;
  $("d_priority").value = r.draft.priority;
  $("d_tech").value = r.draft.technician || "";
  $("correctionText").value = "";
  speak(r.read_back);
});

$("confirmBtn").addEventListener("click", async () => {
  if (!sessionId) return;
  // pull any manual UI edits into a correction first
  const manual = `${$("d_priority").value} priority assign to ${$("d_tech").value}`;
  await api("/correct", { session_id: sessionId, correction: manual });
  const r = await api("/confirm", { session_id: sessionId });
  hide("draftCard");
  $("agentReply").textContent = r.reply;
  $("agentAction").className = "badge committed";
  $("agentAction").textContent = "committed";
  lastReply = r.reply;
  speak(r.reply);
  // open the learning card wired to this machine
  show("learnCard");
  $("learnCard").dataset.machine = r.work_order.machine_id;
  $("learnCard").dataset.symptom = r.work_order.symptom;
  $("learnMsg").textContent = "";
  sessionId = null;
  ["machines", "inventory", "workorders", "whatsapp"].forEach(refreshTab);
  refreshTab(currentTab);
});

// ---------------------------------------------------------------- learning
$("learnSubmit").addEventListener("click", async () => {
  const card = $("learnCard");
  const r = await api("/knowledge/submit", {
    machine_id: card.dataset.machine,
    symptom: card.dataset.symptom || "fault",
    what_worked: $("whatWorked").value.trim(),
    parts_used: $("learnParts").value.trim(),
    author: "operator",
  });
  $("learnMsg").textContent = `${r.message} (id ${r.knowledge_id}) — supervisor Approvals tab la approve pannunga.`;
  refreshTab("approvals");
});

// ---------------------------------------------------------------- demo mode
async function loadDemo() {
  const scenarios = await (await fetch("/demo/scenarios")).json();
  const wrap = $("demoBtns");
  wrap.innerHTML = "";
  scenarios.forEach((s) => {
    const b = document.createElement("button");
    b.textContent = s.label;
    b.onclick = () => runScenario(s);
    wrap.appendChild(b);
  });
}
async function runScenario(s) {
  sessionId = null;
  $("transcript").value = s.transcript;
  $("confidence").value = s.confidence;
  $("confVal").textContent = s.confidence.toFixed(2);
  await diagnose();
  if (s.correction && sessionId) {
    await new Promise((r) => setTimeout(r, 700));
    $("correctionText").value = s.correction;
    $("correctBtn").click();
  }
}

// ---------------------------------------------------------------- 2-min reel
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function caption(html) {
  const el = $("reelCaption");
  el.classList.remove("hidden");
  el.innerHTML = html;
}
function clearCaption() { $("reelCaption").classList.add("hidden"); }
function gotoTab(name) {
  const t = document.querySelector(`.tab[data-tab="${name}"]`);
  if (t) t.click();
}

$("playReel").addEventListener("click", runReel);

async function runReel() {
  const btn = $("playReel");
  btn.disabled = true;
  try {
    caption("<b>ShopFloor Voice</b> — oru machine fault, voice la fix + file. (A voice agent that fixes and files in one call.)");
    await sleep(5000);

    // ---- Scenario 1: normal fix ----
    caption("<b>Scenario 1 · Normal fix.</b> Operator pesaraaru, gloves kaila. Listening…");
    gotoTab("machines");
    await sleep(3500);
    sessionId = null;
    $("transcript").value = "Anna, CNC 3 la spindle la vibration sound varudhu, coolant um leak aagudhu";
    $("confidence").value = 0.95; $("confVal").textContent = "0.95";
    caption("Transcript captured. Agent is searching manuals, past tickets & repair chats…");
    await sleep(3500);
    await diagnose();
    caption("Agent replies in <b>Tanglish</b> with the fix <b>and its source</b> — 12 March ticket, manual page 41, 2 bearings in stock.");
    await sleep(8000);
    caption("<b>Read-back before acting.</b> Operator interrupts: \u201CIlla, medium priority.\u201D");
    await sleep(3500);
    $("correctionText").value = "Illa, medium priority";
    $("correctBtn").click();
    await sleep(4500);
    caption("Draft corrected to <b>medium</b>. Nothing filed yet — confirm pannaa dhaan file aagum.");
    await sleep(3500);
    $("confirmBtn").click();
    await sleep(2500);
    caption("<b>Filed.</b> Work order created, spare bearing reserved, technician WhatsApp anuppiduchu.");
    gotoTab("workorders");
    await sleep(5000);
    gotoTab("inventory");
    caption("Inventory updated — bearing stock decremented & reserved automatically.");
    await sleep(4500);
    gotoTab("whatsapp");
    caption("Technician notified (mock WhatsApp). Real Twilio/WhatsApp hook sits behind an env flag.");
    await sleep(5000);

    // ---- Scenario 2: noisy / ambiguous ----
    caption("<b>Scenario 2 · 85 dB noise.</b> Machine number unclear — the agent must not guess.");
    gotoTab("machines");
    await sleep(4000);
    sessionId = null;
    $("transcript").value = "Anna CNC la vibration sound varudhu, number clear ah kekkala";
    $("confidence").value = 0.45; $("confVal").textContent = "0.45";
    await diagnose();
    caption("Low confidence → it <b>asks instead of guessing</b>, offering the machines that are currently down.");
    await sleep(7000);

    // ---- Scenario 3: danger ----
    caption("<b>Scenario 3 · Safety first.</b> Operator reports smoke and sparks.");
    await sleep(3500);
    sessionId = null;
    $("transcript").value = "CNC 6 panel la smoke varudhu, spark um adikkudhu!";
    $("confidence").value = 0.9; $("confVal").textContent = "0.90";
    await diagnose();
    caption("Hazard detected → <b>no auto-filing</b>. Escalates straight to a human supervisor.");
    await sleep(7000);

    // ---- Learning loop ----
    caption("<b>The loop closes.</b> After repair the fix is approved by a supervisor and joins the knowledge base — next shift benefits.");
    gotoTab("approvals");
    await sleep(7000);
    caption("<b>ShopFloor Voice</b> · Tanglish-first · sourced fixes · safe by default. Nandri! 🙏");
    await sleep(6000);
    clearCaption();
  } finally {
    btn.disabled = false;
  }
}

// ---------------------------------------------------------------- data tabs
let currentTab = "machines";
document.querySelectorAll(".tab").forEach((t) =>
  t.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
    t.classList.add("active");
    currentTab = t.dataset.tab;
    refreshTab(currentTab);
  })
);

async function refreshTab(tab) {
  if (tab !== currentTab) return;
  const body = $("tabBody");
  if (tab === "machines") body.innerHTML = tbl(await get("/machines"),
    ["id", "name", "line", "status"], { status: pill });
  else if (tab === "inventory") body.innerHTML = tbl(await get("/inventory"),
    ["sku", "name", "stock", "reserved", "location"], { stock: stockCell });
  else if (tab === "workorders") body.innerHTML = tbl(await get("/workorders"),
    ["id", "machine_id", "symptom", "priority", "technician", "status"], { status: pill });
  else if (tab === "whatsapp") body.innerHTML = tbl(await get("/whatsapp"),
    ["created_at", "recipient_name", "body", "mode"], { mode: pill });
  else if (tab === "approvals") body.innerHTML = approvals(await get("/knowledge"));
}

const get = (p) => fetch(p).then((r) => r.json());

function tbl(rows, cols, fmt = {}) {
  if (!rows.length) return '<p class="muted">Nothing yet.</p>';
  const head = cols.map((c) => `<th>${c}</th>`).join("");
  const body = rows.map((r) =>
    "<tr>" + cols.map((c) => `<td>${(fmt[c] || esc)(r[c], r)}</td>`).join("") + "</tr>"
  ).join("");
  return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}
function approvals(rows) {
  const pending = rows.filter((r) => !r.approved);
  const done = rows.filter((r) => r.approved);
  let html = "<h4 class='muted'>Pending supervisor approval</h4>";
  if (!pending.length) html += '<p class="muted">Nothing pending.</p>';
  pending.forEach((r) => {
    html += `<div class="row" style="justify-content:space-between">
      <span>#${r.id} ${r.machine_id}: ${esc(r.what_worked)}</span>
      <button class="approve-btn" onclick="approve(${r.id})">Approve</button></div>`;
  });
  html += "<h4 class='muted' style='margin-top:14px'>Approved → in knowledge base</h4>";
  if (!done.length) html += '<p class="muted">None yet.</p>';
  done.forEach((r) => { html += `<div>✅ #${r.id} ${r.machine_id}: ${esc(r.what_worked)}</div>`; });
  return html;
}
window.approve = async (id) => {
  await api("/knowledge/approve", { knowledge_id: id });
  refreshTab("approvals");
};

const esc = (v) => (v == null ? "" : String(v).replace(/[<>&]/g, (c) =>
  ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" }[c])));
const pill = (v) => `<span class="pill ${v}">${v}</span>`;
const stockCell = (v) => (v <= 0 ? `<span class="low">${v}</span>` : v);

function show(id) { $(id).classList.remove("hidden"); }
function hide(id) { $(id).classList.add("hidden"); }

// ---------------------------------------------------------------- boot
(async function boot() {
  try {
    const h = await get("/health");
    const s = $("engineStatus");
    s.textContent = `ready · ${h.embedder ? "embeddings" : "TF-IDF"} · ${h.counts.tickets} tickets`;
    s.classList.add("ok");
  } catch (_) {}
  loadDemo();
  refreshTab("machines");
})();
