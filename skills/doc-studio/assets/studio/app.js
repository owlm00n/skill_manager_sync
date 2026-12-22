const state = {
  catalog: null,
  token: null,
  categoryId: null,
  profileFile: null,
  tab: "preview",
  query: "",
  editingSection: null,
  drafts: {},
  draftPreview: null,
  previewTimer: null,
  previewSeq: 0,
  theme: localStorage.theme || "dark",
  confirmCallback: null,
  importCandidates: [],
};

const $ = (id) => document.getElementById(id);

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function icon(name) {
  const paths = {
    plus: '<path d="M12 5v14M5 12h14"></path>',
    edit: '<path d="m14 5 5 5M4 20l4-1 11-11a2.8 2.8 0 0 0-4-4L4 15z"></path>',
    trash: '<path d="M4 7h16M9 7V4h6v3M7 7l1 13h8l1-13M10 11v5M14 11v5"></path>',
    open: '<path d="M14 4h6v6M20 4l-9 9"></path><path d="M18 13v6H5V6h6"></path>',
    folder: '<path d="M3 7h7l2 2h9v10H3z"></path>',
    copy: '<rect x="8" y="8" width="12" height="12" rx="2"></rect><path d="M16 8V4H4v12h4"></path>',
    refresh: '<path d="M20 6v5h-5"></path><path d="M19 11a7 7 0 1 0-1 6"></path>',
    import: '<path d="M12 3v12M7 8l5-5 5 5"></path><path d="M5 14v6h14v-6"></path>',
  };
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">${paths[name] || ""}</svg>`;
}

async function api(path, method = "GET", body) {
  const headers = {};
  if (state.token) headers["X-Studio-Token"] = state.token;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `请求失败（${response.status}）`);
  return data;
}

function activeCategory() {
  return state.catalog?.categories.find((item) => item.id === state.categoryId) || null;
}

function activeProfile() {
  return activeCategory()?.profiles.find((item) => item.file === state.profileFile) || null;
}

function matchesQuery(text) {
  return text.toLowerCase().includes(state.query.trim().toLowerCase());
}

function hasDrafts() {
  return Object.keys(state.drafts).length > 0;
}

function confirmDiscard() {
  return !hasDrafts() || window.confirm("当前有未保存的规则草稿，切换后会丢弃。是否继续？");
}

function ensureSelection() {
  if (!state.catalog.categories.some((item) => item.id === state.categoryId)) {
    state.categoryId = state.catalog.categories[0]?.id || null;
  }
  const category = activeCategory();
  if (!category?.profiles.some((item) => item.file === state.profileFile)) {
    state.profileFile = category?.profiles[0]?.file || null;
  }
}

async function loadCatalog() {
  const data = await api("/api/catalog");
  state.catalog = data;
  state.token = data.token;
  ensureSelection();
}

function renderCategories() {
  const categories = state.catalog.categories.filter((item) =>
    matchesQuery(`${item.name} ${item.description} ${item.profiles.map((p) => p.title).join(" ")}`)
  );
  $("category-list").innerHTML = categories.length
    ? categories.map((item) => `
        <div class="category-item ${item.id === state.categoryId ? "active" : ""}">
          <button class="category-button" data-category="${escapeHtml(item.id)}" type="button">
            <span class="category-name">${escapeHtml(item.name)}</span>
            <span class="category-count">${item.profiles.length}</span>
          </button>
          <div class="category-tools">
            <button class="mini-icon" data-category-action="edit" data-id="${escapeHtml(item.id)}" title="编辑类别" aria-label="编辑类别">${icon("edit")}</button>
            <button class="mini-icon danger" data-category-action="delete" data-id="${escapeHtml(item.id)}" title="删除类别" aria-label="删除类别">${icon("trash")}</button>
          </div>
        </div>
      `).join("")
    : '<div class="empty-state">没有匹配的类别</div>';
}

