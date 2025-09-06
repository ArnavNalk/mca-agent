const CHAT_ID = "mca_agent_session_v1";
const CACHE_ID = "mca_agent_cache_v1";
const THEME_KEY = "mca_agent_theme_v1";
const API_BASE = "http://127.0.0.1:8000"; // backend FastAPI

const chatEl = document.getElementById("chat");
const inputEl = document.getElementById("input");
const sendEl = document.getElementById("send");
const landingEl = document.getElementById("landing");
const themeToggle = document.getElementById("themeToggle");
const themeIcon = document.getElementById("themeIcon");

/* Theme */
function applyTheme(theme){
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem(THEME_KEY, theme);
  themeIcon.textContent = theme === "dark" ? "🌙" : "☀️";
}
(function initTheme(){
  applyTheme(localStorage.getItem(THEME_KEY) || "dark");
})();
themeToggle.addEventListener("click", ()=>{
  const cur = document.documentElement.getAttribute("data-theme") || "dark";
  applyTheme(cur === "dark" ? "light" : "dark");
});

/* Landing + background control */
function hideLanding(){
  landingEl.classList.add("hide");
  const bg = document.getElementById("bg");
  if (bg) bg.style.display = "none"; // hide bg after entering chat
  setTimeout(()=> { landingEl.style.display = "none"; }, 400);
}
landingEl.addEventListener("click", hideLanding);
// swipe up
let startY=null;
landingEl.addEventListener("touchstart", e=> startY = e.touches[0].clientY);
landingEl.addEventListener("touchmove", e=>{
  if (startY===null) return;
  const dy = startY - e.touches[0].clientY;
  if (dy > 40) hideLanding();
});

/* Session + cache */
function loadState() {
  let msgs = JSON.parse(localStorage.getItem(CHAT_ID) || "null");
  if (!msgs) msgs = [{ role: "assistant", content: "Hi, I’m MCA Agent. Ask me about MCA reports (2007–2025)." }];
  let cache = JSON.parse(localStorage.getItem(CACHE_ID) || "{}");
  return { msgs, cache };
}
function saveState(msgs, cache) {
  localStorage.setItem(CHAT_ID, JSON.stringify(msgs));
  localStorage.setItem(CACHE_ID, JSON.stringify(cache));
}
let { msgs, cache } = loadState();

/* Render */
function render() {
  chatEl.innerHTML = "";
  msgs.forEach(m => {
    const div = document.createElement("div");
    div.className = `bubble ${m.role}`;
    div.textContent = m.content;
    chatEl.appendChild(div);
  });
  chatEl.scrollTop = chatEl.scrollHeight;
}
render();

/* Reply helper */
function reply(text) {
  msgs.push({ role: "assistant", content: text });
  saveState(msgs, cache);
  render();
}

/* Backend call */
async function askBackend(q) {
  const body = { q, top_k: 8, mode: "fast" };
  const resp = await fetch(`${API_BASE}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return await resp.json();
}

/* Send */
async function handleSend() {
  const q = inputEl.value.trim();
  if (!q) return;
  msgs.push({ role: "user", content: q });
  saveState(msgs, cache);
  render();
  inputEl.value = "";

  const key = q.toLowerCase();
  if (cache[key]) { reply(cache[key] + " [cached]"); return; }

  try {
    const data = await askBackend(q);
    let answer = data?.answer || "No answer.";
    // if backend asked for clarification, append follow-ups as plain text (no UI changes)
    if (data?.needs_clarification && Array.isArray(data.follow_ups) && data.follow_ups.length) {
      answer += "\n\nTry one of these:\n- " + data.follow_ups.join("\n- ");
    }
    cache[key] = answer;
    saveState(msgs, cache);
    reply(answer);
  } catch (err) {
    reply("Error contacting backend. Please make sure it’s running on http://127.0.0.1:8000");
    console.error(err);
  }
}
sendEl.addEventListener("click", handleSend);
inputEl.addEventListener("keydown", e => { if (e.key === "Enter") handleSend(); });
