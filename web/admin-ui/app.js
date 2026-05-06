const state = {
  lastAuditEventId: null,
  bearerToken: localStorage.getItem("llmopsBearerToken") || "",
  adminApiKey: localStorage.getItem("llmopsAdminApiKey") || "",
  isAdmin: false,
};

const samples = [
  "ما المطلوب عند الإجابة على سؤال موارد بشرية؟",
  "هل يمكن تسجيل بيانات شخصية في سجلات النظام؟",
  "لماذا يجب أن تمر طلبات النماذج عبر بوابة النموذج؟",
  "ما الذي تتحقق منه الجاهزية قبل اعتبار الخدمة جاهزة؟",
  "هل يكفي تخزين التدقيق المحلي JSONL للإنتاج؟",
];

const $ = (selector) => document.querySelector(selector);

function statusClass(status) {
  if (["ok", "ready", "pass", "allow"].includes(status)) return "ok";
  if (["degraded", "warn", "misconfigured"].includes(status)) return "warn";
  return "bad";
}

async function fetchJson(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.bearerToken) {
    headers.Authorization = `Bearer ${state.bearerToken}`;
  }
  if (state.adminApiKey) {
    headers["X-Admin-API-Key"] = state.adminApiKey;
  }
  const response = await fetch(path, {
    headers,
    ...options,
  });
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }
  return response.json();
}

function renderSession(session) {
  state.isAdmin = Boolean(session.is_admin);
  $("#sessionUser").textContent = `${session.user_id} · ${session.tenant_id} · ${session.auth_mode}`;
  $("#sessionRoles").textContent = `roles: ${(session.roles || []).join(", ") || "none"}`;
  $("#sessionRoles").className = state.isAdmin ? "ok" : "warn";
  $("#runEval").disabled = !state.isAdmin;
  $("#runEval").title = state.isAdmin ? "Run evaluation" : "Admin role required";
}

async function loadSession() {
  try {
    const session = await fetchJson("/v1/auth/session");
    renderSession(session);
  } catch (error) {
    state.isAdmin = false;
    $("#sessionUser").textContent = "unauthenticated";
    $("#sessionRoles").textContent = error.message;
    $("#sessionRoles").className = "bad";
    $("#runEval").disabled = true;
  }
}

function renderTrace(response) {
  const trace = response.retrieval_trace || {};
  const safety = response.safety || {};
  const entries = {
    retrieved: trace.retrieved_count,
    citations: response.citations?.length || 0,
    index: trace.index_version,
    embedding: trace.embedding_model,
    policy: safety.policy_decision,
    reason: safety.policy_reason_code,
    freshness: trace.source_freshness_status,
    human_review: safety.requires_human_review,
    review_id: safety.human_review_id,
  };
  $("#traceList").innerHTML = Object.entries(entries)
    .map(([key, value]) => `<div><dt>${key}</dt><dd>${value ?? "unknown"}</dd></div>`)
    .join("");
}

function renderCitations(citations = []) {
  $("#citations").innerHTML = citations
    .map(
      (citation) => `
        <article class="citation">
          <strong>${citation.document_title}</strong>
          <code>${citation.source_id} / ${citation.chunk_id}</code>
          <p>${citation.quote_preview || ""}</p>
          <small>page ${citation.page ?? "?"} · confidence ${citation.confidence ?? "n/a"}</small>
        </article>
      `,
    )
    .join("");
}

async function loadReadiness() {
  const data = await fetchJson("/ready");
  $("#apiStatus").textContent = data.status;
  $("#apiStatus").className = statusClass(data.status);
  $("#dependencyList").innerHTML = Object.entries(data.dependencies || {})
    .map(
      ([name, dependency]) => `
        <div class="dependency">
          <span>${name}</span>
          <strong class="${statusClass(dependency.status)}">${dependency.status}</strong>
        </div>
      `,
    )
    .join("");
}

