let meetingId = null;
let outreachTaskId = null;
let samples = null;
let outreachDrafts = [];
let outreachChannelFilter = "all";
let chatPeople = [];
let chatSelected = null; // { name, email }

const $ = (id) => document.getElementById(id);

const TITLES = {
  meetings: ["Home", "One click to see tasks split by person, then mass outreach."],
  chat: ["Chat", "After the meeting — tasks get assigned in chat. Text anyone."],
  actions: ["People", "Each task has a named owner."],
  outreach: ["Outreach", "Gmail, LinkedIn, and Instagram — in one place."],
  slack: ["Slack", "Optional — send reminders to Slack."],
  activity: ["Activity", "Audit log — one row per event."],
};

const PERSON_COLORS = {
  priya: "owner-priya",
  amit: "owner-amit",
  sara: "owner-sara",
};

function ts() {
  return new Date().toISOString().slice(11, 19);
}

function term(msg, cls = "out") {
  const el = $("termLog");
  const line = document.createElement("div");
  line.className = `line ${cls}`;
  line.innerHTML = `<span class="ts">${ts()}</span>${escapeHtml(typeof msg === "string" ? msg : JSON.stringify(msg))}`;
  el.appendChild(line);
  el.scrollTop = el.scrollHeight;

  const hdr = $("headerLogs");
  const h = document.createElement("div");
  h.className = cls === "err" ? "warn" : cls === "ok" || cls === "cmd" ? "live" : "";
  h.innerHTML = `<span class="prompt">&gt;</span>${escapeHtml(String(typeof msg === "string" ? msg : JSON.stringify(msg)).slice(0, 120))}`;
  hdr.prepend(h);
  while (hdr.children.length > 6) hdr.removeChild(hdr.lastChild);

  setLive(String(typeof msg === "string" ? msg : "agent update").slice(0, 80));
}

function log(msg) {
  const el = $("log");
  const line = typeof msg === "string" ? msg : JSON.stringify(msg, null, 2);
  el.textContent = `${ts()}  ${line}\n` + el.textContent;
  term(typeof msg === "string" ? msg : JSON.stringify(msg), "out");
}

function setLive(detail) {
  $("liveDetail").textContent = detail;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail || res.statusText));
  return data;
}

function showView(name) {
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
  document.querySelectorAll(".nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
  const [t, s] = TITLES[name] || ["FollowThrough", ""];
  $("pageTitle").textContent = t;
  $("pageSub").textContent = s;
  const label = { meetings: "home", chat: "chat", actions: "people", outreach: "outreach", slack: "slack", activity: "activity" }[name] || name;
  $("termSession").textContent = label;
  if (name === "chat" && meetingId) refreshChat();
  if (name === "activity") refreshAuditTable();
}

function shortDetail(raw) {
  if (!raw) return "—";
  let s = String(raw);
  try {
    const j = JSON.parse(s);
    if (j && typeof j === "object") {
      if (j.message) return String(j.message);
      if (j.count != null) return `count=${j.count}`;
      if (j.recipients) return `to ${Array.isArray(j.recipients) ? j.recipients.length : j.recipients}`;
      if (j.mode) return `mode=${j.mode}`;
      if (j.task_id) return `task #${j.task_id}`;
      s = JSON.stringify(j);
    }
  } catch {
    /* plain string */
  }
  return s.length > 80 ? s.slice(0, 80) + "…" : s;
}

function formatAuditTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso.endsWith("Z") ? iso : iso + "Z");
  if (Number.isNaN(d.getTime())) return String(iso).slice(0, 19) || iso;
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function formatAuditDetail(detail) {
  const raw = String(detail || "").trim();
  if (!raw) return "—";
  try {
    const o = JSON.parse(raw);
    if (o && typeof o === "object" && !Array.isArray(o)) {
      const skip = new Set(["channels", "progress", "drafts", "ownership", "helpers", "chat", "people", "steps"]);
      const parts = [];
      for (const [k, v] of Object.entries(o)) {
        if (skip.has(k) || v === null || v === undefined) continue;
        if (typeof v === "object") continue;
        parts.push(`${k}=${v}`);
        if (parts.length >= 4) break;
      }
      const s = parts.join(" · ") || "—";
      return s.length > 72 ? s.slice(0, 72) + "…" : s;
    }
  } catch (_) {
    /* plain */
  }
  return raw.length > 72 ? raw.slice(0, 72) + "…" : raw;
}

