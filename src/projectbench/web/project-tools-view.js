window.createProjectToolsView = function ({ esc, button, date, statusLabels }) {
  let query = "",
    category = "",
    showUnavailable = false,
    projectId = null;
  const groups = [
    "Ejecutar y dispositivos",
    "Compilar y generar",
    "Pruebas y calidad",
    "Git y colaboración",
    "Entorno y dependencias",
    "Otras herramientas",
  ];
  function group(action) {
    const categoryAliases = {
      Ejecutar: groups[0],
      Ejecución: groups[0],
      Compilar: groups[1],
      Compilación: groups[1],
      Pruebas: groups[2],
      Git: groups[3],
      Entorno: groups[4],
    };
    if (Object.hasOwn(categoryAliases, action.category))
      return categoryAliases[action.category];
    if (
      action.category &&
      ![
        "ProjectDock",
        "Proyecto",
        "Personalizadas",
        "Otras herramientas",
      ].includes(action.category)
    )
      return action.category;
    const text = `${action.name} ${action.label}`
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
    if (/\bgit\b|github|gource|tohub/.test(text)) return groups[3];
    if (/test|prueba|lint|check|verific/.test(text)) return groups[2];
    if (/build|compil|generat|empaquet/.test(text)) return groups[1];
    if (/environment|install|depend|entorno|venv/.test(text)) return groups[4];
    if (
      /start|iniciar|ejecut|run|serve|flash|upload|monitor|\btui\b/.test(text)
    )
      return groups[0];
    return groups[5];
  }
  function render(project, tools) {
    if (projectId !== project.id) {
      query = "";
      category = "";
      projectId = project.id;
    }
    const categories = [
      ...new Set([...groups, ...tools.actions.map(group)]),
    ].filter((key) => tools.actions.some((action) => group(action) === key));
    return `<div class="project-section-heading"><div><h3>Herramientas del repositorio</h3><p>Acciones agrupadas por su función. Cada ejecución se revisa y confirma.</p></div>${button("Editar recetas y perfiles", "project-configure", project.id, "small")}</div><div class="tools-controls"><label class="field"><span>Buscar herramienta</span><input type="search" id="toolSearch" value="${esc(query)}" placeholder="Nombre, función u origen…"></label><label class="field"><span>Grupo de herramientas</span><select id="toolCategory"><option value="">Todos los grupos</option>${categories.map((key) => `<option value="${esc(key)}" ${key === category ? "selected" : ""}>${esc(key)}</option>`).join("")}</select></label><label class="check-field"><input type="checkbox" id="toolUnavailable" ${showUnavailable ? "checked" : ""}>Mostrar no disponibles</label></div><p class="notice" id="toolCount"></p><div id="projectToolList"></div><details class="form-details"><summary>Entorno y avisos</summary><p class="notice">Python: <code>${esc(tools.python)}</code></p>${tools.warnings.map((value) => `<p class="notice">${esc(value)}</p>`).join("")}</details><section class="project-console"><h3>Consola e historial de ejecuciones</h3><p class="notice">Las tareas continúan al salir del proyecto. Selecciona una ejecución para ver su salida.</p><details class="form-details"><summary>Historial de ejecuciones (${tools.runs.length})</summary><div class="project-runs">${tools.runs.map((run) => `<button class="project-run" data-action="project-run-view" data-id="${project.id}|${run.id}"><span>${esc(run.action)} · ${esc(run.profile)}</span><small>${esc(statusLabels[run.status] || run.status)} · ${esc(date(run.started_at))}</small></button>`).join("") || '<p class="notice">Aún no se han ejecutado tareas desde ProjectBench.</p>'}</div></details><div id="projectRunDetail"></div></section>`;
  }
  function bind(project, tools) {
    const target = document.getElementById("projectToolList");
    if (!target) return;
    const update = () => {
      const matches = tools.actions.filter(
        (action) =>
          (showUnavailable || action.available) &&
          (!category || group(action) === category) &&
          `${action.label} ${action.name} ${action.source} ${group(action)}`
            .toLocaleLowerCase()
            .includes(query.toLocaleLowerCase()),
      );
      const categories = [...new Set([...groups, ...matches.map(group)])];
      document.getElementById("toolCount").textContent =
        `${matches.length} mostradas · ${tools.actions.filter((a) => a.available).length} disponibles · ${tools.actions.filter((a) => !a.available).length} no disponibles`;
      target.innerHTML =
        categories
          .map((key) => {
            const actions = matches.filter((action) => group(action) === key);
            return actions.length
              ? `<details class="tool-group" open><summary>${esc(key)} <span class="tag">${actions.length}</span></summary><div class="organized-tool-grid">${actions.map((action) => `<article class="project-tool ${action.available ? "" : "unavailable"}"><div><strong>${esc(action.label)}</strong><small>Origen: ${esc(action.source)}</small></div><button type="button" class="button small" data-action="project-tool" data-id="${esc(project.id + "|" + action.name)}" ${action.available ? "" : "disabled"}>Revisar y ejecutar</button>${!action.available ? `<p>${esc(action.reason)}</p>` : ""}</article>`).join("")}</div></details>`
              : "";
          })
          .join("") ||
        '<p class="notice">No hay herramientas para estos filtros.</p>';
    };
    document.getElementById("toolSearch").oninput = (event) => {
      query = event.target.value;
      update();
    };
    document.getElementById("toolCategory").onchange = (event) => {
      category = event.target.value;
      update();
    };
    document.getElementById("toolUnavailable").onchange = (event) => {
      showUnavailable = event.target.checked;
      update();
    };
    update();
  }
  return { render, bind };
};
