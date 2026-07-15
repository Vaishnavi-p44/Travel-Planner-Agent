/**
 * ════════════════════════════════════════════════════════════
 *  Yatra AI — Travel Planner  |  app.js
 *  IBM Watsonx.ai + Granite   |  Chat, Itinerary, Budget, Profiles
 * ════════════════════════════════════════════════════════════
 */

// ─── State ────────────────────────────────────────────────────────────────────
const State = {
  conversationHistory: [],
  currentStyle:        "family",
  travelers:           [],
  expenses:            [],
  budgetEstimate:      null,
  currentTab:          "chat",
  destinations:        {},
};

// ─── DOM Ready ────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initTheme();
  initNavigation();
  initChat();
  initItineraryBuilder();
  initBudgetTracker();
  initWeather();
  initProfiles();
  initExplore();
  showWelcomeMessage();
});

// ═══════════════════════════════════════════════════════════════
//  THEME (DARK / LIGHT)
// ═══════════════════════════════════════════════════════════════
function initTheme() {
  const saved = localStorage.getItem("yatraTheme") || "light";
  applyTheme(saved);

  document.getElementById("themeToggle").addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    applyTheme(next);
    localStorage.setItem("yatraTheme", next);
  });
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const icon = document.getElementById("themeIcon");
  if (icon) {
    icon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-fill";
  }
}

// ═══════════════════════════════════════════════════════════════
//  NAVIGATION
// ═══════════════════════════════════════════════════════════════
function initNavigation() {
  document.querySelectorAll("[data-tab]").forEach(link => {
    link.addEventListener("click", e => {
      e.preventDefault();
      const tab = link.getAttribute("data-tab");
      switchTab(tab);

      // Close mobile offcanvas if open
      const oc = document.getElementById("sidebarCanvas");
      if (oc && oc.classList.contains("show")) {
        bootstrap.Offcanvas.getInstance(oc)?.hide();
      }
    });
  });

  document.getElementById("globalTravelStyle")?.addEventListener("change", e => {
    State.currentStyle = e.target.value;
    document.getElementById("chatStyleSelect").value = e.target.value;
  });

  document.getElementById("chatStyleSelect")?.addEventListener("change", e => {
    State.currentStyle = e.target.value;
    document.getElementById("globalTravelStyle").value = e.target.value;
  });
}

function switchTab(tabId) {
  State.currentTab = tabId;

  // Hide all tabs
  document.querySelectorAll(".ya-tab").forEach(t => t.classList.remove("active"));

  // Activate target
  const target = document.getElementById(`tab-${tabId}`);
  if (target) target.classList.add("active");

  // Update sidebar links
  document.querySelectorAll(".nav-link[data-tab]").forEach(l => {
    l.classList.toggle("active", l.getAttribute("data-tab") === tabId);
  });

  // Lazy load explore
  if (tabId === "explore" && Object.keys(State.destinations).length === 0) {
    loadDestinations();
  }
}

// ═══════════════════════════════════════════════════════════════
//  CHAT
// ═══════════════════════════════════════════════════════════════
function initChat() {
  const input   = document.getElementById("userInput");
  const sendBtn = document.getElementById("sendBtn");

  sendBtn.addEventListener("click", sendMessage);
  input.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  // Auto-resize textarea
  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
  });

  // Quick prompt chips
  document.querySelectorAll(".chip[data-prompt]").forEach(chip => {
    chip.addEventListener("click", () => {
      input.value = chip.getAttribute("data-prompt");
      input.dispatchEvent(new Event("input"));
      sendMessage();
    });
  });

  // Clear chat
  document.getElementById("clearChat").addEventListener("click", () => {
    State.conversationHistory = [];
    const msgs = document.getElementById("chatMessages");
    msgs.innerHTML = "";
    showWelcomeMessage();
    showToast("Chat cleared", "info");
  });

  // Export chat
  document.getElementById("exportChat").addEventListener("click", exportChatHistory);
}

function showWelcomeMessage() {
  appendMessage(
    "bot",
    "🌏 **Namaste! I'm Yatra AI**, your personal India travel planner powered by **IBM Granite**.\n\n" +
    "I can help you plan trips, build itineraries, track budgets, and discover amazing destinations!\n\n" +
    "Try asking: *\"Plan a 5-day Kerala trip for a family of 4\"* or click a quick prompt above. 🗺️",
    "Yatra AI"
  );
}

