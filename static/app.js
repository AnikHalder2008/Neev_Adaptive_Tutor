const state = {
  token: localStorage.getItem("neev_token") || null,
  user: null,
  isGuest: false,
  guestClass: "10",
  guestBoard: "CBSE",
  markRules: {},
  activePracticeQ: null,
  selectedPracticeAns: "",
  activePyqQ: null,
  selectedPyqAns: "",
  assessMode: "quiz",
  activeAssessment: null,
  assessmentAnswers: {},
  guestLessonPlan: [],
  doubtMessages: [],
  doubtImageDataUrl: null,
  doubtImageFile: null,
  activeLessonQuestion: null,
  nlImageFile: null,
  nlImageDataUrl: null,
  lang: localStorage.getItem("neev_lang") === "bn" ? "bn" : "en",
  timerHandle: null,
  remainingSeconds: 0,
};

const $ = (id) => document.getElementById(id);

function t(path, vars = {}) {
  const dict = (window.NEEV_I18N && (window.NEEV_I18N[state.lang] || window.NEEV_I18N.en)) || {};
  const fallback = (window.NEEV_I18N && window.NEEV_I18N.en) || {};
  const keys = String(path).split(".");
  let val = dict;
  let fb = fallback;
  for (const k of keys) {
    val = val && typeof val === "object" ? val[k] : undefined;
    fb = fb && typeof fb === "object" ? fb[k] : undefined;
  }
  let out = typeof val === "string" ? val : (typeof fb === "string" ? fb : path);
  Object.entries(vars).forEach(([k, v]) => {
    out = out.replace(new RegExp(`\\{${k}\\}`, "g"), String(v));
  });
  return out;
}

function applyLanguage(lang) {
  state.lang = lang === "bn" ? "bn" : "en";
  localStorage.setItem("neev_lang", state.lang);
  document.documentElement.lang = state.lang;

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (!key) return;
    el.textContent = t(key);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    if (key) el.setAttribute("placeholder", t(key));
  });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => {
    const key = el.getAttribute("data-i18n-title");
    if (key) el.setAttribute("title", t(key));
  });

  const btnLabel = state.lang === "bn" ? "English" : "বাংলা";
  if ($("langToggleDesktop")) $("langToggleDesktop").textContent = btnLabel;
  if ($("langToggleMobile")) $("langToggleMobile").textContent = btnLabel;

  const doubtSub = $("doubtScopeSubtitle");
  if (doubtSub) {
    doubtSub.textContent = t("doubt.subtitle", { board: activeBoard(), cls: activeClass() });
  }
  const greetingSub = $("doubtGreetingSubtitle");
  if (greetingSub) {
    greetingSub.textContent = t("doubt.greetingSub", { board: activeBoard(), cls: activeClass() });
  }
  if ($("sidebarProfileName") && state.isGuest) {
    $("sidebarProfileName").textContent = t("guest.sessionLabel");
  }
}

function applyTheme(theme) {
  const next = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", next);
  document.body.setAttribute("data-theme", next);
  localStorage.setItem("neev_theme", next);
  const icon = next === "dark" ? "☀️" : "🌙";
  if ($("themeToggleDesktop")) $("themeToggleDesktop").textContent = icon;
  if ($("themeToggleMobile")) $("themeToggleMobile").textContent = icon;
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(current === "dark" ? "light" : "dark");
}

function pulseMemoryIndicator() {
  const dot = $("geniffyMemoryDot");
  if (!dot) return;
  dot.classList.remove("neev-pulse-ring");
  void dot.offsetWidth; // restart animation cleanly
  dot.classList.add("neev-pulse-ring");
}

applyTheme(localStorage.getItem("neev_theme") || "light");
if ($("themeToggleDesktop")) $("themeToggleDesktop").addEventListener("click", toggleTheme);
if ($("themeToggleMobile")) $("themeToggleMobile").addEventListener("click", toggleTheme);

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatMathInline(escaped) {
  let s = escaped;
  // Convert display/inline LaTeX delimiters
  s = s.replace(/\$\$([\s\S]+?)\$\$/g, "<span class=\"math-inline\">$1</span>");
  s = s.replace(/\$([^$]+?)\$/g, "<span class=\"math-inline\">$1</span>");
  // Remove \text{...} wrapper, keep inner text
  s = s.replace(/\\mathbf\{([^}]*)\}/g, "<strong>$1</strong>");
  s = s.replace(/\\text\{([^}]*)\}/g, "$1");
  s = s.replace(/\\mathrm\{([^}]*)\}/g, "$1");
  // Common LaTeX fractions and square roots
  s = s.replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, "($1)/($2)");
  s = s.replace(/\\sqrt\{([^}]+)\}/g, "√($1)");
  s = s.replace(/sqrt\(([^)]+)\)/g, "√($1)");
  // Common LaTeX symbols
  s = s
    .replace(/\\times/g, "×")
    .replace(/\\cdot/g, "·")
    .replace(/\\div/g, "÷")
    .replace(/\\pm/g, "±")
    .replace(/\\leq?/g, "≤")
    .replace(/\\geq?/g, "≥")
    .replace(/\\neq/g, "≠")
    .replace(/\\approx/g, "≈")
    .replace(/\\degree|\\circ/g, "°")
    .replace(/\\pi/g, "π")
    .replace(/\\theta/g, "θ")
    .replace(/\\Rightarrow/g, "⇒")
    .replace(/\\rightarrow|\\to/g, "→")
    .replace(/=&gt;/g, "⇒")
    .replace(/\+\/-/g, "±")
    .replace(/\\,/g, " ")
    .replace(/\\;/g, " ")
    .replace(/\\quad/g, "  ")
    .replace(/\\left|\\right/g, "");
  // Exponents & subscripts
  s = s
    .replace(/\^\{([^}]+)\}/g, "<sup>$1</sup>")
    .replace(/\^\(([^)]+)\)/g, "<sup>$1</sup>")
    .replace(/\^([0-9a-zA-Z]+)/g, "<sup>$1</sup>")
    .replace(/_\{([^}]+)\}/g, "<sub>$1</sub>")
    .replace(/([a-zA-Z])_([0-9a-zA-Z]+)/g, "$1<sub>$2</sub>");
  return s;
}

