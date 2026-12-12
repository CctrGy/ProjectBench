window.createProjectWorkspace = function (ctx) {
  "use strict";
  const {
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
  } = ctx;
  const baseTabs = [
    ["resumen", '<img class="project-folder-icon" src="/assets/folder-icons/project.svg" alt="">Resumen'],
    ["carpeta", "Carpeta"],
    ["repositorios", "Repositorios"],
    ["estabilidad", "Estabilidad · Save Stable"],
    ["estructura", "Estructura"],
    ["contratos", "Contratos"],
    ["git", "Git · repositorio"],
    ["herramientas", "Herramientas"],
    ["materiales", '<img class="project-folder-icon" src="/assets/folder-icons/hardware.svg" alt="">Materiales'],
    ["documentos", '<img class="project-folder-icon" src="/assets/folder-icons/docs.svg" alt="">Documentos'],
    ["versiones", "Versiones"],
    ["metadatos", '<img class="project-folder-icon" src="/assets/folder-icons/project.svg" alt="">Metadatos'],
    ["web", "Web pública"],
    ["actividad", "Actividad"],
  ];
  const tabs = [...baseTabs];
  const structure = window.createProjectStructureView(ctx);
  const statusLabels = {
    queued: "En cola",
    running: "En ejecución",
    succeeded: "Completada",
    failed: "Fallida",
    cancelled: "Detenida",
    timeout: "Tiempo agotado",
    interrupted: "Interrumpida",
  };
  const folderBrowser = window.createProjectFolder({ api, esc, button, date });
  const organizedTools = window.createProjectToolsView({
    esc,
    button,
    date,
    statusLabels,
  });
  let graphController = null;
  let current = null,
    folder = ".",
    selectedRun = null,
    epoch = 0,
    polling = false,
    terminalRun = null,
    revealRun = false,
    lastRepository = null;
  const pair = (id, value) => `${id}|${encodeURIComponent(value)}`;
  const entryButton = (text, action, id, disabled = false, reason = "") =>
    `<button type="button" class="button small" data-action="${action}" data-id="${esc(id)}" ${disabled ? "disabled" : ""} title="${esc(reason)}">${esc(text)}</button>`;
  const notice = (text) => `<p class="notice">${esc(text)}</p>`;
  const endpoint = (id, suffix) => {
    const repository = structure.repositoryId();
    const scoped = /^(git(?:-|$)|tools(?:$|\?)|runs(?:$|\/preview))/.test(suffix);
    return `/api/v1/projects/${encodeURIComponent(id)}/${suffix}${repository && scoped ? (suffix.includes("?") ? "&" : "?") + "repository_id=" + encodeURIComponent(repository) : ""}`;
  };
  const toolButton = (project, action, text) =>
    button(text, "project-tool", `${project.id}|${action}`, "small");

  function fileStatus(project) {
    const sync = project.metadata_sync || {};
    return `<div class="help-box project-files-status"><strong>${sync.status === "synced" ? ".project sincronizado" : "Sincronización de .project pendiente"}</strong><p>${esc(sync.status === "synced" ? "La lista de ensamblaje y el estado del hardware asignado están guardados." : sync.error || "Prepara los metadatos de esta carpeta para conservar su ficha y materiales.")}</p>${sync.synced_at ? `<small>Última sincronización: ${esc(date(sync.synced_at))}</small>` : ""}<div class="actions">${button("Sincronizar archivos", "project-files-sync", project.id, "small")}</div></div>`;
  }
  function assemblyView(project, materials) {
    const info = materials.assembly || {};
    const title =
      {
        unassembled: "Sin hardware asignado",
        partial: "Montaje parcial",
        ready: "Material de ensamblaje cubierto",
        assigned: "Hardware en uso · sin lista definida",
      }[info.state] || "Estado del hardware";
    return `<section class="assembly-overview" aria-label="Estado del prototipo"><div class="project-section-heading"><div><h3>${esc(title)}</h3><p>${info.assigned_units ? "Las unidades asignadas representan el hardware montado o en uso en este proyecto." : "No hay piezas asignadas al prototipo. La lista de ensamblaje se conserva para el próximo montaje."}</p></div>${button("Asignar o devolver hardware", "movement-project", project.location_id, "small")}</div><div class="project-metrics">${[
      [info.required_units || 0, "Necesarias para ensamblar"],
      [info.assigned_units || 0, "Asignadas al proyecto"],
      [info.missing_units || 0, "Faltan para el montaje"],
    ]
      .map(
        ([value, name]) =>
          `<div><strong>${value}</strong><span>${name}</span></div>`,
      )
      .join(
        "",
      )}</div>${info.assigned_units > info.usable_units ? notice(`${info.assigned_units - info.usable_units} unidades asignadas no son utilizables en su estado actual.`) : ""}${project.metadata_sync?.pending ? `<div class="help-box"><strong>Datos guardados; archivos .project pendientes</strong>${notice(project.metadata_sync.error || "Revisa la sincronización de los archivos del proyecto.")}${button("Revisar metadatos", "project-tab", `${project.id}|metadatos`, "small")}</div>` : ""}</section>`;
  }

  function splitBody(body) {
    const template = document.createElement("template");
    template.innerHTML = body;
    let section = "resumen";
    const pieces = { resumen: "", materiales: "", documentos: "" };
    for (const node of template.content.children) {
      if (node.matches(".actions")) continue;
      if (
        node.matches("h3") &&
        ["Material necesario", "Lista de ensamblaje"].includes(node.textContent)
      )
        section = "materiales";
      if (node.matches("h3") && node.textContent === "Documentación")
        section = "documentos";
      pieces[section] += node.outerHTML;
    }
    return pieces;
  }

  async function render(project, materials, documents, body, selected) {
    const serial = ++epoch;
    if (current?.project.id !== project.id) {
      folder = ".";
      selectedRun = null;
    }
    const tab =
      selected ||
      (current?.project.id === project.id ? current.tab : "resumen");
    await structure.load(project, tab);
    if (serial !== epoch) return;
    if (lastRepository !== structure.repositoryId()) {
      selectedRun = null;
      revealRun = false;
      lastRepository = structure.repositoryId();
    }
    tabs.splice(0, tabs.length, ...baseTabs, ...structure.tabs());
    current = { project, materials, documents, tab };
    let content = "",
      tools = null;
    const pieces = splitBody(body);
    if (tab === "resumen") {
      const identity = await api(endpoint(project.id, "identity"));
      if (serial !== epoch) return;
      current.identity = identity;
      const detected =
        identity.versions.detected ||
        (identity.versions.conflict
          ? "Fuentes con versiones diferentes"
          : identity.versions.proposed
            ? fmtVersion(identity.versions.proposed)
            : "Sin versión detectada");
      content = `<div class="project-version-summary"><div><small>Versión detectada en archivos / Git (propuesta)</small><strong>${esc(detected)}</strong></div>${button("Versiones y .project", "project-tab", `${project.id}|metadatos`, "small")}</div><div class="project-metrics">${[
        [project.parts.length, "Partes del proyecto"],
        [materials.needs.length, "Materiales necesarios"],
        [
          materials.in_use.reduce((n, r) => n + r.quantity, 0),
          "Unidades asignadas",
        ],
      ]
        .map(
          ([value, title]) =>
            `<div><strong>${value}</strong><span>${title}</span></div>`,
        )
        .join("")}</div>${pieces.resumen}`;
      content += structure.summary();
    } else if (["repositorios", "estabilidad", "estructura", "contratos"].includes(tab) || tab.startsWith("seccion-"))
      content = await structure.render(tab);
    else if (tab === "materiales")
      content = assemblyView(project, materials) + pieces.materiales + structure.materials(materials);
    else if (tab === "documentos")
      content = `<div class="actions">${button("Añadir documento", "document-project", project.id, "primary")}</div>${pieces.documentos}`;
    else if (tab === "carpeta") content = await folderView(project);
    else if (tab === "git") content = await gitView(project);
    else if (tab === "versiones") content = await versionsView(project, serial);
    else if (tab === "web") content = await publicationView(project);
    else if (tab === "metadatos") content = await metadataView(project, serial);
    else if (tab === "herramientas") {
      tools = await api(endpoint(project.id, "tools"));
      content = toolsView(project, tools);
    } else content = await activityView(project);
    if (serial !== epoch) return;
    if (["git", "herramientas"].includes(tab)) content = structure.toolbar() + content;
    current.tools = tools;
    const shortcut = `[InternetShortcut]\r\nURL=${location.origin}/#proyecto/${project.id}\r\n`;
    const shortcutUrl =
      "data:application/internet-shortcut;charset=utf-8," +
      encodeURIComponent(shortcut);
    const classification = classificationOf(project);
    const view = $("view");
    const changedTab = view.dataset.projectTab !== tab;
    const scrollPosition = window.scrollY;
    view.innerHTML = `<article class="project-page" aria-labelledby="projectTitle"><header class="project-page-heading"><div><div class="eyebrow">PROYECTO</div><h1 id="projectTitle" tabindex="-1">${esc(project.name)}</h1></div><div class="actions">${button("← Volver", "project-back", "", "small")}<a class="button small" href="#proyectos">Todos los proyectos</a></div></header><div class="project-hero"><dl class="project-facts"><div><dt>Estado</dt><dd><span class="tag ${project.status === "active" ? "green" : ""}">${esc(label(project.status))}</span></dd></div><div><dt>Ámbitos</dt><dd class="project-content-types">${classification.domains.map((type) => `<span class="tag">${esc(label(type))}</span>`).join("")}<small>Partes registradas: ${project.parts.length}</small></dd></div><div><dt>Versión general</dt><dd>${esc(structure.compositionLabel() || fmtVersion(project.version))}</dd>${!project.version && !structure.compositionLabel() ? "<small>Aún no se ha registrado una versión.</small>" : ""}</div></dl><details class="project-extra" ${matchMedia("(max-width: 760px)").matches ? "" : "open"}><summary>Detalles técnicos y carpeta</summary><dl class="project-technical-facts"><div><dt>Tipos de parte</dt><dd>${classification.deliverables.length ? classification.deliverables.map((type) => `<span class="tag">${esc(label(type))}</span>`).join(" ") : "Por definir en las partes"}</dd></div><div><dt>Lenguajes</dt><dd>${esc(classification.languages.join(", ") || "Sin indicar")}</dd></div></dl><p class="project-root">${esc(project.root_path)}</p></details><div class="actions">${button("Editar ficha", "project-edit", project.id, "small")}${button("Versiones del proyecto", "project-version", project.id, "small")}${button("Historial general", "project-version-history", project.id, "small")}${button("Mover material", "movement-project", project.location_id, "small")}<a class="button small" href="${esc(shortcutUrl)}" download="${esc(project.name.replace(/[^\p{L}\p{N} _-]/gu, "")) || "Proyecto"}.url">Acceso directo ↗</a></div></div><div class="project-tabs" role="tablist" aria-label="Secciones del proyecto">${tabs.map(([key, title]) => `<button role="tab" type="button" class="project-tab ${key === tab ? "active" : ""}" aria-selected="${key === tab}" data-action="project-tab" data-id="${project.id}|${key}">${title}</button>`).join("")}</div><section class="project-panel" role="tabpanel" aria-label="${esc(structure.tabLabel(tab) || (tabs.find((t) => t[0] === tab)?.[1] || "Resumen").replace(/<[^>]*>/g, ""))}">${content}</section></article>`;
    // Inline project fields coexist with modal editors, so they need their own IDs.
    for (const form of view.querySelectorAll(".project-panel form")) {
      const ids = new Map();
      for (const field of form.querySelectorAll("[id]")) {
        const previous = field.id;
        field.id = "project-field-" + previous;
        ids.set(previous, field.id);
      }
      for (const label of form.querySelectorAll("label[for]"))
        if (ids.has(label.htmlFor)) label.htmlFor = ids.get(label.htmlFor);
    }
    view.dataset.projectId = project.id;
    view.dataset.projectTab = tab;
    if (changedTab) {
      window.scrollTo(0, 0);
      view.querySelector(".project-tab.active")?.focus({ preventScroll: true });
    } else window.scrollTo(0, scrollPosition);
    if (tab === "carpeta") folderBrowser.bind();
    if (tab === "herramientas") organizedTools.bind(project, tools);
    if (tab === "git" && $("projectGitGraph")) loadGraph(project.id, serial);
    if (tab === "herramientas") {
      if (!selectedRun && tools.runs.length) selectedRun = tools.runs[0].id;
      await updateRun(true);
      if (revealRun && $("projectRunDetail"))
        $("projectRunDetail").scrollIntoView({ block: "start" });
      revealRun = false;
    }
  }

  async function folderView(project) {
    try {
      return await folderBrowser.render(project, folder);
    } catch (error) {
      folder = ".";
      toast(error.message, true);
      return folderBrowser.render(project, folder);
    }
  }

  async function previewFile(id, path) {
    const data = await api(
      endpoint(id, "file-preview?path=" + encodeURIComponent(path)),
    );
    const target = $("projectFilePreview");
    if (!target || current?.project.id !== id) return;
    target.innerHTML = `<div class="project-section-heading"><h3>${esc(path)}</h3><a class="button small" href="${endpoint(id, "file?path=" + encodeURIComponent(path))}">Descargar archivo</a></div>${data.text !== null ? `<pre class="project-file-code">${esc(data.text)}</pre>` : notice(data.message)}`;
    target.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  async function gitView(project) {
    const data = await api(endpoint(project.id, "git"));
    if (!data.repository)
      return `<div class="empty"><div class="empty-symbol">⑂</div><h3>Git del proyecto</h3>${notice(data.message)}${data.available ? button("Inicializar Git y preparar .project", "project-git-init", project.id, "primary") : ""}</div>`;
    const days = new Map();
    for (const commit of data.commits) {
      const day = commit.date.slice(0, 10);
      days.set(day, (days.get(day) || 0) + 1);
    }
    const peak = Math.max(1, ...days.values());
    return `<div class="project-section-heading"><div><h3>Git · ${esc(data.branch)}</h3><p>${esc(data.root)}</p></div>${button("Actualizar", "project-git", project.id, "small")}</div><div class="project-metrics"><div><strong>${data.commits.length}</strong><span>Commits recientes · máximo 60</span></div><div><strong>${data.changes_total}</strong><span>Archivos con cambios</span></div><div><strong>${data.changes_total ? "Pendiente" : "Limpio"}</strong><span>Directorio de trabajo</span></div></div><div class="actions">${toolButton(project, "git-stage", "Preparar cambios")}${toolButton(project, "git-commit", "Commit")}${toolButton(project, "git-switch", "Cambiar rama")}${toolButton(project, "git-branch-create", "Nueva rama")}${toolButton(project, "git-tag", "Crear etiqueta")}${toolButton(project, "git-fetch", "Fetch")}${toolButton(project, "git-pull", "Pull · avance rápido")}${toolButton(project, "git-push", "Push")}${toolButton(project, "gource", "Gource")}${toolButton(project, "github-actions", "GitHub Actions")}</div><p class="notice">Ramas: ${esc((data.branches || []).join(" · ") || "Sin ramas")}</p><details class="form-details"><summary>Etiquetas locales (${(data.tags || []).length})</summary><p>${esc((data.tags || []).join(" · ") || "Sin etiquetas")}</p></details><div class="actions">${button("Guardar base .project de ProjectBench", "project-metadata", `${project.id}|write`, "small")}</div><h3 class="section-title">Diagrama de progreso · mapa del repositorio</h3><div id="projectGitGraph">${notice("Preparando git-big-picture…")}</div><h3 class="section-title">Actividad de los commits cargados</h3><div class="commit-spark" aria-label="Commits por día">${
      Array.from(days)
        .reverse()
        .map(
          ([day, count]) =>
            `<div title="${esc(day)} · ${count} commits"><span style="height:${Math.max(8, Math.round((count / peak) * 65))}px"></span><small>${esc(day.slice(5))}</small></div>`,
        )
        .join("") || notice("Todavía no hay commits.")
    }</div><div class="project-two-columns"><section><h3 class="section-title">Evolución del repositorio</h3><ol class="commit-timeline">${data.commits.map((commit) => `<li><div class="timeline-dot"></div><div><strong>${esc(commit.subject)}</strong><small>${esc(commit.author)} · ${esc(date(commit.date))}</small><code>${esc(commit.short)}</code></div></li>`).join("") || notice("No hay commits en esta carpeta.")}</ol></section><section><h3 class="section-title">Cambios locales</h3>${data.changes.map((change) => `<div class="git-change"><code>${esc(change.status)}</code><span>${esc(change.path)}</span></div>`).join("") || notice("No hay cambios pendientes.")}<h3 class="section-title">Diferencias sin preparar</h3><pre>${esc(data.diff || "Sin diferencias.")}</pre><h3 class="section-title">Diferencias preparadas</h3><pre>${esc(data.staged_diff || "Sin diferencias preparadas.")}</pre></section></div>`;
  }

  async function loadGraph(id, serial) {
    try {
      const graph = await api(endpoint(id, "git-graph"), { timeout: 90000 });
      const target = $("projectGitGraph");
      if (!target || epoch !== serial || current?.project.id !== id) return;
      target.innerHTML = graph.available
        ? `<div class="git-graph-toolbar"><div class="actions">${button("−", "project-graph-zoom", "out", "small")}${button("Encajar", "project-graph-zoom", "fit", "small")}${button("Tamaño real", "project-graph-zoom", "actual", "small")}${button("+", "project-graph-zoom", "in", "small")}${button("Ampliar visor", "project-graph-expand", "", "small")}<span id="graphZoomLabel" aria-live="polite">100%</span></div><div class="actions"><a class="button small" href="${esc(graph.svg_url)}&download=true">Descargar SVG</a><a class="button small" href="${esc(graph.png_url)}&download=true">Descargar PNG</a></div></div><div class="git-graph-canvas" tabindex="0" role="region" aria-label="Diagrama Git. Arrastra para desplazar, usa la rueda para acercar o alejar y las flechas para navegar."><div class="git-graph-world"><img draggable="false" class="git-graph-image" src="${esc(graph.svg_url)}" alt="Mapa de ramas, etiquetas y uniones generado por git-big-picture"></div></div><p class="notice">Arrastra para recorrer · rueda o pellizco para ampliar solo el diagrama · doble clic para encajar · flechas para desplazar. Ramas, etiquetas, raíces y uniones · <a class="subtle-link" target="_blank" rel="noopener" href="https://github.com/git-big-picture/git-big-picture">git-big-picture</a> · Estética ProjectBench</p>`
        : notice(graph.message);
      if (graph.available) bindGraph();
    } catch (error) {
      if ($("projectGitGraph") && epoch === serial)
        $("projectGitGraph").textContent = error.message;
    }
  }

  function zoomGraph(value) {
    graphController?.zoom(value);
  }
  function bindGraph() {
    graphController?.dispose();
    const canvas = document.querySelector(".git-graph-canvas");
    if (canvas)
      graphController = window.createGitGraphViewport(canvas, (value) => {
        if ($("graphZoomLabel"))
          $("graphZoomLabel").textContent = value + "% de ajuste";
      });
  }
  function expandGraph() {
    const target = $("projectGitGraph");
    if (!target) return;
    const expanded = target.classList.toggle("git-graph-expanded");
    const toggle = target.querySelector('[data-action="project-graph-expand"]');
    if (toggle)
      toggle.textContent = expanded ? "Cerrar visor ampliado" : "Ampliar visor";
  }

  async function versionsView(project, serial) {
    const identity = await api(endpoint(project.id, "identity"));
    if (serial !== epoch) return "";
    current.identity = identity;
    const candidates = identity.versions.candidates;
    const row = (record, depth, general = false) => {
      const sources = candidates
        .map((candidate, index) => ({ candidate, index }))
        .filter(
          ({ candidate }) =>
            candidate.target_id === record.id && candidate.valid,
        );
      const unique = new Map();
      for (const value of sources) {
        const key = JSON.stringify(value.candidate.raw);
        if (!unique.has(key)) unique.set(key, value);
      }
      return `<article class="version-record ${general ? "version-general" : ""}" style="--version-depth:${Math.min(depth, 6)}" aria-label="Versión de ${esc(record.name)}"><div class="version-record-heading"><div><span class="tag">${general ? "Proyecto general" : esc(label(record.kind))}</span><h4>${esc(record.name)}</h4><small>Carpeta: ${esc(general ? "." : record.relative_path)}</small></div><div class="version-value"><small>Versión registrada</small><strong>${esc(fmtVersion(record.version))}</strong></div><div class="actions">${button(general ? "Editar versión general" : "Editar versión", general ? "project-version-edit" : "part-version", record.id, "small primary")}${button(general ? "Historial general" : "Historial de la parte", general ? "project-version-history" : "part-version-history", record.id, "small")}</div></div>${unique.size ? `<details class="version-detections"><summary>Fuentes detectadas para este ámbito (${unique.size})</summary>${[...unique.values()].map(({ candidate, index }) => `<div class="version-proposal"><div><strong>${esc(typeof candidate.raw === "string" ? candidate.raw : fmtVersion(candidate.version))}</strong><small>${esc(candidate.source)} · ${esc(candidate.origin)}</small></div>${candidateButton(project, candidate, index)}</div>`).join("")}</details>` : '<p class="notice">Sin versión detectada para este ámbito.</p>'}</article>`;
    };
    const seen = new Set();
    const children = (parent, depth) =>
      project.parts
        .filter(
          (part) => (part.parent_id || null) === parent && !seen.has(part.id),
        )
        .map((part) => {
          seen.add(part.id);
          return row(part, depth) + children(part.id, depth + 1);
        })
        .join("");
    let parts = children(null, 1);
    for (const part of project.parts)
      if (!seen.has(part.id)) {
        seen.add(part.id);
        parts += row(part, 1) + children(part.id, 2);
      }
    return `<div class="project-section-heading"><div><h3>Versiones del proyecto y sus partes</h3><p>Elige el ámbito que quieres versionar según la estructura del proyecto.</p></div><div class="actions">${button("Organizar partes", "project-parts", project.id, "small")}${button("Configurar fuentes .project", "project-tab", project.id + "|metadatos", "small")}</div></div><div class="help-box">La versión general identifica el conjunto. Cada programa, app, firmware o PCB mantiene una versión independiente de tres enteros A.B.C entre 0 y 255. Cada cambio requiere motivo, revisión y confirmación.</div><div class="version-tree">${row(project, 0, true)}${parts}</div>${!project.parts.length ? '<p class="notice">Este proyecto todavía no tiene partes. Añádelas en Resumen para gestionar versiones independientes.</p>' : ""}<p class="notice">Las carpetas y la relación entre partes organizan esta vista. La detección muestra propuestas del ámbito correspondiente; cada versión se registra de forma explícita.</p>`;
  }

  async function metadataView(project, serial) {
    const identity = await api(endpoint(project.id, "identity"));
    if (serial !== epoch) return;
    current.identity = identity;
    const data = identity.versions;
    return `<div class="project-section-heading"><div><h3>Identidad y versiones</h3><p>Fuentes del repositorio y metadatos portables del proyecto.</p></div>${button("Actualizar", "project-tab", `${project.id}|metadatos`, "small")}</div><div class="project-version-summary"><div><small>Registrada en ProjectBench</small><strong>${esc(fmtVersion(data.registered))}</strong></div><div><small>Propuesta detectada</small><strong>${esc(data.detected || (data.conflict || data.release_conflict ? "Fuentes diferentes" : fmtVersion(data.proposed)))}</strong></div></div>${data.conflict || data.release_conflict ? `<div class="help-box">Hay versiones diferentes entre las fuentes. Revisa cada una antes de elegir la versión registrada.</div>` : ""}${notice("Detectar no cambia versiones. Cada campo A.B.C admite un entero de 0 a 255; la adopción se revisa y confirma.")}${data.git.repository ? `<p class="notice">Git: <code>${esc(data.git.describe || data.git.head)}</code>${data.git.dirty ? " · Cambios de trabajo pendientes" : ""}</p>` : ""}<div class="version-sources">${data.candidates.map((candidate, index) => `<article class="version-source"><div class="row-main"><strong>${esc(candidate.source)}</strong><small>${esc(candidate.part_name || { project: "Proyecto general", history: "Histórico", other: "Archivo sin parte asociada" }[candidate.scope] || "")} · ${esc(candidate.origin)}${candidate.tracked ? "" : " · Sin seguimiento en Git"}</small></div><div><span class="tag ${candidate.valid ? "green" : "red"}">${esc(candidate.valid ? (typeof candidate.raw === "string" ? candidate.raw : fmtVersion(candidate.version)) : JSON.stringify(candidate.raw).slice(0, 120))}</span>${!candidate.valid ? '<small class="muted">Formato incompatible con A.B.C (0–255)</small>' : typeof candidate.raw === "string" && /[-+]/.test(candidate.raw) ? `<small class="muted">Origen: ${esc(candidate.raw)} · Se propone únicamente la base A.B.C.</small>` : ""}</div>${candidateButton(project, candidate, index)}</article>`).join("") || notice("No se ha encontrado una versión declarada en los archivos o etiquetas del repositorio.")}</div>${data.warnings.map(notice).join("")}<h3 class="section-title">Metadatos en .project</h3>${fileStatus(project)}<p class="notice">Archivo propio: <code>.project/projectbench.json</code>. Se crea automáticamente al registrar una carpeta y conserva identidad, partes, recetas, versiones y lista de ensamblaje. Las asignaciones actuales se reflejan en .project/hardware.local.json; el stock real se registra mediante movimientos en la base de datos.</p><div class="actions">${button(identity.manifest.exists ? "Actualizar .project" : "Crear .project", "project-metadata", `${project.id}|write`, "small primary")}${identity.manifest.data ? button("Cargar datos de .project", "project-metadata", `${project.id}|load`, "small") : ""}</div>${notice("Los archivos de ProjectDock se conservan. Cargar metadatos recupera las necesidades de ensamblaje y sus variantes, sin crear existencias ni repetir asignaciones. Conserva las partes adicionales y las versiones registradas.")}${identity.manifest.error ? notice(identity.manifest.error) : ""}${identity.manifest.data ? `<details class="form-details"><summary>Ver ${esc(identity.manifest.path)}</summary><pre>${esc(JSON.stringify(identity.manifest.data, null, 2))}</pre></details>` : ""}`;
  }

  function candidateButton(project, candidate, index) {
    if (!candidate.valid || !candidate.target_id) return "";
    const registered =
      candidate.scope === "part"
        ? project.parts.find((part) => part.id === candidate.target_id)?.version
        : project.version;
    if (
      registered &&
      ["a", "b", "c"].every((key) => registered[key] === candidate.version[key])
    )
      return '<span class="tag">Coincide con registro</span>';
    return button(
      "Revisar versión",
      "project-adopt-version",
      `${project.id}|${index}`,
      "small",
    );
  }
  function adoptVersion(value) {
    const [id, index] = value.split("|");
    const candidate =
      current?.project.id === id
        ? current.identity?.versions.candidates[Number(index)]
        : null;
    if (!candidate?.valid || !candidate.target_id)
      throw new Error("Actualiza la detección antes de elegir una versión.");
    return ctx.versionForm(
      candidate.scope === "part" ? "parts" : "projects",
      candidate.target_id,
      { version: candidate.version, source: candidate.source },
    );
  }

  async function publicationView(project) {
    const data = await api(endpoint(project.id, "publication"));
    const publication = data.publication;
    const components = data.exists ? `<div class="workspace-cards">${(publication.components || []).map(c => `<article class="workspace-card"><h3>${esc(c.name)}</h3><p>${esc(c.purpose)}</p><p>Versión ${esc(c.version)}${c.commit ? " · " + esc(c.commit.slice(0, 12)) : ""}</p><div class="actions">${Object.entries(c.downloads).map(([name,url]) => `<a class="button primary" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(name)}</a>`).join("")}${c.repository_url ? `<a class="button small" href="${esc(c.repository_url)}" target="_blank" rel="noopener noreferrer">Código</a>` : ""}</div></article>`).join("")}</div>${publication.composition_id ? notice("Composición pública: " + publication.composition_id) : ""}` : "";
    return components + `<div class="project-section-heading"><div><h3>Web pública · Victor.dev</h3><p>Fuentes opcionales para incluir este proyecto en tu web.</p></div>${button(data.exists ? "Editar fuentes públicas" : "Preparar .web", "project-publication", project.id, "small primary")}</div>${notice("Gestionar un proyecto no lo incluye automáticamente en Victor.dev. Guardar aquí prepara .web/; la importación y publicación se revisan en el repositorio de la web.")}${
      data.exists
        ? `<div class="project-metrics"><div><strong>${esc(publication.name)}</strong><span>${esc(publication.slug)}</span></div><div><strong>${esc(publication.maturity)}</strong><span>Madurez pública</span></div><div><strong>${esc(publication.license || "Sin licencia definida")}</strong><span>Licencia</span></div></div><div class="actions"><a class="button small" href="${endpoint(project.id, "publication/export")}">Exportar fuentes .web (ZIP)</a></div><p class="notice">Idioma de respaldo: ${esc(publication.default_locale)} · ${publication.distribution.selected_release ? "Entrega declarada: " + esc(publication.distribution.selected_release.tag) : "Sin entrega seleccionada; no se ofrece descarga del programa."}</p><h3>Revisión de contenidos públicos</h3>${Object.entries(
            data.contents,
          )
            .map(
              ([path, text]) =>
                `<details class="form-details"><summary>${esc(path)}</summary><pre>${esc(text)}</pre></details>`,
            )
            .join("")}`
        : notice(
            "Este proyecto todavía no tiene fuentes públicas. Puedes mantenerlo así o prepararlas cuando decidas presentarlo en tu web.",
          )
    }`;
  }

  async function publicationEdit(id) {
    const data = await api(endpoint(id, "publication"));
    const composition = await api(endpoint(id, "structure"));
    openModal(
      "Fuentes públicas para Victor.dev",
      `<form id="recordForm"><div class="actions"><button type="button" class="button small" id="publicationUseComponents">Copiar componentes y descargas para revisar</button></div>${notice("Revisa únicamente información pública. Los enlaces desconocidos y la licencia pueden ser null. Conserva el slug si ya existe una URL publicada. Guardar escribe las fuentes en .web/.")}${field("public_name", "Nombre público", data.publication.name)}${field("public_slug", "Ruta pública (slug)", data.publication.slug)}${field("public_summary", "Resumen", data.publication.locales[data.publication.default_locale].summary)}${selectField(
        "public_maturity",
        "Madurez pública",
        [
          ["unspecified", "Sin definir"],
          ["development", "En desarrollo"],
          ["beta", "Beta"],
          ["stable", "Estable"],
        ],
        data.publication.maturity,
      )}${Object.entries(data.contents)
        .map(([path, text], index) =>
          textarea("public_text_" + index, path, text, true, "required"),
        )
        .join(
          "",
        )}<details class="form-details"><summary>Configuración avanzada: enlaces, idiomas, recursos y entregas</summary>${textarea("publication", "Contrato público (JSON)", JSON.stringify(data.publication, null, 2), true, 'class="json-editor" required')}${textarea("contents", "Textos por ruta (JSON, para añadir idiomas o cambiar rutas)", JSON.stringify(data.contents, null, 2), true, 'class="json-editor" required')}${notice("Los campos anteriores tienen prioridad para el nombre, la ruta, el resumen, la madurez y los textos existentes. Para añadir imágenes, cópialas expresamente a .web/assets/ y declara sus rutas. Las capturas necesitan path y alt.")}</details></form>`,
      async (form) => {
        const values = new FormData(form);
        const publication = JSON.parse(values.get("publication"));
        const contents = JSON.parse(values.get("contents"));
        publication.name = values.get("public_name");
        publication.slug = values.get("public_slug");
        publication.maturity = values.get("public_maturity");
        if (publication.locales[data.publication.default_locale])
          publication.locales[data.publication.default_locale].summary =
            values.get("public_summary");
        Object.keys(data.contents).forEach((path, index) => {
          if (Object.hasOwn(contents, path))
            contents[path] = values.get("public_text_" + index);
        });
        await api(endpoint(id, "publication"), {
          method: "PUT",
          body: {
            publication,
            contents,
            fingerprint: data.fingerprint,
          },
        });
        $("recordDialog").close();
        state.modal = null;
        await ctx.projectDetail(id, "web");
        toast(
          "Fuentes públicas guardadas. Pendientes de importar y publicar en Victor.dev.",
        );
      },
      "Guardar fuentes .web",
    );
    $("publicationUseComponents").onclick = () => {
      const publication = JSON.parse($("f-publication").value);
      const stable = composition.latest_stable;
      publication.composition_id = stable?.id || null;
      publication.components = composition.workspace.repositories.map(r => {
        const reference = stable?.repositories.find(c => c.id === r.id);
        return {repository_id:r.id,name:r.name,purpose:r.purpose,version:reference?.version || r.version,
          commit:reference?.commit || null,repository_url:r.url || null,downloads:r.downloads};
      });
      $("f-publication").value = JSON.stringify(publication,null,2);
      $("f-publication").closest("details").open = true;
      toast("Componentes copiados al borrador público. Revisa los enlaces antes de guardar.");
    };
  }

  async function metadataOperation(value, nextAction = null) {
    const [id, action] = value.split("|");
    const identity = await api(endpoint(id, "identity"));
    const body = { expected_revision: identity.revision };
    let preview = null;
    const key = crypto.randomUUID();
    openModal(
      action === "write"
        ? "Guardar metadatos .project"
        : "Cargar metadatos .project",
      `<form id="recordForm">${notice(action === "write" ? "Se creará o actualizará .project/projectbench.json. Los archivos de ProjectDock se conservan." : "Se cargarán nombre, tipo, descripción, partes, recetas y lista de ensamblaje. Se vincularán o crearán las variantes necesarias en el catálogo, con stock cero si son nuevas. Las asignaciones guardadas no se importan como existencias; las versiones registradas y partes adicionales se conservan.")}${action === "write" ? textarea("version_sources", "Fuentes de versión (JSON)", JSON.stringify(identity.manifest.data?.version_sources || [], null, 2), true, 'class="json-editor" required') + notice('Usa rutas como "VERSION" o descriptores: {"path":"config/info.json","format":"json","key":"release.version"}. Formatos: auto, text, json, toml, python. En Python, key es el nombre de una constante literal; no se ejecuta código.') : ""}<div id="metadataReview" class="review-box" hidden></div></form>`,
      async (form) => {
        if (action === "write")
          body.version_sources = JSON.parse(
            new FormData(form).get("version_sources"),
          );
        if (!preview) {
          preview = await api(endpoint(id, `metadata/${action}/preview`), {
            method: "POST",
            body,
          });
          $("metadataReview").hidden = false;
          $("metadataReview").innerHTML =
            `<h3>Revisa los metadatos</h3><pre>${esc(JSON.stringify(preview.plan.manifest, null, 2))}</pre>`;
          $("modalSubmit").textContent =
            action === "write" ? "Confirmar escritura" : "Confirmar carga";
          return;
        }
        await api(endpoint(id, `metadata/${action}`), {
          method: "POST",
          body,
          headers: {
            "Idempotency-Key": key,
            "X-Confirmation-Token": preview.confirmation_token,
          },
        });
        await ctx.loadData();
        await ctx.projectDetail(id, "metadatos");
        if (nextAction) {
          await runForm(id, nextAction);
          return;
        }
        toast(
          action === "write"
            ? "Metadatos guardados en .project."
            : "Metadatos cargados. Las versiones se gestionan por separado.",
        );
      },
      "Revisar metadatos",
    );
    const invalidate = () => {
      preview = null;
      $("metadataReview").hidden = true;
      $("modalSubmit").textContent = "Revisar metadatos";
    };
    $("recordForm").addEventListener("input", invalidate);
    $("recordForm").addEventListener("change", invalidate);
  }

  function toolsView(project, tools) {
    return organizedTools.render(project, tools);
  }

  async function runForm(id, action) {
    const tools = await api(endpoint(id, "tools"));
    const selected = tools.actions.find((item) => item.name === action);
    if (!selected) throw new Error("Esta receta ya no existe.");
    if (!selected.available) throw new Error(selected.reason);
    const gitInputs = {
      "git-switch": ["", "Rama de destino"],
      "git-branch-create": ["", "Nombre de la nueva rama"],
      "git-tag": ["", "Nombre de etiqueta (ej.: v0.3.4-beta.23)"],
      "git-commit": ["", "Mensaje del commit"],
    };
    const gitInput = gitInputs[action];
    let preview = null;
    const operationKey = crypto.randomUUID();
    openModal(
      selected.label,
      `<form id="recordForm" class="form-grid"><div class="help-box field full"><strong>${esc(current?.project.name || "Proyecto")}</strong><br>Revisa la receta antes de ejecutar código o herramientas en el PC del taller.</div>${selectField(
        "profile",
        "Perfil",
        tools.profiles.map((p) => [p, p]),
        "default",
      )}${gitInput ? field("git_value", gitInput[1], "", "text", 'required maxlength="500"', true) : textarea("arguments", "Argumentos adicionales (lista JSON)", "[]", true, 'class="json-editor" required')}${action === "git-stage" ? notice("Se prepararán todos los cambios dentro de la carpeta del proyecto, incluidos archivos nuevos no ignorados. Revisa antes el listado de cambios.") : ""}${action === "git-commit" ? notice("El commit incluirá todo lo que esté preparado en el repositorio. Revisa las diferencias preparadas antes de confirmar.") : ""}<div class="field full review-box" id="projectRunReview" hidden></div></form>`,
      async (form) => {
        const value = gitInput
          ? String(new FormData(form).get("git_value")).trim()
          : "";
        if (
          gitInput &&
          (!value || value.startsWith("-") || /[\r\n\0]/.test(value))
        )
          throw new Error(
            "Introduce un valor válido que no empiece por guion.",
          );
        const argumentsValue = gitInput
          ? [value]
          : JSON.parse(new FormData(form).get("arguments"));
        if (
          !Array.isArray(argumentsValue) ||
          argumentsValue.some((v) => typeof v !== "string")
        )
          throw new Error("Los argumentos deben ser una lista JSON de textos.");
        const request = {
          action,
          profile: new FormData(form).get("profile"),
          arguments: argumentsValue,
        };
        if (!preview) {
          preview = await api(endpoint(id, "runs/preview"), {
            method: "POST",
            body: request,
          });
          $("projectRunReview").hidden = false;
          $("projectRunReview").innerHTML =
            `<h3>Plan de ejecución</h3><pre>${esc(JSON.stringify(preview.plan, null, 2))}</pre>${notice("Confirma únicamente si quieres ejecutar estos comandos. La autorización se limita a este plan y caduca en cinco minutos.")}`;
          $("modalSubmit").textContent = "Confirmar ejecución";
          return;
        }
        const run = await api(endpoint(id, "runs"), {
          method: "POST",
          body: request,
          headers: {
            "Idempotency-Key": operationKey,
            "X-Confirmation-Token": preview.confirmation_token,
          },
        });
        selectedRun = run.id;
        revealRun = true;
        await ctx.projectDetail(id, "herramientas");
        toast(
          "Tarea iniciada. Puedes seguir su salida en la consola del proyecto.",
        );
      },
      "Revisar ejecución",
    );
    $("recordForm").addEventListener("input", () => {
      preview = null;
      $("projectRunReview").hidden = true;
      $("modalSubmit").textContent = "Revisar ejecución";
    });
    $("recordForm").addEventListener("change", () => {
      preview = null;
      $("projectRunReview").hidden = true;
      $("modalSubmit").textContent = "Revisar ejecución";
    });
  }

  async function configure(id) {
    const tools = await api(endpoint(id, "tools"));
    const config = {
      recipes: tools.configuration.recipes,
      profiles: tools.configuration.profiles,
    };
    const example = {
      name: "mi-accion",
      label: "Mi acción",
      command: ["{python}", "{root}/main.py"],
      cwd: ".",
      timeout: 300,
    };
    openModal(
      "Recetas y perfiles",
      `<form id="recordForm">${notice("Guarda acciones específicas del proyecto. Las recetas originales de .project se leen sin sobrescribirlas. Una receta personalizada con el mismo nombre tiene prioridad.")}${textarea("configuration", "Configuración JSON", JSON.stringify(config, null, 2), true, 'class="json-editor project-config-editor" required')}<details class="form-details"><summary>Ejemplo y campos disponibles</summary><pre>${esc(JSON.stringify(example, null, 2))}</pre>${notice('Perfiles: {"development":{"environment":{},"args":{"mi-accion":["--debug"]}}}. Para grupos usa steps con nombres de recetas y mode "sequence" o "parallel". Variables disponibles: {root}, {python} y herramientas configuradas de ProjectDock. Guardar no ejecuta nada.')}</details></form>`,
      async (form) => {
        const value = JSON.parse(new FormData(form).get("configuration"));
        if (!value || Array.isArray(value) || typeof value !== "object")
          throw new Error("Introduce un objeto JSON.");
        await api(endpoint(id, "tools"), {
          method: "PUT",
          body: { ...value, expected_revision: tools.revision },
        });
        await ctx.loadData();
        await ctx.projectDetail(id, "herramientas");
        toast("Recetas y perfiles guardados.");
      },
    );
  }

  async function activityView(project) {
    const events = await api(endpoint(project.id, "activity"));
    return `<div class="project-section-heading"><div><h3>Actividad del proyecto</h3><p>Registro de fichas, versiones y ejecuciones.</p></div>${button("Actualizar", "project-activity", project.id, "small")}</div><ol class="commit-timeline">${
      events
        .map(
          (event) =>
            `<li><div class="timeline-dot"></div><div><strong>${esc(
              {
                "project.created": "Proyecto registrado",
                "projects.updated": "Ficha actualizada",
                "part.created": "Parte añadida",
                "version.changed": "Versión confirmada",
                "project.run.started": "Ejecución iniciada",
                "project.run.finished": "Ejecución finalizada",
                "project.metadata.written": "Metadatos guardados",
                "project.metadata.loaded": "Metadatos cargados",
                "need.created": "Material necesario añadido",
                "need.updated": "Necesidad actualizada",
                "document.created": "Documento añadido",
              }[event.action] || event.action,
            )}</strong><small>${esc(date(event.created_at))}</small><p>${esc(event.payload.reason || event.payload.action || event.payload.name || event.payload.status || "")}</p></div></li>`,
        )
        .join("") ||
      notice("No hay actividad del proyecto entre los eventos cargados.")
    }</ol>`;
  }

  async function updateRun(force = false) {
    if (
      polling ||
      document.hidden ||
      (!force && terminalRun === selectedRun) ||
      !selectedRun ||
      !current ||
      current.tab !== "herramientas" ||
      state.page !== "proyecto" ||
      state.projectId !== current.project.id ||
      state.projectTab !== "herramientas" ||
      !document.querySelector(".project-page")
    )
      return;
    const id = current.project.id,
      runId = selectedRun;
    polling = true;
    try {
      const run = await api(endpoint(id, "runs/" + runId));
      const target = $("projectRunDetail");
      if (!target || current?.project.id !== id || selectedRun !== runId)
        return;
      const active = ["queued", "running"].includes(run.status);
      if (!active) terminalRun = run.id;
      for (const row of document.querySelectorAll(".project-run")) {
        if (row.dataset.id === `${id}|${run.id}` && row.querySelector("small"))
          row.querySelector("small").textContent =
            `${statusLabels[run.status] || run.status} · ${date(run.started_at)}`;
      }
      target.innerHTML = `<div class="project-section-heading"><h3>${esc(run.action)} · ${esc(statusLabels[run.status] || run.status)}</h3>${active ? button("Detener tarea", "project-run-stop", `${id}|${run.id}`, "small danger") : ""}</div>${notice(`Inicio: ${date(run.started_at)}${run.finished_at ? " · Fin: " + date(run.finished_at) : ""}${run.exit_code !== null ? " · Código: " + run.exit_code : ""}`)}<pre class="project-run-output" aria-label="Salida de la tarea">${esc(run.output || "Esperando salida…")}</pre>`;
    } catch (error) {
      if ($("projectRunDetail"))
        $("projectRunDetail").textContent = error.message;
    } finally {
      polling = false;
    }
  }
  setInterval(() => updateRun(), 2000);
  return {
    render,
    metadataOperation,
    async syncFiles(id) {
      const result = await api(endpoint(id, "sync-project-files"), {
        method: "POST",
      });
      await ctx.projectDetail(id, current?.tab || "metadatos");
      toast(
        result.status === "synced"
          ? "Archivos .project sincronizados."
          : result.error || "Revisa los metadatos existentes.",
        result.status !== "synced",
      );
    },
    publicationEdit,
    adoptVersion,
    zoomGraph,
    expandGraph,
    initializeRepository(id) {
      return metadataOperation(`${id}|write`, "git-init");
    },
    cancel() {
      epoch++;
      folderBrowser.cancel();
      graphController?.dispose();
      graphController = null;
    },
    previewFile,
    runForm,
    configure,
    updateRun,
    browse(value) {
      const [id, path] = value.split("|");
      folder = decodeURIComponent(path);
      return ctx.projectDetail(id, "carpeta");
    },
    viewRun(value) {
      const [id, run] = value.split("|");
      selectedRun = run;
      revealRun = true;
      return ctx.projectDetail(id, "herramientas");
    },
  };
};