async function sendMessage() {
  const input   = document.getElementById("userInput");
  const message = input.value.trim();
  if (!message) return;

  // Clear input
  input.value = "";
  input.style.height = "auto";

  // Show user message
  appendMessage("user", message, "You");

  // Disable send btn
  const sendBtn = document.getElementById("sendBtn");
  sendBtn.disabled = true;

  // Show typing indicator
  const typingId = showTyping();

  // Add to history
  State.conversationHistory.push({ role: "user", content: message });

  try {
    const res = await fetch("/api/chat", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        travel_style:          State.currentStyle,
        conversation_history:  State.conversationHistory.slice(-8),
      }),
    });

    removeTyping(typingId);

    if (res.ok) {
      const data = await res.json();
      appendMessage("bot", data.response, data.agent || "Yatra AI");
      State.conversationHistory.push({ role: "assistant", content: data.response });
    } else {
      appendMessage("bot", "⚠️ Sorry, I encountered an error. Please try again.", "Yatra AI");
    }
  } catch {
    removeTyping(typingId);
    appendMessage("bot", "⚠️ Connection error. Make sure the Flask server is running.", "Yatra AI");
  }

  sendBtn.disabled = false;
  scrollToBottom();
}

function appendMessage(role, content, name) {
  const msgs    = document.getElementById("chatMessages");
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;

  const avatarIcon = role === "user" ? "bi-person-fill" : "bi-robot";
  const time       = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  wrapper.innerHTML = `
    <div class="msg-avatar"><i class="bi ${avatarIcon}"></i></div>
    <div>
      <div class="msg-bubble">${formatMarkdown(content)}</div>
      <span class="msg-meta">${name} · ${time}</span>
    </div>
  `;

  msgs.appendChild(wrapper);
  scrollToBottom();
}

function showTyping() {
  const msgs = document.getElementById("chatMessages");
  const el   = document.createElement("div");
  el.className = "message bot";
  el.id = "typing-" + Date.now();
  el.innerHTML = `
    <div class="msg-avatar"><i class="bi bi-robot"></i></div>
    <div class="typing-indicator">
      <span></span><span></span><span></span>
    </div>
  `;
  msgs.appendChild(el);
  scrollToBottom();
  return el.id;
}

function removeTyping(id) {
  document.getElementById(id)?.remove();
}

function scrollToBottom() {
  const msgs = document.getElementById("chatMessages");
  msgs.scrollTop = msgs.scrollHeight;
}

function exportChatHistory() {
  const lines = State.conversationHistory.map(
    m => `[${m.role.toUpperCase()}]: ${m.content}`
  ).join("\n\n");

  const blob = new Blob([lines], { type: "text/plain" });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href     = url;
  a.download = `yatra-ai-chat-${Date.now()}.txt`;
  a.click();
  URL.revokeObjectURL(url);
  showToast("Chat exported!", "success");
}

// ═══════════════════════════════════════════════════════════════
//  MARKDOWN FORMATTER (simple)
// ═══════════════════════════════════════════════════════════════
function formatMarkdown(text) {
  if (!text) return "";
  return text
    // Bold
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    // Italic
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    // Inline code
    .replace(/`(.+?)`/g, "<code>$1</code>")
    // Headers
    .replace(/^### (.+)$/gm, "<h3>$1</h3>")
    .replace(/^## (.+)$/gm,  "<h2>$1</h2>")
    .replace(/^# (.+)$/gm,   "<h1>$1</h1>")
    // Bullet points
    .replace(/^- (.+)$/gm, "<li>$1</li>")
    .replace(/(<li>.*<\/li>(\n|$))+/g, s => `<ul>${s}</ul>`)
    // Line breaks
    .replace(/\n\n/g, "</p><p>")
    .replace(/\n/g, "<br />")
    // Wrap in paragraph
    .replace(/^(?!<[hup]|<br)(.+)$/gm, m => m ? m : "")
    // Cleanup
    .replace(/<\/ul><\/p>/g, "</ul>")
    .replace(/<p><\/p>/g, "");
}

// ═══════════════════════════════════════════════════════════════
//  ITINERARY BUILDER
// ═══════════════════════════════════════════════════════════════
function initItineraryBuilder() {
  document.getElementById("generateItinerary").addEventListener("click", generateItinerary);
  document.getElementById("printItinerary")?.addEventListener("click", () => {
    window.print();
  });
}

async function generateItinerary() {
  const destination = document.getElementById("planDestination").value.trim();
  const days        = parseInt(document.getElementById("planDays").value) || 5;
  const travelers   = parseInt(document.getElementById("planTravelers").value) || 2;
  const style       = document.getElementById("planStyle").value;

  const interests = Array.from(
    document.querySelectorAll("#interestsGrid input:checked")
  ).map(el => el.value);

  if (!destination) {
    showToast("Please enter a destination", "warning");
    return;
  }

  document.getElementById("itineraryOutput").classList.add("d-none");
  document.getElementById("itineraryLoading").classList.remove("d-none");

  try {
    const res = await fetch("/api/itinerary", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ destination, days, travelers, travel_style: style, interests }),
    });

    const data = await res.json();

    document.getElementById("itineraryLoading").classList.add("d-none");
    document.getElementById("itineraryOutput").classList.remove("d-none");
    document.getElementById("itineraryTitle").textContent =
      `${destination} — ${days}-Day ${capitalize(style)} Trip (${travelers} Traveler${travelers > 1 ? "s" : ""})`;
    document.getElementById("itineraryContent").innerHTML = formatMarkdown(data.itinerary);

  } catch {
    document.getElementById("itineraryLoading").classList.add("d-none");
    showToast("Error generating itinerary. Please try again.", "danger");
  }
}