async function refreshAuditTable() {
  const body = $("auditBody");
  const outBody = $("outboxBody");
  if (!body) return;
  try {
    const a = await api(`/api/audit${meetingId ? `?meeting_id=${meetingId}` : ""}`);
    const o = await api("/api/outbox");
    if ($("auditCount")) {
      $("auditCount").textContent = `${a.length} event${a.length === 1 ? "" : "s"}`;
    }
    if (!a.length) {
      body.innerHTML = `<div class="audit-empty">No events yet — run the demo.</div>`;
    } else {
      body.innerHTML = a
        .map((e) => {
          const detailFull = String(e.detail || "");
          const detailShort = formatAuditDetail(e.detail);
          const ok = !!e.success;
          return `<div class="audit-row" role="row" title="${escapeAttr(detailFull)}">
            <div class="a-time" role="cell">${escapeHtml(formatAuditTime(e.created_at))}</div>
            <div class="a-event" role="cell">${escapeHtml(e.event_type || "—")}</div>
            <div class="a-mtg" role="cell">${e.meeting_id != null ? "#" + e.meeting_id : "—"}</div>
            <div class="a-status" role="cell"><span class="audit-status ${ok ? "" : "fail"}">${ok ? "OK" : "FAIL"}</span></div>
            <div class="a-detail" role="cell">${escapeHtml(detailShort)}</div>
            <div class="a-corr" role="cell">${escapeHtml((e.correlation_id || "").slice(0, 8) || "—")}</div>
          </div>`;
        })
        .join("");
    }
    const files = (o && o.files) || [];
    if (outBody) {
      if (!files.length) {
        outBody.innerHTML = `<div class="audit-empty">Empty.</div>`;
      } else {
        outBody.innerHTML = files
          .slice()
          .reverse()
          .slice(0, 80)
          .map(
            (f, i) =>
              `<div class="audit-row" role="row" title="${escapeAttr(f)}">
                <div class="a-mtg" role="cell">${i + 1}</div>
                <div class="a-detail" role="cell">${escapeHtml(f)}</div>
              </div>`
          )
          .join("");
      }
    }
    term(`Audit log · ${a.length} events`, "ok");
    setLive(`Audit log · ${a.length} events`);
  } catch (e) {
    term(String(e.message || e), "err");
  }
}

function formatChatTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

let chatCache = { title: "", messages: [], people: [] };

function messagesForPerson(messages, personName) {
  if (!personName) {
    // Team feed: notes + system + all assigns
    return messages;
  }
  const name = personName.toLowerCase();
  return messages.filter((m) => {
    if (m.kind === "notes" || m.kind === "system") return false;
    if ((m.to_name || "").toLowerCase() === name) return true;
    if ((m.from_name || "").toLowerCase() === name) return true;
    if ((m.body || "").toLowerCase().includes(`task assigned to ${name}`)) return true;
    return false;
  });
}

function renderChat(data) {
  const thread = $("chatThread");
  const peopleBox = $("chatPeople");
  if (!thread) return;
  chatCache = {
    title: data.title || chatCache.title || "",
    messages: data.messages || [],
    people: data.people || [],
  };
  chatPeople = chatCache.people;
  const focus = chatSelected?.name || "";
  if ($("chatSubtitle")) {
    $("chatSubtitle").textContent = focus
      ? `Chat with ${focus} — like a Slack DM from FollowThrough`
      : `Meeting: ${chatCache.title || "—"} — pick someone for their private chat`;
  }
  const visible = messagesForPerson(chatCache.messages, focus);
  if (!chatCache.messages.length) {
    thread.innerHTML = `<div class="empty">Run the demo to see assignment messages.</div>`;
  } else if (focus && !visible.length) {
    thread.innerHTML = `<div class="empty">No messages with ${escapeHtml(focus)} yet — send one below.</div>`;
  } else {
    const header = focus
      ? `<div class="chat-bubble system"><div class="cmeta">DM</div>FollowThrough → ${escapeHtml(focus)}</div>`
      : `<div class="chat-bubble system"><div class="cmeta">Team</div>All assignments · tap a person for their chat</div>`;
    thread.innerHTML =
      header +
      visible
        .map((m) => {
          let cls = "system";
          if (m.kind === "notes") cls = "notes";
          else if (m.kind === "assign") cls = "assign";
          else if (m.kind === "outreach") cls = "outreach";
          else if (m.kind === "dm") cls = m.from_name === "You" || m.from_name === "Noah" ? "dm-out" : "dm-in";
          const who =
            m.kind === "system"
              ? formatChatTime(m.created_at)
              : m.kind === "notes"
                ? `Meeting notes · ${formatChatTime(m.created_at)}`
                : m.kind === "dm"
                  ? `${escapeHtml(m.from_name)} → ${escapeHtml(m.to_name || "…")} · ${formatChatTime(m.created_at)}`
                  : `${escapeHtml(m.from_name)} · ${formatChatTime(m.created_at)}`;
          return `<div class="chat-bubble ${cls}"><div class="cmeta">${who}</div>${escapeHtml(m.body)}</div>`;
        })
        .join("");
    thread.scrollTop = thread.scrollHeight;
  }
  if (peopleBox) {
    if (!chatPeople.length) {
      peopleBox.innerHTML = `<div class="empty">No people yet.</div>`;
    } else {
      const teamActive = !focus ? "active" : "";
      peopleBox.innerHTML =
        `<button type="button" class="person-chip ${teamActive}" data-name="" data-email="">
          <strong>Team feed</strong>
          <span>Everyone</span>
        </button>` +
        chatPeople
          .map((p) => {
            const tasks = (p.tasks || []).map((t) => t.title).join(" · ");
            const active = chatSelected && chatSelected.name === p.name ? "active" : "";
            return `<button type="button" class="person-chip ${active}" data-name="${escapeAttr(p.name)}" data-email="${escapeAttr(p.email || "")}">
            <strong>${escapeHtml(p.name)}</strong>
            <span>${escapeHtml(tasks || "No tasks")}</span>
          </button>`;
          })
          .join("");
      peopleBox.querySelectorAll(".person-chip").forEach((btn) => {
        btn.onclick = () => selectChatPerson(btn.dataset.name || "", btn.dataset.email || "");
      });
    }
  }
}

