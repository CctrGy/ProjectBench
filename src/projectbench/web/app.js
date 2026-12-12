(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (char) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[char],
    );
  const uuid = () =>
    window.crypto?.randomUUID
      ? crypto.randomUUID()
      : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
  const fmtVersion = (version) =>
    version ? `${version.a}.${version.b}.${version.c}` : "No registrada";
  const date = (value) =>
    new Date(value).toLocaleString("es", {
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
  const labels = {
    software: "Software",
    hardware: "Hardware",
    desktop: "Programa de PC",
    electronics: "Electrónica",
    mixed: "Mixto",
    pcb: "PCB",
    firmware: "Firmware de microcontrolador",
    mobile: "App móvil",
    web: "Web",
    service: "Servicio / API",
    library: "Biblioteca",
    mechanical: "Diseño mecánico",
    active: "Activo",
    inactive: "Inactivo",
    planned: "Planificado",
    paused: "Pausado",
    archived: "Archivado",
    entry: "Entrada",
    transfer: "Traslado",
    condition: "Cambio de estado",
    consume: "Consumo",
    discard: "Baja",
    adjustment: "Ajuste",
    reversal: "Reversión",
    warehouse: "Almacén",
    workbench: "Banco de trabajo",
    project: "Proyecto",
  };
  const label = (key) => labels[key] || key;
  const typeDomains = {
    desktop: "software",
    web: "software",
    mobile: "software",
    firmware: "software",
    service: "software",
    library: "software",
    pcb: "hardware",
    electronics: "hardware",
    mechanical: "hardware",
  };
  const normalizedClassification = (value) => ({
    domains: ["software", "hardware"].filter(
      (domain) =>
        (value.domains || []).includes(domain) ||
        (value.deliverables || []).some((type) => typeDomains[type] === domain),
    ),
    deliverables: [...new Set(value.deliverables || [])],
    languages: [...new Set(value.languages || [])],
  });
  function classificationOf(record, declared = false) {
    const stored = declared
      ? record.metadata?.classification
      : record.classification || record.metadata?.classification;
    if (stored) return normalizedClassification(stored);
    const kinds = (declared
      ? record.metadata?.content_types
      : record.content_types) || [record.kind || "software"];
    return normalizedClassification({
      domains: kinds.filter((kind) => ["software", "hardware"].includes(kind)),
      deliverables: kinds.filter(
        (kind) => !["software", "hardware", "mixed"].includes(kind),
      ),
      languages: [],
    });
  }
  const classificationSummary = (record) =>
    classificationOf(record).domains.map(label).join(" + ") || "Por definir";
  function classificationFields(value) {
    const check = (name, key, selected) =>
      `<label class="check-field"><input name="${name}" value="${esc(key)}" type="checkbox" ${selected.includes(key) ? "checked" : ""}>${esc(label(key))}</label>`;
    const known = Object.keys(typeDomains);
    return `<fieldset class="field full project-type-picker"><legend>Ámbitos del proyecto</legend><div class="project-type-options">${["software", "hardware"].map((domain) => check("domains", domain, value.domains)).join("")}</div><small>Puedes combinar software y hardware en un mismo proyecto.</small></fieldset><fieldset class="field full project-type-picker"><legend>Tipos de parte previstos</legend>${[
      "software",
      "hardware",
    ]
      .map(
        (domain) =>
          `<div class="classification-group"><strong>${esc(label(domain))}</strong><div class="project-type-options">${known
            .filter((key) => typeDomains[key] === domain)
            .map((key) => check("deliverables", key, value.deliverables))
            .join("")}</div></div>`,
      )
      .join("")}${value.deliverables
      .filter((key) => !known.includes(key))
      .map((key) => check("deliverables", key, value.deliverables))
      .join(
        "",
      )}<small>Opcional. Las partes que añadas también se reflejarán en la ficha general.</small></fieldset>${field("languages", "Lenguajes del proyecto", value.languages.join(", "), "text", 'placeholder="Python, C++, JavaScript…"', true)}<p class="notice field full">Separa los lenguajes por comas. Cada parte puede tener sus propios lenguajes.</p>`;
  }
  function classificationValues(form) {
    const data = new FormData(form);
    const value = normalizedClassification({
      domains: data.getAll("domains"),
      deliverables: data.getAll("deliverables"),
      languages: String(data.get("languages") || "")
        .split(/[,;]+/)
        .map((item) => item.trim())
        .filter(Boolean),
    });
    if (!value.domains.length)
      throw new Error("Selecciona software, hardware o ambos.");
    return value;
  }
  function partTypeField(selected = "software") {
    return `<label class="field"><span>Tipo de parte</span><select name="kind" id="f-kind">${["software", "hardware"].map((domain) => `<optgroup label="${label(domain)}">${[domain, ...Object.keys(typeDomains).filter((key) => typeDomains[key] === domain)].map((key) => `<option value="${key}" ${selected === key ? "selected" : ""}>${esc(key === domain ? label(key) + " · tipo por definir" : label(key))}</option>`).join("")}</optgroup>`).join("")}${!["software", "hardware", ...Object.keys(typeDomains)].includes(selected) ? `<option value="${esc(selected)}" selected>${esc(label(selected))} · heredado</option>` : ""}</select><small class="part-domain-label">Ámbito: ${esc(label(typeDomains[selected] || selected))}</small></label>`;
  }
  function partValues(form, metadata = {}) {
    const values = dataOf(form);
    const languages = String(values.languages || "")
      .split(/[,;]+/)
      .map((item) => item.trim())
      .filter(Boolean);
    delete values.languages;
    if ("parent_id" in values) values.parent_id = values.parent_id || null;
    values.metadata = {
      ...metadata,
      classification: normalizedClassification({
        domains: [typeDomains[values.kind] || values.kind].filter((key) =>
          ["software", "hardware"].includes(key),
        ),
        deliverables: ["software", "hardware"].includes(values.kind)
          ? []
          : [values.kind],
        languages,
      }),
    };
    return values;
  }
  const moduleViews = [
    ["icons-xl", "Iconos muy grandes", "▦"],
    ["icons-lg", "Iconos grandes", "▦"],
    ["icons-md", "Iconos medianos", "▦"],
    ["icons-sm", "Iconos pequeños", "▦"],
    ["list", "Lista", "☷"],
    ["details", "Detalles", "☷"],
    ["tiles", "Mosaicos", "▤"],
    ["content", "Contenido", "▤"],
  ];
  function savedModuleView(catalog = "modules") {
    try {
      const value = localStorage.getItem(`projectbench.${catalog}.view`);
      return moduleViews.some(([key]) => key === value) ? value : "tiles";
    } catch {
      return "tiles";
    }
  }
  const state = {
    page: "resumen",
    ready: false,
    showArchived: false,
    moduleView: savedModuleView(),
    projectView: savedModuleView("projects"),
    projectMaterials: null,
    summary: {},
    projects: [],
    variants: [],
    locations: [],
    conditions: [],
    balances: [],
    movements: [],
    events: [],
    health: {},
    preferences: {},
    theme: {},
    locale: {},
    query: "",
    filter: "",
    pageNumber: 0,
    warehouseTab: "existencias",
    projectId: null,
    projectTab: "resumen",
    projectReturnTo: "#proyectos",
    option: "general",
    caps: null,
    hello: null,
    latency: null,
    clientEvents: [],
    modal: null,
  };
  let loadPromise = null,
    toastTimer,
    resizeTimer,
    helloBusy = false,
    queuedHello = false;
  let clientId;
  try {
    clientId = localStorage.getItem("projectbench.prototype.client");
    if (!clientId) {
      clientId = uuid();
      localStorage.setItem("projectbench.prototype.client", clientId);
    }
  } catch {
    clientId = uuid();
  }
  const tabId = uuid();
  let projectRequest = 0;
  const lookup = (items, id) => items.find((item) => item.id === id);
  const variantName = (id) => lookup(state.variants, id)?.name || "Módulo";
  const locationName = (id) => {
    const value = lookup(state.locations, id);
    return value
      ? `${value.name}${value.part_id ? " · parte" : value.project_id ? " · proyecto" : ""}`
      : "Exterior";
  };
  const conditionName = (id) => lookup(state.conditions, id)?.name || id || "";
  const t = (key, fallback) => state.locale.strings?.[key] || fallback;

  async function api(path, options = {}) {
    const control = new AbortController(),
      timeout = setTimeout(() => control.abort(), options.timeout || 20000);
    const headers = { ...(options.headers || {}) };
    let body = options.body;
    if (
      body !== undefined &&
      !(body instanceof Blob) &&
      typeof body !== "string"
    ) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(body);
    }
    try {
      const response = await fetch(path, {
        method: options.method || "GET",
        body,
        headers,
        credentials: "same-origin",
        signal: control.signal,
      });
      const data = response.status === 204 ? null : await response.json();
      if (!response.ok) {
        let message =
          data?.error?.message ||
          (typeof data?.detail === "string" ? data.detail : null);
        if (!message && Array.isArray(data?.detail))
          message = data.detail
            .map(
              (item) =>
                `${item.loc.filter((x) => x !== "body").join(".")}: ${item.msg}`,
            )
            .join(" · ");
        const error = new Error(
          message || "No se pudo completar la operación.",
        );
        error.code = data?.error?.code;
        error.status = response.status;
        if (response.status === 401 && !path.startsWith("/api/v1/auth/"))
          accountManager.expired().catch(() => {});
        throw error;
      }
      return data;
    } catch (error) {
      if (error.name === "AbortError")
        throw new Error(
          "La petición ha tardado demasiado. Puedes reintentar la operación.",
        );
      if (error instanceof TypeError)
        throw new Error(
          "No se pudo contactar con el servidor. Comprueba la conexión.",
        );
      throw error;
    } finally {
      clearTimeout(timeout);
    }
  }
  async function all(path) {
    let items = [],
      offset = 0;
    while (true) {
      const data = await api(
        `${path}${path.includes("?") ? "&" : "?"}limit=1000&offset=${offset}`,
      );
      items.push(...data.items);
      offset += data.items.length;
      if (offset >= data.total || !data.items.length) return items;
    }
  }
  function toast(message, error = false) {
    clearTimeout(toastTimer);
    $("toast").hidden = false;
    $("toast").textContent = message;
    $("toast").className = "toast" + (error ? " error" : "");
    toastTimer = setTimeout(() => ($("toast").hidden = true), 5500);
  }
  function connection(ok, message) {
    $("connection").className = "connection " + (ok ? "online" : "offline");
    $("connection").lastElementChild.textContent = message;
    $("offlineBanner").hidden = ok;
    if (!ok)
      $("offlineBanner").textContent =
        message + " · Tus formularios abiertos se conservan.";
  }
  function clientEvent(message) {
    state.clientEvents.unshift({ time: new Date().toISOString(), message });
    state.clientEvents = state.clientEvents.slice(0, 12);
  }
  function capabilities() {
    return {
      protocol: 1,
      client_id: clientId,
      tab_id: tabId,
      requested_layout: state.preferences.layout || "auto",
      viewport: {
        width: document.documentElement.clientWidth,
        height: window.innerHeight,
        pixel_ratio: window.devicePixelRatio || 1,
      },
      input: {
        touch: navigator.maxTouchPoints > 0,
        coarse: matchMedia("(pointer:coarse)").matches,
        hover: matchMedia("(hover:hover)").matches,
      },
      orientation:
        window.innerWidth > window.innerHeight ? "landscape" : "portrait",
      language: navigator.language || "es",
      reduced_motion: matchMedia("(prefers-reduced-motion:reduce)").matches,
    };
  }
  function applyPreferences() {
    document.documentElement.dataset.layout =
      state.preferences.layout || "auto";
    for (const key of [
      "bg",
      "panel",
      "panel2",
      "line",
      "text",
      "muted",
      "accent",
    ]) {
      const value = state.theme[key];
      if (typeof value === "string" && CSS.supports("color", value))
        document.documentElement.style.setProperty("--" + key, value);
      else document.documentElement.style.removeProperty("--" + key);
    }
    if (
      typeof state.theme.radius === "number" &&
      state.theme.radius >= 0 &&
      state.theme.radius <= 32
    )
      document.documentElement.style.setProperty(
        "--radius",
        state.theme.radius + "px",
      );
    else document.documentElement.style.removeProperty("--radius");
  }
  async function hello(reason = "Cliente identificado") {
    if (!accountManager.authenticated() || !accountManager.can("system.read")) return;
    state.caps = capabilities();
    if (helloBusy) {
      queuedHello = true;
      return;
    }
    helloBusy = true;
    const start = performance.now();
    try {
      state.hello = await api("/api/prototype/hello", {
        method: "POST",
        body: state.caps,
      });
      state.latency = Math.round(performance.now() - start);
      connection(true, "Conectado");
      if (reason) clientEvent(reason);
      updateDiagnostics();
    } catch (error) {
      connection(false, error.message);
      clientEvent(error.message);
    } finally {
      helloBusy = false;
      if (queuedHello) {
        queuedHello = false;
        hello("Pantalla actualizada");
      }
    }
  }
  async function loadData({ quiet = false } = {}) {
    if (loadPromise) return loadPromise;
    loadPromise = (async () => {
      try {
        const identity = await accountManager.refresh();
        if (!identity.authenticated) { accountManager.loginScreen(); return; }
        const data = await Promise.all([
          accountManager.optional("system.read",()=>api("/api/v1/summary"),{}),
          accountManager.optional("project.read",()=>all("/api/v1/projects"),[]),
          Promise.all([
            accountManager.optional("inventory.read",()=>all("/api/v1/variants"),[]),
            accountManager.optional("inventory.read",()=>all("/api/v1/variants?archived=true"),[]),
          ]).then(([active, archived]) => [...active, ...archived]),
          accountManager.optional("inventory.read",()=>api("/api/v1/locations"),[]),
          accountManager.optional("inventory.read",()=>api("/api/v1/conditions"),[]),
          accountManager.optional("inventory.read",()=>api("/api/v1/balances"),[]),
          accountManager.optional("inventory.read",()=>api("/api/v1/movements?limit=1000"),{items:[]}),
          accountManager.optional("activity.read",()=>api("/api/v1/events?limit=1000&latest=true"),[]),
          accountManager.optional("system.read",()=>api("/api/v1/health"),{application_version:"0.1.1"}),
          accountManager.optional("settings.read",()=>api("/api/v1/settings/preferences"),{value:{}}),
          accountManager.optional("settings.read",()=>api("/api/v1/settings/theme"),{value:{}}),
          accountManager.optional("settings.read",()=>api("/api/v1/settings/locale"),{value:{}}),
        ]);
        [
          state.summary,
          state.projects,
          state.variants,
          state.locations,
          state.conditions,
          state.balances,
        ] = data;
        state.movements = data[6].items;
        state.events = data[7];
        state.health = data[8];
        state.preferences = data[9].value;
        state.theme = data[10].value;
        state.locale = data[11].value;
        state.ready = true;
        applyPreferences();
        document
          .querySelectorAll(".release")
          .forEach(
            (element) =>
              (element.textContent = state.health.application_version),
          );
        connection(true, "Conectado");
        render();
        $("view").setAttribute("aria-busy", "false");
      } catch (error) {
        if (error.status === 401) { await accountManager.expired(); return; }
        connection(false, error.message);
        if (!state.ready)
          $("view").innerHTML = empty(
            "No podemos abrir tu taller",
            error.message,
            "retry",
            "Volver a intentar",
          );
        if (!quiet) toast(error.message, true);
        throw error;
      } finally {
        loadPromise = null;
      }
    })();
    return loadPromise;
  }
  function button(text, action, id = "", style = "") {
    const permission = actionPermission(action);
    const disabled = permission && !accountManager.can(permission);
    return `<button class="button ${style}" data-action="${action}" data-id="${esc(id)}" type="button" ${disabled ? 'disabled title="Tu cuenta no tiene permiso para esta acción"' : ""}>${esc(text)}</button>`;
  }
  function empty(title, message, action, text) {
    return `<div class="empty"><div class="empty-symbol">⌘</div><h2>${esc(title)}</h2><p>${esc(message)}</p>${action ? button(text, action, "", "primary") : ""}</div>`;
  }
  function nav() {
    const entries = [
      ["resumen", "▦", "Resumen", ""],
      [
        "proyectos",
        "▱",
        t("projects.title", "Proyectos"),
        state.projects.length,
      ],
      [
        "modulos",
        "▧",
        t("modules.title", "Módulos"),
        state.variants.filter((v) => !v.archived).length,
      ],
      ["almacen", "▤", t("warehouse.title", "Almacén"), ""],
      ["movimientos", "⇄", t("movements.title", "Movimientos"), ""],
      ["cuentas", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.5"/><path d="M5 21v-2a7 7 0 0 1 14 0v2"/></svg>', t("accounts.title", "Cuentas"), ""],
      ["permisos", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/></svg>', t("permissions.title", "Permisos"), ""],
      ["settings", "⚙", "Settings", ""],
    ];
    const requiredNavigation = {proyectos:"project.read",modulos:"inventory.read",almacen:"inventory.read",movimientos:"inventory.read",cuentas:"account.manage",permisos:"permission.manage",settings:"settings.read"};
    const html = entries
      .filter(([key]) => !requiredNavigation[key] || accountManager.can(requiredNavigation[key]))
      .map(
        ([key, symbol, title, count]) =>
          `<a href="#${key}" class="nav-link ${state.page === key ? "active" : ""}" ${state.page === key ? 'aria-current="page"' : ""}><span class="nav-symbol" aria-hidden="true">${symbol}</span>${esc(title)}${count !== "" ? `<span class="nav-count">${count}</span>` : ""}</a>`,
      )
      .join("");
    $("desktopNav").innerHTML = html;
    $("mobileNav").innerHTML = html;
    if ($("mobileNav").getClientRects().length)
      $("mobileNav").querySelector('[aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "center" });
    $("crumb").textContent =
      ({cuenta:"Mi cuenta",acceso:"Iniciar sesión"})[state.page] || entries.find((x) => x[0] === state.page)?.[2] || "Resumen";
  }
  function heading(kicker, title, subtitle, action, text) {
    return `<section class="heading"><div><div class="eyebrow">${esc(kicker)}</div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div>${action ? button(text, action, "", "primary") : ""}</section>`;
  }
  function metrics() {
    const s = state.summary;
    return `<section class="metric-grid" aria-label="Resumen del taller">${[
      ["Proyectos", s.projects, "Ideas en marcha"],
      ["Módulos", s.variants, "Variantes en tu catálogo"],
      ["Disponibles", s.units_available, "Unidades utilizables en almacén"],
      ["En proyectos", s.units_in_projects, "Unidades asignadas a montajes"],
    ]
      .map(
        ([title, value, detail]) =>
          `<article class="metric"><div class="metric-label">${title}</div><strong>${value ?? "—"}</strong><small>${detail}</small></article>`,
      )
      .join("")}</section>`;
  }
  function stock(id) {
    const rows = state.balances.filter((b) => b.variant_id === id);
    return {
      total: rows.reduce((n, r) => n + r.quantity, 0),
      available: rows
        .filter((r) => !r.project_id && r.usable)
        .reduce((n, r) => n + r.quantity, 0),
      used: rows
        .filter((r) => r.project_id)
        .reduce((n, r) => n + r.quantity, 0),
    };
  }
  function projectQuickActions(project) {
    return `<div class="project-quick-actions" aria-label="Accesos de ${esc(project.name)}">${button("Abrir", "project-detail", project.id, "small primary")}${button("Carpeta", "project-folder", project.id, "small")}${button("Git", "project-git", project.id, "small")}${button("Actividad", "project-activity", project.id, "small")}</div>`;
  }
  function projectCard(project) {
    return `<article class="card record-card"><div class="record-top"><div class="record-icon">▱</div><span class="tag ${project.status === "active" ? "green" : ""}">Estado: ${esc(label(project.status))}</span></div><h2>${esc(project.name)}</h2><p class="description">${esc(project.description || "Organiza el código, la documentación y los materiales de este proyecto.")}</p><div class="chip-row"><span class="tag">Ámbito: ${esc(classificationSummary(project))}</span><span class="tag">Versión: ${esc(fmtVersion(project.version))}</span></div><p class="project-card-technical">Tipos de parte: ${esc(classificationOf(project).deliverables.map(label).join(" / ") || "Por definir")}<br>Lenguajes: ${esc(classificationOf(project).languages.join(", ") || "Sin indicar")}</p><p title="${esc(project.root_path)}">${esc(project.root_path)}</p><div class="card-actions">${projectQuickActions(project)}</div></article>`;
  }
  function moduleCard(variant) {
    const totals = stock(variant.id);
    return `<article class="card record-card"><div class="record-top"><div class="record-icon">▧</div><span class="tag">${esc(variant.category || "Sin categoría")}</span></div><h2>${esc(variant.name)}</h2><p>${esc([variant.manufacturer, variant.part_number].filter(Boolean).join(" · ") || "Sin referencia")}</p><div class="chip-row">${(
      variant.tags || []
    )
      .slice(0, 3)
      .map((tag) => `<span class="tag">${esc(tag)}</span>`)
      .join(
        "",
      )}${variant.specs?.voltage !== null ? `<span class="tag">${esc(variant.specs.voltage)} V</span>` : ""}</div><div class="stock-pills"><span><strong>${totals.available}</strong>Disponibles</span><span><strong>${totals.used}</strong>En proyectos</span><span><strong>${totals.total}</strong>Total</span></div><div class="card-actions">${button("Ver módulo", "module-detail", variant.id, "small primary")}${button("Ver stock", "module-stock", variant.id, "small")}${button("Añadir stock", "stock-add", variant.id, "small primary")}${button("Mover", "move-module", variant.id, "small")}</div></article>`;
  }
  function moduleViewPicker(catalog = "modules") {
    const selected = catalog === "projects" ? state.projectView : state.moduleView;
    const current = moduleViews.find(([key]) => key === selected);
    return `<div class="module-view-toolbar"><span class="module-view-label">Presentación del catálogo</span><details class="module-view-picker"><summary><span aria-hidden="true">${current[2]}</span> Vista: ${current[1]}</summary><fieldset class="module-view-options"><legend>Elegir vista de ${catalog === "projects" ? "proyectos" : "módulos"}</legend>${moduleViews.map(([key, title, icon]) => `<label><input type="radio" name="${catalog}-view" value="${key}" ${selected === key ? "checked" : ""}><span aria-hidden="true">${icon}</span><span>${title}</span></label>`).join("")}</fieldset></details></div>`;
  }
  function projectName(project) {
    return `<button type="button" class="module-name" data-action="project-detail" data-id="${esc(project.id)}">${esc(project.name)}</button>`;
  }
  function projectCollection(items) {
    const mode = state.projectView;
    if (!items.length) return empty("Aquí empieza tu próximo proyecto", state.query || state.filter ? "Prueba con otros términos o un estado diferente." : "Registra una carpeta y organiza sus partes, materiales y documentos.", state.query || state.filter ? null : "project-new", "Crear proyecto");
    if (mode === "details") return `<div class="card table-wrap module-details"><table class="data-table"><caption class="sr-only">Proyectos: vista de detalles</caption><thead><tr><th scope="col">Nombre</th><th scope="col">Estado</th><th scope="col">Versión</th><th scope="col">Ámbito</th><th scope="col">Carpeta</th><th scope="col">Acciones</th></tr></thead><tbody>${items.map((p) => `<tr><th scope="row">${projectName(p)}</th><td>${esc(label(p.status))}</td><td>${esc(fmtVersion(p.version))}</td><td>${esc(classificationSummary(p))}</td><td>${esc(p.root_path)}</td><td>${projectQuickActions(p)}</td></tr>`).join("")}</tbody></table></div>`;
    if (mode === "tiles") return `<div class="project-grid module-collection" data-module-view="tiles">${items.map(projectCard).join("")}</div>`;
    return `<div class="module-collection" data-module-view="${mode}">${items.map((p) => `<article class="card module-item"><div class="record-icon" aria-hidden="true">▱</div><div class="module-item-info"><h2>${projectName(p)}</h2><p class="module-reference">${esc(classificationSummary(p))} · ${esc(fmtVersion(p.version))}</p>${mode === "content" ? `<p class="module-description">${esc(p.description || "Sin descripción registrada")}</p><p class="module-location">${esc(p.root_path)}</p><p class="module-location">${esc(classificationOf(p).deliverables.map(label).join(" / ") || "Tipos de parte por definir")} · ${esc(classificationOf(p).languages.join(", ") || "Lenguajes sin indicar")}</p>` : ""}</div><div class="module-item-stock"><span>${esc(label(p.status))}</span></div><details class="module-action-menu"><summary aria-label="Acciones para ${esc(p.name)}">Acciones</summary><div class="module-action-options">${projectQuickActions(p)}</div></details></article>`).join("")}</div>`;
  }
  function moduleLocations(variant) {
    const names = unique(state.balances.filter((row) => row.variant_id === variant.id && row.quantity > 0).map((row) => locationName(row.location_id)));
    return names.join(", ") || variant.metadata?.reported_location || "Sin ubicación";
  }
  function moduleName(variant) {
    return `<button type="button" class="module-name" data-action="module-detail" data-id="${esc(variant.id)}">${esc(variant.name)}</button>${variant.archived ? '<span class="tag">Archivado</span>' : ""}`;
  }
  function moduleActionMenu(variant) {
    return `<details class="module-action-menu"><summary aria-label="Acciones para ${esc(variant.name)}">Acciones</summary><div class="module-action-options">${button("Ver módulo", "module-detail", variant.id, "small")}${button("Ver stock", "module-stock", variant.id, "small")}${button("Añadir stock", "stock-add", variant.id, "small")}${button("Mover", "move-module", variant.id, "small")}</div></details>`;
  }
  function moduleCollection(items) {
    const mode = state.moduleView;
    if (!items.length) return empty("Da un lugar a tus componentes", state.query || state.filter ? "Prueba con otra búsqueda o categoría." : "Empieza por una placa, un chip o un módulo de tu taller.", state.query || state.filter ? null : "module-new", "Registrar módulo");
    if (mode === "details") {
      return `<div class="card table-wrap module-details"><table class="data-table"><caption class="sr-only">Módulos y componentes: vista de detalles</caption><thead><tr><th scope="col">Nombre</th><th scope="col">Fabricante / referencia</th><th scope="col">Categoría</th><th scope="col">Ubicación</th><th scope="col">Disponibles</th><th scope="col">En proyectos</th><th scope="col">Total</th><th scope="col">Acciones</th></tr></thead><tbody>${items.map((variant) => {
        const totals = stock(variant.id);
        return `<tr><th scope="row">${moduleName(variant)}</th><td>${esc([variant.manufacturer, variant.part_number].filter(Boolean).join(" · ") || "Sin referencia")}</td><td>${esc(variant.category || "Sin categoría")}</td><td>${esc(moduleLocations(variant))}</td><td class="module-number">${totals.available}</td><td class="module-number">${totals.used}</td><td class="module-number">${totals.total}</td><td><div class="module-table-actions">${button("Ver stock", "module-stock", variant.id, "small")}${button("Añadir stock", "stock-add", variant.id, "small")}${button("Mover", "move-module", variant.id, "small")}</div></td></tr>`;
      }).join("")}</tbody></table></div>`;
    }
    if (mode === "tiles") return `<div class="module-grid module-collection" data-module-view="tiles">${items.map(moduleCard).join("")}</div>`;
    return `<div class="module-collection" data-module-view="${mode}">${items.map((variant) => {
      const totals = stock(variant.id);
      return `<article class="card module-item"><div class="record-icon" aria-hidden="true">▧</div><div class="module-item-info"><h2>${moduleName(variant)}</h2><p class="module-reference">${esc([variant.manufacturer, variant.part_number].filter(Boolean).join(" · ") || "Sin referencia")}</p>${mode === "content" ? `<p class="module-description">${esc(variant.description || "Sin descripción registrada")}</p><p class="module-location">${esc(variant.category || "Sin categoría")} · ${esc(moduleLocations(variant))}</p>` : ""}</div><div class="module-item-stock"><span><strong>${totals.total}</strong> unidades</span>${mode === "content" ? `<span>${totals.available} disponibles · ${totals.used} en proyectos</span>` : ""}</div>${moduleActionMenu(variant)}</article>`;
    }).join("")}</div>`;
  }
  const eventTitles = {
    "project.run.started": "Ejecución iniciada",
    "project.run.finished": "Ejecución finalizada",
    "project.metadata.written": "Metadatos guardados",
    "project.metadata.loaded": "Metadatos cargados",
    "project.created": "Proyecto registrado",
    "projects.updated": "Proyecto actualizado",
    "part.created": "Parte añadida",
    "variant.created": "Módulo registrado",
    "variants.updated": "Módulo actualizado",
    "need.created": "Material necesario añadido",
    "need.updated": "Necesidad actualizada",
    "need.removed": "Necesidad eliminada",
    "location.created": "Ubicación creada",
    "condition.created": "Estado creado",
    "document.created": "Documento guardado",
    "version.changed": "Versión confirmada",
    "stock.entry": "Entrada de material",
    "stock.transfer": "Material trasladado",
    "stock.condition": "Estado del material actualizado",
    "stock.discard": "Baja registrada",
    "stock.consume": "Consumo registrado",
    "stock.reversal": "Movimiento corregido",
    "stock.adjustment": "Inventario ajustado",
    "setting.updated": "Preferencias guardadas",
  };
  function eventList() {
    const events = state.events.slice(-7).reverse();
    return events.length
      ? `<ol class="activity-list">${events.map((event) => `<li><time>${new Date(event.created_at).toLocaleTimeString("es", { hour: "2-digit", minute: "2-digit" })}</time><div>${esc(eventTitles[event.action] || event.action)}<small>${esc(event.payload.name || event.payload.reason || event.entity_type)}</small></div></li>`).join("")}</ol>`
      : '<p class="notice">Los cambios del taller aparecerán aquí.</p>';
  }
  function render() {
    if (!state.ready) return;
    document.body.classList.toggle("project-mode", state.page === "proyecto");
    document.title =
      state.page === "proyecto"
        ? `${lookup(state.projects, state.projectId)?.name || "Proyecto"} · ProjectBench`
        : "ProjectBench · Tu taller";
    nav();
    const view = $("view");
    if (state.page === "proyecto") {
      $("crumb").textContent =
        lookup(state.projects, state.projectId)?.name || "Proyecto";
      return;
    }
    delete view.dataset.projectId;
    delete view.dataset.projectTab;
    if (state.page === "resumen") {
      view.innerHTML =
        heading(
          "TU ESPACIO DE TRABAJO",
          t("home.title", "Tu taller, al día."),
          "Del código al componente. Todo lo que necesitas para seguir construyendo.",
          "project-new",
          t("actions.new_project", "+ Nuevo proyecto"),
        ) +
        metrics() +
        `<div class="dashboard-grid"><section class="card"><div class="card-header"><h2>Continúa con tus proyectos</h2><a class="subtle-link" href="#proyectos">Ver todos ↗</a></div><div class="card-body">${
          state.projects
            .slice(0, 4)
            .map(
              (p) =>
                `<div class="simple-row project-shortcut-row"><span class="record-icon">▱</span><div class="row-main"><strong>${esc(p.name)}</strong><small>Ámbito: ${esc(classificationSummary(p))} · Versión: ${esc(fmtVersion(p.version))}</small></div>${projectQuickActions(p)}</div>`,
            )
            .join("") ||
          empty(
            "Tu próximo proyecto empieza aquí",
            "Registra su carpeta para reunir sus partes y materiales.",
            "project-new",
            "Crear proyecto",
          )
        }</div></section><div class="stack"><section class="card"><div class="card-header"><h2>Un sitio para cada pieza</h2><span class="tag">Inventario</span></div><div class="card-body"><p class="notice" style="margin-top:0">Registra tus módulos, distingue sus variantes y sigue el material que usas en cada proyecto.</p><div class="actions">${button("+ Nuevo módulo", "module-new", "", "primary")}${button("Registrar movimiento", "movement-new")}</div></div></section><section class="card"><div class="card-header"><h2>Última actividad</h2><span class="tag">Historial</span></div><div class="card-body compact">${eventList()}</div></section></div></div>`;
      return;
    }
    if (state.page === "proyectos") {
      const q = state.query.toLocaleLowerCase();
      const found = state.projects.filter(
        (p) =>
          (!state.filter || p.status === state.filter) &&
          searchText(p).includes(q),
      );
      view.innerHTML =
        heading(
          "IDEAS QUE TOMAN FORMA",
          t("projects.title", "Tus proyectos"),
          "Código, firmware, PCB y documentación. Un lugar para cada parte.",
          "project-new",
          "+ Nuevo proyecto",
        ) +
        `<div class="searchbar"><input class="search" id="search" type="search" placeholder="Buscar por nombre, carpeta o descripción…" aria-label="Buscar proyectos" value="${esc(state.query)}"><select id="filter" aria-label="Estado del proyecto">${options([["", "Todos los estados"], ...unique([...state.projects.map((p) => p.status), "active", "inactive", "paused"]).map((x) => [x, label(x)])], state.filter)}</select><span class="search-count" role="status">${found.length} proyectos</span></div>` +
        moduleViewPicker("projects") +
        projectCollection(found.slice(state.pageNumber * 24, (state.pageNumber + 1) * 24)) +
        pagination(found.length);
      return;
    }
    if (state.page === "almacen") {
      renderWarehouse();
      return;
    }
    if (["cuentas", "permisos", "cuenta", "acceso"].includes(state.page)) {
      document.title = `${({cuentas:"Cuentas",permisos:"Permisos",cuenta:"Mi cuenta",acceso:"Iniciar sesión"})[state.page]} · ProjectBench`;
      accountManager.render(view, state.page);
      return;
    }
    if (state.page === "modulos") {
      const q = state.query.toLocaleLowerCase();
      const found = state.variants.filter(
        (v) =>
          (state.showArchived || !v.archived) &&
          (!state.filter || v.category === state.filter) &&
          searchText(v).includes(q),
      );
      view.innerHTML =
        heading(
          "CADA COMPONENTE CUENTA",
          t("modules.title", "Módulos y componentes"),
          "Conoce tus existencias y las diferencias entre cada variante.",
          "module-new",
          "+ Nuevo módulo",
        ) +
        `<div class="searchbar"><input class="search" id="search" type="search" aria-label="Buscar módulos" placeholder="Buscar referencia, fabricante, etiquetas o especificaciones…" value="${esc(state.query)}"><select id="filter" aria-label="Categoría">${options([["", "Todas las categorías"], ...unique(state.variants.map((v) => v.category).filter(Boolean)).map((x) => [x, x])], state.filter)}</select><label class="check-field"><input type="checkbox" id="showArchived" ${state.showArchived ? "checked" : ""}>Archivados también</label><span class="search-count" role="status">${found.length} variantes</span></div>` +
        moduleViewPicker() +
        moduleCollection(found.slice(state.pageNumber * 24, (state.pageNumber + 1) * 24)) +
        pagination(found.length);
      return;
    }
    const found = state.movements.filter(
      (m) =>
        (!state.filter || m.kind === state.filter) &&
        `${variantName(m.variant_id)} ${m.reason} ${locationName(m.source_location_id)} ${locationName(m.destination_location_id)}`
          .toLocaleLowerCase()
          .includes(state.query.toLocaleLowerCase()),
    );
    view.innerHTML =
      heading(
        "EL MATERIAL TIENE HISTORIA",
        t("movements.title", "Movimientos de stock"),
        "Entradas, montajes, devoluciones y cambios de estado, con trazabilidad.",
        "movement-new",
        "+ Registrar movimiento",
      ) +
      `<div class="searchbar"><input class="search" id="search" aria-label="Buscar movimientos" type="search" placeholder="Buscar módulo, motivo o ubicación…" value="${esc(state.query)}"><select id="filter" aria-label="Tipo de movimiento">${options([["", "Todos los movimientos"], ...["entry", "transfer", "condition", "consume", "discard", "adjustment", "reversal"].map((x) => [x, label(x)])], state.filter)}</select><span class="search-count">${found.length} movimientos cargados</span></div>` +
      (found.length
        ? `<div class="card table-wrap"><table class="data-table responsive"><thead><tr><th>Módulo</th><th>Tipo</th><th>Unidades</th><th>Recorrido</th><th>Fecha</th><th></th></tr></thead><tbody>${found
            .slice(state.pageNumber * 24, (state.pageNumber + 1) * 24)
            .map(
              (m) =>
                `<tr><td data-label="Módulo">${esc(variantName(m.variant_id))}<small>${esc(m.reason)}</small></td><td data-label="Tipo"><span class="tag ${["discard", "consume"].includes(m.kind) ? "red" : ""}">${esc(label(m.kind))}</span></td><td data-label="Cantidad">${m.quantity}</td><td data-label="Recorrido" class="movement-route">${esc(locationName(m.source_location_id))} → ${esc(locationName(m.destination_location_id))}<small>${esc(conditionName(m.destination_condition_id || m.source_condition_id))}</small></td><td data-label="Fecha">${esc(date(m.created_at))}</td><td>${button("Corregir", "reverse", m.id, "small")}</td></tr>`,
            )
            .join("")}</tbody></table></div>` + pagination(found.length)
        : empty(
            "Todavía no hay movimientos",
            "Registra una entrada y empieza a seguir el material de tu taller.",
            "movement-new",
            "Registrar movimiento",
          ));
  }
  function renderWarehouse() {
    const tabs = [
      ["existencias", "Existencias"],
      ["ubicaciones", "Ubicaciones"],
      ["estados", "Estados del material"],
      ["intercambio", "Importar / exportar"],
    ];
    const tab = state.warehouseTab;
    let content = "";
    if (tab === "ubicaciones")
      content = `<section class="option-section"><h3>Ubicaciones de material</h3><form id="locationForm" class="form-grid">${field("loc_name", "Nombre de ubicación", "", "text", "required")}${selectField(
        "loc_kind",
        "Tipo",
        ["warehouse", "workbench", "project"].map((x) => [x, label(x)]),
      )}${selectField("loc_parent", "Ubicación superior", [["", "Sin ubicación superior"], ...state.locations.map((l) => [l.id, locationName(l.id)])])}${selectField("loc_project", "Proyecto", [["", "Sin proyecto"], ...state.projects.map((p) => [p.id, p.name])])}<div class="actions field full"><button type="submit" class="button primary">Crear ubicación</button></div></form><div style="margin-top:15px">${state.locations.map((l) => `<div class="simple-row"><div class="row-main"><strong>${esc(l.name)}</strong><small>${esc(label(l.kind))}${l.project_id ? " · " + esc(lookup(state.projects, l.project_id)?.name || "Proyecto") : ""}</small></div>${button("Editar", "location-edit", l.id, "small")}</div>`).join("") || '<p class="notice">Aún no hay ubicaciones.</p>'}</div></section>`;
    else if (tab === "estados")
      content = `<section class="option-section"><h3>Estados del material</h3>${state.conditions.map((c) => `<div class="simple-row"><div class="row-main"><strong>${esc(c.name)}</strong><small>${c.usable ? "Utilizable" : "No utilizable"}</small></div>${button("Editar", "condition-edit", c.id, "small")}</div>`).join("")}<div class="actions" style="margin-top:14px">${button("+ Nuevo estado", "condition-new")}</div></section>`;
    else if (tab === "intercambio")
      content = `<section class="option-section"><h3>Importar y exportar catálogo</h3><div class="actions"><a class="button" href="/api/v1/exports/variants.csv">Exportar módulos CSV</a><a class="button" href="/api/v1/exports/catalog.json" target="_blank" rel="noopener">Exportar catálogo JSON</a></div><p class="notice">Importa un catálogo JSON de ProjectBench o un CSV de módulos. Primero se validará y mostrará un resumen.</p><label class="field"><span>Archivo para importar</span><input type="file" id="importFile" accept=".json,.csv"></label><div class="actions" style="margin-top:12px">${button("Revisar importación", "import-preview")}</div></section>`;
    else {
      const rows = state.balances.filter(
        (row) =>
          (!state.filter || row.location_id === state.filter) &&
          `${variantName(row.variant_id)} ${locationName(row.location_id)} ${row.condition_name}`
            .toLocaleLowerCase()
            .includes(state.query.toLocaleLowerCase()),
      );
      const total = state.balances.reduce((sum, row) => sum + row.quantity, 0);
      const usable = state.balances
        .filter((row) => !row.project_id && row.usable)
        .reduce((sum, row) => sum + row.quantity, 0);
      const used = state.balances
        .filter((row) => row.project_id)
        .reduce((sum, row) => sum + row.quantity, 0);
      content = `<section class="warehouse-metrics" aria-label="Existencias del taller">${[
        [total, "Unidades registradas"],
        [usable, "Disponibles en almacén"],
        [used, "En proyectos"],
      ]
        .map(
          ([value, title]) =>
            `<article class="card metric"><strong>${value}</strong><small>${title}</small></article>`,
        )
        .join(
          "",
        )}</section><div class="searchbar"><input id="search" type="search" class="search" aria-label="Buscar existencias" placeholder="Buscar módulo, ubicación o estado…" value="${esc(state.query)}"><select id="filter" aria-label="Ubicación de las existencias">${options([["", "Todas las ubicaciones"], ...state.locations.map((item) => [item.id, locationName(item.id)])], state.filter)}</select><span class="search-count">${rows.length} grupos de existencias</span></div>${
        rows.length
          ? `<div class="card table-wrap"><table class="data-table responsive"><thead><tr><th>Módulo</th><th>Ubicación</th><th>Estado</th><th>Unidades</th><th>Acciones</th></tr></thead><tbody>${rows
              .slice(state.pageNumber * 24, (state.pageNumber + 1) * 24)
              .map(
                (row) =>
                  `<tr><td data-label="Módulo">${esc(variantName(row.variant_id))}</td><td data-label="Ubicación">${esc(locationName(row.location_id))}</td><td data-label="Estado">${esc(row.condition_name)}</td><td data-label="Unidades">${row.quantity}</td><td>${button("Ver módulo", "module-stock", row.variant_id, "small")}${button("Añadir stock", "stock-add", row.variant_id, "small")}${button("Mover", "move-module", row.variant_id, "small")}</td></tr>`,
              )
              .join("")}</tbody></table></div>${pagination(rows.length)}`
          : `<section class="card warehouse-empty"><h2>${state.query || state.filter ? "Sin existencias para este filtro" : "Tu almacén empieza aquí"}</h2><p class="notice">${state.query || state.filter ? "Prueba otra búsqueda o ubicación." : "Registra tus módulos y añade las unidades que ya tienes desde su ficha."}</p><a class="button primary" href="#modulos">Ir a módulos y añadir stock</a></section>`
      }`;
    }
    $("view").innerHTML =
      heading(
        "MATERIAL DEL TALLER",
        "Almacén",
        "Existencias, ubicaciones y estados del material en un acceso directo.",
        "movement-new",
        "+ Registrar movimiento",
      ) +
      `<nav class="warehouse-tabs option-tabs" role="tablist" aria-label="Secciones del almacén">${tabs.map(([key, title]) => `<a class="option-tab ${tab === key ? "active" : ""}" role="tab" aria-selected="${tab === key}" href="#almacen/${key}">${title}</a>`).join("")}</nav><div class="warehouse-content" role="tabpanel" aria-label="${tabs.find(([key]) => key === tab)[1]}">${content}</div><div id="warehouseFeedback" class="option-feedback" role="status"></div>`;
    if (tab === "ubicaciones") {
      $("locationForm").onsubmit = (event) => {
        event.preventDefault();
        optionAction(async () => {
          const v = dataOf(event.target);
          await api("/api/v1/locations", {
            method: "POST",
            body: {
              name: v.loc_name,
              kind: v.loc_kind,
              parent_id: v.loc_parent || null,
              project_id:
                v.loc_kind === "project" ? v.loc_project || null : null,
            },
          });
          await loadData();
          optionFeedback("Ubicación creada.");
        });
      };
      const toggle = () => {
        $("f-loc_project").disabled = $("f-loc_kind").value !== "project";
        $("f-loc_project").required = $("f-loc_kind").value === "project";
      };
      $("f-loc_kind").onchange = toggle;
      toggle();
      $("locationForm").addEventListener("input", () => {
        $("locationForm").dataset.dirty = "true";
      });
      $("locationForm").addEventListener("change", () => {
        $("locationForm").dataset.dirty = "true";
      });
    }
  }

  function unique(values) {
    return [...new Set(values)];
  }
  function searchText(value) {
    if (value === null || value === undefined) return "";
    if (typeof value === "object")
      return Object.values(value).map(searchText).join(" ");
    return String(value).toLocaleLowerCase();
  }
  function options(entries, selected = "") {
    return entries
      .map(
        ([value, text]) =>
          `<option value="${esc(value)}" ${String(value) === String(selected) ? "selected" : ""}>${esc(text)}</option>`,
      )
      .join("");
  }
  function pagination(total) {
    return total > 24
      ? `<div class="pagination">${button("← Anterior", "page-prev", "", "small")}<span>${state.pageNumber + 1} / ${Math.ceil(total / 24)}</span>${button("Siguiente →", "page-next", String(Math.ceil(total / 24)), "small")}</div>`
      : "";
  }
  function field(
    name,
    title,
    value = "",
    type = "text",
    extra = "",
    full = false,
  ) {
    return `<label class="field ${full ? "full" : ""}" for="f-${name}"><span>${esc(title)}</span><input id="f-${name}" name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;
  }
  function selectField(name, title, entries, selected = "", extra = "") {
    return `<label class="field" for="f-${name}"><span>${esc(title)}</span><select name="${name}" id="f-${name}" ${extra}>${options(entries, selected)}</select></label>`;
  }
  function textarea(name, title, value = "", full = true, extra = "") {
    return `<label class="field ${full ? "full" : ""}" for="f-${name}"><span>${esc(title)}</span><textarea name="${name}" id="f-${name}" ${extra}>${esc(value)}</textarea></label>`;
  }
  const dataOf = (form) => Object.fromEntries(new FormData(form));
  function modalError(error) {
    $("modalError").textContent = error.message || String(error);
    $("modalError").hidden = false;
    $("modalError").focus();
  }
  function openModal(
    title,
    body,
    submit = null,
    submitText = "Guardar",
    after = null,
  ) {
    state.modal = { submit, after };
    $("modalTitle").textContent = title;
    $("modalBody").innerHTML = body;
    $("modalError").hidden = true;
    $("modalSubmit").textContent = submitText;
    $("modalSubmit").hidden = !submit;
    $("modalFooter").hidden = !submit;
    $("modalSubmit").disabled = false;
    if (!$("recordDialog").open) $("recordDialog").showModal();
    $("recordDialog").scrollTop = 0;
    const form = $("recordForm");
    if (form && submit)
      form.onsubmit = async (event) => {
        event.preventDefault();
        if (!form.reportValidity()) return;
        $("modalError").hidden = true;
        $("modalSubmit").disabled = true;
        try {
          await submit(form);
        } catch (error) {
          modalError(error);
        } finally {
          $("modalSubmit").disabled = false;
        }
      };
  }
  function closeModal() {
    if ($("modalSubmit").disabled) return;
    $("recordDialog").close();
    state.modal = null;
  }
  async function saved(message) {
    $("recordDialog").close();
    state.modal = null;
    await loadData();
    if (state.page === "proyecto")
      await loadProjectPage(state.projectId, state.projectTab);
    if ($("optionsDialog").open) renderOptions();
    toast(message);
  }
  async function projectForm(id) {
    const project = id ? await api("/api/v1/projects/" + id) : null;
    let storage = { path: "" };
    if (!project) {
      try { storage = (await api("/api/v1/settings/project_path")).value; }
      catch (error) { toast(error.message, true); }
    }
    const current = project || {};
    const classification = classificationOf(current, true);
    openModal(
      project ? "Editar proyecto" : "Nuevo proyecto",
      `<form id="recordForm" class="form-grid">${field("name", "Nombre del proyecto", current.name || "", "text", 'required maxlength="500"')}${classificationFields(classification)}${project ? "" : selectField("folder_mode", "Carpeta del proyecto", [["create", "Crear carpeta nueva"], ["existing", "Incorporar carpeta existente"]], storage.path ? "create" : "existing")}${field("root_path", "Carpeta raíz en este ordenador", current.root_path || "", "text", "required", true)}${selectField(
        "status",
        "Estado del proyecto",
        unique(
          ["active", "inactive", "paused", current.status].filter(Boolean),
        ).map((value) => [value, label(value)]),
        current.status || "active",
      )}${field("current_version", "Versión registrada", fmtVersion(current.version), "text", "disabled")}${textarea("description", "Descripción", current.description || "")}<p id="detectedProjectVersion" class="notice field full" hidden></p><div class="actions field full">${button("Detectar datos de .project", "project-detect", "", "small")}</div><p class="notice field full">Al registrar la carpeta se crea .project con la ficha y la lista de ensamblaje. Si ya hay metadatos, podrás revisarlos y cargarlos. La versión registrada se gestiona por separado, con revisión y confirmación.</p></form>`,
      async (form) => {
        const values = dataOf(form),
          classification = classificationValues(form);
        if (!project) {
          values.create_folder = values.folder_mode === "create";
          delete values.folder_mode;
        }
        delete values.domains;
        delete values.deliverables;
        delete values.languages;
        values.kind =
          classification.domains.length > 1
            ? "mixed"
            : classification.domains[0];
        values.metadata = {
          ...(current.metadata || {}),
          classification,
          content_types: classification.deliverables.length
            ? classification.deliverables
            : classification.domains,
        };
        if (project) values.expected_revision = project.revision;
        const detectedProject = form.dataset.detectedProject === "true";
        const result = await api("/api/v1/projects" + (id ? "/" + id : ""), {
          method: id ? "PATCH" : "POST",
          body: values,
        });
        await saved(project ? "Proyecto actualizado." : "Proyecto registrado.");
        if (!id && (detectedProject || result.metadata_sync?.pending)) {
          await projectDetail(result.id, "metadatos");
          if (result.metadata_sync?.pending)
            toast(
              result.metadata_sync.error ||
                "Revisa la sincronización de .project.",
              true,
            );
        }
      },
    );
    if (!project) {
      const name = $("f-name"), root = $("f-root_path"), mode = $("f-folder_mode");
      const propose = () => {
        root.readOnly = mode.value === "create";
        if (root.readOnly) {
          const separator = storage.path.includes("\\") ? "\\" : "/";
          root.value = storage.path.replace(/[\\/]+$/, "") + separator + name.value.trim();
        }
      };
      mode.onchange = () => { root.value = ""; propose(); };
      name.oninput = propose;
      propose();
    }
  }
  const projectTabs = [
    "repositorios", "estabilidad", "estructura", "contratos",
    "resumen",
    "carpeta",
    "git",
    "herramientas",
    "materiales",
    "documentos",
    "versiones",
    "metadatos",
    "web",
    "actividad",
  ];
  async function projectDetail(id, tab = null) {
    const selected =
      tab || (state.projectId === id ? state.projectTab : "resumen");
    const target = `#proyecto/${encodeURIComponent(id)}/${selected}`;
    if (state.page !== "proyecto")
      state.projectReturnTo = location.hash || "#resumen";
    if (location.hash !== target) history.pushState(null, "", target);
    state.page = "proyecto";
    state.projectId = id;
    state.projectTab = selected;
    if ($("recordDialog").open) $("recordDialog").close();
    state.modal = null;
    render();
    return loadProjectPage(id, selected);
  }
  async function refreshProject(id, tab = null) {
    if (state.page !== "proyecto" || state.projectId !== id) return;
    return projectDetail(id, tab);
  }
  async function loadProjectPage(id, tab) {
    workspace.cancel();
    const targetView = $("view");
    if (targetView.dataset.projectId !== id) {
      targetView.innerHTML = `<section class="project-page"><div class="project-page-heading">${button("← Volver", "project-back", "", "small")}<h1>Cargando proyecto…</h1></div><p class="notice" role="status">Preparando las secciones del proyecto.</p></section>`;
      targetView.dataset.projectId = id;
      delete targetView.dataset.projectTab;
      window.scrollTo(0, 0);
    }
    targetView.setAttribute("aria-busy", "true");
    const requestId = ++projectRequest;
    try {
      const [project, materials, documents] = await Promise.all([
        api("/api/v1/projects/" + id),
        api("/api/v1/projects/" + id + "/materials"),
        api(
          `/api/v1/documents?owner_type=project&owner_id=${encodeURIComponent(id)}`,
        ),
      ]);
      if (
        requestId !== projectRequest ||
        state.page !== "proyecto" ||
        state.projectId !== id ||
        state.projectTab !== tab
      )
        return;
      state.projectMaterials = materials;
      $("crumb").textContent = project.name;
      document.title = `${project.name} · ProjectBench`;
      const parts = project.parts;
      const projectBody = `<div class="actions">${button("Editar ficha", "project-edit", id, "small")}${button("Gestionar versión", "project-version", id, "small")}${button("Mover material", "movement-project", project.location_id, "small")}${button("Añadir documento", "document-project", id, "small")}</div><p class="notice">${esc(project.description || "Sin descripción.")}</p><h3 class="section-title">Partes del proyecto</h3>${parts.map((part) => `<div class="simple-row"><div class="row-main"><strong>${esc(part.name)}</strong><small>Ámbito: ${esc(classificationSummary(part))} · Tipo de parte: ${esc(label(part.kind))} · Lenguajes: ${esc(classificationOf(part).languages.join(", ") || "Sin indicar")} · Ruta: ${esc(part.relative_path)} · Versión: ${esc(fmtVersion(part.version))}</small></div>${button("Editar", "part-edit", part.id, "small")}${button("Versión", "part-version", part.id, "small")}</div>`).join("") || '<p class="notice">Añade el programa, firmware, PCB u otras partes del proyecto.</p>'}<form id="partForm" class="form-grid parts-form">${field("name", "Nombre de la parte", "", "text", "required")}${partTypeField()}${selectField("parent_id", "Parte superior", [["", "Proyecto general"], ...parts.map((part) => [part.id, part.name])])}${field("relative_path", "Ruta relativa", "", "text", 'required placeholder="firmware/sensor"')}${field("languages", "Lenguajes de esta parte", "", "text", 'placeholder="C, C++…"')}<button class="button" type="submit">Añadir parte</button></form><h3 class="section-title">Lista de ensamblaje</h3><div class="table-wrap"><table class="data-table responsive"><thead><tr><th>Módulo</th><th>Necesario</th><th>Asignado utilizable</th><th>Falta para montar</th><th></th></tr></thead><tbody>${materials.needs.map((need) => `<tr><td data-label="Módulo">${esc(variantName(need.variant_id))}<small>${esc(parts.find((p) => p.id === need.part_id)?.name || "Proyecto general")}</small></td><td data-label="Necesario">${need.quantity}</td><td data-label="Asignado utilizable">${need.in_use}</td><td data-label="Falta para montar">${need.missing}</td><td>${button("Editar", "need-edit", need.id, "small")}${button("Quitar", "need-remove", need.id, "small")}<span hidden data-need-project="${need.id}">${esc(id)}</span></td></tr>`).join("") || '<tr><td colspan="5" class="muted">Sin materiales definidos.</td></tr>'}</tbody></table></div><form id="needForm" class="inline-form">${selectField(
        "variant_id",
        "Módulo",
        [
          ["", "Selecciona un módulo…"],
          ...state.variants.map((v) => [v.id, v.name]),
        ],
        "",
        "required",
      )}${field("quantity", "Unidades", "1", "number", 'required min="1" step="1"')}${selectField("part_id", "Destino de la necesidad", [["", "Selecciona proyecto general o parte…"], ["__project__", "Proyecto general"], ...parts.map((p) => [p.id, p.name])], "", "required")}<button class="button" type="submit" ${!state.variants.length ? "disabled" : ""}>Añadir</button></form><p class="notice">Esta lista indica qué piezas necesita el ensamblaje y se conserva al desmontarlo. Para asignar o devolver piezas, registra un traslado de stock.</p><h3 class="section-title">Hardware asignado al prototipo</h3>${stockTable(materials.in_use)}<h3 class="section-title">Documentación</h3>${documentList(documents)}`;
      await workspace.render(project, materials, documents, projectBody, tab);
      if (
        requestId !== projectRequest ||
        state.page !== "proyecto" ||
        state.projectId !== id ||
        state.projectTab !== tab
      )
        return;
      if ($("partForm"))
        $("partForm").onsubmit = (event) =>
          inlineSubmit(event, async (form) => {
            await api(`/api/v1/projects/${id}/parts`, {
              method: "POST",
              body: partValues(form),
            });
            await loadData();
            await refreshProject(id);
            toast("Parte añadida.");
          });
      if ($("needForm"))
        $("needForm").onsubmit = (event) =>
          inlineSubmit(event, async (form) => {
            const values = dataOf(form);
            values.quantity = integer(values.quantity, "Unidades", 1);
            if (!values.variant_id || !values.part_id)
              throw new Error(
                "Selecciona un módulo y el ámbito de la necesidad.",
              );
            values.part_id =
              values.part_id === "__project__" ? null : values.part_id;
            await api(`/api/v1/projects/${id}/needs`, {
              method: "POST",
              body: values,
            });
            await refreshProject(id);
            toast("Necesidad guardada.");
          });
      if ($("needForm")) {
        const form = $("needForm");
        const update = () => {
          form.querySelector('button[type="submit"]').disabled =
            !form.elements.variant_id.value ||
            !form.elements.part_id.value ||
            !form.elements.quantity.validity.valid;
        };
        form.addEventListener("input", update);
        form.addEventListener("change", update);
        update();
      }
      targetView.setAttribute("aria-busy", "false");
    } catch (error) {
      if (requestId !== projectRequest) return;
      if (
        state.page === "proyecto" &&
        state.projectId === id &&
        state.projectTab === tab &&
        requestId === projectRequest
      ) {
        targetView.innerHTML = `<section class="project-page"><div class="project-page-heading">${button("← Volver", "project-back", "", "small")}<h1>No se pudo abrir el proyecto</h1></div><p class="notice" role="alert">${esc(error.message)}</p>${button("Reintentar", "project-tab", `${id}|${tab}`)}</section>`;
        targetView.setAttribute("aria-busy", "false");
      }
      throw error;
    }
  }
  const workspace = window.createProjectWorkspace({
    api,
    esc,
    button,
    field,
    selectField,
    textarea,
    openModal,
    toast,
    state,
    date,
    label,
    fmtVersion,
    classificationOf,
    $,
    projectDetail: refreshProject,
    versionForm,
    loadData,
  });

  async function inlineSubmit(event, fn) {
    event.preventDefault();
    const form = event.target;
    const submit = form.querySelector("button[type=submit]");
    submit.disabled = true;
    try {
      await fn(form);
    } catch (error) {
      if ($("recordDialog").open) modalError(error);
      else toast(error.message, true);
    } finally {
      submit.disabled = false;
    }
  }
  async function partForm(id) {
    const part = await api("/api/v1/parts/" + id);
    openModal(
      "Editar parte",
      `<form id="recordForm" class="form-grid">${field("name", "Nombre", part.name, "text", "required")}${partTypeField(part.kind)}${field("languages", "Lenguajes de esta parte", classificationOf(part).languages.join(", "), "text", 'placeholder="Python, C++…"', true)}${field("relative_path", "Ruta relativa", part.relative_path, "text", "required", true)}${textarea("description", "Descripción", part.description)}</form>`,
      async (form) => {
        await api("/api/v1/parts/" + id, {
          method: "PATCH",
          body: {
            ...partValues(form, part.metadata),
            expected_revision: part.revision,
          },
        });
        await loadData();
        await refreshProject(part.project_id);
        toast("Parte actualizada.");
      },
    );
  }
  function needForm(id) {
    const need = state.projectMaterials?.needs.find((item) => item.id === id);
    if (!need) return;
    const projectId = need.project_id;
    openModal(
      "Editar material necesario",
      `<form id="recordForm" class="form-grid">${field("quantity", "Unidades necesarias", need.quantity, "number", 'required min="1" step="1"', true)}${textarea("notes", "Notas", need.notes || "")}</form>`,
      async (form) => {
        const values = dataOf(form);
        values.quantity = integer(values.quantity, "Unidades necesarias", 1);
        await api("/api/v1/needs/" + id, { method: "PUT", body: values });
        await refreshProject(projectId);
        toast("Necesidad actualizada.");
      },
    );
  }
  function integer(value, title, min = 0, max = Number.MAX_SAFE_INTEGER) {
    if (
      !/^\d+$/.test(String(value)) ||
      !Number.isSafeInteger(Number(value)) ||
      Number(value) < min ||
      Number(value) > max
    )
      throw new Error(`${title}: introduce un entero entre ${min} y ${max}.`);
    return Number(value);
  }
  function stockTable(rows) {
    return rows.length
      ? `<div class="table-wrap"><table class="data-table responsive"><thead><tr><th>Ubicación</th><th>Estado</th><th>Unidades</th></tr></thead><tbody>${rows.map((row) => `<tr><td data-label="Ubicación">${esc(locationName(row.location_id))}${lookup(state.locations, row.location_id)?.project_id ? `<small>Proyecto: ${esc(lookup(state.projects, lookup(state.locations, row.location_id).project_id)?.name || "Proyecto")}</small>` : ""}${row.variant_id ? `<small>${esc(variantName(row.variant_id))}</small>` : ""}</td><td data-label="Estado">${esc(row.condition_name)}</td><td data-label="Unidades">${row.quantity}</td></tr>`).join("")}</tbody></table></div>`
      : '<p class="notice">No hay existencias en este ámbito.</p>';
  }
  function documentList(documents) {
    return documents.length
      ? documents
          .map(
            (doc) =>
              `<div class="simple-row"><div class="row-main"><strong>${esc(doc.label)}</strong><small>${esc(doc.filename)} · ${doc.mode === "copy" ? "Copia" : "Enlace"}</small></div>${doc.mode === "link" && /^https?:\/\//i.test(doc.source) ? `<a class="button small" href="${esc(doc.source)}" target="_blank" rel="noopener noreferrer">Abrir ↗</a>` : `<a class="button small" href="/api/v1/documents/${encodeURIComponent(doc.id)}/file" target="_blank" rel="noopener">Descargar</a>`}</div>`,
          )
          .join("")
      : '<p class="notice">Todavía no hay documentos asociados.</p>';
  }
  const specGroups = [
    [
      "Datos generales",
      [
        ["pin_count", "Pines", "int"],
        ["controller", "Controlador", "text"],
        ["cores", "Núcleos", "int"],
      ],
    ],
    [
      "Alimentación",
      [
        ["voltage", "Voltaje (V)", "number"],
        ["voltage_min", "Voltaje mínimo (V)", "number"],
        ["voltage_max", "Voltaje máximo (V)", "number"],
        ["voltage_power", "Voltaje de potencia", "number"],
        ["voltage_signal", "Voltaje de señal", "number"],
        ["current_max", "Corriente máxima (A)", "number"],
        ["power_max", "Potencia máxima (W)", "number"],
      ],
    ],
    [
      "Memoria y conectividad",
      [
        ["flash_mb", "Flash (MB)", "number"],
        ["ram_mb", "RAM (MB)", "number"],
        ["psram_mb", "PSRAM (MB)", "number"],
        ["wifi", "Wi-Fi", "boolean"],
        ["bluetooth", "Bluetooth", "boolean"],
        ["usb", "USB", "boolean"],
      ],
    ],
    [
      "Periféricos",
      [
        ["spi", "SPI", "int"],
        ["uart", "UART", "int"],
        ["i2c", "I²C", "int"],
        ["can", "CAN", "int"],
        ["pwm", "PWM", "int"],
        ["adc", "ADC", "int"],
        ["adc_resolution", "Resolución ADC (bits)", "int"],
        ["resolution", "Resolución de pantalla", "text"],
      ],
    ],
  ];
  function parseObject(value, title) {
    let parsed;
    try {
      parsed = JSON.parse(value || "{}");
    } catch {
      throw new Error(`${title}: el JSON no es válido.`);
    }
    if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed))
      throw new Error(`${title}: debe ser un objeto JSON.`);
    return parsed;
  }
  function specFields(values) {
    return specGroups
      .map(
        ([group, fields]) =>
          `<h3 class="field-title">${group}</h3>${fields
            .map(([key, title, type]) =>
              type === "boolean"
                ? selectField(
                    "spec_" + key,
                    title,
                    [
                      ["", "Sin especificar"],
                      ["true", "Sí"],
                      ["false", "No"],
                    ],
                    values[key] === null || values[key] === undefined
                      ? ""
                      : String(values[key]),
                  )
                : field(
                    "spec_" + key,
                    title,
                    values[key] ?? "",
                    type === "text" ? "text" : "number",
                    type === "text"
                      ? ""
                      : 'min="0" step="' + (type === "int" ? "1" : "any") + '"',
                  ),
            )
            .join("")}`,
      )
      .join("");
  }
  async function moduleForm(id) {
    const current = id ? await api("/api/v1/variants/" + id) : {};
    openModal(
      id ? "Editar módulo" : "Nuevo módulo",
      `<form id="recordForm"><div class="form-grid">${field("name", "Nombre del módulo", current.name || "", "text", "required")}${field("part_number", "Referencia / part number", current.part_number || "")}${field("manufacturer", "Fabricante", current.manufacturer || "")}${field("family", "Familia / variante", current.family || "")}${field("category", "Categoría", current.category || "")}${field("subcategory", "Subcategoría", current.subcategory || "")}${field("package", "Encapsulado o formato", current.package || "")}${field("minimum_stock", "Stock mínimo", current.minimum_stock ?? 0, "number", 'min="0" step="1" required')}${field("tags", "Etiquetas (separadas por comas)", (current.tags || []).join(", "), "text", "", true)}${textarea("description", "Descripción y notas", current.description || "")}</div>${!id ? `<h3 class="section-title">Stock inicial</h3>${field("initial_quantity", "Unidades que tienes", "0", "number", 'required min="0" step="1"')}<p class="notice">Si indicas una cantidad, después de guardar elegirás el estado y la ubicación y revisarás la entrada. Puedes crear la ubicación desde ese paso.</p>` : ""}<details class="form-details"><summary>Identificación, referencias y documentación</summary><div class="form-grid">${field("supplier", "Proveedor", current.supplier || "")}${field("lcsc_code", "Código LCSC", current.lcsc_code || "")}${field("barcode", "Código de barras / QR", current.barcode || "")}${field("purchase_date", "Fecha de compra", current.purchase_date || "", "date")}${field("url_shop", "Enlace a tienda", current.url_shop || "", "url")}${field("url_specs", "Enlace a datasheet", current.url_specs || "", "url")}${field("references", "Referencias alternativas (separadas por comas)", (current.references || []).join(", "), "text", "", true)}</div></details><details class="form-details"><summary>Especificaciones técnicas completas</summary><div class="form-grid">${specFields(current.specs || {})}${field("interfaces", "Otras interfaces (separadas por comas)", (current.specs?.interfaces || []).join(", "), "text", "", true)}${textarea("extra_specs", "Especificaciones adicionales (JSON)", JSON.stringify(current.specs?.extra || {}, null, 2), true, 'class="json-editor"')}</div></details><details class="form-details"><summary>Datos adicionales y archivo de ficha</summary><div class="form-grid">${textarea("metadata", "Metadatos (JSON)", JSON.stringify(current.metadata || {}, null, 2), true, 'class="json-editor"')}${id ? `<label class="check-field"><input name="archived" type="checkbox" ${current.archived ? "checked" : ""}>Archivar esta variante</label>` : ""}</div></details><p class="notice">Las cantidades se registran mediante movimientos. Los campos técnicos vacíos significan «sin especificar».</p></form>`,
      async (form) => {
        const values = dataOf(form),
          specs = {};
        for (const [, fields] of specGroups)
          for (const [key, title, type] of fields) {
            const raw = values["spec_" + key];
            delete values["spec_" + key];
            if (raw === "") {
              specs[key] = null;
              continue;
            }
            if (type === "boolean") specs[key] = raw === "true";
            else if (type === "int") specs[key] = integer(raw, title);
            else if (type === "number") {
              specs[key] = Number(raw);
              if (!Number.isFinite(specs[key]) || specs[key] < 0)
                throw new Error(`${title}: valor no válido.`);
            } else specs[key] = raw;
          }
        specs.interfaces = unique(
          (values.interfaces || "")
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
        );
        specs.extra = parseObject(
          values.extra_specs,
          "Especificaciones adicionales",
        );
        delete values.interfaces;
        delete values.extra_specs;
        values.specs = specs;
        values.tags = unique(
          values.tags
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
        );
        values.references = unique(
          values.references
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
        );
        values.minimum_stock = integer(values.minimum_stock, "Stock mínimo");
        values.purchase_date = values.purchase_date || null;
        values.metadata = parseObject(values.metadata, "Metadatos");
        if (id) {
          values.expected_revision = current.revision;
          values.archived = form.elements.archived.checked;
        }
        const initialQuantity = !id
          ? integer(values.initial_quantity, "Stock inicial")
          : 0;
        delete values.initial_quantity;
        const registered = await api(
          "/api/v1/variants" + (id ? "/" + id : ""),
          {
            method: id ? "PATCH" : "POST",
            body: values,
          },
        );
        await saved(id ? "Módulo actualizado." : "Módulo registrado.");
        if (initialQuantity > 0)
          await addStockForm(registered.id, initialQuantity);
        else if (id) await moduleDetail(id);
      },
    );
  }
  async function moduleDetail(id, showStock = false) {
    const [variant, documents] = await Promise.all([
      api("/api/v1/variants/" + id),
      api(
        `/api/v1/documents?owner_type=variant&owner_id=${encodeURIComponent(id)}`,
      ),
    ]);
    const s = variant.stock_summary;
    openModal(
      variant.name,
      `<div class="actions">${button("Editar ficha", "module-edit", id, "small")}${button("Añadir stock", "stock-add", id, "small primary")}${button("Mover stock", "move-module", id, "small")}${button("Añadir documento", "document-variant", id, "small")}</div><dl class="details-grid">${[
        ["Referencia", variant.part_number || "Sin referencia"],
        ["Fabricante", variant.manufacturer || "Sin especificar"],
        ["Disponible", `${s.available} unidades utilizables`],
        ["En proyectos", `${s.in_projects} unidades`],
        ["Total poseído", `${s.owned} unidades`],
        ["No utilizable", `${s.unusable} unidades`],
      ]
        .map(
          ([k, v]) =>
            `<div class="detail-item"><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`,
        )
        .join(
          "",
        )}</dl><p class="notice">${esc(variant.description || "Sin descripción.")}</p><h3 class="section-title" id="moduleStock">Existencias por ubicación, proyecto y estado</h3>${stockTable(variant.stock)}<h3 class="section-title">Especificaciones</h3><dl class="details-grid">${
        specGroups
          .flatMap(([, fields]) => fields)
          .filter(
            ([key]) =>
              variant.specs[key] !== null && variant.specs[key] !== undefined,
          )
          .map(
            ([key, title]) =>
              `<div class="detail-item"><dt>${esc(title)}</dt><dd>${esc(typeof variant.specs[key] === "boolean" ? (variant.specs[key] ? "Sí" : "No") : variant.specs[key])}</dd></div>`,
          )
          .join("") || '<p class="notice">Sin especificaciones todavía.</p>'
      }</dl><h3 class="section-title">Documentación</h3>${documentList(documents)}`,
    );
    if (showStock) $("moduleStock").scrollIntoView({ block: "start" });
  }

  async function addStockForm(id, initialQuantity = 1) {
    const locations = state.locations.filter((l) => l.kind !== "project");
    const choices = [
      ["", "Selecciona una ubicación"],
      ...state.locations.map((l) => [l.id, locationName(l.id)]),
      ["__new__", "+ Crear ubicación…"],
    ];
    let preview = null,
      operationKey = uuid();
    openModal(
      `Añadir stock · ${variantName(id)}`,
      `<form id="recordForm"><p class="notice">Registra las unidades que tienes. Revisa la entrada antes de confirmarla.</p><div class="form-grid">${field("quantity", "Cantidad de unidades", initialQuantity, "number", 'required min="1" step="1"')}${selectField(
        "condition",
        "Estado del material",
        state.conditions.map((c) => [c.id, c.name]),
        "new",
        "required",
      )}${selectField("location", "Ubicación", choices, locations.length === 1 ? locations[0].id : locations.length ? "" : "__new__", "required")}<div class="field full" id="newStockLocation"><div class="form-grid">${field("location_name", "Nombre de la nueva ubicación", "", "text", 'maxlength="500" placeholder="Ej.: Caja de electrónica"')}${selectField(
        "location_kind",
        "Tipo de ubicación",
        [
          ["warehouse", "Almacén"],
          ["workbench", "Banco de trabajo"],
        ],
        "warehouse",
      )}</div><p class="notice">La ubicación se creará al revisar la entrada y permanecerá disponible aunque canceles el movimiento.</p></div>${textarea("reason", "Motivo", "Inventario inicial", true, "required")}</div><div class="review-box" id="stockReview" hidden></div></form>`,
      async (form) => {
        if (form.elements.location.value === "__new__") {
          const location = await api("/api/v1/locations", {
            method: "POST",
            body: {
              name: form.elements.location_name.value,
              kind: form.elements.location_kind.value,
              parent_id: null,
              project_id: null,
            },
          });
          state.locations.push(location);
          const option = document.createElement("option");
          option.value = location.id;
          option.textContent = location.name;
          form.elements.location.add(
            option,
            form.elements.location.options.length - 1,
          );
          form.elements.location.value = location.id;
          update();
        }
        const data = {
          kind: "entry",
          variant_id: id,
          quantity: integer(form.elements.quantity.value, "Cantidad", 1),
          destination: {
            location_id: form.elements.location.value,
            condition_id: form.elements.condition.value,
          },
          reason: form.elements.reason.value,
        };
        if (!preview) {
          preview = await api("/api/v1/movements/preview", {
            method: "POST",
            body: data,
          });
          $("stockReview").hidden = false;
          $("stockReview").innerHTML =
            `<h3>Revisa la entrada</h3><p><strong>${data.quantity}</strong> unidades de <strong>${esc(variantName(id))}</strong></p><p>${esc(locationName(data.destination.location_id))} · ${esc(conditionName(data.destination.condition_id))}</p><p>${esc(data.reason)}</p>`;
          $("modalSubmit").textContent = "Confirmar entrada";
          return;
        }
        await api("/api/v1/movements", {
          method: "POST",
          body: data,
          headers: {
            "Idempotency-Key": operationKey,
            "X-Confirmation-Token": preview.confirmation_token,
          },
        });
        await saved("Stock añadido.");
        await moduleDetail(id, true);
      },
      "Revisar entrada",
    );
    const form = $("recordForm");
    const update = () => {
      preview = null;
      operationKey = uuid();
      $("stockReview").hidden = true;
      $("modalSubmit").textContent = "Revisar entrada";
      const creating = form.elements.location.value === "__new__";
      $("newStockLocation").hidden = !creating;
      form.elements.location_name.required = creating;
      form.elements.location_name.disabled = !creating;
      form.elements.location_kind.disabled = !creating;
    };
    form.addEventListener("input", update);
    form.addEventListener("change", update);
    update();
  }

  function endpointOptions(selected = "") {
    return options(
      [
        ["", "Selecciona una ubicación"],
        ...state.locations.map((location) => [
          location.id,
          locationName(location.id),
        ]),
      ],
      selected,
    );
  }
  function movementForm(preset = {}) {
    if (!state.variants.length) {
      toast("Registra primero un módulo.", true);
      return;
    }
    if (!state.locations.length) {
      $("recordDialog").close();
      location.hash = "almacen/ubicaciones";
      toast("Crea primero una ubicación de almacén.");
      return;
    }
    let preview = null,
      operationKey = uuid();
    const initialKind = preset.kind || "entry";
    openModal(
      "Registrar movimiento",
      `<form id="recordForm"><div class="form-grid">${selectField(
        "variant_id",
        "Módulo",
        state.variants.map((v) => [v.id, v.name]),
        preset.variant_id || "",
        "required",
      )}${selectField(
        "operation",
        "Operación",
        [
          ["entry", "Entrada al almacén"],
          ["transfer", "Traslado / montaje / devolución"],
          ["condition", "Cambio de estado"],
          ["consume", "Consumo"],
          ["discard", "Baja de material"],
          ["adjustment-in", "Ajuste: añadir existencias"],
          ["adjustment-out", "Ajuste: retirar existencias"],
        ],
        initialKind,
      )}${field("quantity", "Unidades", "1", "number", 'required min="1" step="1"')}<div></div><div class="field full" id="sourceFields"><div class="form-grid">${selectField("source_location", "Ubicación de origen", [["", "Selecciona una ubicación"], ...state.locations.map((l) => [l.id, locationName(l.id)])], preset.source_location || "")}${selectField(
        "source_condition",
        "Estado de origen",
        state.conditions.map((c) => [c.id, c.name]),
        "new",
      )}</div></div><div class="field full" id="destinationFields"><div class="form-grid">${selectField("destination_location", "Ubicación de destino", [["", "Selecciona una ubicación"], ...state.locations.map((l) => [l.id, locationName(l.id)])], preset.destination_location || "")}${selectField(
        "destination_condition",
        "Estado de destino",
        state.conditions.map((c) => [c.id, c.name]),
        "new",
      )}</div></div>${textarea("reason", "Motivo del movimiento", "", true, 'required maxlength="2000"')}</div><div id="stockHint" class="stock-hint"></div><div class="review-box" id="movementReview" hidden></div></form>`,
      async (form) => {
        const data = movementPayload(form);
        if (!preview) {
          preview = await api("/api/v1/movements/preview", {
            method: "POST",
            body: data,
          });
          $("movementReview").hidden = false;
          $("movementReview").innerHTML =
            `<h3>Revisa antes de confirmar</h3><p><strong>${data.quantity}</strong> unidades de <strong>${esc(variantName(data.variant_id))}</strong></p><p>${esc(locationName(data.source?.location_id))} → ${esc(locationName(data.destination?.location_id))}</p><p>${esc(data.reason)}</p><p class="notice">El movimiento se aplicará cuando pulses «Confirmar movimiento».</p>`;
          $("modalSubmit").textContent = "Confirmar movimiento";
          return;
        }
        await api("/api/v1/movements", {
          method: "POST",
          body: data,
          headers: {
            "Idempotency-Key": operationKey,
            "X-Confirmation-Token": preview.confirmation_token,
          },
        });
        await saved("Movimiento registrado.");
      },
      "Revisar movimiento",
    );
    const form = $("recordForm");
    const update = () => {
      preview = null;
      operationKey = uuid();
      $("movementReview").hidden = true;
      $("modalSubmit").textContent = "Revisar movimiento";
      const op = form.elements.operation.value;
      const hasSource = !["entry", "adjustment-in"].includes(op),
        hasDestination = !["consume", "discard", "adjustment-out"].includes(op);
      $("sourceFields").hidden = !hasSource;
      $("destinationFields").hidden = !hasDestination;
      form.elements.source_location.required = hasSource;
      form.elements.destination_location.required =
        hasDestination && op !== "condition";
      form.elements.destination_location.disabled = op === "condition";
      if (op === "condition")
        form.elements.destination_location.value =
          form.elements.source_location.value;
      const available = state.balances
        .filter(
          (b) =>
            b.variant_id === form.elements.variant_id.value &&
            b.location_id === form.elements.source_location.value &&
            b.condition_id === form.elements.source_condition.value,
        )
        .reduce((n, r) => n + r.quantity, 0);
      $("stockHint").textContent = hasSource
        ? `En el origen y estado elegidos hay ${available} unidades. El servidor volverá a comprobarlo al confirmar.`
        : "La entrada aumentará las existencias en la ubicación y estado de destino.";
    };
    form.addEventListener("input", update);
    form.addEventListener("change", update);
    update();
  }
  function movementPayload(form) {
    const value = dataOf(form),
      op = value.operation;
    const source = ["entry", "adjustment-in"].includes(op)
      ? null
      : {
          location_id: value.source_location,
          condition_id: value.source_condition,
        };
    const destination = ["consume", "discard", "adjustment-out"].includes(op)
      ? null
      : {
          location_id:
            op === "condition"
              ? value.source_location
              : value.destination_location,
          condition_id: value.destination_condition,
        };
    return {
      variant_id: value.variant_id,
      quantity: integer(value.quantity, "Unidades", 1),
      kind: op.startsWith("adjustment") ? "adjustment" : op,
      source,
      destination,
      reason: value.reason,
      metadata: {},
    };
  }
  async function reverseForm(id) {
    const movement = lookup(state.movements, id);
    if (!movement) return;
    let plan = null;
    const operationKey = uuid();
    openModal(
      "Corregir movimiento",
      `<form id="recordForm"><div class="help-box">Se creará un movimiento compensatorio de <strong>${movement.quantity} unidades</strong> de ${esc(variantName(movement.variant_id))}. El original se conservará en el historial.</div><div class="form-grid" style="margin-top:18px">${textarea("reason", "Motivo de la corrección", "", true, "required")}</div><div class="review-box" id="reverseReview" hidden><h3>Reversión validada</h3><p>Comprueba el motivo y confirma para aplicar el movimiento inverso.</p></div></form>`,
      async (form) => {
        const body = { reason: dataOf(form).reason };
        if (!plan) {
          plan = await api(`/api/v1/movements/${id}/reverse/preview`, {
            method: "POST",
            body,
          });
          $("reverseReview").hidden = false;
          $("modalSubmit").textContent = "Confirmar reversión";
          return;
        }
        await api(`/api/v1/movements/${id}/reverse`, {
          method: "POST",
          body,
          headers: {
            "Idempotency-Key": operationKey,
            "X-Confirmation-Token": plan.confirmation_token,
          },
        });
        await saved("Movimiento compensado.");
      },
      "Revisar reversión",
    );
    $("recordForm").addEventListener("input", () => {
      plan = null;
      $("reverseReview").hidden = true;
      $("modalSubmit").textContent = "Revisar reversión";
    });
  }
  async function versionForm(table, id, detected = null) {
    const record = await api(`/api/v1/${table}/${id}`);
    const current = detected?.version || record.version || { a: 0, b: 0, c: 0 };
    let preview = null;
    const operationKey = uuid();
    openModal(
      "Cambiar versión · " + record.name,
      `<form id="recordForm"><div class="help-box"><strong>${table === "projects" ? "Proyecto general" : "Parte del proyecto"}: ${esc(record.name)}</strong><br>Carpeta: ${esc(table === "projects" ? record.root_path : record.relative_path)}<br>Versión actual: ${esc(fmtVersion(record.version))}. Cambiarla requiere un motivo y una confirmación específica. No se altera la versión del programa instalado.</div><div class="version-inputs">${["a", "b", "c"].map((key) => field(key, key.toUpperCase(), current[key], "number", 'required min="0" max="255" step="1"')).join("")}</div>${textarea("reason", "Motivo de esta versión", detected ? "Versión detectada en " + detected.source : "", true, "required")}<div class="review-box" id="versionReview" hidden></div></form>`,
      async (form) => {
        const values = dataOf(form),
          body = {
            expected_revision: record.revision,
            version: Object.fromEntries(
              ["a", "b", "c"].map((key) => [
                key,
                integer(values[key], key.toUpperCase(), 0, 255),
              ]),
            ),
            reason: values.reason,
          };
        if (!preview) {
          preview = await api(`/api/v1/${table}/${id}/version/preview`, {
            method: "POST",
            body,
          });
          $("versionReview").hidden = false;
          $("versionReview").innerHTML =
            `<h3>Confirmar nueva versión</h3><p>${esc(fmtVersion(record.version))} → <strong>${fmtVersion(body.version)}</strong></p><p>${esc(body.reason)}</p>`;
          $("modalSubmit").textContent = "Confirmar cambio de versión";
          return;
        }
        await api(`/api/v1/${table}/${id}/version`, {
          method: "POST",
          body,
          headers: {
            "Idempotency-Key": operationKey,
            "X-Confirmation-Token": preview.confirmation_token,
          },
        });
        await saved("Versión guardada con confirmación e historial.");
      },
      "Revisar cambio de versión",
    );
    $("recordForm").addEventListener("input", () => {
      preview = null;
      $("versionReview").hidden = true;
      $("modalSubmit").textContent = "Revisar cambio de versión";
    });
  }
  function documentForm(ownerType, id) {
    openModal(
      "Añadir documentación",
      `<form id="recordForm" class="form-grid">${field("label", "Título del documento", "", "text", "required", true)}${selectField(
        "mode",
        "Cómo guardarlo",
        [
          ["upload", "Subir archivo desde este dispositivo"],
          ["link", "Enlazar URL o archivo del servidor"],
          ["copy", "Copiar archivo del servidor a .docs"],
        ],
      )}<div></div><label class="field full" id="uploadField"><span>Archivo</span><input type="file" name="file" id="f-file" required></label><div class="field full" id="documentSource" hidden>${field("source", "URL o ruta del archivo en el servidor", "", "text", "", true)}</div><p class="notice field full">Las copias de proyectos se guardan en .docs. Los archivos subidos desde móvil o portátil quedan almacenados en el servidor.</p></form>`,
      async (form) => {
        const values = dataOf(form);
        if (values.mode === "upload") {
          const file = form.elements.file.files[0];
          if (!file) throw new Error("Selecciona un archivo.");
          if (file.size > 50 * 1024 * 1024)
            throw new Error("El archivo supera 50 MiB.");
          const params = new URLSearchParams({
            owner_type: ownerType,
            owner_id: id,
            label: values.label,
            filename: file.name,
          });
          await api("/api/v1/documents/upload?" + params, {
            method: "POST",
            body: file,
            headers: { "Content-Type": "application/octet-stream" },
            timeout: 60000,
          });
        } else
          await api("/api/v1/documents", {
            method: "POST",
            body: {
              owner_type: ownerType,
              owner_id: id,
              label: values.label,
              mode: values.mode,
              source: values.source,
            },
          });
        await saved("Documento guardado.");
      },
    );
    $("f-mode").addEventListener("change", () => {
      const upload = $("f-mode").value === "upload";
      $("uploadField").hidden = !upload;
      $("documentSource").hidden = upload;
      $("f-file").required = upload;
      $("f-source").required = !upload;
    });
  }

  const linking = window.createLinkingPanel({
    api,
    esc,
    feedback: optionFeedback,
  });
  const optionTabs = [
    ["general", "General"],
    ["conexion", "Conexión"],
    ["vinculacion", "Vinculación"],
    ["datos", "Datos y copias"],
    ["tecnico", "Técnico"],
  ];
  function showOptions(tab = "general") {
    if (!accountManager.can("settings.read")) { toast("Tu cuenta no tiene acceso a Settings.", true); return; }
    state.option = optionTabs.some(([key]) => key === tab) ? tab : "general";
    renderOptions();
    if (!$("optionsDialog").open) $("optionsDialog").showModal();
  }
  function optionFeedback(message, error = false) {
    const node = $("optionsDialog").open
      ? $("optionFeedback")
      : state.page === "almacen"
        ? $("warehouseFeedback")
        : null;
    if (node) {
      node.textContent = message;
      node.className = "option-feedback" + (error ? " error" : "");
    } else toast(message, error);
  }
  function renderOptions() {
    const pane = state.option;
    linking.cancel();
    $("optionTabs").innerHTML = optionTabs
      .map(
        ([key, title]) =>
          `<button class="option-tab ${pane === key ? "active" : ""}" id="tab-${key}" role="tab" aria-selected="${pane === key}" aria-controls="optionsBody" data-action="option-tab" data-id="${key}">${title}</button>`,
      )
      .join("");
    $("optionsBody").setAttribute("aria-labelledby", "tab-" + pane);
    let html = "";
    if (pane === "general")
      html = `<div class="option-panel"><section class="option-section"><h3>Directorio de proyectos</h3><label class="field"><span>project_path · carpeta en el equipo servidor</span><input id="settingsProjectPath" type="text" value=""></label><div class="actions">${button("Guardar directorio", "save-project-path")}</div><p class="notice">Se propone una carpeta con el nombre del proyecto. Cambiar este directorio no mueve ni renombra proyectos registrados. La carpeta debe existir y permitir escritura.</p></section><section class="option-section"><h3>Vista y preferencias</h3><div class="form-grid"><label class="field" for="settingsLayout"><span>Distribución de la interfaz</span><select id="settingsLayout">${options(
        [
          ["auto", "Automática según pantalla"],
          ["compact", "Compacta"],
          ["wide", "Amplia"],
        ],
        state.preferences.layout || "auto",
      )}</select></label><div class="help-box">La vista automática se adapta al ordenador, al portátil y al móvil, también al girar la pantalla.</div></div></section><div class="option-grid"><section class="option-section"><h3>Diseño editable</h3><p class="notice">Colores: bg, panel, panel2, line, text, muted, accent. Radio: radius (0–32).</p><textarea id="themeJson" class="json-editor" aria-label="Configuración JSON del diseño">${esc(JSON.stringify(state.theme, null, 2))}</textarea><div class="actions" style="margin-top:12px">${button("Guardar diseño", "save-theme")}${button("Restablecer", "reset-theme")}</div></section><section class="option-section"><h3>Idioma y textos</h3><p class="notice">Español principal. Sobrescribe claves en strings: home.title, projects.title, modules.title, movements.title, actions.new_project.</p><textarea id="localeJson" class="json-editor" aria-label="Configuración JSON del idioma">${esc(JSON.stringify(state.locale, null, 2))}</textarea><div class="actions" style="margin-top:12px">${button("Guardar textos", "save-locale")}</div></section></div></div>`;
    if (pane === "conexion")
      html = `<div class="option-panel"><section class="option-section"><h3>Este dispositivo</h3><dl class="details-grid"><div class="detail-item"><dt>Área disponible</dt><dd id="diagViewport">—</dd></div><div class="detail-item"><dt>Interacción</dt><dd id="diagInput">—</dd></div><div class="detail-item"><dt>Orientación</dt><dd id="diagOrientation">—</dd></div><div class="detail-item"><dt>Vista efectiva</dt><dd id="diagLayout">—</dd></div><div class="detail-item"><dt>Tipo de acceso</dt><dd id="diagAccess">—</dd></div><div class="detail-item"><dt>Identificador de navegador</dt><dd>${esc(clientId)}</dd></div></dl><div class="actions" style="margin-top:18px">${button("Comprobar conexión", "check-connection", "", "primary")}</div><p class="notice">El identificador distingue navegadores y no sustituye a las credenciales de acceso remoto.</p></section><section class="option-section"><h3>Cliente ⇄ API ⇄ Este PC</h3><div class="details-grid"><div class="detail-item"><dt>Última respuesta</dt><dd id="diagTime">—</dd></div><div class="detail-item"><dt>Tiempo de respuesta</dt><dd id="diagLatency">—</dd></div></div><p class="notice">Desde otro dispositivo de la red usa la IP local del servidor. El acceso remoto exige las credenciales configuradas al arrancar ProjectBench.</p></section></div>`;
    if (pane === "vinculacion")
      html =
        '<div id="linkingPanel"><p class="notice">Preparando la vinculación…</p></div>';
    if (pane === "datos")
      html = `<section class="option-section"><h3>Copias e integridad</h3><p class="notice">La copia incluye la base SQLite y los documentos copiados. Los enlaces a archivos externos se enumeran aparte.</p><div class="actions">${button("Crear y descargar copia", "backup", "", "primary")}${button("Comprobar integridad", "integrity")}</div><pre id="integrityResult" hidden></pre></section>`;
    if (pane === "tecnico")
      html = `<div class="option-panel"><section class="option-section"><h3>Aplicación y almacenamiento</h3><dl class="details-grid"><div class="detail-item"><dt>Versión de aplicación</dt><dd>${esc(state.health.application_version || "—")}</dd></div><div class="detail-item"><dt>Versión del esquema SQLite</dt><dd>${esc(state.health.schema_version || "—")}</dd></div><div class="detail-item"><dt>Servidor y API</dt><dd>Python · FastAPI</dd></div><div class="detail-item"><dt>Datos</dt><dd>SQLite · una base, tablas separadas</dd></div></dl><p class="notice">Partes de la aplicación: servidor y API, interfaz web adaptable y futura ventana de escritorio pywebview.</p><div class="actions"><a class="button" href="/docs" target="_blank" rel="noopener">API interactiva ↗</a><a class="button" href="/openapi.json" target="_blank" rel="noopener">Contrato OpenAPI ↗</a></div></section><section class="option-section"><h3>Intercambio de capacidades</h3><div class="option-grid"><div><h4>Petición del navegador</h4><pre id="diagRequest"></pre></div><div><h4>Respuesta del servidor</h4><pre id="diagResponse"></pre></div></div></section><section class="option-section"><h3>Actividad de esta conexión</h3><div id="clientActivity"></div></section></div>`;
    $("optionsBody").innerHTML =
      html +
      '<div class="option-feedback" id="optionFeedback" role="status"></div>';
    if (!accountManager.can("settings.manage")) {
      $("optionsBody").querySelectorAll('#settingsLayout,#settingsProjectPath,#themeJson,#localeJson').forEach(element => {element.disabled=true;});
    }
    updateDiagnostics();
    if (pane === "general") api("/api/v1/settings/project_path").then((result) => {
      if ($("settingsProjectPath")) $("settingsProjectPath").value = result.value.path;
    }).catch((error) => optionFeedback(error.message, true));
    if (pane === "vinculacion") linking.render($("linkingPanel"));
    if (pane === "general")
      $("settingsLayout").onchange = async () => {
        try {
          state.preferences = {
            ...state.preferences,
            layout: $("settingsLayout").value,
          };
          await api("/api/v1/settings/preferences", {
            method: "PUT",
            body: state.preferences,
          });
          applyPreferences();
          await hello("Preferencia de vista actualizada");
          optionFeedback("Vista guardada.");
        } catch (error) {
          optionFeedback(error.message, true);
        }
      };
  }

  function updateDiagnostics() {
    const caps = state.caps || capabilities(),
      response = state.hello;
    const values = {
      diagViewport: `${caps.viewport.width} × ${caps.viewport.height} px`,
      diagInput: caps.input.coarse
        ? "Táctil"
        : caps.input.touch
          ? "Ratón y pantalla táctil"
          : "Ratón / teclado",
      diagOrientation:
        caps.orientation === "portrait" ? "Vertical" : "Horizontal",
      diagLayout: response
        ? { compact: "Compacta", medium: "Intermedia", wide: "Amplia" }[
            response.layout
          ]
        : "Automática",
      diagAccess: response
        ? response.access === "local"
          ? "Desde este PC"
          : "Red local · autenticado"
        : "Sin conexión",
      diagTime: response ? date(response.server_time) : "Sin respuesta",
      diagLatency: state.latency === null ? "—" : state.latency + " ms",
      diagRequest: JSON.stringify(caps, null, 2),
      diagResponse: response
        ? JSON.stringify(response, null, 2)
        : "Sin respuesta todavía.",
    };
    for (const [key, value] of Object.entries(values))
      if ($(key)) $(key).textContent = value;
    if ($("clientActivity"))
      $("clientActivity").innerHTML = state.clientEvents
        .map(
          (e) =>
            `<div class="simple-row"><div class="row-main"><strong>${esc(e.message)}</strong><small>${esc(date(e.time))}</small></div></div>`,
        )
        .join("");
  }
  async function optionAction(fn) {
    try {
      await fn();
    } catch (error) {
      optionFeedback(error.message, true);
    }
  }
  function conditionForm(id) {
    const current = lookup(state.conditions, id) || {};
    openModal(
      id ? "Editar estado del material" : "Nuevo estado",
      `<form id="recordForm" class="form-grid">${field("name", "Nombre", current.name || "", "text", "required", true)}<label class="check-field field full"><input type="checkbox" name="usable" ${current.usable !== false ? "checked" : ""}>El material en este estado es utilizable</label><p class="notice field full">Esta clasificación se aplica a todas las existencias en este estado. Para cambiar el estado de algunas unidades, registra un movimiento.</p></form>`,
      async (form) => {
        await api("/api/v1/conditions" + (id ? "/" + id : ""), {
          method: id ? "PUT" : "POST",
          body: {
            name: dataOf(form).name,
            usable: form.elements.usable.checked,
          },
        });
        await saved("Estado guardado.");
        if ($("optionsDialog").open) renderOptions();
      },
    );
  }
  function locationForm(id) {
    const current = lookup(state.locations, id);
    if (!current) return;
    openModal(
      "Editar ubicación",
      `<form id="recordForm" class="form-grid">${field("name", "Nombre", current.name, "text", "required", true)}${selectField("parent_id", "Ubicación superior", [["", "Sin ubicación superior"], ...state.locations.filter((l) => l.id !== id).map((l) => [l.id, locationName(l.id)])], current.parent_id || "")}<p class="notice field full">Editar la ubicación no traslada las existencias ni cambia el proyecto propietario. Para mover material usa un movimiento de stock.</p></form>`,
      async (form) => {
        const value = dataOf(form);
        value.parent_id = value.parent_id || null;
        await api("/api/v1/locations/" + id, { method: "PUT", body: value });
        await saved("Ubicación actualizada.");
        if ($("optionsDialog").open) renderOptions();
      },
    );
  }
  async function importPreview() {
    const file = $("importFile")?.files[0];
    if (!file) throw new Error("Selecciona un archivo CSV o JSON.");
    if (file.size > 10 * 1024 * 1024)
      throw new Error("El archivo supera 10 MiB.");
    const content = await file.text();
    let payload, plan;
    if (file.name.toLowerCase().endsWith(".csv")) {
      plan = await api("/api/v1/imports/variants-csv/preview", {
        method: "POST",
        body: content,
        headers: { "Content-Type": "text/csv" },
      });
      payload = plan.payload;
    } else {
      payload = parseObject(content, "Catálogo");
      plan = await api("/api/v1/imports/catalog/preview", {
        method: "POST",
        body: payload,
      });
    }
    const operationKey = uuid();
    openModal(
      "Confirmar importación",
      `<form id="recordForm"><div class="review-box"><h3>Archivo validado</h3><p>${plan.projects} proyectos y ${plan.variants} módulos.</p><p>Archivo: ${esc(file.name)}. La aplicación comprobará de nuevo los conflictos al confirmar.</p></div></form>`,
      async () => {
        await api("/api/v1/imports/catalog", {
          method: "POST",
          body: payload,
          headers: {
            "Idempotency-Key": operationKey,
            "X-Confirmation-Token": plan.confirmation_token,
          },
        });
        await saved("Catálogo importado.");
        if ($("optionsDialog").open) renderOptions();
      },
      "Confirmar importación",
    );
  }
  async function versionHistory(id, table = "projects") {
    const [rows, record] = await Promise.all([
      api(`/api/v1/${table}/${id}/versions`),
      api(`/api/v1/${table}/${id}`),
    ]);
    openModal(
      "Historial · " + record.name,
      rows.length
        ? rows
            .map(
              (row) =>
                `<div class="simple-row"><div class="row-main"><strong>${esc(fmtVersion(row.version))}</strong><small>${esc(date(row.created_at))}</small></div></div>`,
            )
            .join("")
        : '<p class="notice">Este ámbito todavía no tiene versiones asignadas.</p>',
    );
  }

  function actionPermission(action) {
    if (["project-new","project-edit","project-files-sync","project-metadata","project-adopt-version","project-version","project-version-edit","part-version","part-edit","need-edit","need-remove","document-project","document-variant","project-publication"].includes(action)) return "project.update";
    if (["project-tool","project-configure","project-run-stop","project-git-init","project-explorer"].includes(action)) return "tool.execute";
    if (["movement-new","stock-add","module-stock","move-module","movement-project"].includes(action)) return "inventory.move";
    if (["module-new","module-edit","condition-new","condition-edit","location-edit"].includes(action)) return "inventory.update";
    if (["save-project-path","save-theme","reset-theme","save-locale"].includes(action)) return "settings.manage";
    if (["backup","integrity"].includes(action)) return action === "backup" ? "backup.manage" : "system.read";
    if (action === "import-preview") return "exchange.manage";
    return null;
  }
  const accountManager = window.createAccountManager({api,esc,view:()=>$("view"),toast});
  const actions = {
    "account-options": () => { location.hash = "#cuenta"; },
    options: () => showOptions(),
    "close-options": () => {
      linking.cancel();
      $("optionsDialog").close();
    },
    "close-record": closeModal,
    retry: () => loadData(),
    "option-tab": (id) => showOptions(id),
    "project-new": () => projectForm(),
    "project-edit": projectForm,
    "project-back": () => {
      location.hash =
        state.projectReturnTo && !state.projectReturnTo.startsWith("#proyecto/")
          ? state.projectReturnTo
          : "#proyectos";
    },
    "project-detail": (id) => projectDetail(id, "resumen"),
    "project-folder": (id) => projectDetail(id, "carpeta"),
    "project-git": (id) => projectDetail(id, "git"),
    "project-activity": (id) => projectDetail(id, "actividad"),
    "project-version-history": versionHistory,
    "project-tab": (value) => {
      const [id, tab] = value.split("|");
      return projectDetail(id, tab);
    },
    "project-browse": (value) => {
      const [id, path] = value.split("|");
      return workspace.browse(value);
    },
    "project-file": (value) => {
      const [id, path] = value.split("|");
      return workspace.previewFile(id, decodeURIComponent(path));
    },
    "project-explorer": async (id) => {
      await api(`/api/v1/projects/${id}/open-folder`, { method: "POST" });
      toast("Carpeta abierta en el Explorador del PC.");
    },
    "project-tool": (value) => {
      const [id, action] = value.split("|");
      return workspace.runForm(id, action);
    },
    "save-project-path": async () => {
      try {
        const result = await api("/api/v1/settings/project_path", {
          method: "PUT", body: { path: $("settingsProjectPath").value },
        });
        $("settingsProjectPath").value = result.value.path;
        optionFeedback("Directorio guardado. Los proyectos existentes conservan sus rutas.");
      } catch (error) { optionFeedback(error.message, true); }
    },
    "project-configure": (id) => workspace.configure(id),
    "project-publication": (id) => workspace.publicationEdit(id),
    "project-files-sync": (id) => workspace.syncFiles(id),
    "project-metadata": (value) => workspace.metadataOperation(value),
    "project-adopt-version": (value) => workspace.adoptVersion(value),
    "project-git-init": (id) => workspace.initializeRepository(id),
    "project-graph-expand": () => workspace.expandGraph(),
    "project-graph-zoom": (value) => workspace.zoomGraph(value),
    "project-detect": async () => {
      const root = $("f-root_path")?.value;
      if (!root)
        throw new Error("Introduce primero la carpeta raíz del proyecto.");
      const detected = await api("/api/v1/projects/discover", {
        method: "POST",
        body: { root_path: root },
      });
      if (!detected.found) {
        toast(detected.message);
        return;
      }
      $("f-name").value = detected.name;
      const detectedClassification = classificationOf(detected);
      for (const name of ["domains", "deliverables"])
        for (const input of document.querySelectorAll(`input[name="${name}"]`))
          input.checked = detectedClassification[name].includes(input.value);
      $("f-languages").value = detectedClassification.languages.join(", ");
      $("f-description").value = detected.description;
      const hint = $("detectedProjectVersion");
      if (hint) {
        hint.hidden = false;
        hint.textContent =
          "Versión detectada: " +
          fmtVersion(detected.version) +
          ". Se propone por separado; la versión registrada no cambia.";
      }
      $("recordForm").dataset.detectedProject = "true";
      toast(
        `Datos detectados en ${detected.source}. Las partes y versiones se revisan dentro del proyecto.`,
      );
    },
    "project-run-view": (value) => {
      const [id, run] = value.split("|");
      return workspace.viewRun(value);
    },
    "project-run-stop": async (value) => {
      const [id, run] = value.split("|");
      await api(`/api/v1/projects/${id}/runs/${run}/stop`, { method: "POST" });
      toast("Parada solicitada.");
      await workspace.updateRun();
    },
    "project-version": (id) => projectDetail(id, "versiones"),
    "project-version-edit": (id) => versionForm("projects", id),
    "part-version-history": (id) => versionHistory(id, "parts"),
    "project-parts": async (id) => {
      await projectDetail(id, "resumen");
      $("partForm")?.scrollIntoView({ block: "start" });
    },
    "part-version": (id) => versionForm("parts", id),
    "part-edit": partForm,
    "need-edit": needForm,
    "module-new": () => moduleForm(),
    "module-edit": moduleForm,
    "module-detail": moduleDetail,
    "movement-new": () => movementForm(),
    "stock-add": (id) => addStockForm(id),
    "module-stock": (id) => moduleDetail(id, true),
    "move-module": (id) => movementForm({ variant_id: id, kind: "transfer" }),
    "movement-project": (id) =>
      movementForm({ destination_location: id, kind: "transfer" }),
    reverse: reverseForm,
    "document-project": (id) => documentForm("project", id),
    "document-variant": (id) => documentForm("variant", id),
    "need-remove": async (id) => {
      const projectId = document.querySelector(
        `[data-need-project="${CSS.escape(id)}"]`,
      )?.textContent;
      openModal(
        "Quitar material necesario",
        `<form id="recordForm"><p class="notice">Se quitará esta necesidad de la lista del proyecto. Las existencias y los movimientos se conservarán.</p></form>`,
        async () => {
          await api("/api/v1/needs/" + id, { method: "DELETE" });
          await refreshProject(projectId);
          toast("Necesidad retirada.");
        },
        "Confirmar retirada",
      );
    },
    "page-prev": () => {
      state.pageNumber = Math.max(0, state.pageNumber - 1);
      render();
    },
    "page-next": (total) => {
      state.pageNumber = Math.min(Number(total) - 1, state.pageNumber + 1);
      render();
    },
    "check-connection": async () => {
      await hello("Comprobación manual de conexión");
      optionFeedback("Comprobación terminada.");
    },
    "save-theme": () =>
      optionAction(async () => {
        const value = parseObject($("themeJson").value, "Diseño");
        for (const key of [
          "bg",
          "panel",
          "panel2",
          "line",
          "text",
          "muted",
          "accent",
        ])
          if (
            value[key] !== undefined &&
            (typeof value[key] !== "string" ||
              !CSS.supports("color", value[key]))
          )
            throw new Error(`Color no válido: ${key}.`);
        if (
          value.radius !== undefined &&
          (!Number.isFinite(value.radius) ||
            value.radius < 0 ||
            value.radius > 32)
        )
          throw new Error("radius debe estar entre 0 y 32.");
        await api("/api/v1/settings/theme", { method: "PUT", body: value });
        state.theme = value;
        applyPreferences();
        optionFeedback("Diseño guardado.");
      }),
    "reset-theme": () =>
      optionAction(async () => {
        await api("/api/v1/settings/theme", { method: "PUT", body: {} });
        state.theme = {};
        applyPreferences();
        $("themeJson").value = "{}";
        optionFeedback("Diseño predeterminado restaurado.");
      }),
    "save-locale": () =>
      optionAction(async () => {
        const value = parseObject($("localeJson").value, "Idioma");
        if (
          value.strings !== undefined &&
          (typeof value.strings !== "object" ||
            value.strings === null ||
            Array.isArray(value.strings) ||
            Object.values(value.strings).some((x) => typeof x !== "string"))
        )
          throw new Error("strings debe contener claves y textos.");
        await api("/api/v1/settings/locale", { method: "PUT", body: value });
        state.locale = value;
        render();
        optionFeedback("Textos guardados.");
      }),
    "condition-new": () => conditionForm(),
    "condition-edit": conditionForm,
    "location-edit": locationForm,
    backup: () =>
      optionAction(async () => {
        optionFeedback("Preparando copia…");
        const result = await api("/api/v1/backups", {
          method: "POST",
          timeout: 60000,
        });
        const a = document.createElement("a");
        a.href = `/api/v1/backups/${encodeURIComponent(result.id)}/file`;
        a.download = result.filename;
        a.click();
        optionFeedback(
          `Copia preparada: ${result.documents} documentos incluidos.`,
        );
      }),
    integrity: () =>
      optionAction(async () => {
        const result = await api("/api/v1/integrity");
        $("integrityResult").hidden = false;
        $("integrityResult").textContent = JSON.stringify(result, null, 2);
        optionFeedback(
          result.ok
            ? "Integridad correcta."
            : "Se encontraron diferencias que requieren revisión.",
          !result.ok,
        );
      }),
    "import-preview": () => optionAction(importPreview),
  };
  document.addEventListener("click", async (event) => {
    const element = event.target.closest("[data-action]");
    if (!element || element.disabled) return;
    event.preventDefault();
    const required = actionPermission(element.dataset.action);
    if (required && !accountManager.can(required)) { toast("Tu cuenta no tiene permiso para esta acción.", true); return; }
    const handler = actions[element.dataset.action];
    if (!handler) return;
    try {
      await handler(element.dataset.id || "");
    } catch (error) {
      if ($("recordDialog").open) modalError(error);
      else toast(error.message, true);
    }
  });
  document.addEventListener("input", (event) => {
    if (event.target.id === "search") {
      const start = event.target.selectionStart;
      state.query = event.target.value;
      state.pageNumber = 0;
      render();
      $("search")?.focus();
      $("search")?.setSelectionRange(start, start);
    }
  });
  document.addEventListener("change", (event) => {
    const input = event.target;
    if (["modules-view", "projects-view"].includes(input.name) && moduleViews.some(([key]) => key === input.value)) {
      const catalog = input.name === "projects-view" ? "projects" : "modules";
      state[catalog === "projects" ? "projectView" : "moduleView"] = input.value;
      try {
        localStorage.setItem(`projectbench.${catalog}.view`, input.value);
      } catch {
        // The selected view still works when browser storage is unavailable.
      }
      render();
      document.querySelector(".module-view-picker summary")?.focus();
      return;
    }
    if (
      input.name === "deliverables" &&
      input.checked &&
      typeDomains[input.value]
    ) {
      const domain = document.querySelector(
        `input[name="domains"][value="${typeDomains[input.value]}"]`,
      );
      if (domain) domain.checked = true;
    }
    if (input.name === "domains" && !input.checked)
      for (const type of document.querySelectorAll(
        'input[name="deliverables"]',
      ))
        if (typeDomains[type.value] === input.value) type.checked = false;
    if (input.name === "kind") {
      const hint = input.closest("form")?.querySelector(".part-domain-label");
      if (hint)
        hint.textContent =
          "Ámbito: " + label(typeDomains[input.value] || input.value);
    }

    if (event.target.id === "filter") {
      state.filter = event.target.value;
      state.pageNumber = 0;
      render();
    }
    if (event.target.id === "showArchived") {
      state.showArchived = event.target.checked;
      state.pageNumber = 0;
      render();
    }
  });
  function navigate() {
    const page = location.hash.slice(1);
    if ($("recordDialog").open && !$("modalSubmit").disabled)
      $("recordDialog").close();
    projectRequest++;
    workspace.cancel();
    if (page === "almacen" || page.startsWith("almacen/")) {
      state.page = "almacen";
      const section = page.split("/")[1] || "existencias";
      state.warehouseTab = [
        "existencias",
        "ubicaciones",
        "estados",
        "intercambio",
      ].includes(section)
        ? section
        : "existencias";
      state.query = "";
      state.filter = "";
      state.pageNumber = 0;
      render();
      return;
    }

    if (page === "acceso" || !accountManager.authenticated()) { accountManager.loginScreen(); return; }
    if (page === "settings") { showOptions(); return; }
    if (page.startsWith("proyecto/")) {
      const [, id, requestedTab] = page.split("/");
      state.page = "proyecto";
      state.projectId = id;
      state.projectTab = projectTabs.includes(requestedTab) || /^seccion-[a-z][a-z0-9_-]{0,47}$/.test(requestedTab || "")
        ? requestedTab
        : "resumen";
      render();
      if (state.ready)
        loadProjectPage(id, state.projectTab).catch((error) =>
          toast(error.message, true),
        );
      return;
    }
    state.page = ["resumen", "proyectos", "modulos", "movimientos", "cuentas", "permisos", "cuenta", "acceso"].includes(
      page,
    )
      ? page
      : "resumen";
    state.query = "";
    state.filter = "";
    state.pageNumber = 0;
    render();
  }
  window.addEventListener("hashchange", navigate);
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => hello("Pantalla actualizada"), 350);
  });
  window.addEventListener("orientationchange", () =>
    hello("Orientación actualizada"),
  );
  window.addEventListener("online", () => {
    hello("Red disponible");
    loadData({ quiet: true }).catch(() => {});
  });
  window.addEventListener("offline", () =>
    connection(false, "El dispositivo está sin conexión."),
  );
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) hello("Pantalla activa");
  });
  $("optionsDialog").addEventListener("close", () => linking.cancel());
  $("recordDialog").addEventListener("close", () => {
    state.modal = null;
  });
  $("recordDialog").addEventListener("cancel", (event) => {
    if ($("modalSubmit").disabled) event.preventDefault();
  });
  setInterval(() => {
    if (!document.hidden && accountManager.authenticated() && accountManager.can("system.read")) hello("");
  }, 15000);
  setInterval(() => {
    if (
      !document.hidden &&
      state.page !== "proyecto" &&
      !["cuenta", "cuentas", "permisos", "acceso"].includes(state.page) &&
      accountManager.authenticated() &&
      !$("recordDialog").open &&
      !$("optionsDialog").open &&
      !document.querySelector('#locationForm[data-dirty="true"]') &&
      !$("importFile")?.files.length &&
      !document.activeElement?.matches("input,select,textarea")
    )
      loadData({ quiet: true }).catch(() => {});
  }, 30000);
  accountManager.start().then(async ready => {
    if (!ready) return;
    navigate();
    await loadData();
    if (accountManager.can("system.read")) hello();
    if (location.hash.startsWith("#proyecto/")) navigate();
  }).catch(error => { $("view").textContent = error.message; });
})();
