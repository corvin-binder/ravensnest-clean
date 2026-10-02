"use strict";
const $ = id => document.getElementById(id);
const storageKey = "interview-drill:" + location.port;
const token = location.hash.slice(1) || sessionStorage.getItem(storageKey) || "";
if (token) sessionStorage.setItem(storageKey, token);
history.replaceState(null, "", "/");
let S = null, sending = false, shownKey = "";
const LABELS = {0: "miss", 1: "weak", 2: "partial", 3: "strong"};

async function api(path, body) {
  const options = {headers: {"X-Chat-Token": token}};
  if (body !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function list(title, items) {
  const frag = document.createDocumentFragment();
  if (!items || !items.length) return frag;
  frag.append(el("div", "label", title));
  const ul = el("ul");
  for (const item of items) ul.append(el("li", "", item));
  frag.append(ul);
  return frag;
}

function verdictBlock(section, heading, attempt, full) {
  section.replaceChildren();
  if (!attempt) { section.hidden = true; return; }
  section.hidden = false;
  const v = attempt.verdict;
  section.append(el("h2", "", heading));
  const top = el("p");
  top.append(el("span", "score s" + v.score, v.score + "/3"), document.createTextNode(LABELS[v.score] + " · " + attempt.words + " words" + (attempt.seconds != null ? " · " + Math.round(attempt.seconds) + " s" : "") + (attempt.due ? " · next " + attempt.due + " (" + attempt.schedule + ")" : "")));
  section.append(top);
  if (v.delivery && v.delivery.length) {
    const flags = el("p");
    for (const flag of v.delivery) flags.append(el("span", "tag", flag));
    section.append(flags);
  }
  section.append(el("p", "", v.feedback));
  if (full) {
    section.append(list("Missed", v.missed), list("Traps that fired", v.traps), list("Hit", v.hit));
    if (v.model_answer) { section.append(el("div", "label", "Model answer — built from your material"), el("div", "model", v.model_answer)); }
  }
  section.append(el("div", "label", "Your answer"), el("div", "yours", attempt.answer));
}

function render(state) {
  S = state;
  const done = state.phase === "done" || state.ended;
  $("title").textContent = state.bank;
  document.title = "Drill · " + state.bank;
  $("model").textContent = "Grader " + state.provider + " / " + state.model + " · card " + state.position + " of " + state.total;
  $("error").textContent = state.error || "";
  const strip = $("strip");
  strip.replaceChildren();
  for (const h of state.history) {
    const li = el("li", "s" + (h.retry_score ?? h.score), h.id + " " + h.score + (h.retry_score != null ? "→" + h.retry_score : "") + (h.repeat ? " (again)" : ""));
    strip.append(li);
  }
  const card = state.card;
  $("card").hidden = !card;
  if (card) {
    $("meta").textContent = card.id + " · " + card.title + " · " + card.schedule + (card.repeat ? " · second pass this session" : "") + (card.tags.length ? " · " + card.tags.join(", ") : "");
    $("question").textContent = card.asked;
  }
  verdictBlock($("first"), "Verdict", state.first, true);
  verdictBlock($("retry"), "Retry", state.retry, false);
  const summary = $("summary");
  summary.hidden = !done;
  if (done) {
    summary.replaceChildren(el("h2", "", state.ended ? "Session saved" : "Queue finished"),
      el("p", "", state.history.length + " attempts logged. " + (state.ended ? "You can close this window and return to the main chat." : "Press End session to save and hand back to the main chat.")));
  }
  const phase = state.phase, busy = state.busy;
  const awaiting = !done && !busy && (phase === "asking" || (phase === "verdict" && state.needs_retry));
  $("composer").hidden = !awaiting && !busy;
  $("text").disabled = !awaiting || sending;
  $("send").disabled = !awaiting || sending;
  $("send").textContent = phase === "verdict" || phase === "retry_grading" ? "Submit retry" : "Submit";
  $("text").placeholder = phase === "verdict" ? "Now say it the strong way — use the model answer, in your words." : "Answer as you would say it.";
  $("pass").hidden = !(phase === "asking" && !busy);
  $("skip").hidden = !(phase === "asking" && !busy);
  $("next").hidden = !(!busy && (phase === "retry_verdict" || (phase === "verdict" && !state.needs_retry)));
  $("regrade").hidden = !(state.error && state.pending_text && !busy);
  $("end").disabled = busy || state.ended;
  $("status").textContent = state.ended ? "Saved." : busy ? "Grading…" : done ? "All cards done." :
    phase === "asking" ? "Answer, pass, or skip." : phase === "verdict" && state.needs_retry ? "Retry now, then the card comes back later this session." : "Next when ready.";
  const key = phase + ":" + state.position;
  if (key !== shownKey) {
    shownKey = key;
    if (awaiting) {
      if (!$("text").value && state.pending_text) $("text").value = state.pending_text;
      $("text").focus();
    }
    if (phase === "verdict") $("first").scrollIntoView({behavior: "smooth", block: "start"});
    updateCount();
  }
  if (!$("text").value && state.pending_text && state.error) $("text").value = state.pending_text;
}

function updateCount() {
  const words = ($("text").value.match(/[\w'’-]+/g) || []).length;
  $("count").textContent = words + " words";
}

async function act(path, body) {
  sending = true;
  if (S) render(S);
  try { render(await api(path, body || {})); }
  catch (error) { $("error").textContent = error.message; }
  finally { sending = false; if (S) render(S); }
}

async function poll() {
  try { render(await api("/state")); }
  catch (error) { $("status").textContent = "Connection interrupted. Reopen the launch URL."; $("error").textContent = error.message; }
  if (!S || !S.ended) setTimeout(poll, 900);
}

$("composer").addEventListener("submit", async event => {
  event.preventDefault();
  const text = $("text").value;
  if (!text.trim() || sending) return;
  await act("/answer", {text});
  if (S && !S.error) { $("text").value = ""; updateCount(); }
});
$("text").addEventListener("keydown", event => {
  if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) { event.preventDefault(); $("composer").requestSubmit(); }
});
$("text").addEventListener("input", updateCount);
$("pass").addEventListener("click", () => act("/pass"));
$("skip").addEventListener("click", () => act("/skip"));
$("next").addEventListener("click", () => act("/next"));
$("regrade").addEventListener("click", async () => { $("text").value = ""; await act("/regrade"); });
$("end").addEventListener("click", () => {
  if ($("text").value.trim() && !confirm("Your answer has not been submitted. End anyway?")) return;
  act("/end");
});
poll();