function renderProfiles() {
  const category = activeCategory();
  if (!category) return;
  const profiles = category.profiles.filter((item) => matchesQuery(`${item.title} ${item.description}`));
  $("profile-count").textContent = String(profiles.length);
  $("profile-list").innerHTML = profiles.length
    ? profiles.map((item) => `
        <div class="profile-card ${item.file === state.profileFile ? "active" : ""}">
          <button class="profile-select" data-profile="${escapeHtml(item.file)}" type="button">
            <strong>${escapeHtml(item.title)}</strong>
            <span>${escapeHtml(item.description)}</span>
          </button>
          <div class="profile-actions">
            <button class="mini-icon" data-profile-action="open" data-file="${escapeHtml(item.file)}" title="打开本地档案" aria-label="打开本地档案">${icon("open")}</button>
            <button class="mini-icon" data-profile-action="edit" data-file="${escapeHtml(item.file)}" title="重命名档案" aria-label="重命名档案">${icon("edit")}</button>
            <button class="mini-icon danger" data-profile-action="delete" data-file="${escapeHtml(item.file)}" title="删除档案" aria-label="删除档案">${icon("trash")}</button>
          </div>
        </div>
      `).join("")
    : '<div class="empty-state">没有匹配的风格档案</div>';
}

function sectionBody(profile, title) {
  if (Object.hasOwn(state.drafts, title)) return state.drafts[title];
  return profile.sections.find((item) => item.title === title)?.body || "";
}

function parseJsonBody(body) {
  const match = body.match(/```json\s*([\s\S]*?)```/i);
  return JSON.parse(match ? match[1] : body);
}

function jsonBody(value) {
  return "```json\n" + JSON.stringify(value, null, 2) + "\n```";
}

