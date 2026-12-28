"use strict";

const $ = (id) => document.getElementById(id);
const agentNames = {
  knowledge_agent: ["Knowledge Agent", "⌕"], pedagogy_agent: ["Pedagogy Agent", "◇"],
  content_agent: ["Content Agent", "≡"], visual_agent: ["Visual Agent", "▧"],
  assessment_agent: ["Assessment Agent", "✓"], validation_agent: ["Validation Agent", "◎"],
};
const tabs = ["knowledge", "strategies", "lesson", "visuals", "exercises", "validation"];
let current = null;
let stream = null;
let renderedResults = "";

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = String(text);
  return node;
}
function label(key) { return key.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase()); }
function seconds(value) { return value === null || value === undefined ? "—" : value > 0 && value < 0.1 ? "<0.1s" : value < 60 ? `${value.toFixed(1)}s` : `${Math.floor(value / 60)}m ${Math.floor(value % 60)}s`; }
function number(value) { return value === null || value === undefined ? "—" : value.toLocaleString(); }
function money(value) { return value === null || value === undefined ? "—" : value === 0 ? "$0.00" : `$${value.toFixed(6)}`; }
function pill(status) { return element("span", `pill ${status.toLowerCase()}`, status); }
function contentText(text) {
  const node = element("div", "content-text", text);
  node.dir = "auto";
  return node;
}
function empty(panel, title, description) {
  const box = element("div", "empty");
  box.append(element("div", "empty-icon", "◇"), element("strong", "", title), element("p", "", description));
  panel.append(box);
}
function heading(panel, text) { panel.append(element("h4", "group-title", text)); }
function card(panel, title) {
  const box = element("article", "result-block");
  if (title) { const h = element("h4", "", title); h.dir = "auto"; box.append(h); }
  panel.append(box);
  return box;
}
function renderValue(value) {
  if (value === null || value === undefined) return element("span", "muted", "Not provided");
  if (typeof value !== "object") return contentText(value);
  if (Array.isArray(value)) {
    if (!value.length) return element("span", "muted", "None");
    const list = element("div", "");
    value.forEach((item) => {
      const row = element("div", typeof item === "object" ? "result-block" : "");
      row.append(renderValue(item)); list.append(row);
    });
    return list;
  }
  const dl = element("dl", "data-grid");
  Object.entries(value).forEach(([key, item]) => {
    const dd = element("dd");
    if (key.endsWith("_refs") || key.endsWith("_id")) {
      dd.append(element("span", "source-id", Array.isArray(item) ? item.join(" · ") : item));
    } else dd.append(renderValue(item));
    dl.append(element("dt", "", label(key)), dd);
  });
  return dl;
}
function selectedData(panel, data, keys) {
  keys.forEach((key) => {
    const value = data?.[key];
    if (value === undefined || value === null || (Array.isArray(value) && !value.length)) return;
    heading(panel, label(key));
    panel.append(renderValue(value));
  });
}
function sources(panel, title, documents) {
  if (!documents?.length) return;
  heading(panel, title);
  documents.forEach((document) => {
    const box = card(panel, document.metadata?.title || label(document.source_type || "Source"));
    box.append(element("p", "source-meta", `${document.source_path}${document.printed_page ? ` · Page ${document.printed_page}` : ""}`),
      contentText(document.content), element("p", "source-id", document.chunk_id));
  });
}

