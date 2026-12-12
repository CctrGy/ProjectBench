window.createProjectFolder = function (ctx) {
  "use strict";
  const { api, esc, button, date } = ctx;
  let iconCatalog = null;
  const loadIcons = async () => {
    if (iconCatalog) return;
    try {
      iconCatalog = await api("/assets/folder-icons/catalog.json");
    } catch { /* Folder navigation remains available without the catalog. */ }
  };
  const folderSymbol = (file) => {
    const path = file.path.replace(/\\/g, "/").replace(/^\.\//, "");
    const section = project?.metadata?.workspace?.sections?.find(s => s.path.replace(/\\/g, "/").replace(/^\.\//, "") === path);
    const kind = file.directory && (iconCatalog?.paths?.[path] || section?.icon);
    return kind && iconCatalog.types[kind]
      ? `<img class="project-folder-icon" src="/assets/folder-icons/${esc(iconCatalog.types[kind].svg)}" alt="" title="${esc(iconCatalog.types[kind].label)}">`
      : `<span class="file-symbol" aria-hidden="true">${file.directory ? "▱" : "▤"}</span>`;
  };
  const defaults = {
    layout: "github",
    hideFolders: false,
    hideFiles: false,
    order: "name",
    kind: "all",
  };
  let prefs = { ...defaults },
    search = "",
    data = null,
    project = null,
    serial = 0;
  try {
    const saved = JSON.parse(
      localStorage.getItem("projectbench.folder") || "{}",
    );
    for (const key of ["layout", "order", "kind"])
      if (typeof saved[key] === "string") prefs[key] = saved[key];
    for (const key of ["hideFolders", "hideFiles"])
      if (typeof saved[key] === "boolean") prefs[key] = saved[key];
  } catch {}
  if (!["github", "list", "grid"].includes(prefs.layout))
    prefs.layout = "github";
  if (!["name", "date", "size"].includes(prefs.order)) prefs.order = "name";
  if (!["all", "folders", "files"].includes(prefs.kind)) prefs.kind = "all";
  const pair = (path) => `${project.id}|${encodeURIComponent(path)}`;
  const size = (n) =>
    n < 1024
      ? `${n} B`
      : n < 1048576
        ? `${(n / 1024).toFixed(1)} KiB`
        : `${(n / 1048576).toFixed(1)} MiB`;
  const action = (file) =>
    button(
      file.directory ? "Entrar" : "Ver",
      "project-" + (file.directory ? "browse" : "file"),
      pair(file.path),
      "small",
    );
  function entries() {
    return data.entries
      .filter(
        (file) =>
          !(
            file.name.startsWith(".") &&
            (file.directory ? prefs.hideFolders : prefs.hideFiles)
          ) &&
          (prefs.kind === "all" ||
            (prefs.kind === "folders") === file.directory) &&
          file.name.toLocaleLowerCase().includes(search.toLocaleLowerCase()),
      )
      .sort(
        (a, b) =>
          Number(b.directory) - Number(a.directory) ||
          (prefs.order === "date"
            ? b.modified_at.localeCompare(a.modified_at)
            : prefs.order === "size"
              ? b.size - a.size
              : 0) ||
          a.name.localeCompare(b.name, "es", { numeric: true }),
      );
  }
  function listing() {
    const files = entries();
    const count = document.getElementById("folderCount");
    if (count)
      count.textContent = `${files.length} visibles · ${data.entries.length} cargados`;
    if (!files.length)
      return '<p class="notice">No hay elementos para estas opciones de vista.</p>';
    const name = (file) =>
      `${folderSymbol(file)}<button type="button" class="file-name-button" data-action="project-${file.directory ? "browse" : "file"}" data-id="${esc(pair(file.path))}" ${!file.accessible ? "disabled" : ""}>${esc(file.name)}</button>`;
    const safeAction = (file) =>
      file.accessible
        ? action(file)
        : '<span class="tag">Fuera de la raíz</span>';
    if (prefs.layout === "github")
      return `<div class="table-wrap"><table class="data-table folder-table responsive"><thead><tr><th>Nombre</th><th>Tipo</th><th>Tamaño</th><th>Modificado</th><th></th></tr></thead><tbody>${files.map((file) => `<tr><td data-label="Nombre">${name(file)}</td><td data-label="Tipo">${file.directory ? "Carpeta" : "Archivo"}</td><td data-label="Tamaño">${file.directory ? "—" : size(file.size)}</td><td data-label="Modificado">${esc(date(file.modified_at))}</td><td>${safeAction(file)}</td></tr>`).join("")}</tbody></table></div>`;
    return `<div class="folder-${prefs.layout}">${files.map((file) => `<div class="project-file"><div class="row-main"><strong class="folder-entry-name">${name(file)}</strong><small>${file.directory ? "Carpeta" : size(file.size)} · ${esc(date(file.modified_at))}</small></div>${safeAction(file)}</div>`).join("")}</div>`;
  }
  async function render(value, path) {
    const request = ++serial;
    await loadIcons();
    const result = await api(
      `/api/v1/projects/${value.id}/files?path=${encodeURIComponent(path)}`,
    );
    if (request !== serial) return "";
    if (project?.id !== value.id || data?.path !== result.path) search = "";
    project = value;
    data = result;
    const pieces = result.path === "." ? [] : result.path.split("/");
    const crumbs = [button(value.name, "project-browse", pair("."), "small")];
    pieces.forEach((piece, index) =>
      crumbs.push(
        button(
          piece,
          "project-browse",
          pair(pieces.slice(0, index + 1).join("/")),
          "small",
        ),
      ),
    );
    const select = (id, title, choices, selected) =>
      `<label class="field"><span>${title}</span><select id="${id}">${choices.map(([key, label]) => `<option value="${key}" ${selected === key ? "selected" : ""}>${label}</option>`).join("")}</select></label>`;
    return `<div class="project-section-heading"><div><h3>Carpeta del proyecto</h3><p>${esc(value.root_path)}</p></div><div class="actions">${button("Abrir en el Explorador del PC", "project-explorer", value.id, "small")}${result.parent !== null ? button("↑ Subir", "project-browse", pair(result.parent), "small") : ""}</div></div><nav class="folder-breadcrumbs" aria-label="Ruta dentro del proyecto">${crumbs.join('<span aria-hidden="true"> / </span>')}</nav><div class="folder-controls"><label class="field"><span>Filtrar esta carpeta</span><input id="folderSearch" type="search" value="${esc(search)}" placeholder="Nombre del archivo o carpeta…"></label>${select(
      "folderLayout",
      "Vista",
      [
        ["github", "Repositorio · estilo GitHub"],
        ["list", "Lista"],
        ["grid", "Cuadrícula"],
      ],
      prefs.layout,
    )}${select(
      "folderOrder",
      "Ordenar",
      [
        ["name", "Nombre"],
        ["date", "Más recientes"],
        ["size", "Mayor tamaño"],
      ],
      prefs.order,
    )}${select(
      "folderKind",
      "Contenido",
      [
        ["all", "Todo"],
        ["folders", "Solo carpetas"],
        ["files", "Solo archivos"],
      ],
      prefs.kind,
    )}</div><div class="folder-flags"><label class="check-field"><input id="folderHideDirectories" type="checkbox" ${prefs.hideFolders ? "checked" : ""}>Ocultar carpetas que empiezan por .</label><label class="check-field"><input id="folderHideFiles" type="checkbox" ${prefs.hideFiles ? "checked" : ""}>Ocultar archivos que empiezan por .</label><span id="folderCount" class="muted"></span></div><div id="folderListing"></div>${result.truncated ? '<p class="notice">Se han cargado los primeros 500 elementos. Los filtros se aplican a los elementos cargados.</p>' : ""}<div id="projectFilePreview"></div>`;
  }
  function bind() {
    const target = document.getElementById("folderListing");
    if (!target) return;
    const update = () => {
      target.innerHTML = listing();
      try {
        localStorage.setItem("projectbench.folder", JSON.stringify(prefs));
      } catch {}
    };
    document.getElementById("folderSearch").oninput = (event) => {
      search = event.target.value;
      update();
    };
    for (const [id, key] of [
      ["folderLayout", "layout"],
      ["folderOrder", "order"],
      ["folderKind", "kind"],
    ])
      document.getElementById(id).onchange = (event) => {
        prefs[key] = event.target.value;
        update();
      };
    for (const [id, key] of [
      ["folderHideDirectories", "hideFolders"],
      ["folderHideFiles", "hideFiles"],
    ])
      document.getElementById(id).onchange = (event) => {
        prefs[key] = event.target.checked;
        update();
      };
    update();
  }
  return {
    render,
    bind,
    cancel() {
      serial++;
    },
  };
};