function selectChatPerson(name, email) {
  chatSelected = name ? { name, email: email || "" } : null;
  if ($("chatToLabel")) {
    $("chatToLabel").textContent = name ? `DM · FollowThrough → ${name}` : "Team feed · pick someone to DM";
  }
  if ($("chatInput")) {
    $("chatInput").disabled = !name;
    $("chatInput").placeholder = name ? `Message ${name}…` : "Pick a person first…";
    if (name) $("chatInput").focus();
  }
  if ($("chatSendBtn")) $("chatSendBtn").disabled = !name;
  renderChat(chatCache);
  term(name ? `Opened chat with ${name}` : "Team feed", "ok");
}

async function refreshChat() {
  if (!meetingId) return;
  try {
    const data = await api(`/api/meetings/${meetingId}/chat`);
    renderChat(data);
  } catch (e) {
    term(String(e.message || e), "err");
  }
}

document.querySelectorAll(".nav button").forEach((b) => {
  b.addEventListener("click", () => showView(b.dataset.view));
});

function escapeHtml(s) {
  return String(s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
function escapeAttr(s) {
  return escapeHtml(s).replace(/"/g, "&quot;");
}
function toLocalInput(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

async function refreshSlackStatus() {
  try {
    const s = await api("/api/slack/status");
    const connected = s.mode !== "outbox_only";
    $("slackDot").classList.toggle("on", connected);
    $("slackMode").textContent = connected ? `slack:${s.mode}` : "slack:outbox";
    $("slackStatusPill").textContent = s.mode;
    $("slackBannerMeta").textContent = connected
      ? `Slack · ${s.mode} · ${s.default_channel}`
      : "Slack not connected — messages go to outbox";
  } catch {
    $("slackMode").textContent = "slack:?";
  }
}

async function loadSlackForm() {
  const c = await api("/api/slack/config");
  $("slackWebhook").value = c.webhook_url || "";
  $("slackChannel").value = c.default_channel || "#team-followthrough";
  $("slackEmailMap").value = c.email_map || "{}";
  $("slackBotToken").placeholder = c.bot_token_set ? c.bot_token : "xoxb-…";
  $("slackLog").textContent = JSON.stringify(c.status, null, 2);
  try {
    const roster = await api("/api/members");
    if ($("membersRoster") && roster.members) {
      $("membersRoster").innerHTML = roster.members
        .map(
          (m) =>
            `${escapeHtml(m.name)} → <code>${escapeHtml(m.slack_user_id || "—")}</code>${
              m.ready ? " ✓" : " <em>(paste real Slack member ID)</em>"
            }`
        )
        .join("<br>");
    }
  } catch (_) {
    /* optional */
  }
}

async function loadConsent() {
  const c = await api("/api/consent");
  $("consentBox").innerHTML = `<strong>${escapeHtml(c.title)}</strong><br>${escapeHtml(c.body)}`;
}

async function loadSamples() {
  samples = await api("/api/samples");
  // Prefill advanced form only — language demos are wired below via runDemoLang
  if (samples?.hi_en && $("transcript") && !$("transcript").value.trim()) {
    $("transcript").value = samples.hi_en;
  }
}

async function runDemoLang(lang, label) {
  term(`/demo ${lang}`, "cmd");
  term(`Meeting ended (${label}) — extracting & assigning…`, "sys");
  setLive(`running ${label} demo…`);
  try {
    const r = await api("/api/demo/run", {
      method: "POST",
      body: JSON.stringify({ lang }),
    });
    meetingId = r.meeting_id;
    outreachTaskId = r.outreach_task_id || outreachTaskId;
    if ($("log")) $("log").textContent = `Demo finished (${r.lang || lang}).`;
    if ($("meetingMeta")) {
      $("meetingMeta").textContent = `meeting #${meetingId} · ${label} · open Chat / Outreach`;
    }
    // Keep advanced form in sync so judges can inspect the transcript
    if (samples) {
      if (lang === "ar" && samples.ar) {
        $("transcript").value = samples.ar;
        $("lang").value = "Arabic MSA sample (tested)";
      } else if (lang === "en" && samples.en) {
        $("transcript").value = samples.en;
        $("lang").value = "English (tested)";
      } else if (samples.hi_en) {
        $("transcript").value = samples.hi_en;
        $("lang").value = "Hindi+English code-switch (tested)";
      }
    }
    await refreshMeeting();
    showView("chat");
    renderChat({ title: label, messages: r.chat || [], people: r.people || [] });
    for (const o of r.ownership || []) {
      term(`${o.owner_name} → ${o.title.slice(0, 48)}`, "ok");
    }
    term("Tap a person on the right to text them", "sys");
    setTimeout(() => term("Outreach also ready (Gmail · LinkedIn · Instagram)", "ok"), 800);
    setLive(`LIVE — ${label} demo · meeting #${meetingId}`);
  } catch (err) {
    term(String(err.message || err), "err");
    setLive(`demo failed — ${err.message || err}`);
  }
}

async function loadHelpers() {
  const hs = await api("/api/helpers");
  $("helpers").innerHTML = hs
    .map(
      (h) => `<div class="helper-row"><div><strong>${escapeHtml(h.name)}</strong><div class="meta">${escapeHtml(h.summary)}</div></div>
      <span class="pill ${h.implemented ? "ok" : "warn"}">${h.implemented ? "live" : "stub"}</span></div>`
    )
    .join("");
}

async function refreshMeetingList() {
  const meetings = await api("/api/meetings");
  const box = $("meetingList");
  if (!meetings.length) {
    box.innerHTML = `<div class="empty">No meetings yet.</div>`;
    return;
  }
  box.innerHTML = meetings
    .map(
      (m) => `<button type="button" class="meeting-chip ${m.id === meetingId ? "active" : ""}" data-id="${m.id}">
        <strong>${escapeHtml(m.title)}</strong>
        <span>#${m.id} · ${escapeHtml(m.status)} · ${escapeHtml(m.language_note || "—")}</span>
      </button>`
    )
    .join("");
  box.querySelectorAll(".meeting-chip").forEach((chip) => {
    chip.onclick = async () => {
      meetingId = Number(chip.dataset.id);
      await refreshMeeting();
      showView("actions");
    };
  });
}

function personClass(name) {
  const key = String(name || "").trim().toLowerCase().split(/\s+/)[0];
  return PERSON_COLORS[key] || (name ? "owner-amit" : "owner-unclear");
}

function initials(name) {
  const parts = String(name || "?").trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "?";
  return parts.slice(0, 2).map((p) => p[0].toUpperCase()).join("");
}

function renderPeopleBoard(meeting) {
  const box = $("peopleBoard");
  if (!box) return;
  if (!meeting.tasks.length) {
    box.innerHTML = `<div class="empty">Extract a meeting to see the split.</div>`;
    return;
  }
  const groups = {};
  for (const t of meeting.tasks) {
    const key = t.owner_name?.trim() || "UNCLEAR — needs a name";
    if (!groups[key]) groups[key] = { email: t.owner_email || "", tasks: [] };
    groups[key].tasks.push(t);
    if (t.owner_email) groups[key].email = t.owner_email;
  }
  box.innerHTML = Object.entries(groups)
    .map(([name, g]) => {
      const cls = personClass(name.startsWith("UNCLEAR") ? "" : name);
      return `<div class="person-card ${cls}">
        <div class="person-head">
          <span class="avatar" aria-hidden="true">${escapeHtml(initials(name))}</span>
          <div class="person-meta">
            <div class="pname">${escapeHtml(name)}</div>
            <div class="pemail">${escapeHtml(g.email || "no email yet")}</div>
          </div>
        </div>
        <div class="task-count">${g.tasks.length} task${g.tasks.length === 1 ? "" : "s"} assigned</div>
        <ul>${g.tasks.map((t) => `<li><strong>${escapeHtml(t.title)}</strong>${t.helper_type === "outreach" ? ' <span class="pill live">mass outreach</span>' : ""}</li>`).join("")}</ul>
      </div>`;
    })
    .join("");
}

function renderChannelStats(progress) {
  const p = progress || {};
  const by = p.by_channel || {};
  const total = (ch) => (by[ch] && by[ch].total) || 0;
  if ($("statGmail")) $("statGmail").textContent = String(total("gmail"));
  if ($("statLinkedin")) $("statLinkedin").textContent = String(total("linkedin"));
  if ($("statInstagram")) $("statInstagram").textContent = String(total("instagram"));
}

function renderDraftList() {
  const box = $("draftList");
  if (!box) return;
  const rows = outreachDrafts.filter((d) => outreachChannelFilter === "all" || d.channel === outreachChannelFilter);
  if (!rows.length) {
    box.innerHTML = `<div class="empty">No drafts for this filter.</div>`;
    return;
  }
  box.innerHTML = rows
    .map(
      (d) => `<article class="draft-card">
        <div class="dtop">
          <span class="dname">${escapeHtml(d.contact_name)}</span>
          <div>
            <span class="pill ch-${escapeAttr(d.channel || "gmail")}">${escapeHtml(d.channel_label || d.channel || "gmail")}</span>
            <span class="pill ${d.status === "replied" ? "ok" : "live"}">${escapeHtml(d.status)}</span>
          </div>
        </div>
        <div class="meta">${escapeHtml(d.contact_handle || d.contact_email)} · ${escapeHtml(d.subject)}</div>
        <div class="dbody">${escapeHtml(d.body)}</div>
        ${d.reply_snippet ? `<div class="meta" style="margin-top:0.35rem;color:var(--ok)">↩ ${escapeHtml(d.reply_snippet)}</div>` : ""}
      </article>`
    )
    .join("");
}

async function refreshOutreachPanel() {
  if (!outreachTaskId) return;
  try {
    const r = await api(`/api/tasks/${outreachTaskId}/outreach/drafts`);
    outreachDrafts = r.drafts || [];
    renderChannelStats(r.progress);
    renderDraftList();
    if ($("outreachOwnerMeta")) {
      $("outreachOwnerMeta").textContent = `${r.owner_name || "Owner"} · ${r.task_title || "outreach"} — draft once, blast Gmail + LinkedIn + Instagram.`;
    }
    $("outreachLog").textContent = JSON.stringify(r.progress, null, 2);
  } catch (e) {
    /* ignore until drafts exist */
  }
}

function renderTasks(meeting) {
  renderPeopleBoard(meeting);
  const box = $("tasks");
  if (!meeting.tasks.length) {
    box.innerHTML = `<div class="empty">No action items yet.</div>`;
    return;
  }
  box.innerHTML = meeting.tasks
    .map((t) => {
      const unclear = t.unclear_fields || [];
      const live = ["approved", "accepted", "blocked", "slipped", "escalated"].includes(t.status) || unclear.length;
      const ownerLabel = t.owner_name ? `→ ${t.owner_name}` : "→ UNCLEAR owner";
      return `<article class="task ${live ? "live" : ""} ${t.status === "done" ? "done" : ""} ${unclear.length ? "unclear" : ""}" data-id="${t.id}">
        <div class="task-top">
          <h4>${escapeHtml(t.title)} <span class="pill live">${escapeHtml(ownerLabel)}</span></h4>
          <div>
            <span class="pill live">${escapeHtml(t.status)}</span>
            <span class="pill ${t.confidence < 0.5 ? "low" : "ok"}">${t.confidence.toFixed(2)}</span>
            ${t.verdict ? `<span class="pill live">t${t.tier || 1} ${escapeHtml(t.verdict)}</span>` : ""}
            ${t.helper_type ? `<span class="pill live">${escapeHtml(t.helper_type)}</span>` : ""}
            ${unclear.map((u) => `<span class="pill warn">UNCLEAR ${escapeHtml(u)}</span>`).join("")}
          </div>
        </div>
        <p class="quote">“${escapeHtml(t.source_quote)}”</p>
        ${t.xai && (t.xai.reasoning_matrix || t.xai.suggested_action) ? `<details class="xai"><summary>Why this task (XAI)</summary><ul>${(t.xai.reasoning_matrix || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}<li><strong>Action:</strong> ${escapeHtml(t.xai.suggested_action || "")}</li></ul></details>` : ""}
        <div class="fields">
          <div><label>Owner name</label><input data-field="owner_name" value="${escapeAttr(t.owner_name)}" /></div>
          <div><label>Owner email</label><input data-field="owner_email" value="${escapeAttr(t.owner_email)}" /></div>
          <div><label>Deadline</label><input data-field="deadline" type="datetime-local" value="${toLocalInput(t.deadline)}" /></div>
          <button type="button" class="secondary saveTask">Save</button>
        </div>
        <div class="row">
          <a class="btn secondary" href="${escapeAttr(t.links.open)}" target="_blank" rel="noopener">Owner page</a>
          <button type="button" class="secondary actBtn" data-act="accept">Accept</button>
          <button type="button" class="secondary actBtn" data-act="decline">Decline</button>
          <button type="button" class="secondary actBtn" data-act="done">Done</button>
          <button type="button" class="secondary actBtn" data-act="blocked">Blocked</button>
          <button type="button" class="ghost remindBtn">Remind</button>
        </div>
      </article>`;
    })
    .join("");

  box.querySelectorAll(".actBtn").forEach((btn) => {
    btn.onclick = async () => {
      try {
        const id = btn.closest(".task").dataset.id;
        const meeting = await api(`/api/meetings/${meetingId}`);
        const task = meeting.tasks.find((x) => String(x.id) === String(id));
        const act = btn.dataset.act;
        const url = act === "blocked" ? task.links.blocked : task.links[act];
        const res = await fetch(url, { headers: { Accept: "application/json" } });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(JSON.stringify(data));
        term(`${act} → task #${id} · ${data.status || "ok"}`, "ok");
        await refreshMeeting();
      } catch (e) {
        term(String(e.message || e), "err");
      }
    };
  });

  box.querySelectorAll(".saveTask").forEach((btn) => {
    btn.onclick = async () => {
      const card = btn.closest(".task");
      const id = card.dataset.id;
      const deadlineRaw = card.querySelector('[data-field="deadline"]').value;
      await api(`/api/tasks/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          owner_name: card.querySelector('[data-field="owner_name"]').value,
          owner_email: card.querySelector('[data-field="owner_email"]').value,
          deadline: deadlineRaw ? new Date(deadlineRaw).toISOString() : null,
          unclear_fields: [],
        }),
      });
      term(`patched task #${id}`, "ok");
      await refreshMeeting();
    };
  });

  box.querySelectorAll(".remindBtn").forEach((btn) => {
    btn.onclick = async () => {
      const id = btn.closest(".task").dataset.id;
      const r = await api(`/api/slack/remind/${id}`, { method: "POST", body: "{}" });
      term(`remind #${id} ${JSON.stringify(r)}`, "ok");
    };
  });

  outreachTaskId = meeting.tasks.find((t) => t.helper_type === "outreach")?.id || meeting.tasks[0]?.id || null;
  if (outreachTaskId) refreshOutreachPanel();
}

async function refreshMeeting() {
  if (!meetingId) return;
  const m = await api(`/api/meetings/${meetingId}`);
  $("meetingMeta").textContent = `meeting #${m.id} · ${m.status} · audio_discarded=${m.audio_discarded}`;
  $("termSession").textContent = `meeting-${m.id}`;
  renderTasks(m);
  const ready = ["extracted", "approved", "distributed"].includes(m.status);
  $("approveBtn").disabled = !["extracted", "approved"].includes(m.status);
  $("distributeBtn").disabled = !(m.status === "approved" || m.status === "distributed");
  $("nudgeBtn").disabled = !ready;
  $("recapBtn").disabled = !ready;
  $("deleteBtn").disabled = false;
  $("extractBtn").disabled = false;
  $("outreachDraftBtn").disabled = !outreachTaskId;
  $("outreachApproveBtn").disabled = !outreachTaskId;
  $("outreachSendBtn").disabled = !outreachTaskId;
  if ($("outreachProgressBtn")) $("outreachProgressBtn").disabled = !outreachTaskId;
  await refreshMeetingList();
  setLive(`meeting #${m.id} · ${m.status} · ${m.tasks.length} tasks`);
}

/* —— actions —— */
$("uploadBtn").onclick = async () => {
  try {
    if (!$("consent").checked) throw new Error("Confirm consent first");
    const file = $("uploadFile").files[0];
    if (!file) throw new Error("Choose a file first");
    term(`upload ${file.name}`, "cmd");
    const fd = new FormData();
    fd.append("consent_accepted", "true");
    fd.append("title", $("title").value || file.name);
    fd.append("language_note", $("lang").value);
    fd.append("organiser_email", $("orgEmail").value);
    fd.append("organiser_name", "Organiser");
    fd.append("file", file);
    const res = await fetch("/api/meetings/upload", { method: "POST", body: fd });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail ? JSON.stringify(data.detail) : res.statusText);
    meetingId = data.id;
    $("transcript").value = data.transcript || "";
    await refreshMeeting();
    showView("actions");
    term(`ingested meeting #${data.id}`, "ok");
  } catch (e) {
    term(String(e.message || e), "err");
  }
};

$("createBtn").onclick = async () => {
  try {
    if (!$("consent").checked) throw new Error("Confirm consent first");
    term("ingest transcript", "cmd");
    const m = await api("/api/meetings", {
      method: "POST",
      body: JSON.stringify({
        title: $("title").value,
        transcript: $("transcript").value,
        language_note: $("lang").value,
        organiser_name: "Organiser",
        organiser_email: $("orgEmail").value,
        consent_accepted: true,
      }),
    });
    meetingId = m.id;
    await refreshMeeting();
    showView("actions");
    term(`meeting #${m.id} saved`, "ok");
  } catch (e) {
    term(String(e.message || e), "err");
  }
};

$("extractBtn").onclick = async () => {
  term("extract commitments", "cmd");
  await api(`/api/meetings/${meetingId}/extract`, { method: "POST", body: "{}" });
  await refreshMeeting();
  showView("actions");
  term("extraction complete", "ok");
};

$("approveBtn").onclick = async () => {
  try {
    term("approve clear tasks", "cmd");
    await api(`/api/meetings/${meetingId}/approve`, { method: "POST", body: "{}" });
    await refreshMeeting();
    term("approved", "ok");
  } catch (e) {
    term(String(e.message || e), "err");
  }
};

$("distributeBtn").onclick = async () => {
  term("distribute → slack/email", "cmd");
  await api(`/api/meetings/${meetingId}/distribute`, { method: "POST", body: "{}" });
  await refreshMeeting();
  await refreshSlackStatus();
  term("distributed", "ok");
};

$("nudgeBtn").onclick = async () => {
  term("nudge owners", "cmd");
  const r = await api(`/api/meetings/${meetingId}/nudge?force=true`, { method: "POST", body: "{}" });
  term(JSON.stringify(r.results || r), "ok");
};

$("recapBtn").onclick = async () => {
  term("generate recap", "cmd");
  const r = await api(`/api/meetings/${meetingId}/recap`, { method: "POST", body: "{}" });
  term(r.text.split("\n")[0], "ok");
  log(r.text);
};

$("deleteBtn").onclick = async () => {
  term(`delete meeting #${meetingId}`, "cmd");
  await api(`/api/meetings/${meetingId}`, { method: "DELETE" });
  meetingId = null;
  $("tasks").innerHTML = `<div class="empty">Meeting data deleted.</div>`;
  $("meetingMeta").textContent = "No meeting selected.";
  await refreshMeetingList();
  term("deleted", "ok");
};

$("outreachDraftBtn").onclick = async () => {
  try {
    term("mass outreach draft · Gmail + LinkedIn + Instagram", "cmd");
    const file = $("vendorCsv").files[0];
    let r;
    if (file) {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`/api/tasks/${outreachTaskId}/outreach/draft`, { method: "POST", body: fd });
      r = await res.json();
      if (!res.ok) throw new Error(JSON.stringify(r.detail || r));
    } else {
      r = await api(`/api/tasks/${outreachTaskId}/outreach/draft-sample`, { method: "POST", body: "{}" });
    }
    outreachDrafts = r.drafts || [];
    renderChannelStats(r.progress);
    renderDraftList();
    $("outreachLog").textContent = JSON.stringify(r.progress || r, null, 2);
    term(`drafted ${r.drafts.length} across channels`, "ok");
    showView("outreach");
  } catch (e) {
    term(String(e.message || e), "err");
  }
};

$("outreachApproveBtn").onclick = async () => {
  const r = await api(`/api/tasks/${outreachTaskId}/outreach/approve`, { method: "POST", body: "{}" });
  $("outreachLog").textContent = JSON.stringify(r, null, 2);
  term(`outreach approved ${r.approved}`, "ok");
  await refreshOutreachPanel();
};

$("outreachSendBtn").onclick = async () => {
  const r = await api(`/api/tasks/${outreachTaskId}/outreach/send`, { method: "POST", body: "{}" });
  $("outreachLog").textContent = JSON.stringify(r, null, 2);
  term(`mass send complete · ${r.sent} messages`, "ok");
  await refreshOutreachPanel();
};

$("outreachProgressBtn").onclick = async () => {
  await refreshOutreachPanel();
  term("outreach panel refreshed", "ok");
};

if ($("outreachMassDemoBtn")) {
  $("outreachMassDemoBtn").onclick = async () => {
    await $("demoBtn").onclick();
  };
}

document.querySelectorAll("#channelTabs button").forEach((btn) => {
  btn.addEventListener("click", () => {
    outreachChannelFilter = btn.dataset.ch || "all";
    document.querySelectorAll("#channelTabs button").forEach((b) => b.classList.toggle("active", b === btn));
    renderDraftList();
  });
});

$("demoBtn").onclick = () => runDemoLang("hi_en", "English + Hindi");
if ($("loadHiEn")) $("loadHiEn").onclick = () => runDemoLang("en", "English");
if ($("loadAr")) $("loadAr").onclick = () => runDemoLang("ar", "Arabic");

if ($("chatCompose")) {
  $("chatCompose").onsubmit = async (e) => {
    e.preventDefault();
    if (!meetingId || !chatSelected) {
      term("Pick someone on the right first", "err");
      return;
    }
    const text = ($("chatInput").value || "").trim();
    if (!text) return;
    try {
      const r = await api(`/api/meetings/${meetingId}/chat/dm`, {
        method: "POST",
        body: JSON.stringify({
          to_name: chatSelected.name,
          to_email: chatSelected.email,
          text,
          from_name: "You",
        }),
      });
      $("chatInput").value = "";
      renderChat(r);
      term(`Sent to ${chatSelected.name}`, "ok");
    } catch (err) {
      term(String(err.message || err), "err");
    }
  };
}

$("refreshMeetingsBtn").onclick = () => refreshMeetingList();
$("auditBtn").onclick = () => refreshAuditTable();

$("slackSaveBtn").onclick = async () => {
  const body = {
    webhook_url: $("slackWebhook").value.trim(),
    default_channel: $("slackChannel").value.trim(),
    email_map: $("slackEmailMap").value.trim() || "{}",
  };
  const token = $("slackBotToken").value.trim();
  if (token) body.bot_token = token;
  const r = await api("/api/slack/config", { method: "POST", body: JSON.stringify(body) });
  $("slackBotToken").value = "";
  $("slackLog").textContent = JSON.stringify(r, null, 2);
  await refreshSlackStatus();
  term("slack config saved", "ok");
};

$("slackTestBtn").onclick = async () => {
  term("slack test message", "cmd");
  const r = await api("/api/slack/test", { method: "POST", body: "{}" });
  $("slackLog").textContent = JSON.stringify(r, null, 2);
  term(JSON.stringify(r.config || r), r.error ? "err" : "ok");
  await refreshSlackStatus();
};

$("slackDemoBtn").onclick = async () => {
  const btn = $("slackDemoBtn");
  if (btn.disabled) return;
  btn.disabled = true;
  const prev = btn.textContent;
  btn.textContent = "Running… (~6s)";
  try {
    term("slack demo starting — watch your Slack channel", "cmd");
    term("ingest → extract → approve → distribute → nudge → recap…", "sys");
    const r = await api("/api/demo/slack", { method: "POST", body: "{}" });
    meetingId = r.meeting_id;
    outreachTaskId = r.outreach_task_id || outreachTaskId;
    const stepNames = (r.steps || []).map((s) => s.step).join(" → ");
    $("slackLog").textContent = JSON.stringify(
      { meeting_id: r.meeting_id, ownership: r.ownership, outreach: r.outreach, correlation_id: r.correlation_id, steps: r.steps, slack: r.slack },
      null,
      2
    );
    await refreshMeeting();
    showView("actions");
    term(`DONE meeting #${meetingId} · ${stepNames}`, "ok");
    term("People board: Priya / Amit / Sara — then Outreach tab for Gmail·LinkedIn·Instagram", "ok");
    setLive(`demo ok · meeting #${meetingId} · check Slack`);
    setTimeout(() => {
      showView("outreach");
      refreshOutreachPanel();
    }, 1800);
  } catch (e) {
    term(String(e.message || e), "err");
    $("slackLog").textContent = String(e.message || e);
  } finally {
    btn.disabled = false;
    btn.textContent = prev || "Run Slack demo";
  }
};

/* —— Basic commands only (non-tech friendly) —— */
async function runCommand(raw) {
  const line = raw.trim();
  if (!line) return;
  const cmd = line.split(/\s+/)[0].toLowerCase();
  try {
    switch (cmd) {
      case "/help":
        term("/help", "cmd");
        term("/demo — run demo (assigns tasks in chat)", "sys");
        term("/chat — open assignment chat", "sys");
        term("/outreach — Gmail · LinkedIn · Instagram", "sys");
        term("/home — go back home", "sys");
        break;
      case "/demo":
        await $("demoBtn").onclick();
        break;
      case "/chat":
        term("/chat", "cmd");
        showView("chat");
        if (!meetingId) term("Tip: run /demo first", "sys");
        break;
      case "/people":
      case "/actions":
        term("/people", "cmd");
        showView("actions");
        if (!meetingId) term("Tip: run /demo first", "sys");
        break;
      case "/outreach":
        term("/outreach", "cmd");
        showView("outreach");
        await refreshOutreachPanel();
        if (!outreachTaskId) term("Tip: run /demo first", "sys");
        break;
      case "/home":
      case "/meetings":
        term("/home", "cmd");
        showView("meetings");
        break;
      case "/slack":
        term("/slack", "cmd");
        showView("slack");
        break;
      case "/clear":
        $("termLog").innerHTML = "";
        term("Ready. Try /demo", "ok");
        break;
      default:
        term(line, "cmd");
        term("Try /demo  /chat  /outreach  /help", "err");
    }
  } catch (e) {
    term(String(e.message || e), "err");
  }
}

$("cmdForm").onsubmit = (e) => {
  e.preventDefault();
  const v = $("cmdInput").value;
  $("cmdInput").value = "";
  runCommand(v);
};

$("cmdInput").addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    $("cmdInput").value = "";
  }
});

document.querySelectorAll("#termQuick button").forEach((btn) => {
  btn.addEventListener("click", () => runCommand(btn.dataset.cmd || "/help"));
});

(async function init() {
  term("FollowThrough ready", "ok");
  term("Press Run demo — then chat shows who got which task", "sys");
  await loadConsent();
  await loadSamples();
  await loadHelpers();
  await refreshSlackStatus();
  await loadSlackForm();
  await refreshMeetingList();
  setLive("ready — press Run demo");
})();
