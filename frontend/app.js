const CHAT_ID = "mca_agent_session_v1";
const CACHE_ID = "mca_agent_cache_v1";
const THEME_KEY = "mca_agent_theme_v1";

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

/* Send */
function handleSend() {
  const q = inputEl.value.trim();
  if (!q) return;
  msgs.push({ role: "user", content: q });
  saveState(msgs, cache);
  render();
  inputEl.value = "";

  const key = q.toLowerCase();
  if (cache[key]) { reply(cache[key] + " [cached]"); return; }

  const isGreeting = /^(hi|hello|hey)\b/i.test(q);
  const answer = isGreeting
    ? "Hello! This is a local placeholder. We’ll wire the RAG backend next."
    : "Local demo response. Next step: connect to a /chat API for grounded answers with citations.";

  cache[key] = answer;
  saveState(msgs, cache);
  setTimeout(() => reply(answer), 250);
}
sendEl.addEventListener("click", handleSend);
inputEl.addEventListener("keydown", e => { if (e.key === "Enter") handleSend(); });