function replaceSectionText(raw, title, content) {
  const lines = raw.split("\n");
  let fence = null;
  let start = -1;
  let end = lines.length;
  for (let index = 0; index < lines.length; index += 1) {
    const marker = lines[index].match(/^\s*(`{3,}|~{3,})/);
    if (marker) {
      const token = marker[1];
      if (fence === null) fence = token;
      else if (token[0] === fence[0] && token.length >= fence.length) fence = null;
      continue;
    }
    if (fence === null && lines[index] === `## ${title}`) {
      start = index + 1;
      continue;
    }
    if (start >= 0 && fence === null && lines[index].startsWith("## ")) {
      end = index;
      break;
    }
  }
  if (start < 0) return raw;
  return [...lines.slice(0, start), "", content.trim(), "", ...lines.slice(end)].join("\n");
}

function composedRaw(profile = activeProfile()) {
  if (!profile) return "";
  let raw = profile.raw;
  for (const [title, body] of Object.entries(state.drafts)) raw = replaceSectionText(raw, title, body);
  return raw;
}

function renderPreview() {
  const profile = activeProfile();
  if (!profile) return;
  const preview = state.draftPreview || profile;
  $("preview-frame").srcdoc = preview.previews[state.theme];
  $("sample-kind").textContent = profile.format;
  const warnings = state.draftPreview?.warnings || profile.warnings || [];
  $("preview-status").textContent = hasDrafts()
    ? `草稿预览 · ${Object.keys(state.drafts).length} 个未保存章节`
    : "预览已与本地规则同步";
  $("preview-status").classList.toggle("draft", hasDrafts());
  $("preview-warning").textContent = warnings.join("；");
  $("preview-warning").hidden = !warnings.length;
  $("discard-drafts").hidden = !hasDrafts();
}

function renderVisualControls() {
  const profile = activeProfile();
  if (!profile) return;
  let controls;
  try {
    controls = parseJsonBody(sectionBody(profile, "预览控制"));
  } catch {
    $("visual-controls").querySelectorAll("input, select").forEach((item) => { item.disabled = true; });
    $("control-error").textContent = "预览控制 JSON 无效，请先在规则编辑中修正。";
    $("control-error").hidden = false;
    return;
  }
  $("control-error").hidden = true;
  $("visual-controls").querySelectorAll("input, select").forEach((item) => { item.disabled = false; });
  $("control-layout").value = controls.layout || "article";
  $("control-density").value = controls.density || "comfortable";
  $("control-heading").value = controls.heading_style || "underlined";
  $("control-accent").value = controls.accent || "#667eea";
  const toggles = [
    ["show_metadata", "元信息"], ["show_toc", "目录"], ["show_question", "问题开场"],
    ["show_intuition", "直觉"], ["show_definition", "定义 / 机制"], ["show_steps", "步骤"],
    ["show_table", "对比表"], ["show_callout", "提示块"], ["show_faq", "FAQ"],
    ["show_glossary", "术语表"], ["show_sources", "来源"],
  ];
  $("preview-toggles").innerHTML = toggles.map(([key, label]) => `
    <label class="toggle-chip"><input type="checkbox" data-control="${key}" ${controls[key] ? "checked" : ""}><span>${label}</span></label>
  `).join("");
}

function renderRules() {
  const profile = activeProfile();
  if (!profile) return;
  $("rules-list").innerHTML = profile.sections.map((section) => {
    const body = sectionBody(profile, section.title);
    const driver = ["预览控制", "样例文本"].includes(section.title);
    if (state.editingSection === section.title) {
      return `
        <article class="rule-card" data-section="${escapeHtml(section.title)}">
          <div class="rule-head"><h3>${escapeHtml(section.title)}</h3><span class="rule-badge">${driver ? "驱动预览" : "AI 语义规则"}</span></div>
          <div class="editor">
            <textarea id="rule-editor" spellcheck="false">${escapeHtml(body)}</textarea>
            <div class="editor-actions">
              <button class="secondary-button compact" data-action="cancel" type="button">取消</button>
              <button class="primary-button" data-action="save" type="button">保存并写回</button>
            </div>
          </div>
        </article>`;
    }
    return `
      <article class="rule-card" data-section="${escapeHtml(section.title)}">
        <div class="rule-head">
          <h3>${escapeHtml(section.title)}</h3>
          <div class="rule-head-actions"><span class="rule-badge">${driver ? "驱动预览" : "AI 语义规则"}</span><button class="edit-button" data-action="edit" type="button">编辑</button></div>
        </div>
        <div class="rule-body">${section.html}</div>
      </article>`;
  }).join("");
  if (state.editingSection) {
    const editor = $("rule-editor");
    editor?.focus();
    editor?.setSelectionRange(editor.value.length, editor.value.length);
  }
}

function renderSource() {
  const profile = activeProfile();
  if (profile) $("source-view").textContent = composedRaw(profile);
}

function renderProfile() {
  const category = activeCategory();
  const profile = activeProfile();
  if (!category || !profile) return;
  $("profile-format").textContent = category.format;
  $("profile-title").textContent = profile.title;
  $("profile-description").textContent = profile.description || category.description;
  renderPreview();
  renderVisualControls();
  renderRules();
  renderSource();
}

function renderAll() {
  renderCategories();
  renderProfiles();
  renderProfile();
}

function clearDrafts() {
  state.drafts = {};
  state.draftPreview = null;
  state.editingSection = null;
  clearTimeout(state.previewTimer);
}

function selectCategory(id) {
  if (state.categoryId === id) return;
  if (!confirmDiscard()) return;
  const category = state.catalog.categories.find((item) => item.id === id);
  if (!category) return;
  clearDrafts();
  state.categoryId = id;
  state.profileFile = category.profiles[0]?.file || null;
  renderAll();
}

function selectProfile(file) {
  if (state.profileFile === file) return;
  if (!confirmDiscard()) return;
  clearDrafts();
  state.profileFile = file;
  renderAll();
}

function setTab(tab) {
  state.tab = tab;
  document.querySelectorAll(".tab").forEach((button) => {
    const active = button.dataset.tab === tab;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tab-pane").forEach((pane) => pane.classList.toggle("active", pane.id === `tab-${tab}`));
  if (tab === "preview") renderPreview();
}

let toastTimer;
function showToast(message, error = false) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.toggle("error", error);
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 3600);
}

async function requestPreview() {
  const profile = activeProfile();
  if (!profile) return;
  if (!hasDrafts()) {
    state.draftPreview = null;
    renderPreview();
    return;
  }
  const seq = ++state.previewSeq;
  try {
    const data = await api("/api/preview", "POST", { raw: composedRaw(profile), format_key: profile.format_key });
    if (seq !== state.previewSeq) return;
    state.draftPreview = data;
    renderPreview();
  } catch (error) {
    if (seq === state.previewSeq) showToast(error.message, true);
  }
}

function schedulePreview() {
  clearTimeout(state.previewTimer);
  state.previewTimer = setTimeout(requestPreview, 220);
  renderPreview();
}

function updateDraft(title, body) {
  state.drafts[title] = body;
  schedulePreview();
}

function updatePreviewControl(key, value) {
  const profile = activeProfile();
  if (!profile) return;
  let controls;
  try {
    controls = parseJsonBody(sectionBody(profile, "预览控制"));
  } catch {
    showToast("预览控制 JSON 无效", true);
    return;
  }
  controls[key] = value;
  const body = jsonBody(controls);
  state.drafts["预览控制"] = body;
  if (state.editingSection === "预览控制" && $("rule-editor")) $("rule-editor").value = body;
  renderVisualControls();
  schedulePreview();
}

async function saveSection() {
  const profile = activeProfile();
  const editor = $("rule-editor");
  if (!profile || !editor || !state.editingSection) return;
  const section = state.editingSection;
  const button = document.querySelector('[data-action="save"]');
  if (button) { button.disabled = true; button.textContent = "保存中…"; }
  try {
    const data = await api(`/api/profile/${encodeURIComponent(profile.file)}/section`, "POST", {
      section,
      content: editor.value,
    });
    const category = activeCategory();
    const index = category.profiles.findIndex((item) => item.file === profile.file);
    category.profiles[index] = data.profile;
    delete state.drafts[section];
    state.editingSection = null;
    state.draftPreview = null;
    renderProfile();
    showToast(`规则已写回 ${profile.file}`);
  } catch (error) {
    showToast(error.message, true);
    if (button) { button.disabled = false; button.textContent = "保存并写回"; }
  }
}

function cancelEdit() {
  if (!state.editingSection) return;
  delete state.drafts[state.editingSection];
  state.editingSection = null;
  state.draftPreview = null;
  renderProfile();
}

function discardDrafts() {
  clearDrafts();
  renderProfile();
  showToast("未保存草稿已丢弃");
}

function applyTheme() {
  const light = state.theme === "light";
  document.body.classList.toggle("light", light);
  document.documentElement.classList.toggle("dark", !light);
  localStorage.theme = state.theme;
  renderPreview();
}

async function copySource() {
  const profile = activeProfile();
  if (!profile) return;
  try {
    await navigator.clipboard.writeText(composedRaw(profile));
    showToast("源文件已复制");
  } catch {
    const area = document.createElement("textarea");
    area.value = composedRaw(profile);
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
    showToast("源文件已复制");
  }
}

async function openLocal(file) {
  try {
    await api("/api/open", "POST", { target: "profile", file });
    showToast("已请求系统打开本地档案");
  } catch (error) {
    showToast(error.message, true);
  }
}

async function openFolder(folder) {
  try {
    await api("/api/open", "POST", { target: "folder", folder });
  } catch (error) {
    showToast(error.message, true);
  }
}

async function refresh() {
  if (!confirmDiscard()) return;
  try {
    clearDrafts();
    await loadCatalog();
    renderAll();
    showToast("本地风格资源已刷新");
  } catch (error) {
    showToast(error.message, true);
  }
}

function openCategoryDialog(category = null) {
  $("category-dialog-title").textContent = category ? "编辑类别" : "新增类别";
  $("category-id").value = category?.id || "";
  $("category-name").value = category?.name || "";
  $("category-description").value = category?.description || "";
  $("category-format").value = category?.format_key || "md";
  $("category-dialog").showModal();
}

async function submitCategory(event) {
  event.preventDefault();
  const id = $("category-id").value;
  const payload = {
    name: $("category-name").value,
    description: $("category-description").value,
    format_key: $("category-format").value,
  };
  const button = $("category-submit");
  button.disabled = true;
  try {
    const data = await api(id ? `/api/category/${encodeURIComponent(id)}` : "/api/category", id ? "PATCH" : "POST", payload);
    $("category-dialog").close();
    await loadCatalog();
    state.categoryId = id || data.category.id;
    state.profileFile = activeCategory()?.profiles[0]?.file || null;
    renderAll();
    showToast(id ? "类别已更新" : "类别已新增");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    button.disabled = false;
  }
}

function askConfirm(title, message, label, callback) {
  $("confirm-title").textContent = title;
  $("confirm-message").textContent = message;
  $("confirm-button").textContent = label;
  state.confirmCallback = callback;
  $("confirm-dialog").showModal();
}

function deleteCategory(category) {
  askConfirm("删除类别", `“${category.name}”及其未共享档案将移到本地回收站。请输入类别名称确认。`, "删除并移入回收站", async () => {
    await api(`/api/category/${encodeURIComponent(category.id)}`, "DELETE", { confirm: category.name });
    clearDrafts();
    await loadCatalog();
    renderAll();
    showToast("类别已移入回收站");
  });
}

function openProfileDialog(profile = null) {
  const category = activeCategory();
  if (!category) return;
  $("profile-dialog-title").textContent = profile ? "编辑风格档案" : "新增风格档案";
  $("profile-old-file").value = profile?.file || "";
  $("profile-name").value = profile?.title || "";
  $("profile-dialog-description").value = profile?.description || "";
  $("profile-filename").value = profile?.file || "";
  $("profile-filename").placeholder = "留空自动生成";
  $("profile-dialog").showModal();
}

async function submitProfile(event) {
  event.preventDefault();
  const category = activeCategory();
  const oldFile = $("profile-old-file").value;
  const payload = {
    title: $("profile-name").value,
    description: $("profile-dialog-description").value,
    filename: $("profile-filename").value || undefined,
  };
  const button = $("profile-submit");
  button.disabled = true;
  try {
    const data = await api(
      oldFile ? `/api/profile/${encodeURIComponent(oldFile)}` : `/api/category/${encodeURIComponent(category.id)}/profile`,
      oldFile ? "PATCH" : "POST",
      payload,
    );
    $("profile-dialog").close();
    clearDrafts();
    await loadCatalog();
    state.categoryId = category.id;
    state.profileFile = data.profile.file;
    renderAll();
    showToast(oldFile ? "档案已更新" : "档案已新增");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    button.disabled = false;
  }
}

function deleteProfile(profile) {
  askConfirm("删除风格档案", `“${profile.title}”将移到本地回收站，可从 assets/studio/.trash 恢复。`, "删除并移入回收站", async () => {
    await api(`/api/profile/${encodeURIComponent(profile.file)}`, "DELETE", { confirm: profile.title });
    clearDrafts();
    await loadCatalog();
    renderAll();
    showToast("档案已移入回收站");
  });
}

function populateImportTargets() {
  const categorySelect = $("import-category");
  categorySelect.innerHTML = state.catalog.categories.map((item) => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name)}</option>`).join("");
  if (activeCategory()) categorySelect.value = activeCategory().id;
  updateImportProfiles();
}

function updateImportProfiles() {
  const category = state.catalog.categories.find((item) => item.id === $("import-category").value);
  $("import-profile").innerHTML = (category?.profiles || []).map((item) => `<option value="${escapeHtml(item.file)}">${escapeHtml(item.title)}</option>`).join("") || '<option value="">请先新增档案</option>';
  if (category?.profiles.some((item) => item.file === state.profileFile)) $("import-profile").value = state.profileFile;
}

function openImportDialog() {
  populateImportTargets();
  $("import-dialog").showModal();
}

async function readImportFile(file) {
  if (!file) return;
  if (file.size > 2_000_000) {
    showToast("文件不能超过 2 MB", true);
    return;
  }
  $("import-source-name").textContent = file.name;
  $("import-text").value = await file.text();
  state.importCandidates = [];
  $("import-results").innerHTML = "";
}

async function analyzeImport() {
  const text = $("import-text").value;
  if (!text.trim()) {
    showToast("请先导入或粘贴文档", true);
    return;
  }
  const button = $("analyze-import");
  button.disabled = true;
  button.textContent = "分析中…";
  try {
    const data = await api("/api/import/analyze", "POST", {
      text,
      focus: $("import-focus").value,
    });
    state.importCandidates = data.candidates;
    renderImportResults(data);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "提炼候选规则";
  }
}

function renderImportResults(data) {
  const summary = data.summary;
  $("import-summary").innerHTML = `
    <span>${summary.headings} 个标题</span><span>${summary.tables} 个表格</span>
    <span>${summary.characters} 字符</span><span>约 ${summary.reading_minutes} 分钟</span>`;
  $("import-results").innerHTML = `
    <p class="import-note">${escapeHtml(data.note)}</p>
    ${state.importCandidates.map((item) => `
      <article class="candidate-card" data-candidate="${escapeHtml(item.id)}">
        <label class="candidate-check"><input type="checkbox" data-field="selected" ${item.selected === false ? "" : "checked"}><strong>${escapeHtml(item.title)}</strong>${item.focus_match ? '<span class="focus-badge">焦点命中</span>' : ""}</label>
        <p class="candidate-evidence">证据：${escapeHtml(item.evidence || "结构观察")}</p>
        <textarea data-field="rule" spellcheck="false">${escapeHtml(item.rule)}</textarea>
      </article>`).join("")}
    <button id="add-manual-rule" class="secondary-button compact" type="button">＋ 添加手写规则</button>`;
}

function addManualRule() {
  state.importCandidates.push({
    id: `manual-${Date.now()}`,
    title: "手写规则",
    rule: "",
    evidence: "由你根据优秀点手动提炼",
    focus_match: true,
    selected: true,
  });
  renderImportResults({ summary: { headings: "—", tables: "—", characters: "—", reading_minutes: "—" }, note: "手写规则也会在确认后写入。" });
}

async function applyImport() {
  const category = state.catalog.categories.find((item) => item.id === $("import-category").value);
  const file = $("import-profile").value;
  const rules = state.importCandidates.filter((item) => item.selected !== false).map((item) => item.rule.trim()).filter(Boolean);
  if (!category || !file) {
    showToast("请选择目标类别和档案", true);
    return;
  }
  if (!rules.length) {
    showToast("请至少确认一条有效规则", true);
    return;
  }
  const button = $("apply-import");
  button.disabled = true;
  button.textContent = "写入中…";
  try {
    const data = await api("/api/import/apply", "POST", {
      category_id: category.id,
      profile_file: file,
      source_name: $("import-source-name").textContent || "粘贴文档",
      rules,
    });
    const index = category.profiles.findIndex((item) => item.file === file);
    category.profiles[index] = data.profile;
    state.categoryId = category.id;
    state.profileFile = file;
    clearDrafts();
    $("import-dialog").close();
    renderAll();
    showToast(`已确认并写入 ${data.count} 条学习规则`);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "确认导入所选规则";
  }
}

function bindEvents() {
  $("category-list").addEventListener("click", (event) => {
    const action = event.target.closest("[data-category-action]");
    if (action) {
      const category = state.catalog.categories.find((item) => item.id === action.dataset.id);
      if (action.dataset.categoryAction === "edit") openCategoryDialog(category);
      if (action.dataset.categoryAction === "delete") deleteCategory(category);
      return;
    }
    const button = event.target.closest("[data-category]");
    if (button) selectCategory(button.dataset.category);
  });

  $("profile-list").addEventListener("click", (event) => {
    const action = event.target.closest("[data-profile-action]");
    if (action) {
      const profile = activeCategory().profiles.find((item) => item.file === action.dataset.file);
      if (action.dataset.profileAction === "open") openLocal(profile.file);
      if (action.dataset.profileAction === "edit") openProfileDialog(profile);
      if (action.dataset.profileAction === "delete") deleteProfile(profile);
      return;
    }
    const button = event.target.closest("[data-profile]");
    if (button) selectProfile(button.dataset.profile);
  });

  document.querySelectorAll(".tab").forEach((button) => button.addEventListener("click", () => setTab(button.dataset.tab)));
  $("rules-list").addEventListener("click", (event) => {
    const button = event.target.closest("[data-action]");
    const card = event.target.closest("[data-section]");
    if (!button || !card) return;
    if (button.dataset.action === "edit") {
      state.editingSection = card.dataset.section;
      renderRules();
    }
    if (button.dataset.action === "cancel") cancelEdit();
    if (button.dataset.action === "save") saveSection();
  });
  $("rules-list").addEventListener("input", (event) => {
    if (event.target.id !== "rule-editor") return;
    const card = event.target.closest("[data-section]");
    if (card) updateDraft(card.dataset.section, event.target.value);
  });

  $("visual-controls").addEventListener("change", (event) => {
    const key = event.target.dataset.control;
    if (key) updatePreviewControl(key, event.target.type === "checkbox" ? event.target.checked : event.target.value);
  });
  $("visual-controls").addEventListener("input", (event) => {
    if (event.target.id === "control-accent") updatePreviewControl("accent", event.target.value);
  });

  $("search").addEventListener("input", (event) => {
    state.query = event.target.value;
    renderCategories();
    renderProfiles();
  });
  $("copy-source").addEventListener("click", copySource);
  $("refresh-button").addEventListener("click", refresh);
  $("open-folder").addEventListener("click", () => openFolder("references"));
  $("open-current").addEventListener("click", () => activeProfile() && openLocal(activeProfile().file));
  $("import-button").addEventListener("click", openImportDialog);
  $("add-category").addEventListener("click", () => openCategoryDialog());
  $("add-profile").addEventListener("click", () => openProfileDialog());
  $("edit-profile").addEventListener("click", () => openProfileDialog(activeProfile()));
  $("discard-drafts").addEventListener("click", discardDrafts);
  $("theme-toggle").addEventListener("click", () => {
    state.theme = state.theme === "dark" ? "light" : "dark";
    applyTheme();
  });

  $("category-form").addEventListener("submit", submitCategory);
  $("profile-form").addEventListener("submit", submitProfile);
  document.querySelectorAll("[data-close-dialog]").forEach((button) => button.addEventListener("click", () => button.closest("dialog").close()));
  $("confirm-button").addEventListener("click", async () => {
    const callback = state.confirmCallback;
    const button = $("confirm-button");
    button.disabled = true;
    try {
      await callback?.();
      $("confirm-dialog").close();
    } catch (error) {
      showToast(error.message, true);
    } finally {
      button.disabled = false;
      state.confirmCallback = null;
    }
  });

  $("import-category").addEventListener("change", updateImportProfiles);
  $("import-file").addEventListener("change", (event) => readImportFile(event.target.files[0]));
  $("import-dropzone").addEventListener("click", () => $("import-file").click());
  $("import-dropzone").addEventListener("dragover", (event) => {
    event.preventDefault();
    $("import-dropzone").classList.add("dragging");
  });
  $("import-dropzone").addEventListener("dragleave", () => $("import-dropzone").classList.remove("dragging"));
  $("import-dropzone").addEventListener("drop", (event) => {
    event.preventDefault();
    $("import-dropzone").classList.remove("dragging");
    readImportFile(event.dataTransfer.files[0]);
  });
  $("analyze-import").addEventListener("click", analyzeImport);
  $("apply-import").addEventListener("click", applyImport);
  $("import-results").addEventListener("input", (event) => {
    const field = event.target.dataset.field;
    const card = event.target.closest("[data-candidate]");
    if (!field || !card) return;
    const candidate = state.importCandidates.find((item) => item.id === card.dataset.candidate);
    if (candidate) candidate[field] = field === "selected" ? event.target.checked : event.target.value;
  });
  $("import-results").addEventListener("change", (event) => {
    if (event.target.dataset.field !== "selected") return;
    const card = event.target.closest("[data-candidate]");
    const candidate = state.importCandidates.find((item) => item.id === card.dataset.candidate);
    if (candidate) candidate.selected = event.target.checked;
  });
  $("import-results").addEventListener("click", (event) => {
    if (event.target.closest("#add-manual-rule")) addManualRule();
  });
}

async function init() {
  try {
    applyTheme();
    await loadCatalog();
    bindEvents();
    renderAll();
  } catch (error) {
    showToast(error.message, true);
    $("profile-title").textContent = "加载失败";
    $("profile-description").textContent = error.message;
  }
}

init();