function renderKnowledge(panel, value) {
  if (!value) return empty(panel, "Start with trusted sources", "Retrieved curriculum, pedagogical evidence and source references will appear here.");
  if (value.status === "needs_clarification") {
    panel.append(element("div", "alert", "Topic clarification needed: related passages were retrieved, but they were not confirmed as a match. This is a curriculum-scope check, not an LLM failure. Use a more precise topic or retry after a matching correction."));
  } else panel.append(pill(value.status === "success" ? "Completed" : "Failed"));
  sources(panel, "Official learning objectives", value.official_objectives);
  sources(panel, "Pedagogical references", value.pedagogical_references);
  sources(panel, "Source evidence", value.source_evidence?.filter((item) =>
    ![...(value.official_objectives || []), ...(value.pedagogical_references || [])].some((doc) => doc.chunk_id === item.chunk_id)));
  selectedData(panel, value, ["concept_nodes", "concept_edges", "limitations"]);
}
function renderStrategies(panel, plan) {
  if (!plan) return empty(panel, "A strategy for your learners", "Selected teaching approaches and their justification will appear after planning.");
  selectedData(panel, plan, ["teaching_approaches", "differentiation_plan", "prerequisites", "formative_checkpoints", "limitations"]);
}
function renderLesson(panel, plan, course) {
  if (!plan && !course) return empty(panel, "A structured lesson, ready to review", "The timed lesson plan, student explanations and worked examples will appear here.");
  if (plan) {
    card(panel, plan.lesson_title).append(renderValue({session_competency: plan.session_competency, learning_objectives: plan.learning_objectives}));
    heading(panel, "Lesson phases");
    (plan.lesson_phases || []).forEach((phase) => {
      const box = card(panel);
      const head = element("div", "phase-head");
      head.append(element("h4", "", label(phase.phase_type || phase.phase_id)), element("span", "pill", `${phase.duration_minutes} min`));
      box.append(head, renderValue({teacher_actions: phase.teacher_actions, learner_actions: phase.learner_actions,
        expected_result: phase.expected_result, formative_check: phase.formative_check}));
    });
  }
  if (course) {
    heading(panel, "Student course");
    (course.sections || []).forEach((section) => card(panel, section.title).append(renderValue(section.explanations)));
    selectedData(panel, course, ["worked_examples", "guided_practice", "key_takeaways", "limitations"]);
  }
}
function renderVisuals(panel, value) {
  if (!value) return empty(panel, "See the ideas take shape", "Real rendered Mermaid diagrams and verified visual assets will appear here.");
  const assets = [...(value.illustrations || []), ...(value.charts || []), ...(value.diagrams || []), ...(value.concept_graph ? [value.concept_graph] : [])];
  if (!assets.length) empty(panel, "No rendered visual available", "Check the tool responses below for unavailable or failed assets.");
  assets.forEach((asset) => {
    const box = card(panel, asset.description || "Lesson visual");
    const image = element("img", "visual-image");
    image.src = `/api/assets/${encodeURIComponent(asset.asset_id)}`;
    image.alt = asset.alt_text || asset.description || "Generated lesson diagram";
    image.loading = "lazy";
    image.addEventListener("error", () => { image.hidden = true; box.append(element("p", "error-detail", "This asset could not be loaded or failed verification.")); });
    box.append(image, element("p", "visual-caption", `${label(asset.source?.kind || "Unknown source")} · ${asset.validation_status}`));
    if (asset.source?.mermaid) {
      const details = element("details", "code-details");
      details.append(element("summary", "", "View Mermaid source"), element("pre", "", asset.source.mermaid));
      box.append(details);
    }
  });
  selectedData(panel, value, ["unavailable_assets", "asset_errors"]);
}
function renderExercises(panel, value) {
  if (!value) return empty(panel, "Practice with a purpose", "Aligned activities, answer keys and formative assessment will appear here.");
  const activities = new Map();
  (value.differentiated_activities || []).forEach((item) => activities.set(item.activity_id, {...item, purpose: "Practice"}));
  (value.formative_assessments || []).forEach((item) => activities.set(item.activity_id, {...item, purpose: activities.has(item.activity_id) ? "Practice · Formative check" : "Formative check"}));
  const keys = new Map((value.answer_keys || []).map((item) => [item.activity_id, item]));
  activities.forEach((activity) => {
    const box = card(panel, activity.purpose);
    box.append(contentText(activity.instruction), renderValue({problem: activity.problem, duration_minutes: activity.duration_minutes,
      success_indicator: activity.success_indicator, variant: activity.variant}));
    const key = keys.get(activity.activity_id);
    if (key) {
      const answer = element("div", "answer");
      answer.append(element("div", "label", `CORRECTION · ${label(key.provenance)}`), renderValue(key.expected_answer), contentText(key.explanation));
      box.append(answer);
    }
  });
  selectedData(panel, value, ["success_criteria", "feedback_templates", "remediation_activities", "observation_grid", "limitations"]);
}
function renderValidation(panel, value) {
  if (!value) return empty(panel, "Checks before the classroom", "Completeness, timing, source references and consistency checks will appear here.");
  const alert = element("div", `alert ${value.status === "ready_for_review" ? "success" : "error"}`,
    value.status === "ready_for_review" ? "Checks passed. This lesson is a draft awaiting teacher review." : "This lesson needs attention before approval.");
  panel.append(alert, contentText(value.summary_fr));
  heading(panel, "Deterministic checks");
  (value.checks || []).forEach((check) => {
    const row = card(panel);
    row.append(pill(check.passed ? "Completed" : "Failed"), renderValue(check));
  });
  selectedData(panel, value, ["issues", "revision_targets", "source_trace"]);
}
function renderResults(results) {
  const serialized = JSON.stringify(results);
  if (serialized === renderedResults) return;
  renderedResults = serialized;
  tabs.forEach((tab) => $(`panel-${tab}`).replaceChildren());
  renderKnowledge($("panel-knowledge"), results.knowledge);
  renderStrategies($("panel-strategies"), results.pedagogical_plan);
  renderLesson($("panel-lesson"), results.pedagogical_plan, results.lesson_content);
  renderVisuals($("panel-visuals"), results.visual_assets);
  renderExercises($("panel-exercises"), results.assessment);
  renderValidation($("panel-validation"), results.validation_report);
}