// ═══════════════════════════════════════════════════════════════
//  BUDGET TRACKER
// ═══════════════════════════════════════════════════════════════
function initBudgetTracker() {
  document.getElementById("calculateBudget").addEventListener("click", calculateBudget);
  document.getElementById("addExpense").addEventListener("click", addExpense);
}

async function calculateBudget() {
  const destination = document.getElementById("budgetDest").value.trim() || "India";
  const days        = parseInt(document.getElementById("budgetDays").value) || 5;
  const travelers   = parseInt(document.getElementById("budgetTravelers").value) || 2;
  const style       = document.getElementById("budgetStyle").value;

  try {
    const res  = await fetch("/api/budget", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ destination, days, travelers, travel_style: style }),
    });
    const data = await res.json();
    State.budgetEstimate = data;

    document.getElementById("budgetResult").classList.remove("d-none");
    document.getElementById("budgetTotal").textContent = fmt(data.total_estimate);
    document.getElementById("budgetSub").textContent =
      `${travelers} traveler${travelers > 1 ? "s" : ""} × ${days} days · ${capitalize(style)} style · ₹${data.per_day_per_person}/person/day`;

    document.getElementById("bAccommodation").textContent = fmt(data.breakdown.accommodation);
    document.getElementById("bFood").textContent          = fmt(data.breakdown.food);
    document.getElementById("bTransport").textContent     = fmt(data.breakdown.transport);
    document.getElementById("bActivities").textContent    = fmt(data.breakdown.activities);

    showToast("Budget calculated!", "success");
  } catch {
    showToast("Could not calculate budget", "danger");
  }
}

function addExpense() {
  const name     = document.getElementById("expenseName").value.trim();
  const amount   = parseFloat(document.getElementById("expenseAmount").value);
  const category = document.getElementById("expenseCategory").value;

  if (!name || !amount) { showToast("Enter name and amount", "warning"); return; }

  const expense = { id: Date.now(), name, amount, category };
  State.expenses.push(expense);

  renderExpenses();

  document.getElementById("expenseName").value   = "";
  document.getElementById("expenseAmount").value = "";
  showToast(`Added: ₹${amount} for ${name}`, "success");
}

function renderExpenses() {
  const list  = document.getElementById("expenseList");
  const total = State.expenses.reduce((s, e) => s + e.amount, 0);
  const catIcons = {
    accommodation: "🏨", food: "🍛", transport: "🚌", activities: "📷", other: "📦"
  };

  list.innerHTML = State.expenses.map(e => `
    <div class="expense-item" id="exp-${e.id}">
      <div class="d-flex align-items-center gap-2">
        <span>${catIcons[e.category] || "📦"}</span>
        <div>
          <div style="font-weight:600;font-size:13px">${e.name}</div>
          <div style="font-size:11px;color:var(--text-muted)">${capitalize(e.category)}</div>
        </div>
      </div>
      <div class="d-flex align-items-center gap-2">
        <strong>${fmt(e.amount)}</strong>
        <button class="btn-icon" style="width:28px;height:28px"
          onclick="removeExpense(${e.id})"><i class="bi bi-x"></i></button>
      </div>
    </div>
  `).join("") + (State.expenses.length ?
    `<div class="expense-item" style="background:var(--primary-l);border-color:var(--primary)">
      <strong>Total Spent</strong>
      <strong style="color:var(--primary)">${fmt(total)}</strong>
    </div>` : "");
}

