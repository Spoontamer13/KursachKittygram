const state = {
  access: localStorage.getItem("access_token") || "",
  refresh: localStorage.getItem("refresh_token") || "",
  user: null,
  cats: [],
  relations: [],
};

const els = {
  session: document.getElementById("sessionPanel"),
  catsGrid: document.getElementById("catsGrid"),
  search: document.getElementById("searchInput"),
  genderFilter: document.getElementById("genderFilter"),
  ordering: document.getElementById("orderingFilter"),
  authModal: document.getElementById("authModal"),
  catModal: document.getElementById("catModal"),
  catDetail: document.getElementById("catDetail"),
  loginForm: document.getElementById("loginForm"),
  registerForm: document.getElementById("registerForm"),
  catForm: document.getElementById("catForm"),
  relationForm: document.getElementById("relationForm"),
  toast: document.getElementById("toast"),
};

function authHeaders(extra = {}) {
  return state.access ? { ...extra, Authorization: `Bearer ${state.access}` } : extra;
}

function toast(message) {
  els.toast.textContent = message;
  els.toast.classList.add("show");
  window.setTimeout(() => els.toast.classList.remove("show"), 3200);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...authHeaders(options.headers || {}),
    },
  });
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const detail = data?.detail || data?.non_field_errors?.[0] || data?.[0] || JSON.stringify(data);
    throw new Error(detail || "Ошибка запроса");
  }
  return data;
}

function genderLabel(value) {
  return { male: "кот", female: "кошка", unknown: "пол неизвестен" }[value] || value;
}

function renderSession() {
  if (!state.user) {
    els.session.innerHTML = `<button class="ghost-button" data-open-login>Войти</button>`;
    return;
  }
  els.session.innerHTML = `
    <div class="session-user">
      <strong>${state.user.username}</strong>
      <span>${state.user.role}${state.user.is_staff ? " / staff" : ""}</span>
    </div>
    <button class="ghost-button" data-logout>Выйти</button>
  `;
}

function renderMetrics() {
  document.getElementById("metricCats").textContent = state.cats.length;
  document.getElementById("metricRelations").textContent = state.relations.length;
  document.getElementById("metricOwners").textContent = new Set(state.cats.map((cat) => cat.owner)).size;
}

function renderSelects() {
  const options = state.cats.map((cat) => `<option value="${cat.id}">${cat.name} · ${cat.slug}</option>`).join("");
  els.relationForm.elements.parent.innerHTML = options;
  els.relationForm.elements.child.innerHTML = options;
}

function catCard(cat) {
  const parentCount = state.relations.filter((rel) => rel.child === cat.id).length;
  const childCount = state.relations.filter((rel) => rel.parent === cat.id).length;
  return `
    <article class="event-card cat-card">
      <div class="event-visual"></div>
      <div class="event-body">
        <div>
          <div class="event-meta">
            <span class="pill live">${genderLabel(cat.gender)}</span>
            <span class="pill">${cat.breed || "порода не указана"}</span>
            <span class="pill">${cat.is_public ? "public" : "private"}</span>
          </div>
          <h3>${cat.name}</h3>
          <p>${cat.bio || "Карточка кота в семейном древе Kittygram."}</p>
          <p>${cat.color || "окрас не указан"} · владелец ${cat.owner}</p>
          <p>${parentCount} родителей · ${childCount} потомков</p>
        </div>
        <div class="event-actions">
          <button class="primary-button" data-open-cat="${cat.slug}">Древо</button>
          ${state.user && (state.user.username === cat.owner || state.user.is_staff) ? `<button class="ghost-button" data-delete-cat="${cat.slug}">Удалить</button>` : ""}
        </div>
      </div>
    </article>
  `;
}

function renderCats() {
  renderMetrics();
  renderSelects();
  if (!state.cats.length) {
    els.catsGrid.innerHTML = `<div class="empty">Пока нет публичных котов. Запустите seed_kittygram или добавьте кота через форму.</div>`;
    return;
  }
  els.catsGrid.innerHTML = state.cats.map(catCard).join("");
}

function renderWorkspace() {
  const visible = !!state.user;
  els.catForm.style.display = visible ? "block" : "none";
  els.relationForm.style.display = visible ? "block" : "none";
  document.getElementById("workspaceHint").textContent = visible
    ? "Добавляйте котов и связи. API проверит уникальность и запретит циклы в дереве."
    : "Войдите, чтобы добавить кота или связь родитель-потомок.";
}

async function loadMe() {
  if (!state.access) return;
  try {
    state.user = await api("/api/users/me/");
  } catch {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    state.access = "";
    state.refresh = "";
    state.user = null;
  }
}

async function loadCats() {
  const params = new URLSearchParams();
  if (els.search.value) params.set("search", els.search.value);
  if (els.genderFilter.value) params.set("gender", els.genderFilter.value);
  if (els.ordering.value) params.set("ordering", els.ordering.value);
  const data = await api(`/api/cats/?${params}`);
  state.cats = data.results || data;
}

async function loadRelations() {
  const data = await api("/api/cat-relations/");
  state.relations = data.results || data;
}

async function refreshCatalog() {
  await loadCats();
  await loadRelations();
  renderCats();
}

function relationList(title, rows, direction) {
  return `
    <div class="panel">
      <h3>${title}</h3>
      <div class="review-list">
        ${rows.length ? rows.map((rel) => `<div class="review"><strong>${direction === "parents" ? rel.parent_name : rel.child_name}</strong><p>${rel.relation_type}</p></div>`).join("") : "<p>Нет данных.</p>"}
      </div>
    </div>
  `;
}