function paintAgents() {
  const agents = current?.agents || {};
  $("agents").replaceChildren(); $("metrics-body").replaceChildren();
  Object.entries(agentNames).forEach(([id, [name, icon]]) => {
    const agent = agents[id] || {status: "Pending", seconds: 0, attempts: 0};
    const duration = agent.seconds + (agent.running_since ? Date.now() / 1000 - agent.running_since : 0);
    const tile = element("div", `agent ${agent.status.toLowerCase()}`);
    const top = element("div", "agent-top");
    top.append(element("span", "agent-icon", icon), pill(agent.status));
    if (agent.status === "Running") top.lastChild.prepend(element("span", "spinner"));
    tile.append(top, element("div", "agent-name", name), element("div", "agent-time",
      agent.attempts ? `${seconds(duration)}${agent.attempts > 1 ? ` · ${agent.attempts} attempts` : ""}` : current?.finished_at ? "Not executed" : "Waiting to execute"));
    if (agent.error) tile.title = agent.error;
    $("agents").append(tile);
    const row = element("tr");
    const model = element("td", "", agent.provider === "deterministic" ? "Deterministic" : agent.provider || "—");
    if (agent.model) model.append(element("small", "", agent.model));
    if (agent.gpu_bytes > 0) model.append(element("small", "", `${(agent.gpu_bytes / 1024 ** 3).toFixed(1)} GiB GPU verified`));
    row.append(element("td", "", name.replace(" Agent", "")), model,
      element("td", "", agent.attempts ? seconds(duration) : "—"),
      element("td", "", `${number(agent.prompt_tokens)} / ${number(agent.completion_tokens)}`),
      element("td", "", money(agent.cost)), element("td", "", agent.attempts ? agent.tool_calls || 0 : "—"));
    $("metrics-body").append(row);
  });
  $("workflow-count").textContent = `${Object.values(agents).filter((a) => a.status === "Completed").length} of 6 completed`;
  if (current) {
    const total = (current.finished_at || Date.now() / 1000) - current.started_at;
    $("run-time").textContent = `${current.finished_at ? "Finished in" : "Elapsed"} ${seconds(total)}`;
    $("metric-time").textContent = seconds(total);
  }
}
function renderCalls(run) {
  $("calls").replaceChildren(); $("errors").replaceChildren();
  for (const [title, values] of [["LangGraph tools", run.tools], ["MCP calls", run.mcp_calls]]) {
    if (!values.length) continue;
    $("calls").append(element("div", "calls-heading", title));
    const list = element("ul", "call-list");
    values.forEach((item) => {
      const row = element("li");
      row.append(element("span", "", `${item.name}${item.seconds !== undefined ? ` · ${seconds(item.seconds)}` : ""}`), pill(item.status));
      list.append(row);
    });
    $("calls").append(list);
  }
  Object.entries(run.agents).filter(([, a]) => a.error).forEach(([id, a]) => {
    $("errors").append(element("div", "error-detail", `${agentNames[id][0]}: ${a.error}`));
  });
}
function update(run) {
  current = run;
  paintAgents(); renderResults(run.results || {}); renderCalls(run);
  const agents = Object.values(run.agents);
  const tokens = agents.filter((a) => a.prompt_tokens !== null && a.completion_tokens !== null);
  const costs = agents.filter((a) => a.cost !== null);
  $("metric-tokens").textContent = tokens.length ? number(tokens.reduce((sum, a) => sum + a.prompt_tokens + a.completion_tokens, 0)) : "—";
  $("metric-cost").textContent = costs.length ? money(costs.reduce((sum, a) => sum + a.cost, 0)) : "—";
  $("metric-tools").textContent = `${run.tools.length} / ${run.mcp_calls.length}`;
  const busy = run.status === "Running";
  $("generate").disabled = busy;
  $("generate-label").textContent = busy ? "Generating lesson…" : "Generate lesson";
  $("generate-icon").textContent = busy ? "" : "↗";
  $("generate-icon").className = busy ? "spinner" : "";
  $("run-badge").className = `pill ${run.status.toLowerCase()}`;
  $("run-badge").textContent = busy ? "Workflow running" : run.status === "Completed" ? "Ready for review" : "Needs attention";
  $("run-alert").hidden = busy;
  $("run-alert").className = `alert ${run.status === "Completed" ? "success" : "error"}`;
  $("run-alert").textContent = run.error || "Lesson generated and checked. Teacher approval is still required.";
  $("result-note").textContent = busy ? "Results appear as each agent finishes." : run.status === "Completed" ? "Complete draft · Review before classroom use." : "Review the available results and reported errors.";
  $("download").disabled = !run.lesson;
  $("retry").hidden = run.status !== "Failed";
  if (!busy && stream) { stream.close(); stream = null; }
}
async function requestJSON(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(`${data.error || "Request failed"}${data.fields ? " " + data.fields.map((f) => `${f.field}: ${f.message}`).join("; ") : ""}`);
  return data;
}
async function connect(id) {
  if (stream) stream.close();
  update(await requestJSON(`/api/runs/${encodeURIComponent(id)}`));
  if (current.status !== "Running") return;
  stream = new EventSource(`/api/runs/${encodeURIComponent(id)}/events`);
  stream.addEventListener("snapshot", (event) => update(JSON.parse(event.data)));
  stream.onerror = () => {
    if (current?.status === "Running") {
      $("run-alert").hidden = false; $("run-alert").className = "alert";
      $("run-alert").textContent = "The live connection was interrupted. Reconnecting to the same run…";
    }
  };
}