function renderFormattedText(raw) {
  const safe = escapeHtml(raw);
  const lines = safe.split(/\r?\n/);
  const html = [];
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    if (/^(-{3,}|\*{3,})$/.test(trimmed)) {
      html.push(`<hr style="border:none;border-top:1px solid var(--border);margin:10px 0;" />`);
      continue;
    }
    let formatted = trimmed.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    formatted = formatted.replace(/(^|[^*])\*([^*\s][^*]*?)\*(?!\*)/g, "$1<em>$2</em>");
    formatted = formatted.replace(/`([^`]+)`/g, "<code>$1</code>");
    formatted = formatMathInline(formatted);
    const headingMatch = formatted.match(/^(#{1,6})\s+(.*)$/);
    if (headingMatch) {
      html.push(`<h4>${headingMatch[2]}</h4>`);
    } else if (/^[-*•]\s+/.test(trimmed)) {
      const bulletContent = formatted.replace(/^[-*•]\s+/, "");
      html.push(`<p>• ${bulletContent}</p>`);
    } else if (trimmed.startsWith("$$") && trimmed.endsWith("$$")) {
      html.push(`<p class="math-block">${formatted}</p>`);
    } else {
      html.push(`<p>${formatted}</p>`);
    }
  }
  return html.join("");
}

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

async function apiFetch(url, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  const resp = await fetch(url, { ...options, headers });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.detail || `Request failed (${resp.status})`);
  }
  return data;
}

function activeClass() {
  return state.user ? state.user.student_class : state.guestClass;
}

function activeBoard() {
  return state.user ? state.user.board : state.guestBoard;
}

function profileQueryParams(extra = {}) {
  const params = new URLSearchParams(extra);
  if (!state.user) {
    params.set("guest_class", state.guestClass);
    params.set("guest_board", state.guestBoard);
  }
  return params;
}

function showAuthError(msg) {
  const el = $("authError");
  el.textContent = msg;
  el.classList.toggle("hidden", !msg);
}

function enterWorkspace() {
  $("authView").classList.add("hidden");
  $("appShell").classList.remove("hidden");

  const label = state.user
    ? state.user.name
    : "Guest Session";
  const meta = `${activeBoard()} · Class ${activeClass()}`;
  $("sidebarProfileName").textContent = label;
  $("sidebarProfileMeta").textContent = meta;
  $("mobileProfileBadge").textContent = state.isGuest ? `Guest · Cl ${activeClass()} ${activeBoard()}` : `Cl ${activeClass()} · ${activeBoard()}`;

  const isGuest = state.isGuest;
  $("guestMemoryNotice").classList.toggle("hidden", !isGuest);
  $("memorySignedInBody").classList.toggle("hidden", isGuest);
  $("memoryActionsRow").classList.toggle("hidden", isGuest);

  const doubtSub = $("doubtScopeSubtitle");
  if (doubtSub) {
    doubtSub.textContent = t("doubt.subtitle", { board: activeBoard(), cls: activeClass() });
  }
  applyLanguage(state.lang);
  resetDoubtChat();
  switchTab("doubt");

  loadHealth();
  loadCurriculumMeta();
  loadNextLesson();
  loadRevisionTopics();
  loadPyqs();
  loadTeacherMisconceptions();
}

function toggleLanguage() {
  applyLanguage(state.lang === "en" ? "bn" : "en");
  resetDoubtChat();
  if (!$("appShell").classList.contains("hidden")) {
    loadNextLesson();
  }
}

applyLanguage(state.lang);
if ($("langToggleDesktop")) $("langToggleDesktop").addEventListener("click", toggleLanguage);
if ($("langToggleMobile")) $("langToggleMobile").addEventListener("click", toggleLanguage);

async function loadHealth() {
  try {
    const h = await apiFetch("/api/health");
    $("setupBanner").classList.toggle("hidden", h.geniffy_configured);
  } catch {
    // ignore
  }
}

async function loadCurriculumMeta() {
  try {
    const params = profileQueryParams();
    const meta = await apiFetch(`/api/curriculum/meta?${params.toString()}`);
    state.markRules = meta.mark_rules || {};
    renderMarkTierOptions();
  } catch {
    // ignore
  }
}

// --- Auth & Auto-Login ---
$("showLoginTab").addEventListener("click", () => {
  $("showLoginTab").classList.add("active");
  $("showSignupTab").classList.remove("active");
  $("loginForm").classList.remove("hidden");
  $("signupForm").classList.add("hidden");
  showAuthError("");
});

$("showSignupTab").addEventListener("click", () => {
  $("showSignupTab").classList.add("active");
  $("showLoginTab").classList.remove("active");
  $("signupForm").classList.remove("hidden");
  $("loginForm").classList.add("hidden");
  showAuthError("");
});

$("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  showAuthError("");
  try {
    const data = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: $("loginEmail").value.trim(),
        password: $("loginPassword").value,
      }),
    });
    state.token = data.token;
    state.user = data.user;
    state.isGuest = false;
    localStorage.setItem("neev_token", data.token);
    enterWorkspace();
  } catch (err) {
    showAuthError(err.message);
  }
});

$("signupForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  showAuthError("");
  try {
    const data = await apiFetch("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({
        name: $("signupName").value.trim(),
        email: $("signupEmail").value.trim(),
        password: $("signupPassword").value,
        student_class: $("signupClass").value,
        board: $("signupBoard").value,
      }),
    });
    state.token = data.token;
    state.user = data.user;
    state.isGuest = false;
    localStorage.setItem("neev_token", data.token);
    enterWorkspace();
  } catch (err) {
    showAuthError(err.message);
  }
});

// Guest Mode + Mandatory Popup
$("guestModeEntryBtn").addEventListener("click", () => {
  $("guestAckActions").classList.remove("hidden");
  $("guestProfilePicker").classList.add("hidden");
  $("guestModal").classList.remove("hidden");
});

$("cancelGuestBtn").addEventListener("click", () => {
  $("guestModal").classList.add("hidden");
});

$("ackGuestBtn").addEventListener("click", () => {
  $("guestAckActions").classList.add("hidden");
  $("guestProfilePicker").classList.remove("hidden");
});

$("startGuestSessionBtn").addEventListener("click", () => {
  state.token = null;
  state.user = null;
  state.isGuest = true;
  state.guestClass = $("guestClassSelect").value;
  state.guestBoard = $("guestBoardSelect").value;
  $("guestModal").classList.add("hidden");
  enterWorkspace();
});

async function handleLogout() {
  stopTimer();
  if (state.token) {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
  }
  localStorage.removeItem("neev_token");
  state.token = null;
  state.user = null;
  state.isGuest = false;
  state.activeAssessment = null;
  state.guestLessonPlan = [];
  resetDoubtChat();
  $("stickyTimerBar").classList.add("hidden");
  $("appShell").classList.add("hidden");
  $("authView").classList.remove("hidden");
}

$("desktopLogoutBtn").addEventListener("click", handleLogout);
$("mobileLogoutBtn").addEventListener("click", handleLogout);

// --- Navigation (Desktop Sidebar + Mobile Bottom Bar) ---
function switchTab(tabName) {
  document.querySelectorAll(".nav-btn, .m-nav-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
}

document.querySelectorAll(".nav-btn, .m-nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

// --- Ephemeral Doubt Solver (Default Tab) ---
function clearDoubtImage() {
  state.doubtImageDataUrl = null;
  state.doubtImageFile = null;
  const imgInput = $("doubtImageInput");
  if (imgInput) imgInput.value = "";
  const previewBox = $("doubtImagePreviewBox");
  if (previewBox) previewBox.classList.add("hidden");
}

function resetDoubtChat() {
  state.doubtMessages = [];
  clearDoubtImage();
  const shell = $("doubtShell");
  const empty = $("doubtEmptyState");
  const log = $("doubtChatLog");
  if (shell) shell.classList.add("is-empty");
  if (empty) empty.classList.remove("hidden");
  if (log) {
    log.innerHTML = "";
    log.classList.add("hidden");
  }
  const titleEl = $("doubtGreetingTitle");
  const subEl = $("doubtGreetingSubtitle");
  if (titleEl && subEl) {
    if (state.lang === "bn") {
      titleEl.textContent = "আজ কোন প্রশ্নটি সমাধান করবো?";
      subEl.textContent = `${activeBoard()} Class ${activeClass()} অনুযায়ী প্রশ্ন লেখো অথবা ছবি আপলোড করো — ধাপে ধাপে সহজ সমাধান পাবে।`;
    } else {
      titleEl.textContent = "What doubt can we solve today?";
      subEl.textContent = `Type a question or upload a photo for step-by-step help tailored to ${activeBoard()} Class ${activeClass()}.`;
    }
  }
}

function exitDoubtEmptyState() {
  const shell = $("doubtShell");
  const empty = $("doubtEmptyState");
  const log = $("doubtChatLog");
  if (shell) shell.classList.remove("is-empty");
  if (empty) empty.classList.add("hidden");
  if (log) log.classList.remove("hidden");
}

function appendDoubtMessage(role, text, imageUrl = null) {
  exitDoubtEmptyState();
  const log = $("doubtChatLog");
  if (!log) return;
  const msg = document.createElement("div");
  msg.className = `doubt-msg ${role === "user" ? "doubt-user" : "doubt-ai"}`;
  const imgHtml = imageUrl ? `<img class="doubt-msg-img" src="${imageUrl}" alt="Uploaded question" />` : "";
  const bodyHtml = role === "user"
    ? `<p>${formatMathInline(escapeHtml(text || "Uploaded question image"))}</p>`
    : renderFormattedText(text);
  msg.innerHTML = `${imgHtml}<div class="doubt-msg-body">${bodyHtml}</div>`;
  log.appendChild(msg);
  const stream = log.closest(".doubt-stream") || log;
  stream.scrollTop = stream.scrollHeight;
}

document.querySelectorAll(".starter-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    const promptText = chip.dataset.prompt || chip.textContent.trim();
    if ($("doubtTextInput") && $("doubtForm")) {
      $("doubtTextInput").value = promptText;
      $("doubtForm").requestSubmit();
    }
  });
});

if ($("doubtUploadBtn") && $("doubtImageInput")) {
  $("doubtUploadBtn").addEventListener("click", () => {
    $("doubtImageInput").click();
  });
}

if ($("doubtImageInput")) {
  $("doubtImageInput").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    state.doubtImageFile = file;
    const reader = new FileReader();
    reader.onload = () => {
      state.doubtImageDataUrl = reader.result;
      $("doubtImagePreview").src = reader.result;
      $("doubtImagePreviewBox").classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  });
}

if ($("removeDoubtImageBtn")) {
  $("removeDoubtImageBtn").addEventListener("click", clearDoubtImage);
}

if ($("clearDoubtChatBtn")) {
  $("clearDoubtChatBtn").addEventListener("click", resetDoubtChat);
}

if ($("doubtForm")) {
  $("doubtForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = ($("doubtTextInput").value || "").trim();
    const imgFile = state.doubtImageFile;
    const imgPreview = state.doubtImageDataUrl;
    if (!text && !imgFile) return;

    const btn = $("sendDoubtBtn");
    btn.disabled = true;
    state.doubtMessages.push({ role: "user", text, hasImage: Boolean(imgFile) });
    appendDoubtMessage("user", text, imgPreview);
    $("doubtTextInput").value = "";

    const formData = new FormData();
    formData.append("question", text);
    if (imgFile) {
      formData.append("image", imgFile);
    }
    formData.append("lang", state.lang);
    formData.append("guest_class", state.guestClass);
    formData.append("guest_board", state.guestBoard);
    clearDoubtImage();

    // Multi-stop shimmer loading bar while waiting for Gemini Vision OCR
    const shimmerEl = document.createElement("div");
    shimmerEl.className = "doubt-msg doubt-ai";
    shimmerEl.innerHTML = `<div class="doubt-msg-body"><p class="muted" style="margin-bottom:8px;">${escapeHtml(imgFile ? t("doubt.readingImage") : t("doubt.thinking"))}</p><div class="neev-shimmer"></div></div>`;
    const chatLog = $("doubtChatLog");
    if (chatLog) {
      chatLog.appendChild(shimmerEl);
      const stream = chatLog.closest(".doubt-stream") || chatLog;
      stream.scrollTop = stream.scrollHeight;
    }

    try {
      const headers = {};
      if (state.token) {
        headers["Authorization"] = `Bearer ${state.token}`;
      }
      const resp = await fetch("/api/doubt-solver", {
        method: "POST",
        headers,
        body: formData,
      });
      const data = await resp.json().catch(() => ({}));
      if (shimmerEl.parentNode) shimmerEl.remove();
      if (!resp.ok) {
        // Do NOT log out on failed doubt-solver response; show error in chat thread
        appendDoubtMessage("ai", `Unable to solve right now: ${data.detail || `Error ${resp.status}`}`);
        return;
      }
      state.doubtMessages.push({ role: "ai", text: data.answer });
      appendDoubtMessage("ai", data.answer);
    } catch (err) {
      if (shimmerEl.parentNode) shimmerEl.remove();
      appendDoubtMessage("ai", `Network error: ${err.message}`);
    } finally {
      btn.disabled = false;
    }
  });
}

// --- Next Lesson & Dynamic Lesson Plan ---
function renderLessonPlan(plan) {
  const list = $("lessonPlanList");
  if (state.isGuest && state.guestLessonPlan.length > 0) {
    plan = state.guestLessonPlan;
  } else if (state.isGuest && plan && plan.length > 0) {
    state.guestLessonPlan = plan;
  }
  const effectivePlan = (plan && plan.length > 0) ? plan : state.guestLessonPlan;
  if (!effectivePlan || effectivePlan.length === 0) {
    list.innerHTML = `<p class="muted">Complete a practice or quiz to build your adaptive lesson plan.</p>`;
    return;
  }
  list.innerHTML = "";
  effectivePlan.forEach((item) => {
    const badgeClass =
      item.status === "needs_remediation"
        ? "pill-warn"
        : item.status === "mastered" || item.status === "progressing"
          ? "pill-ok"
          : "pill-soft";
    const statusLabel = item.status.replace(/_/g, " ");
    const el = document.createElement("div");
    el.className = "plan-item";
    el.innerHTML = `
      <div class="plan-item-head">
        <strong>${escapeHtml(item.subject)}: ${escapeHtml(item.topic)}</strong>
        <span class="pill ${badgeClass}">${escapeHtml(statusLabel)}</span>
      </div>
      ${item.last_mistake_reason ? `<p class="muted">${formatMathInline(escapeHtml(item.last_mistake_reason))}</p>` : ""}
    `;
    list.appendChild(el);
  });
}

function updateGuestLessonPlan(subject, topic, isCorrect, mistakeReason) {
  if (!state.isGuest || !state.guestLessonPlan.length) return;
  const target = state.guestLessonPlan.find(
    (item) => item.subject === subject && item.topic === topic
  );
  if (target) {
    target.status = isCorrect ? "progressing" : "needs_remediation";
    target.priority_score = isCorrect ? Math.max(10, target.priority_score - 12) : 90;
    if (!isCorrect && mistakeReason) {
      target.last_mistake_reason = mistakeReason;
    }
    state.guestLessonPlan.sort((a, b) => b.priority_score - a.priority_score);
  }
  renderLessonPlan(state.guestLessonPlan);
}

async function loadNextLesson() {
  const btn = $("generateLessonBtn");
  btn.disabled = true;
  btn.textContent = "Loading...";
  try {
    const data = await apiFetch("/api/lesson/plan", {
      method: "POST",
      body: JSON.stringify({
        subject: $("lessonSubjectFilter").value || null,
        lang: state.lang,
        guest_class: state.guestClass,
        guest_board: state.guestBoard,
      }),
    });
    $("lessonBody").innerHTML = renderFormattedText(data.lesson_text);
    renderLessonPlan(data.lesson_plan);
    renderNextLessonQuestion(data.active_question);
  } catch (err) {
    $("lessonBody").textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = t("lesson.loadBtn");
  }
}

function clearNlImage() {
  state.nlImageFile = null;
  state.nlImageDataUrl = null;
  if ($("nlImageInput")) $("nlImageInput").value = "";
  if ($("nlImagePreviewBox")) $("nlImagePreviewBox").classList.add("hidden");
}

function renderNextLessonQuestion(q) {
  const card = $("nlQuestionCard");
  if (!card) return;
  if (!q) {
    card.classList.add("hidden");
    return;
  }
  state.activeLessonQuestion = q;
  card.classList.remove("hidden");
  $("nlQSubjectBadge").textContent = q.subject;
  $("nlQTopicBadge").textContent = q.topic;
  $("nlQDiffBadge").textContent = `${q.marks}m · ${q.difficulty}`;
  $("nlQuestionPrompt").innerHTML = formatMathInline(escapeHtml(q.prompt));
  $("nlErrorBanner").classList.add("hidden");
  $("nlFeedbackBox").classList.add("hidden");
}

if ($("nlUploadBtn") && $("nlImageInput")) {
  $("nlUploadBtn").addEventListener("click", () => {
    $("nlImageInput").click();
  });
}

if ($("nlImageInput")) {
  $("nlImageInput").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    state.nlImageFile = file;
    const reader = new FileReader();
    reader.onload = () => {
      state.nlImageDataUrl = reader.result;
      $("nlImagePreview").src = reader.result;
      $("nlImagePreviewBox").classList.remove("hidden");
      $("nlErrorBanner").classList.add("hidden");
    };
    reader.readAsDataURL(file);
  });
}

if ($("removeNlImageBtn")) {
  $("removeNlImageBtn").addEventListener("click", clearNlImage);
}

if ($("nlAnswerForm")) {
  $("nlAnswerForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.activeLessonQuestion) return;

    const typedAnswer = ($("nlAnswerInput").value || "").trim();
    const reasoning = ($("nlReasoningInput").value || "").trim();
    const imgFile = state.nlImageFile;

    const errBanner = $("nlErrorBanner");
    const feedbackBox = $("nlFeedbackBox");
    errBanner.classList.add("hidden");
    feedbackBox.classList.add("hidden");

    if (!typedAnswer && !imgFile) {
      errBanner.textContent = "Please type your answer or upload a photo of your handwritten solution.";
      errBanner.classList.remove("hidden");
      return;
    }

    const btn = $("nlSubmitBtn");
    btn.disabled = true;
    btn.textContent = "Checking...";

    const formData = new FormData();
    formData.append("question_id", state.activeLessonQuestion.id);
    formData.append("typed_answer", typedAnswer);
    formData.append("student_reasoning", reasoning);
    formData.append("lang", state.lang);
    formData.append("guest_class", state.guestClass);
    formData.append("guest_board", state.guestBoard);
    if (imgFile) {
      formData.append("image", imgFile);
    }

    try {
      const headers = {};
      if (state.token) {
        headers["Authorization"] = `Bearer ${state.token}`;
      }
      const resp = await fetch("/api/lesson/check-answer", {
        method: "POST",
        headers,
        body: formData,
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        // Never log out on failed upload/check response; render clear rejection/error inline
        errBanner.textContent = data.detail || `Could not check answer (${resp.status}).`;
        errBanner.classList.remove("hidden");
        return;
      }

      feedbackBox.classList.remove("hidden");
      const badge = $("nlFeedbackBadge");
      badge.textContent = data.is_correct ? "Correct" : `Incorrect (${data.mistake_category_label})`;
      badge.className = `status-badge ${data.is_correct ? "status-ok" : "status-err"}`;
      $("nlFeedbackText").innerHTML = renderFormattedText(data.tutor_feedback);
      clearNlImage();
      $("nlAnswerInput").value = "";
      $("nlReasoningInput").value = "";

      if (data.lesson_plan && data.lesson_plan.length > 0) {
        renderLessonPlan(data.lesson_plan);
      } else if (state.isGuest) {
        updateGuestLessonPlan(data.subject, data.topic, data.is_correct, data.why_wrong);
      }
      if (data.saved_to_memory) pulseMemoryIndicator();
      loadRevisionTopics();
    } catch (err) {
      errBanner.textContent = `Network error: ${err.message}`;
      errBanner.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Check Answer";
    }
  });
}

$("generateLessonBtn").addEventListener("click", loadNextLesson);

function openPracticeQuestion(q) {
  state.activePracticeQ = q;
  state.selectedPracticeAns = "";
  const drawer = $("practiceDrawer");
  drawer.classList.remove("hidden");
  $("practiceFeedback").classList.add("hidden");
  $("practiceReasoning").value = "";
  const topicBadge = $("practiceTopicBadge");
  if (topicBadge) topicBadge.textContent = `${q.subject} · ${q.topic}`;
  $("practiceQPrompt").innerHTML = formatMathInline(escapeHtml(q.prompt));
  const opts = $("practiceOptions");
  opts.innerHTML = "";
  (q.options || []).forEach((opt) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "option-btn";
    btn.innerHTML = formatMathInline(escapeHtml(opt));
    btn.addEventListener("click", () => {
      opts.querySelectorAll(".option-btn").forEach((b) => b.classList.remove("selected"));
      btn.classList.add("selected");
      state.selectedPracticeAns = opt;
    });
    opts.appendChild(btn);
  });
  drawer.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

if ($("closePracticeDrawerBtn")) {
  $("closePracticeDrawerBtn").addEventListener("click", () => {
    $("practiceDrawer").classList.add("hidden");
  });
}

$("submitPracticeBtn").addEventListener("click", async () => {
  if (!state.activePracticeQ || !state.selectedPracticeAns) {
    alert("Please select an answer first.");
    return;
  }
  const btn = $("submitPracticeBtn");
  btn.disabled = true;
  try {
    const res = await apiFetch("/api/practice/submit", {
      method: "POST",
      body: JSON.stringify({
        question_id: state.activePracticeQ.id,
        student_answer: state.selectedPracticeAns,
        student_reasoning: $("practiceReasoning").value.trim(),
        lang: state.lang,
        guest_class: state.guestClass,
        guest_board: state.guestBoard,
      }),
    });
    $("practiceFeedback").classList.remove("hidden");
    const badge = $("practiceBadge");
    badge.textContent = res.is_correct ? "Correct" : `Mistake: ${res.mistake_category_label}`;
    badge.className = `status-badge ${res.is_correct ? "status-ok" : "status-err"}`;
    $("practiceFeedbackText").innerHTML = renderFormattedText(res.tutor_feedback);
    if (res.lesson_plan && res.lesson_plan.length > 0) {
      renderLessonPlan(res.lesson_plan);
    } else if (state.isGuest) {
      updateGuestLessonPlan(res.subject, res.topic, res.is_correct, res.why_wrong);
    }
    loadNextLesson();
    loadRevisionTopics();
  } catch (err) {
    alert(err.message);
  } finally {
    btn.disabled = false;
  }
});

// --- Revision PDFs & Suggested Questions (Grouped by Topic) ---
async function loadRevisionTopics() {
  try {
    const params = profileQueryParams();
    const data = await apiFetch(`/api/revision/topics?${params.toString()}`);
    const list = $("revisionList");
    list.innerHTML = "";
    let topics = data.topics || [];
    if (state.isGuest && state.guestLessonPlan.length > 0) {
      const guestMap = new Map(
        state.guestLessonPlan.map((p) => [p.topic.toLowerCase(), p])
      );
      topics = topics.map((t) => {
        const gp = guestMap.get(t.topic.toLowerCase());
        return gp
          ? {
              ...t,
              needs_revision: gp.status === "needs_remediation",
              priority_score: gp.priority_score,
            }
          : t;
      });
      topics.sort((a, b) => (b.needs_revision - a.needs_revision) || (b.priority_score - a.priority_score));
    }
    topics.forEach((t) => {
      const group = document.createElement("div");
      group.className = "revision-topic-group";
      group.innerHTML = `
        <div class="card-header-row">
          <div>
            <div class="q-meta">
              <span class="pill">${escapeHtml(t.subject)}</span>
              ${t.needs_revision ? `<span class="pill pill-warn">Needs Revision</span>` : ""}
            </div>
            <h3>${escapeHtml(t.topic)}</h3>
            <p class="muted">${escapeHtml(t.summary)}</p>
          </div>
          <div class="row-actions">
            <button type="button" class="btn btn-primary btn-sm view-pdf-btn">View PDF</button>
            <a href="${t.pdf_url}&download=true" class="btn btn-ghost btn-sm" download>Download PDF</a>
          </div>
        </div>
        <div class="topic-questions-list"></div>
      `;
      group.querySelector(".view-pdf-btn").addEventListener("click", () => {
        $("pdfModalTitle").textContent = `${t.subject}: ${t.topic}`;
        $("pdfFrame").src = t.pdf_url;
        $("pdfDownloadLink").href = `${t.pdf_url}&download=true`;
        $("pdfModal").classList.remove("hidden");
      });

      const qContainer = group.querySelector(".topic-questions-list");
      const qs = t.suggested_questions || [];
      if (qs.length === 0) {
        qContainer.innerHTML = `<p class="muted">No topic questions available for this filter.</p>`;
      } else {
        qs.forEach((q) => {
          const qCard = document.createElement("div");
          qCard.className = "topic-q-mini";
          qCard.innerHTML = `
            <div>
              <span class="pill pill-soft">${q.marks}m · ${escapeHtml(q.difficulty)}</span>
              <p><strong>${formatMathInline(escapeHtml(q.prompt))}</strong></p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm">Practice</button>
          `;
          qCard.querySelector("button").addEventListener("click", () => openPracticeQuestion(q));
          qContainer.appendChild(qCard);
        });
      }
      list.appendChild(group);
    });
  } catch {
    // ignore
  }
}

$("refreshRevisionBtn").addEventListener("click", loadRevisionTopics);
$("closePdfModalBtn").addEventListener("click", () => {
  $("pdfModal").classList.add("hidden");
  $("pdfFrame").src = "";
});

// --- PYQs (Class 10 & 12) ---
async function loadPyqs() {
  try {
    const params = profileQueryParams();
    const subj = $("pyqSubjectFilter").value;
    if (subj) params.set("subject", subj);
    const data = await apiFetch(`/api/pyqs?${params.toString()}`);
    const list = $("pyqList");
    list.innerHTML = "";

    if (!data.pyqs_available) {
      list.innerHTML = `<p class="muted">PYQs are curated specifically for Board Exam Classes 10 &amp; 12. Your profile is Class ${data.student_class} (${data.board}).</p>`;
      $("pyqPracticeBox").classList.add("hidden");
      return;
    }

    if (!data.questions || data.questions.length === 0) {
      list.innerHTML = `<p class="muted">No PYQs matched this subject filter for ${data.board} Class ${data.student_class}.</p>`;
      return;
    }

    data.questions.forEach((q) => {
      const card = document.createElement("div");
      card.className = "item-card";
      card.innerHTML = `
        <div>
          <span class="pill">${q.pyq_board_label}</span>
          <span class="pill pill-soft">${q.marks}m</span>
        </div>
        <strong>${q.prompt}</strong>
        <button type="button" class="btn btn-secondary btn-sm">Solve PYQ</button>
      `;
      card.querySelector("button").addEventListener("click", () => {
        state.activePyqQ = q;
        state.selectedPyqAns = "";
        $("pyqPracticeBox").classList.remove("hidden");
        $("pyqFeedback").classList.add("hidden");
        $("pyqYearBadge").textContent = q.pyq_board_label;
        $("pyqTopicBadge").textContent = `${q.subject} · ${q.topic}`;
        $("pyqPrompt").textContent = q.prompt;
        const opts = $("pyqOptions");
        opts.innerHTML = "";
        (q.options || []).forEach((opt) => {
          const b = document.createElement("button");
          b.type = "button";
          b.className = "option-btn";
          b.textContent = opt;
          b.addEventListener("click", () => {
            opts.querySelectorAll(".option-btn").forEach((x) => x.classList.remove("selected"));
            b.classList.add("selected");
            state.selectedPyqAns = opt;
          });
          opts.appendChild(b);
        });
      });
      list.appendChild(card);
    });
  } catch {
    // ignore
  }
}

$("pyqSubjectFilter").addEventListener("change", loadPyqs);

$("submitPyqBtn").addEventListener("click", async () => {
  if (!state.activePyqQ || !state.selectedPyqAns) {
    alert("Please select an answer first.");
    return;
  }
  try {
    const res = await apiFetch("/api/practice/submit", {
      method: "POST",
      body: JSON.stringify({
        question_id: state.activePyqQ.id,
        student_answer: state.selectedPyqAns,
        guest_class: state.guestClass,
        guest_board: state.guestBoard,
      }),
    });
    $("pyqFeedback").classList.remove("hidden");
    const badge = $("pyqBadge");
    badge.textContent = res.is_correct ? "Correct" : `Mistake: ${res.mistake_category_label}`;
    badge.className = `status-badge ${res.is_correct ? "status-ok" : "status-err"}`;
    $("pyqFeedbackText").innerHTML = renderFormattedText(res.tutor_feedback);
    if (res.lesson_plan && res.lesson_plan.length > 0) {
      renderLessonPlan(res.lesson_plan);
    } else if (state.isGuest) {
      updateGuestLessonPlan(res.subject, res.topic, res.is_correct, res.why_wrong);
    }
    loadNextLesson();
    loadRevisionTopics();
  } catch (err) {
    alert(err.message);
  }
});

// --- Quiz, Test & Mock Test ---
function renderMarkTierOptions() {
  const subj = $("assessSubject").value;
  const allowed = state.markRules[subj] || [1, 2, 3, 4];
  const container = $("markTierCheckboxes");
  container.innerHTML = "";
  allowed.forEach((m) => {
    const lbl = document.createElement("label");
    lbl.className = "tier-chip";
    lbl.innerHTML = `<input type="checkbox" value="${m}" checked /> ${m} Mark${m > 1 ? "s" : ""}`;
    container.appendChild(lbl);
  });
}

$("assessSubject").addEventListener("change", renderMarkTierOptions);

document.querySelectorAll(".mode-pill").forEach((pill) => {
  pill.addEventListener("click", () => {
    document.querySelectorAll(".mode-pill").forEach((p) => p.classList.remove("active"));
    pill.classList.add("active");
    state.assessMode = pill.dataset.mode;

    $("quizCountRow").classList.toggle("hidden", state.assessMode !== "quiz");
    $("testMarksRow").classList.toggle("hidden", state.assessMode !== "test");
    $("markTiersRow").classList.toggle("hidden", state.assessMode !== "test");
    $("assessDiffRow").classList.toggle("hidden", state.assessMode === "mock");
    $("mockInfoBox").classList.toggle("hidden", state.assessMode !== "mock");
  });
});

function stopTimer() {
  if (state.timerHandle) {
    clearInterval(state.timerHandle);
    state.timerHandle = null;
  }
}

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function startTimer(seconds) {
  stopTimer();
  state.remainingSeconds = seconds;
  $("stickyTimerBar").classList.remove("hidden");
  $("timerCountdown").textContent = formatTime(state.remainingSeconds);

  state.timerHandle = setInterval(() => {
    state.remainingSeconds -= 1;
    $("timerCountdown").textContent = formatTime(Math.max(0, state.remainingSeconds));
    if (state.remainingSeconds <= 0) {
      stopTimer();
      submitActiveAssessment(true);
    }
  }, 1000);
}

$("startAssessmentBtn").addEventListener("click", async () => {
  const subj = $("assessSubject").value;
  const diff = $("assessDifficulty").value;
  const btn = $("startAssessmentBtn");
  btn.disabled = true;

  try {
    let data;
    if (state.assessMode === "quiz") {
      data = await apiFetch("/api/assessment/quiz", {
        method: "POST",
        body: JSON.stringify({
          subject: subj,
          difficulty: diff,
          num_questions: Number($("quizCountInput").value || 4),
          guest_class: state.guestClass,
          guest_board: state.guestBoard,
        }),
      });
    } else if (state.assessMode === "test") {
      const checked = Array.from(
        $("markTierCheckboxes").querySelectorAll("input:checked")
      ).map((i) => Number(i.value));
      data = await apiFetch("/api/assessment/test", {
        method: "POST",
        body: JSON.stringify({
          subject: subj,
          difficulty: diff,
          total_marks: Number($("testTotalMarksInput").value || 10),
          selected_marks: checked,
          guest_class: state.guestClass,
          guest_board: state.guestBoard,
        }),
      });
    } else {
      data = await apiFetch("/api/assessment/mock", {
        method: "POST",
        body: JSON.stringify({
          subject: subj,
          guest_class: state.guestClass,
          guest_board: state.guestBoard,
        }),
      });
    }

    state.activeAssessment = data;
    state.assessmentAnswers = {};
    renderActiveAssessment(data);
    startTimer(data.duration_seconds);
  } catch (err) {
    alert(err.message);
  } finally {
    btn.disabled = false;
  }
});

function renderActiveAssessment(data) {
  $("assessmentSetupCard").classList.add("hidden");
  $("assessmentReviewCard").classList.add("hidden");
  $("activeAssessmentCard").classList.remove("hidden");

  $("activePaperTitle").textContent =
    data.paper_title || `${data.mode.toUpperCase()} — ${data.subject} (${data.total_marks} Marks)`;
  $("timerModeLabel").textContent =
    data.mode === "mock" ? "Mock Exam" : `${data.mode.toUpperCase()} (${data.difficulty})`;
  $("timerProgressText").textContent = ` · ${data.questions.length} Qs · ${data.total_marks} Marks`;

  const container = $("assessmentQuestionsContainer");
  container.innerHTML = "";
  let lastSection = null;

  data.questions.forEach((q, idx) => {
    if (q.section && q.section !== lastSection) {
      lastSection = q.section;
      const secHeading = document.createElement("h3");
      secHeading.textContent = q.section;
      container.appendChild(secHeading);
    }

    const card = document.createElement("div");
    card.className = "assess-q-card";
    card.innerHTML = `
      <div class="q-meta">
        <span class="pill">Q${q.number}</span>
        <span class="pill pill-soft">${q.marks} Mark${q.marks > 1 ? "s" : ""}</span>
        <span class="pill pill-soft">${q.topic}</span>
      </div>
      <p><strong>${q.prompt}</strong></p>
      <div class="options-grid"></div>
    `;
    const optsGrid = card.querySelector(".options-grid");
    (q.options || []).forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";
      btn.textContent = opt;
      btn.addEventListener("click", () => {
        optsGrid.querySelectorAll(".option-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        state.assessmentAnswers[idx] = opt;
      });
      optsGrid.appendChild(btn);
    });
    container.appendChild(card);
  });
}

async function submitActiveAssessment(autoSubmitted = false) {
  if (!state.activeAssessment) return;
  stopTimer();
  $("stickyTimerBar").classList.add("hidden");

  const items = state.activeAssessment.questions.map((q, idx) => ({
    question_id: q.id,
    selected_answer: state.assessmentAnswers[idx] || "",
    marks: q.marks,
  }));

  try {
    const res = await apiFetch("/api/assessment/submit", {
      method: "POST",
      body: JSON.stringify({
        mode: state.activeAssessment.mode,
        subject: state.activeAssessment.subject,
        items,
        guest_class: state.guestClass,
        guest_board: state.guestBoard,
      }),
    });

    $("activeAssessmentCard").classList.add("hidden");
    $("assessmentReviewCard").classList.remove("hidden");

    $("reviewSubtext").textContent = autoSubmitted
      ? "Time expired (00:00) — submitted automatically."
      : "Submitted! Your mistakes and lesson plan have been updated.";
    $("reviewScoreText").textContent = `${res.score} / ${res.total_marks} Marks`;
    $("reviewAccuracyText").textContent = `${res.accuracy}% Accuracy`;

    const list = $("reviewQuestionsList");
    list.innerHTML = "";
    res.reviewed_questions.forEach((rq, idx) => {
      const div = document.createElement("div");
      div.className = `review-item ${rq.is_correct ? "right" : "wrong"}`;
      div.innerHTML = `
        <div class="plan-item-head">
          <strong>Q${idx + 1}. ${formatMathInline(escapeHtml(rq.prompt))}</strong>
          <span class="pill ${rq.is_correct ? "pill-ok" : "pill-warn"}">
            ${rq.is_correct ? `Correct (+${rq.marks_awarded})` : `Wrong (0/${rq.marks})`}
          </span>
        </div>
        <p class="muted">Your answer: <strong>${formatMathInline(escapeHtml(rq.selected_answer))}</strong> · Correct answer: <strong>${formatMathInline(escapeHtml(rq.correct_answer))}</strong></p>
        ${!rq.is_correct ? `<p><strong>Why this went wrong (${escapeHtml(rq.mistake_category_label)}):</strong> ${formatMathInline(escapeHtml(rq.why_wrong))}</p>` : ""}
        <p><strong>Step-by-step solution:</strong> ${formatMathInline(escapeHtml(rq.solution_steps))}</p>
      `;
      list.appendChild(div);
    });

    if (res.lesson_plan && res.lesson_plan.length > 0) {
      renderLessonPlan(res.lesson_plan);
    } else if (state.isGuest) {
      res.reviewed_questions.forEach((rq) => {
        updateGuestLessonPlan(rq.subject, rq.topic, rq.is_correct, rq.why_wrong);
      });
    }
    loadNextLesson();
    loadRevisionTopics();
  } catch (err) {
    alert(err.message);
  }
}

$("submitAssessmentBtn").addEventListener("click", () => submitActiveAssessment(false));
$("stickySubmitBtn").addEventListener("click", () => submitActiveAssessment(false));

$("newAssessmentBtn").addEventListener("click", () => {
  state.activeAssessment = null;
  $("assessmentReviewCard").classList.add("hidden");
  $("assessmentSetupCard").classList.remove("hidden");
});

// --- Mistake Memory Tab (Two-Part Layout: Mistake Habits Accordion + Small Mistakes) ---
async function loadMemories(searchQuery = "") {
  if (state.isGuest) return;
  const params = new URLSearchParams();
  if (searchQuery) params.set("q", searchQuery);
  const data = await apiFetch(`/api/memory/recall?${params.toString()}`);

  const ctxBox = $("memoryContextBox");
  if (ctxBox) {
    if (data.context) {
      ctxBox.innerHTML = renderFormattedText(data.context);
      ctxBox.classList.remove("hidden");
    } else {
      ctxBox.classList.add("hidden");
    }
  }

  // PART 1: MISTAKE HABITS (Repeated Mistakes) - Collapsed by default
  const habitsEl = $("mistakeHabitsList");
  if (habitsEl) {
    const habits = data.mistake_habits || [];
    habitsEl.innerHTML = "";
    if (habits.length === 0) {
      habitsEl.innerHTML = `<p class="muted">No repeated mistake habits yet. Mistakes that happen 2+ times will automatically be grouped here.</p>`;
    } else {
      habits.forEach((h) => {
        const acc = document.createElement("div");
        acc.className = "habit-accordion";

        const toggleBtn = document.createElement("button");
        toggleBtn.type = "button";
        toggleBtn.className = "habit-toggle";
        toggleBtn.setAttribute("aria-expanded", "false");
        toggleBtn.innerHTML = `
          <span><span class="habit-arrow">▾</span> ${formatMathInline(escapeHtml(h.heading))}</span>
          <span class="pill pill-warn">${h.count}x</span>
        `;

        const body = document.createElement("div");
        body.className = "habit-body hidden";

        // Strictly ordered: 1. Heading -> 2. Ways to Reduce It -> 3. Mistakes Done in Questions
        const reduceItems = (h.ways_to_reduce || [])
          .map((tip) => `<li>${formatMathInline(escapeHtml(tip))}</li>`)
          .join("");
        const questionRows = (h.mistakes || [])
          .map(
            (m) => `
            <div class="habit-question-row">
              <div><strong>${formatMathInline(escapeHtml(m.question))}</strong></div>
              <p class="muted">
                Wrong answer: <strong>${formatMathInline(escapeHtml(m.wrong_answer || "N/A"))}</strong>
                ${m.date ? ` · Date: ${escapeHtml(m.date)}` : ""}
              </p>
              ${m.reasoning ? `<p class="muted">Step: ${formatMathInline(escapeHtml(m.reasoning))}</p>` : ""}
            </div>
          `
          )
          .join("");

        body.innerHTML = `
          <h4 class="habit-heading">${formatMathInline(escapeHtml(h.heading))}</h4>
          <div>
            <h5 class="habit-sublabel">Ways to Reduce It</h5>
            <ul class="habit-reduce-list">${reduceItems}</ul>
          </div>
          <div>
            <h5 class="habit-sublabel">Mistakes Done in Questions</h5>
            ${questionRows}
          </div>
        `;

        toggleBtn.addEventListener("click", () => {
          const isOpen = !body.classList.contains("hidden");
          body.classList.toggle("hidden", isOpen);
          toggleBtn.setAttribute("aria-expanded", String(!isOpen));
        });

        acc.appendChild(toggleBtn);
        acc.appendChild(body);
        habitsEl.appendChild(acc);
      });
    }
  }

  // PART 2: SMALL MISTAKES (Done Very Few Times)
  const smallEl = $("smallMistakesList");
  if (smallEl) {
    const smalls = data.small_mistakes || [];
    smallEl.innerHTML = "";
    if (smalls.length === 0) {
      smallEl.innerHTML = `<p class="muted">No isolated small mistakes stored yet.</p>`;
    } else {
      smalls.forEach((m) => {
        const card = document.createElement("div");
        card.className = "memory-item";
        card.innerHTML = `
          <div class="memory-item-head">
            <span class="pill pill-soft">${formatMathInline(escapeHtml(m.heading || "Small Mistake"))}</span>
            <button type="button" class="btn btn-ghost btn-sm correct-btn">Mark Mastered / Correct</button>
          </div>
          <p><strong>${formatMathInline(escapeHtml(m.question || ""))}</strong></p>
          <p class="muted">Wrong answer: <strong>${formatMathInline(escapeHtml(m.wrong_answer || "N/A"))}</strong>${m.date ? ` · Date: ${escapeHtml(m.date)}` : ""}</p>
        `;
        card.querySelector(".correct-btn").addEventListener("click", async () => {
          if (m.memory_id == null) return;
          const updated = prompt("Update or mark this concept mastered:", `MASTERED: ${m.text}`);
          if (!updated) return;
          try {
            await apiFetch("/api/memory/correct", {
              method: "POST",
              body: JSON.stringify({ memory_id: Number(m.memory_id), corrected_text: updated }),
            });
            pulseMemoryIndicator();
        await loadMemories(searchQuery);
          } catch (err) {
            alert(err.message);
          }
        });
        smallEl.appendChild(card);
      });
    }
  }

  // Optional search hits section
  const searchWrap = $("memorySearchResultsWrap");
  const list = $("memoriesList");
  if (searchWrap && list) {
    if (!searchQuery) {
      searchWrap.classList.add("hidden");
    } else {
      searchWrap.classList.remove("hidden");
      const hits = data.search_hits || [];
      list.innerHTML = "";
      if (hits.length === 0) {
        list.innerHTML = `<p class="muted">No search matches found.</p>`;
      } else {
        hits.forEach((m) => {
          const card = document.createElement("div");
          card.className = "memory-item";
          card.innerHTML = `<p class="memory-text"></p>`;
          card.querySelector(".memory-text").textContent = m.text;
          list.appendChild(card);
        });
      }
    }
  }
}

$("recallMemoryBtn").addEventListener("click", () => {
  loadMemories().catch((err) => alert(err.message));
});

$("memorySearchBtn").addEventListener("click", () => {
  loadMemories($("memorySearchInput").value.trim()).catch((err) => alert(err.message));
});

$("forgetMeBtn").addEventListener("click", async () => {
  if (!confirm(t("memory.forgetConfirm"))) return;
  try {
    await apiFetch("/api/memory/forget", { method: "DELETE" });
    if ($("mistakeHabitsList")) $("mistakeHabitsList").innerHTML = `<p class="muted">${escapeHtml(t("memory.forgottenMsg"))}</p>`;
    if ($("smallMistakesList")) $("smallMistakesList").innerHTML = `<p class="muted">${escapeHtml(t("memory.smallEmpty"))}</p>`;
    if ($("memoryContextBox")) $("memoryContextBox").classList.add("hidden");
    if ($("memorySearchResultsWrap")) $("memorySearchResultsWrap").classList.add("hidden");
  } catch (err) {
    alert(err.message);
  }
});

// --- Teacher / Batch View ---
async function loadTeacherMisconceptions() {
  const list = $("teacherMisconceptionsList");
  if (!list) return;
  try {
    const data = await apiFetch("/api/teacher/misconceptions");
    const items = data.misconceptions || [];
    list.innerHTML = "";
    if (items.length === 0) {
      list.innerHTML = `<p class="muted">No student misconceptions recorded in this batch yet. Signed-in student practice &amp; quiz mistakes appear here automatically.</p>`;
      return;
    }
    items.forEach((m) => {
      const card = document.createElement("div");
      card.className = "memory-item";
      card.innerHTML = `
        <div class="memory-item-head">
          <strong>${escapeHtml(m.subject)}: ${escapeHtml(m.topic)}</strong>
          <span class="pill pill-warn">${m.student_count} student(s) · ${escapeHtml(m.mistake_tag.replace(/_/g, " "))}</span>
        </div>
        <p class="muted">${escapeHtml(m.board)} Class ${escapeHtml(m.student_class)} · Mastered by ${m.mastered_count}/${m.student_count}</p>
        <p>${formatMathInline(escapeHtml(m.why_wrong || ""))}</p>
      `;
      list.appendChild(card);
    });
  } catch {
    list.innerHTML = `<p class="muted">Unable to load batch misconceptions right now.</p>`;
  }
}

if ($("refreshTeacherBtn")) {
  $("refreshTeacherBtn").addEventListener("click", loadTeacherMisconceptions);
}

if ($("batchUploadForm")) {
  $("batchUploadForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const batchName = ($("batchNameInput").value || "").trim();
    const file = $("batchFileInput").files && $("batchFileInput").files[0];
    if (!batchName || !file) return;
    const statusEl = $("batchUploadStatus");
    statusEl.textContent = "Uploading to shared batch space...";
    const fd = new FormData();
    fd.append("batch_name", batchName);
    fd.append("file", file);
    try {
      const resp = await fetch("/api/teacher/batch-upload", { method: "POST", body: fd });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) throw new Error(data.detail || `Error ${resp.status}`);
      statusEl.textContent = `Uploaded '${data.filename}' to shared space '${data.space}' (status: ${data.status}).`;
      $("batchUploadForm").reset();
    } catch (err) {
      statusEl.textContent = `Upload failed: ${err.message}`;
    }
  });
}

// --- Boot: Auto-Login Returning Users ---
(async function boot() {
  if (state.token) {
    try {
      const me = await apiFetch("/api/auth/me");
      state.user = me.user;
      state.isGuest = false;
      enterWorkspace();
      renderLessonPlan(me.lesson_plan);
      return;
    } catch {
      localStorage.removeItem("neev_token");
      state.token = null;
    }
  }
})();
