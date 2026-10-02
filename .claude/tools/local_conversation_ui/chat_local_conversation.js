"use strict";
const $ = id => document.getElementById(id);
const storageKey = "local-conversation:" + location.port;
const token = location.hash.slice(1) || sessionStorage.getItem(storageKey) || "";
if (token) sessionStorage.setItem(storageKey, token);
history.replaceState(null, "", "/");
let ended = false, busy = false, pending = false, sending = false, rendered = "";
let draftKey = "";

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

function controls() {
  $("send").disabled = busy || pending || ended || sending;
  $("text").disabled = ended;
  $("end").disabled = busy || ended || sending;
  $("retry").hidden = !pending || busy || ended;
  $("retry").disabled = sending;
}

function render(state) {
  ended = state.status !== "active";
  busy = state.busy;
  pending = state.awaiting_reply;
  $("title").textContent = state.title;
  document.title = state.title;
  $("model").textContent = state.model + " · " + (state.provider === "openrouter" ? "OpenRouter credits" : "Subscription via " + state.provider);
  $("error").textContent = state.error;
  $("status").textContent = ended ? "Conversation saved for ingestion. You can close this window and return to the main chat." : busy ? "Thinking…" : pending ? "Your message is saved. Retry the reply or end the conversation." : "Ready when you are.";
  if (!draftKey) {
    draftKey = "draft:" + state.id;
    $("text").value = sessionStorage.getItem(draftKey) || "";
  }
  const next = JSON.stringify(state.messages);
  if (rendered !== next) {
    rendered = next;
    const list = $("messages");
    const nearBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 100;
    list.replaceChildren();
    if (!state.messages.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "Your conversation is ready, with the background already in place. Start whenever you like.";
      list.append(empty);
    }
    for (const message of state.messages) {
      const article = document.createElement("article");
      article.className = "message " + message.role;
      const label = document.createElement("div");
      label.className = "label";
      label.textContent = message.author === "main-agent" ? "SESSION KICKOFF" : message.role === "user" ? "YOU" : "ASSISTANT";
      const body = document.createElement("div");
      body.className = "body";
      body.textContent = message.content;
      article.append(label, body);
      list.append(article);
    }
    if (nearBottom) list.scrollTop = list.scrollHeight;
  }
  controls();
}

async function poll() {
  if (ended) return;
  try { render(await api("/state")); }
  catch (error) { $("status").textContent = "Connection interrupted. Reopen the launch URL or resume this session from the main chat."; $("error").textContent = error.message; }
  if (!ended) setTimeout(poll, 900);
}

$("composer").addEventListener("submit", async event => {
  event.preventDefault();
  const text = $("text").value;
  if (!text.trim() || busy || pending || ended || sending) return;
  sending = true; controls();
  try {
    render(await api("/send", {text}));
    $("text").value = "";
    sessionStorage.removeItem(draftKey);
  } catch (error) { $("error").textContent = error.message; }
  finally { sending = false; controls(); $("text").focus(); }
});
$("text").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) { event.preventDefault(); $("composer").requestSubmit(); }
});
$("text").addEventListener("input", () => { if (draftKey) sessionStorage.setItem(draftKey, $("text").value); });
$("retry").addEventListener("click", async () => {
  sending = true; controls();
  try { render(await api("/retry", {})); }
  catch (error) { $("error").textContent = error.message; }
  finally { sending = false; controls(); }
});
$("end").addEventListener("click", async () => {
  if ($("text").value.trim() && !confirm("Your draft has not been sent. End the conversation anyway?")) return;
  sending = true; controls();
  try { render(await api("/end", {})); }
  catch (error) { $("error").textContent = error.message; }
  finally { sending = false; controls(); }
});
poll();