function removeExpense(id) {
  State.expenses = State.expenses.filter(e => e.id !== id);
  renderExpenses();
}

// ═══════════════════════════════════════════════════════════════
//  WEATHER
// ═══════════════════════════════════════════════════════════════
function initWeather() {
  document.getElementById("fetchWeather").addEventListener("click", fetchWeather);
  document.getElementById("weatherCity").addEventListener("keydown", e => {
    if (e.key === "Enter") fetchWeather();
  });
}

async function fetchWeather() {
  const city = document.getElementById("weatherCity").value.trim();
  if (!city) { showToast("Enter a city name", "warning"); return; }

  document.getElementById("weatherResult").classList.add("d-none");
  document.getElementById("weatherError").classList.add("d-none");

  try {
    const res  = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
    const data = await res.json();

    if (data.error) {
      const err = document.getElementById("weatherError");
      err.textContent = data.error.includes("not configured")
        ? "⚠️ Weather API not configured. Add WEATHER_API_KEY to .env"
        : `⚠️ ${data.error}`;
      err.classList.remove("d-none");
      return;
    }

    document.getElementById("weatherCityName").textContent =
      `📍 ${data.city}, ${data.country}`;

    const cards = document.getElementById("weatherCards");
    cards.innerHTML = (data.forecasts || []).map(f => `
      <div class="col-6 col-md-2">
        <div class="weather-card">
          <div style="font-size:11px;font-weight:600;color:var(--text-muted)">${f.date}</div>
          <div class="weather-icon">
            ${getWeatherEmoji(f.description)}
          </div>
          <div class="weather-temp">${f.temp}°C</div>
          <div class="weather-desc">${f.description}</div>
          <div style="font-size:11px;margin-top:4px">💧 ${f.humidity}%</div>
        </div>
      </div>
    `).join("");

    document.getElementById("weatherResult").classList.remove("d-none");
  } catch {
    showToast("Error fetching weather", "danger");
  }
}

function getWeatherEmoji(desc) {
  const d = desc.toLowerCase();
  if (d.includes("rain"))   return "🌧️";
  if (d.includes("cloud"))  return "☁️";
  if (d.includes("clear"))  return "☀️";
  if (d.includes("snow"))   return "❄️";
  if (d.includes("thunder")) return "⛈️";
  if (d.includes("mist") || d.includes("fog")) return "🌫️";
  return "🌤️";
}

// ═══════════════════════════════════════════════════════════════
//  TRAVELER PROFILES
// ═══════════════════════════════════════════════════════════════
function initProfiles() {
  document.getElementById("addTraveler").addEventListener("click", addTraveler);
}

function addTraveler() {
  const name  = document.getElementById("travelerName").value.trim();
  const age   = parseInt(document.getElementById("travelerAge").value);
  const type  = document.getElementById("travelerType").value;
  const prefs = Array.from(
    document.querySelectorAll("#travelerPrefsContainer input:checked")
  ).map(el => el.value);

  if (!name) { showToast("Enter traveler name", "warning"); return; }

  State.travelers.push({ id: Date.now(), name, age: age || "N/A", type, prefs });
  renderTravelers();

  document.getElementById("travelerName").value = "";
  document.getElementById("travelerAge").value  = "";
  document.querySelectorAll("#travelerPrefsContainer input").forEach(i => (i.checked = false));

  showToast(`${name} added to group!`, "success");
}

function renderTravelers() {
  const list = document.getElementById("travelerList");
  const typeEmojis = { adult: "👤", child: "👶", senior: "👴" };

  if (!State.travelers.length) {
    list.innerHTML = `<p class="text-muted small">No travelers added yet.</p>`;
    document.getElementById("groupSummary").classList.add("d-none");
    return;
  }

  list.innerHTML = State.travelers.map(t => `
    <div class="traveler-card" id="trav-${t.id}">
      <div class="d-flex align-items-center gap-3">
        <div class="traveler-avatar">${typeEmojis[t.type] || "👤"}</div>
        <div>
          <div style="font-weight:600">${t.name}</div>
          <div style="font-size:11px;color:var(--text-muted)">
            Age: ${t.age} · ${capitalize(t.type)}
            ${t.prefs.length ? " · " + t.prefs.join(", ") : ""}
          </div>
        </div>
      </div>
      <button class="btn-icon" style="width:28px;height:28px"
        onclick="removeTraveler(${t.id})"><i class="bi bi-x"></i></button>
    </div>
  `).join("");

  // Update group summary
  const adults  = State.travelers.filter(t => t.type === "adult").length;
  const kids    = State.travelers.filter(t => t.type === "child").length;
  const seniors = State.travelers.filter(t => t.type === "senior").length;
  const parts   = [];
  if (adults)  parts.push(`${adults} Adult${adults > 1 ? "s" : ""}`);
  if (kids)    parts.push(`${kids} Child${kids > 1 ? "ren" : ""}`);
  if (seniors) parts.push(`${seniors} Senior${seniors > 1 ? "s" : ""}`);

  document.getElementById("groupSummaryText").textContent =
    `👨‍👩‍👧‍👦 Group: ${parts.join(", ")} — ${State.travelers.length} total`;
  document.getElementById("groupSummary").classList.remove("d-none");
}