async function openCat(slug) {
  const tree = await api(`/api/cats/${slug}/family-tree/`);
  const cat = tree.cat;
  els.catDetail.innerHTML = `
    <div class="detail-head">
      <div class="event-meta">
        <span class="pill live">${genderLabel(cat.gender)}</span>
        <span class="pill">${cat.breed || "порода не указана"}</span>
        <span class="pill">${cat.owner}</span>
      </div>
      <h2>${cat.name}</h2>
      <p>${cat.bio || "Карточка кота в семейном древе Kittygram."}</p>
    </div>
    <div class="detail-grid">
      ${relationList("Родители", tree.parents, "parents")}
      ${relationList("Потомки", tree.children, "children")}
    </div>
    <div class="detail-grid">
      <div class="panel">
        <h3>Предки</h3>
        <div class="review-list">${tree.ancestors.length ? tree.ancestors.map((item) => `<div class="review"><strong>${item.name}</strong><p>${item.breed || ""}</p></div>`).join("") : "<p>Предки не указаны.</p>"}</div>
      </div>
      <div class="panel">
        <h3>Братья и сестры</h3>
        <div class="review-list">${tree.siblings.length ? tree.siblings.map((item) => `<div class="review"><strong>${item.name}</strong><p>${item.breed || ""}</p></div>`).join("") : "<p>Нет найденных siblings.</p>"}</div>
      </div>
    </div>
  `;
  els.catModal.classList.add("open");
  els.catModal.setAttribute("aria-hidden", "false");
}

function openAuth(tab = "login") {
  els.authModal.classList.add("open");
  els.authModal.setAttribute("aria-hidden", "false");
  document.querySelectorAll("[data-auth-tab]").forEach((button) => button.classList.toggle("active", button.dataset.authTab === tab));
  els.loginForm.classList.toggle("hidden", tab !== "login");
  els.registerForm.classList.toggle("hidden", tab !== "register");
}

function closeModals() {
  [els.authModal, els.catModal].forEach((modal) => {
    modal.classList.remove("open");
    modal.setAttribute("aria-hidden", "true");
  });
}

async function init() {
  await loadMe();
  renderSession();
  await refreshCatalog();
  renderWorkspace();
}

document.addEventListener("click", async (event) => {
  const target = event.target.closest("button, a");
  if (!target) return;
  try {
    if (target.matches("[data-open-login]")) openAuth("login");
    if (target.matches("[data-open-register]")) openAuth("register");
    if (target.matches("[data-close-modal], [data-close-cat]")) closeModals();
    if (target.matches("[data-auth-tab]")) openAuth(target.dataset.authTab);
    if (target.matches("[data-logout]")) {
      localStorage.clear();
      state.access = "";
      state.refresh = "";
      state.user = null;
      renderSession();
      renderWorkspace();
      await refreshCatalog();
      toast("Вы вышли");
    }
    if (target.dataset.openCat) await openCat(target.dataset.openCat);
    if (target.dataset.deleteCat) {
      await api(`/api/cats/${target.dataset.deleteCat}/`, { method: "DELETE" });
      toast("Кот удален");
      await refreshCatalog();
    }
  } catch (error) {
    toast(error.message);
  }
});

els.authModal.addEventListener("click", (event) => {
  if (event.target === els.authModal) closeModals();
});
els.catModal.addEventListener("click", (event) => {
  if (event.target === els.catModal) closeModals();
});

els.loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = Object.fromEntries(new FormData(els.loginForm));
    const tokens = await api("/api/auth/jwt/create/", { method: "POST", body: JSON.stringify(payload), headers: {} });
    state.access = tokens.access;
    state.refresh = tokens.refresh;
    localStorage.setItem("access_token", state.access);
    localStorage.setItem("refresh_token", state.refresh);
    await loadMe();
    renderSession();
    renderWorkspace();
    closeModals();
    toast("Вы вошли");
  } catch (error) {
    toast(error.message);
  }
});

els.registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = Object.fromEntries(new FormData(els.registerForm));
    await api("/api/auth/users/", { method: "POST", body: JSON.stringify(payload), headers: {} });
    toast("Аккаунт создан, теперь войдите");
    openAuth("login");
  } catch (error) {
    toast(error.message);
  }
});

els.catForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const data = new FormData(els.catForm);
    const payload = Object.fromEntries(data);
    payload.is_public = data.get("is_public") === "on";
    if (!payload.birth_date) delete payload.birth_date;
    await api("/api/cats/", { method: "POST", body: JSON.stringify(payload) });
    els.catForm.reset();
    toast("Кот добавлен");
    await refreshCatalog();
  } catch (error) {
    toast(error.message);
  }
});

els.relationForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = Object.fromEntries(new FormData(els.relationForm));
    payload.parent = Number(payload.parent);
    payload.child = Number(payload.child);
    await api("/api/cat-relations/", { method: "POST", body: JSON.stringify(payload) });
    toast("Связь добавлена");
    await refreshCatalog();
  } catch (error) {
    toast(error.message);
  }
});

[els.search, els.genderFilter, els.ordering].forEach((control) => {
  control.addEventListener("input", () => refreshCatalog().catch((error) => toast(error.message)));
});

init().catch((error) => toast(error.message));