async function runRagQuery(event) {
  event.preventDefault();
  const payload = {
    question_ar: $("#message").value,
    language: "ar",
    require_citations: $("#requireCitations").checked,
    risk_level: $("#riskLevel").value,
  };
  $("#answerText").textContent = "جار تنفيذ الاستعلام...";
  const response = await fetchJson("/v1/rag/query", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  state.lastAuditEventId = response.audit_event_id;
  $("#answerText").textContent = response.answer_ar || response.answer || "";
  $("#disclaimerText").textContent = response.disclaimer_ar || "";
  $("#auditEventId").textContent = `audit: ${response.audit_event_id}`;
  $("#modelRoute").textContent = `${response.model?.provider || "model"} / ${response.model?.route_decision || "route"}`;
  renderTrace(response);
  renderCitations(response.citations || []);
}

async function runEvaluation() {
  $("#evalSummary").textContent = "جار تشغيل التقييم...";
  const result = await fetchJson("/v1/evals/run", { method: "POST", body: "{}" });
  const gates = Object.entries(result.gates || {})
    .map(
      ([name, gate]) => `
        <div class="gate">
          <span>${name}</span>
          <strong class="${statusClass(gate.status)}">${gate.score} · ${gate.status}</strong>
        </div>
      `,
    )
    .join("");
  $("#evalSummary").innerHTML = `
    <div class="gate">
      <span>run</span>
      <strong class="${statusClass(result.status)}">${result.run_id}</strong>
    </div>
    <div class="gate">
      <span>goldens</span>
      <strong>${result.goldens_loaded}</strong>
    </div>
    ${gates}
  `;
}

async function loadAuditEvent() {
  if (!state.lastAuditEventId) {
    $("#auditOutput").textContent = "Run a RAG query first.";
    return;
  }
  const event = await fetchJson(`/v1/audit/events/${state.lastAuditEventId}`);
  $("#auditOutput").textContent = JSON.stringify(event, null, 2);
}

function renderHumanReviews(items = []) {
  if (!items.length) {
    $("#reviewQueue").textContent = "لا توجد طلبات مراجعة بشرية معلقة.";
    return;
  }
  $("#reviewQueue").innerHTML = items
    .map(
      (item) => `
        <article class="review-item">
          <div>
            <strong>${item.review_id}</strong>
            <code>${item.status}</code>
          </div>
          <p>${item.query_preview}</p>
          <small>${item.reason_code} · freshness ${item.source_freshness_status} · citations ${item.citation_count}</small>
          <div class="review-actions">
            <button type="button" data-review="${item.review_id}" data-status="approved">Approve</button>
            <button type="button" data-review="${item.review_id}" data-status="rejected">Reject</button>
            <button type="button" data-review="${item.review_id}" data-status="resolved">Resolve</button>
          </div>
        </article>
      `,
    )
    .join("");
}

async function loadHumanReviews() {
  $("#reviewQueue").textContent = "جار تحميل قائمة المراجعة...";
  const items = await fetchJson("/v1/human-review?status=pending");
  renderHumanReviews(items);
}

async function updateHumanReview(reviewId, status) {
  await fetchJson(`/v1/human-review/${reviewId}`, {
    method: "PATCH",
    body: JSON.stringify({ status, reviewer_note: "Updated from portfolio admin UI." }),
  });
  await loadHumanReviews();
}

function wireEvents() {
  $("#ragForm").addEventListener("submit", runRagQuery);
  $("#refreshReady").addEventListener("click", loadReadiness);
  $("#runEval").addEventListener("click", runEvaluation);
  $("#loadAudit").addEventListener("click", loadAuditEvent);
  $("#checkSession").addEventListener("click", loadSession);
  $("#loadReviews").addEventListener("click", loadHumanReviews);
  $("#reviewQueue").addEventListener("click", (event) => {
    const button = event.target.closest("button[data-review]");
    if (!button) return;
    updateHumanReview(button.dataset.review, button.dataset.status).catch((error) => {
      $("#reviewQueue").textContent = error.message;
    });
  });
  $("#saveToken").addEventListener("click", () => {
    state.bearerToken = $("#bearerToken").value.trim();
    state.adminApiKey = $("#adminApiKey").value.trim();
    localStorage.setItem("llmopsBearerToken", state.bearerToken);
    localStorage.setItem("llmopsAdminApiKey", state.adminApiKey);
    loadSession();
  });
  $("#clearToken").addEventListener("click", () => {
    state.bearerToken = "";
    state.adminApiKey = "";
    $("#bearerToken").value = "";
    $("#adminApiKey").value = "";
    localStorage.removeItem("llmopsBearerToken");
    localStorage.removeItem("llmopsAdminApiKey");
    loadSession();
  });
  $("#sampleButton").addEventListener("click", () => {
    const current = samples.indexOf($("#message").value);
    $("#message").value = samples[(current + 1) % samples.length];
  });
}

wireEvents();
$("#bearerToken").value = state.bearerToken;
$("#adminApiKey").value = state.adminApiKey;
loadSession();
loadReadiness().catch((error) => {
  $("#apiStatus").textContent = "unavailable";
  $("#apiStatus").className = "bad";
  $("#dependencyList").textContent = error.message;
});