function removeTraveler(id) {
  State.travelers = State.travelers.filter(t => t.id !== id);
  renderTravelers();
}

// ═══════════════════════════════════════════════════════════════
//  EXPLORE — Destinations
// ═══════════════════════════════════════════════════════════════
function initExplore() {
  document.querySelectorAll(".filter-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      renderDestinations(btn.getAttribute("data-filter"));
    });
  });
}

async function loadDestinations() {
  try {
    const res  = await fetch("/api/destinations");
    const data = await res.json();
    State.destinations = data;
    renderDestinations("trending");
  } catch {
    document.getElementById("destinationGrid").innerHTML =
      `<div class="col-12"><p class="text-muted">Could not load destinations.</p></div>`;
  }
}

function renderDestinations(filter) {
  const grid = document.getElementById("destinationGrid");
  const list = State.destinations[filter] || [];

  grid.innerHTML = list.map((d, i) => `
    <div class="col-12 col-sm-6 col-lg-4 fade-in" style="animation-delay:${i * 0.05}s">
      <div class="destination-card" onclick="openDestModal('${d.name}', '${filter}')">
        <div class="dest-tag">${d.tag || ""}</div>
        <div class="dest-name mt-1">${d.name}</div>
        ${d.season ? `<div class="dest-season">🗓️ Best: ${d.season}</div>` : ""}
        ${d.budget ? `<div class="dest-budget">${d.budget}</div>` : ""}
        <div class="mt-2" style="font-size:12px;color:var(--text-muted)">
          Click to explore →
        </div>
      </div>
    </div>
  `).join("");
}

let _modalDestName = "";

function openDestModal(name, category) {
  _modalDestName = name;
  document.getElementById("destModalTitle").textContent = `📍 ${name}`;
  document.getElementById("destModalBody").innerHTML = `
    <p>Would you like Yatra AI to plan a trip to <strong>${name}</strong>?</p>
    <p class="text-muted">Click <em>"Plan This Trip"</em> to open the itinerary builder with this destination pre-filled,
    or <em>ask the AI</em> about this destination in the chat.</p>
    <div class="d-flex gap-2 flex-wrap mt-3">
      <button class="btn-primary-ya" onclick="chatAboutDest('${name}')">
        <i class="bi bi-chat-dots"></i> Ask AI about ${name}
      </button>
    </div>
  `;
  new bootstrap.Modal(document.getElementById("destModal")).show();
}

function chatAboutDest(name) {
  bootstrap.Modal.getInstance(document.getElementById("destModal"))?.hide();
  document.getElementById("userInput").value = `Tell me about ${name} — best places, activities, budget, and travel tips`;
  switchTab("chat");
  setTimeout(sendMessage, 200);
}

document.getElementById("planFromModal")?.addEventListener("click", () => {
  bootstrap.Modal.getInstance(document.getElementById("destModal"))?.hide();
  document.getElementById("planDestination").value = _modalDestName;
  switchTab("plan");
});

// ═══════════════════════════════════════════════════════════════
//  UTILITIES
// ═══════════════════════════════════════════════════════════════
function fmt(n) {
  return "₹" + Number(n).toLocaleString("en-IN");
}

function capitalize(s) {
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
}

function showToast(msg, type = "success") {
  const toast     = document.getElementById("yaToast");
  const toastMsg  = document.getElementById("toastMsg");
  const toastIcon = document.getElementById("toastIcon");

  const icons = {
    success: "bi-check-circle-fill text-success",
    info:    "bi-info-circle-fill text-primary",
    warning: "bi-exclamation-triangle-fill text-warning",
    danger:  "bi-x-circle-fill text-danger",
  };

  toastMsg.textContent = msg;
  toastIcon.className  = `bi ${icons[type] || icons.success}`;

  const t = new bootstrap.Toast(toast, { delay: 3000 });
  t.show();
}