$("lesson-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("form-error").hidden = true;
  $("generate").disabled = true;
  const preferences = $("preferences").value.trim();
  const objectives = $("objectives").value.trim();
  const instructions = [objectives ? `Teacher-requested learning objectives (preferences, not official curriculum):\n${objectives}` : "", preferences].filter(Boolean).join("\n\n");
  const payload = {subject: $("subject").value, topic: $("topic").value.trim(), grade: Number($("grade").value),
    duration_minutes: Number($("duration").value), language: $("language").value,
    class_profile: $("profile").value.trim() || null,
    resources: $("resources").value.split(",").map((v) => v.trim()).filter(Boolean),
    instructions: instructions || null,
    visual_preferences: {mermaid: $("mermaid").checked, required: $("mermaid").checked, max_visuals: 1}};
  try {
    const run = await requestJSON("/api/runs", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
    localStorage.setItem("pedagoai-run", run.id);
    await connect(run.id);
  } catch (error) {
    $("form-error").textContent = error.message; $("form-error").hidden = false;
    $("generate").disabled = false;
  }
});
document.querySelectorAll("[role=tab]").forEach((tab, index, buttons) => {
  tab.addEventListener("click", () => {
    buttons.forEach((button) => { const active = button === tab; button.setAttribute("aria-selected", active); button.tabIndex = active ? 0 : -1; $(`panel-${button.dataset.tab}`).hidden = !active; });
  });
  tab.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === "Home" ? 0 : event.key === "End" ? buttons.length - 1 : (index + (event.key === "ArrowRight" ? 1 : -1) + buttons.length) % buttons.length;
    buttons[next].click(); buttons[next].focus();
  });
});
$("download").addEventListener("click", () => {
  if (!current?.lesson) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(current.lesson, null, 2)], {type: "application/json"}));
  const link = element("a"); link.href = url; link.download = `pedagoai-${current.id}.json`; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$("retry").addEventListener("click", async () => {
  if (!current || current.status !== "Failed") return;
  $("retry").disabled = true;
  try {
    const run = await requestJSON(`/api/runs/${encodeURIComponent(current.id)}/retry`, {method: "POST"});
    localStorage.setItem("pedagoai-run", run.id);
    await connect(run.id);
  } catch (error) {
    $("run-alert").hidden = false; $("run-alert").textContent = error.message;
  } finally { $("retry").disabled = false; }
});
setInterval(() => { if (current?.status === "Running") paintAgents(); }, 1000);
paintAgents(); renderResults({});
requestJSON("/api/config").then(async (config) => {
  $("runtime").textContent = `${label(config.generation_mode)}${config.model ? ` · ${config.model}` : ""}`;
  const previous = new URLSearchParams(location.search).get("run") || localStorage.getItem("pedagoai-run");
  if (previous) {
    try { await connect(previous); }
    catch { localStorage.removeItem("pedagoai-run"); }
  }
}).catch((error) => {
  $("runtime").textContent = "Backend unavailable";
  $("form-error").textContent = error.message; $("form-error").hidden = false;
  $("generate").disabled = true;
});
