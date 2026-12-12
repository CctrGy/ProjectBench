window.createProjectStructureView = function (ctx) {
  "use strict";
  const { api, esc, field, textarea, selectField, openModal, toast, date } = ctx;
  let project = null, data = null, selected = "", currentTab = "estructura";
  const endpoint = (suffix = "structure") => `/api/v1/projects/${project.id}/${suffix}`;
  const note = (text) => `<p class="notice">${esc(text)}</p>`;
  const action = (label, name, value = "", primary = false) => `<button type="button" class="button ${primary ? "primary" : "small"}" data-structure-action="${name}" data-value="${esc(value)}">${esc(label)}</button>`;
  const icon = (kind) => `<img class="project-folder-icon" src="/assets/folder-icons/${esc(kind)}.svg" alt="">`;
  const values = (form) => Object.fromEntries(new FormData(form));
  const refresh = async (tab = currentTab) => { await ctx.loadData(); await ctx.projectDetail(project.id, tab); };
  const save = async (workspace) => {
    data = await api(endpoint(), {method: "PUT", body: {expected_revision: data.revision, workspace}});
    project = await api(`/api/v1/projects/${project.id}`);
  };
  const changedWorkspace = () => structuredClone(data.workspace);
  function jsonEditor(title, name, value, submit) {
    openModal(title, `<form id="recordForm">${textarea(name, "Configuración JSON", JSON.stringify(value, null, 2), true, 'class="json-editor" required')}</form>`, async (form) => {
      await submit(JSON.parse(new FormData(form).get(name)));
      await refresh();
    });
  }
  function reviewed(title, fields, build, previewRoute, applyRoute, done = refresh) {
    let preview = null, request = null;
    const key = crypto.randomUUID();
    openModal(title, `<form id="recordForm">${fields}<div id="structureReview" hidden></div></form>`, async (form) => {
      if (!preview) {
        request = build(values(form));
        preview = await api(endpoint(previewRoute), {method: "POST", body: request});
        document.getElementById("structureReview").hidden = false;
        document.getElementById("structureReview").innerHTML = `<h3>Revisar cambios</h3><pre>${esc(JSON.stringify(preview.plan, null, 2))}</pre>`;
        document.getElementById("modalSubmit").textContent = "Confirmar";
        return;
      }
      await api(endpoint(applyRoute), {method: "POST", body: request,
        headers: {"X-Confirmation-Token": preview.confirmation_token, "Idempotency-Key": key}});
      await done();
      toast("Cambios guardados.");
    }, "Revisar");
    document.getElementById("recordForm").addEventListener("input", () => {
      preview = null;
      document.getElementById("structureReview").hidden = true;
      document.getElementById("modalSubmit").textContent = "Revisar";
    });
  }
  function repositoryForm(id = "") {
    const repository = data.workspace.repositories.find(r => r.id === id) || {
      id: crypto.randomUUID(), name: "", purpose: "", relative_path: "", version: "", url: "", part_ids: [], protocols: {}, downloads: {},
      automation: {recipes: [], profiles: {}}
    };
    const candidates = data.candidates.map(c => `${c.name}: ${c.relative_path}`).join(" · ");
    openModal(id ? "Editar repositorio" : "Vincular repositorio", `<form id="recordForm">${field("name", "Nombre", repository.name, "text", "required")}${field("relative_path", "Carpeta relativa (. para el repositorio existente en la raíz)", repository.relative_path, "text", "required")}${textarea("purpose", "Propósito", repository.purpose)}${field("version", "Versión completa del componente", repository.version)}${field("url", "Repositorio público (opcional)", repository.url, "url")}${textarea("part_ids", "IDs portables de partes, uno por línea", repository.part_ids.join("\n"))}${note(candidates ? "Repositorios detectados: " + candidates : "Se puede vincular una carpeta existente y preparar Git desde sus herramientas.")}</form>`, async form => {
      const v = values(form), workspace = changedWorkspace();
      const entry = {...repository, ...v, part_ids: v.part_ids.split(/\s+/).filter(Boolean)};
      workspace.repositories = workspace.repositories.filter(r => r.id !== entry.id);
      workspace.repositories.push(entry);
      await save(workspace); await refresh("repositorios");
    });
  }
  function sectionForm() {
    openModal("Añadir sección", `<form id="recordForm">${field("title", "Título", "", "text", "required")}${field("path", "Carpeta global relativa", ".docs/", "text", "required")}${selectField("view", "Presentación", [["document","Documento"],["explorer","Explorador"],["gallery","Galería"],["table","Tabla"]], "explorer")}${selectField("icon", "Icono estándar", ["docs","project","hardware","tools","data","api","cli","protocols","guides","media"].map(v=>[v,v]),"docs")}${textarea("rules", "Reglas JSON", '{"entry":"README.md"}')} ${note("Reglas disponibles: entry, extensions, columns, required y template. No ejecutan comandos. La carpeta se crea desde Preparar carpetas.")}</form>`, async form => {
      const v = values(form), workspace = changedWorkspace();
      workspace.sections.push({...v, id: "custom-" + crypto.randomUUID().slice(0, 8), visible: true, rules: JSON.parse(v.rules)});
      await save(workspace); await refresh("estructura");
    });
  }
  async function editDocument(path = "", template = "") {
    let text = template, fingerprint = null;
    if (path) {
      try {
        const document = await api(endpoint(`structure/document?path=${encodeURIComponent(path)}`));
        if (document.text === null) throw new Error("El archivo no admite edición de texto.");
        text = document.text; fingerprint = document.digest;
      } catch (error) {
        if (!/404|no existe|no se encontr|ya no existe/i.test(error.message)) throw error;
      }
    }
    openModal("Documento del proyecto", `<form id="recordForm">${field("path", "Ruta relativa", path, "text", "required")}${textarea("text", "Contenido", text, true, 'class="json-editor"')}</form>`, async form => {
      const value = values(form);
      await api(endpoint("structure/document"), {method:"PUT", body:{...value, expected_digest: value.path === path ? fingerprint : null}});
      await refresh();
    });
  }
  function prepare() {
    const folders = [...new Set([".project", ".docs", ...data.workspace.sections.map(s=>s.path)])];
    reviewed("Preparar carpetas e iconos", textarea("folders", "Carpetas que se crearán si faltan, una por línea", folders.join("\n")) + note("Conserva archivos y repositorios. Detecta repositorios existentes y repara solo iconos administrados por ProjectBench."),
      v => ({expected_revision:data.revision, folders:v.folders.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)}),
      "structure/prepare/preview", "structure/prepare");
  }
  function stableForm() {
    const paths = [...new Set([...(data.common_files || []), ...data.workspace.contracts.map(c=>c.path)])];
    reviewed("Save Stable · Guardar punto estable", field("label", "Versión o nombre de la entrega", "", "text", "required") + textarea("reason", "Descripción del punto estable", "", true, "required") + textarea("evidence", "Pruebas realizadas o referencias de validación") + textarea("paths", "Archivos comunes que se conservarán, uno por línea", paths.join("\n")) + '<label class="check-field"><input name="validated" type="checkbox" required>He validado esta combinación y la considero estable.</label>' + note("Exige commits y versiones en todos los repositorios, sin código pendiente. Conserva contratos y ficha; no hace commit, push ni publicación."),
      v => ({expected_revision:data.revision, label:v.label, reason:v.reason, evidence:v.evidence, validated:v.validated==="on", paths:v.paths.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)}),
      "stable/preview", "stable", () => refresh("estabilidad"));
  }
  async function compare(id) {
    const result = await api(endpoint("stable/" + id));
    openModal("Comparar punto estable", `<div><h3>${esc(result.marker.label)}</h3>${note(result.marker.reason)}${result.files.map(f=>`<div class="workspace-row"><code>${esc(f.path)}</code><span class="tag">${f.changed ? "Diferente" : "Sin cambios"}</span>${f.restorable && f.path !== ".hardware/materials.json" ? action("Recuperar", "restore", JSON.stringify({id,path:f.path})) : ""}</div>`).join("")}<details><summary>Composición registrada</summary><pre>${esc(JSON.stringify(result.marker, null, 2))}</pre></details></div>`);
  }
  function contractForm() {
    openModal("Añadir contrato compartido", `<form id="recordForm">${field("name", "Nombre", "usb-protocol", "text", "required")}${field("version", "Versión del contrato", "1", "text", "required")}${field("path", "Especificación común", ".docs/protocols/usb/README.md", "text", "required")}${textarea("implementations", "Implementaciones JSON: ID de repositorio → archivo relativo", "{}")} ${note("Declara las revisiones admitidas por cada repositorio desde su configuración avanzada, en protocols. El código permanece en el repositorio.")}</form>`, async form => {
      const v=values(form), workspace=changedWorkspace();
      workspace.contracts.push({...v,id:crypto.randomUUID(),implementations:JSON.parse(v.implementations)});
      await save(workspace); await refresh("contratos");
    });
  }
  function materialForm() {
    openModal("Material pendiente de adquirir", `<form id="recordForm">${field("name", "Componente", "", "text", "required")}${field("reference", "Referencia técnica / fabricante")}${field("quantity", "Cantidad necesaria", 1, "number", 'min="1" required')}${field("supplier_url", "Enlace de referencia", "", "url")}${textarea("notes", "Especificaciones y notas")}</form>`, async form => {
      const v=values(form), workspace=changedWorkspace();
      workspace.pending_materials.push({...v,id:crypto.randomUUID(),quantity:Number(v.quantity),part_id:null});
      await save(workspace); await refresh("materiales");
    });
  }
  document.addEventListener("click", async event => {
    const target=event.target.closest("[data-structure-action]");
    if(!target || !project) return;
    event.preventDefault();
    const value=target.dataset.value;
    try {
      switch(target.dataset.structureAction) {
        case "prepare": prepare(); break;
        case "add-repository": repositoryForm(); break;
        case "edit-repository": repositoryForm(value); break;
        case "repository-json": {
          const entry=data.workspace.repositories.find(r=>r.id===value);
          jsonEditor("Configuración del repositorio", "entry", entry, async v=>{const w=changedWorkspace();w.repositories=w.repositories.map(r=>r.id===value?v:r);await save(w);}); break;
        }
        case "remove-repository": {const w=changedWorkspace(); w.repositories=w.repositories.filter(r=>r.id!==value); await save(w); await refresh("repositorios"); break;}
        case "add-section": sectionForm(); break;
        case "workspace-json": jsonEditor("Estructura y reglas del proyecto", "workspace", data.workspace, save); break;
        case "section-toggle": {const w=changedWorkspace(); const section=w.sections.find(s=>s.id===value); section.visible=!section.visible; await save(w); await refresh("estructura"); break;}
        case "section-remove": {const w=changedWorkspace(); w.sections=w.sections.filter(s=>s.id!==value); await save(w); await refresh("estructura"); break;}
        case "document": await editDocument(value); break;
        case "new-document": {const section=data.workspace.sections.find(s=>s.id===value); await editDocument(section.path+"/"+(section.rules.entry||"README.md"),section.rules.template||"");break;}
        case "section-folder": {const [id,path]=JSON.parse(value); await ctx.projectDetail(project.id,"seccion-"+id); await renderSection(data.workspace.sections.find(s=>s.id===id),path,true);break;}
        case "save-stable": stableForm(); break;
        case "compare": await compare(value); break;
        case "restore": {const v=JSON.parse(value); reviewed("Recuperar archivo común",note(v.path)+note("Conserva una copia de recuperación local. No cambia código, versiones A.B.C protegidas ni movimientos de inventario. Recuperar la ficha restaura sus datos descriptivos, estructura y contratos."),()=>({expected_revision:data.revision,marker_id:v.id,paths:[v.path]}),"stable-restore/preview","stable-restore");break;}
        case "contract": contractForm();break;
        case "pending-material": materialForm();break;
        case "remove-pending": {const w=changedWorkspace();w.pending_materials=w.pending_materials.filter(m=>m.id!==value);await save(w);await refresh("materiales");break;}
        case "link-pending": {
          const variants = await api("/api/v1/variants?limit=1000");
          openModal("Vincular con el almacén", `<form id="recordForm">${selectField("variant_id","Referencia del catálogo",[["","Elige una referencia"],...variants.items.map(v=>[v.id,v.name+" · "+v.part_number])],"","required")}</form>`,async form=>{await api(endpoint("structure/material-link"),{method:"POST",body:{expected_revision:data.revision,material_id:value,variant_id:values(form).variant_id}});await refresh("materiales");});break;
        }
        case "retry-tracking": await api(endpoint(`runs/${value}/retry-tracking`),{method:"POST"}); await refresh("estabilidad");break;
      }
    } catch(error) { toast(error.message,true); }
  });
  document.addEventListener("change", async event => {
    if(event.target.id!=="workspaceRepository") return;
    selected=event.target.value;
    sessionStorage.setItem("projectbench.repository."+project.id,selected);
    try { await ctx.projectDetail(project.id,currentTab); } catch(error) {toast(error.message,true);}
  });
  function repositoryCards() {
    return data.workspace.repositories.map(r=>{
      const observation=data.repositories.find(o=>o.id===r.id);
      return `<article class="workspace-card"><h3>⑂ ${esc(r.name)}</h3><p>${esc(r.purpose||"Propósito pendiente de describir")}</p><code>${esc(r.relative_path)}</code><p>Versión: ${esc(r.version||"Sin declarar")} · ${esc(observation.branch||"Sin rama")} · ${esc(observation.commit?.slice(0,12)||"Sin commit")}</p>${note(observation.error|| (observation.dirty ? "Código con cambios pendientes" : "Sin cambios de código"))}<div class="actions">${action("Editar","edit-repository",r.id)}${action("Configuración avanzada","repository-json",r.id)}${action("Desvincular","remove-repository",r.id)}</div></article>`;
    }).join("") || note("Todavía no hay repositorios vinculados. Preparar carpetas incorpora los repositorios Git existentes; también puedes vincular una carpeta manualmente.");
  }
  function materialSummary(materials) {
    const coverage = materials?.needs.length ? `<h3>Cobertura desde el almacén</h3><div class="table-wrap"><table class="data-table"><thead><tr><th>Referencia</th><th>Necesarias</th><th>Asignadas útiles</th><th>Disponibles para cubrir</th><th>Por adquirir</th></tr></thead><tbody>${materials.needs.map(n=>`<tr><td>${esc(ctx.state.variants.find(v=>v.id===n.variant_id)?.name||n.variant_id)}</td><td>${n.quantity}</td><td>${n.in_use}</td><td>${n.covered_from_warehouse}</td><td>${n.to_acquire}</td></tr>`).join("")}</tbody></table></div>${note("La cobertura reparte las existencias entre necesidades sin contarlas dos veces; no reserva ni mueve piezas.")}` : "";
    return coverage + `<section class="workspace-card"><h3>Referencias pendientes de compra</h3>${action("Añadir referencia aún no comprada","pending-material")}${data.workspace.pending_materials.map(m=>`<div class="workspace-row"><div><strong>${esc(m.name)}</strong><small>${esc(m.reference)} · ${m.quantity} unidades · ${esc(m.notes)}</small></div>${action("Vincular al catálogo","link-pending",m.id)}${action("Retirar necesidad","remove-pending",m.id)}</div>`).join("")||note("No hay referencias pendientes fuera del catálogo.")}<p>Revisión física: ${esc(data.workspace.hardware_revision||"Sin identificar")}. Lista portable: <code>.hardware/materials.json</code>.</p></section>`;
  }
  async function renderSection(section,path=section.path,replace=false) {
    let html=`<div class="project-section-heading"><h3>${icon(section.icon)}${esc(section.title)}</h3><div class="actions">${action("Crear / editar documento","new-document",section.id)}${action("Preparar carpeta","prepare")}</div></div>${note(path)}`;
    try {
      const listing=await api(endpoint(`files?path=${encodeURIComponent(path)}`));
      let entries=listing.entries.filter(e=>e.name!=="desktop.ini");
      if(section.rules.extensions?.length) entries=entries.filter(e=>e.directory||section.rules.extensions.some(ext=>e.name.toLowerCase().endsWith(ext.toLowerCase())));
      if(path!==section.path) html+=action("Volver a la sección","section-folder",JSON.stringify([section.id,section.path]));
      if(section.view==="document") {
        const file=path+"/"+(section.rules.entry||"README.md");
        try { const content=await api(endpoint(`structure/document?path=${encodeURIComponent(file)}`)); html+=`<pre class="project-file-code">${esc(content.text||content.message||"")}</pre>`+action("Editar documento","document",file); }
        catch(error) {html+=note("Crea el documento inicial de esta sección.");}
      } else if(section.view==="table") {
        const file=path+"/"+(section.rules.entry||"data.json");
        try {
          const content=await api(endpoint(`structure/document?path=${encodeURIComponent(file)}`));
          const rows=JSON.parse(content.text); if(!Array.isArray(rows)) throw new Error("Se espera una lista de objetos JSON.");
          const columns=section.rules.columns||[...new Set(rows.flatMap(r=>Object.keys(r)))];
          html+=`<div class="table-wrap"><table class="data-table"><thead><tr>${columns.map(c=>`<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows.slice(0,500).map(row=>`<tr>${columns.map(c=>`<td>${esc(typeof row[c]==="object"?JSON.stringify(row[c]):String(row[c]??""))}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`+action("Editar tabla JSON","document",file);
        }catch(error){html+=note("Configura entry con un archivo JSON que contenga una lista de objetos.");}
      }
      html+=`<div class="${section.view==="gallery"?"workspace-cards":"workspace-files"}">${entries.map(e=>e.directory?action("▱ "+e.name,"section-folder",JSON.stringify([section.id,e.path])):`<div class="workspace-card">${section.view==="gallery"&&/\.(png|jpe?g|gif|webp)$/i.test(e.name)?`<img class="workspace-media" src="${endpoint('structure/media?path='+encodeURIComponent(e.path))}" alt="${esc(e.name)}" loading="lazy">`:""}<strong>${esc(e.name)}</strong><div class="actions">${/\.(md|txt|json|csv|ya?ml)$/i.test(e.name)&&e.name!=="materials.json"?action("Ver / editar","document",e.path):""}<a class="button small" href="${endpoint('file?path='+encodeURIComponent(e.path))}">Descargar</a></div></div>`).join("")}</div>`;
    } catch(error) {html+=note("La carpeta aún no está preparada: "+error.message);}
    if(replace) document.querySelector(".project-panel").innerHTML=html;
    return html;
  }
  return {
    async load(value,tab) {
      project=value;currentTab=tab;
      data=await api(endpoint());
      selected=sessionStorage.getItem("projectbench.repository."+project.id)||"";
      if(!data.workspace.repositories.some(r=>r.id===selected)) selected=data.workspace.repositories[0]?.id||"";
      return data;
    },
    repositoryId:()=>selected,
    compositionLabel:()=>data?.latest_stable ? data.latest_stable.label + " · " + data.latest_stable.id.slice(0,8) : "",
    tabLabel:(tab)=>tab.startsWith("seccion-") ? data.workspace.sections.find(s=>s.id===tab.slice(8))?.title : "",
    tabs:()=>data.workspace.sections.filter(s=>s.visible).map(s=>["seccion-"+s.id,`${icon(s.icon)}${esc(s.title)}`]),
    toolbar:()=>data.workspace.repositories.length?`<div class="workspace-toolbar"><label class="field"><span>Repositorio de destino</span><select id="workspaceRepository">${data.workspace.repositories.map(r=>`<option value="${esc(r.id)}" ${r.id===selected?"selected":""}>${esc(r.name)} · ${esc(r.relative_path)}</option>`).join("")}</select></label>${note("Git, compilación, flasheo y pruebas se aplican solo al repositorio seleccionado.")}</div>`:"",
    summary:()=>`<section class="workspace-card"><h3>Composición del proyecto</h3><p>Último punto estable: <strong>${esc(data.latest_stable?.label||"Ninguno")}</strong> · ${data.differences.length} repositorios diferentes o pendientes · ${data.global_differences.length} archivos comunes modificados.</p><div class="workspace-cards">${repositoryCards()}</div></section>`,
    materials:materialSummary,
    async render(tab) {
      if(tab.startsWith("seccion-")) {const section=data.workspace.sections.find(s=>s.id===tab.slice(8)&&s.visible);return section?renderSection(section):note("La sección no existe o está oculta.");}
      if(tab==="repositorios") return `<div class="project-section-heading"><h3>Repositorios del proyecto</h3><div class="actions">${action("Vincular repositorio","add-repository","",true)}${action("Detectar y preparar","prepare")}</div></div><div class="workspace-cards">${repositoryCards()}</div>${note("Desvincular conserva la carpeta y el historial Git. Las referencias usadas por contratos deben actualizarse antes de retirar un repositorio.")}`;
      if(tab==="estructura") return `<div class="project-section-heading"><h3>Carpetas y secciones globales</h3><div class="actions">${action("Preparar carpetas e iconos","prepare","",true)}${action("Añadir sección","add-section")}${action("Configuración avanzada","workspace-json")}</div></div>${note("Información global fuera de los repositorios. API, CLI, protocolos, guías y medios se organizan dentro de .docs. Ocultar o retirar una pestaña conserva sus archivos.")}${data.workspace.sections.map(s=>`<div class="workspace-row"><div>${icon(s.icon)}<strong>${esc(s.title)}</strong><small>${esc(s.path)} · ${esc(s.view)}</small></div>${action(s.visible?"Ocultar":"Mostrar","section-toggle",s.id)}${action("Retirar pestaña","section-remove",s.id)}</div>`).join("")||note("Prepara las carpetas para crear las primeras secciones.")}${data.metadata_sync.pending?note(data.metadata_sync.error||"Metadatos pendientes de sincronización."):""}`;
      if(tab==="contratos") return `<div class="project-section-heading"><h3>Contratos compartidos</h3><div class="actions">${action("Añadir contrato","contract","",true)}${action("Editar contratos y compatibilidad","workspace-json")}</div></div>${data.workspace.contracts.map(c=>`<article class="workspace-card"><h3>${esc(c.name)} · ${esc(c.version)}</h3><code>${esc(c.path)}</code>${action("Ver / editar especificación","document",c.path)}${Object.entries(c.implementations).map(([id,path])=>`<p>${esc(data.workspace.repositories.find(r=>r.id===id)?.name||id)} → <code>${esc(path)}</code></p>`).join("")}</article>`).join("")||note("Define un protocolo común y vincula los archivos que lo implementan en cada repositorio.")}`;
      if(tab==="estabilidad") return `<div class="project-section-heading"><h3>Estabilidad del proyecto</h3>${action("Save Stable · Guardar punto estable","save-stable","",true)}</div>${note("Historial local del conjunto. Cada marcador conserva una composición exacta; no hace commit, push ni publica contenido.")}${data.version_error?note(data.version_error):""}<div class="workspace-cards">${[...data.markers].reverse().map(m=>`<article class="workspace-card"><h3>${esc(m.label)}</h3><p>${esc(m.reason)}</p><small>${esc(date(m.created_at))} · ${esc(m.id)}</small>${action("Comparar / recuperar archivos","compare",m.id)}</article>`).join("")||note("Todavía no hay puntos estables.")}</div><h3>Seguimiento de repositorios</h3>${data.tracking_pending.map(r=>`<div class="workspace-row"><span>${esc(r.action)}: operación terminada; registro local pendiente</span>${action("Reintentar solo el registro","retry-tracking",r.id)}</div>`).join("")}${data.events.map(e=>`<div class="workspace-row"><span>${esc(e.action)} · ${esc(e.status)} · ${esc(e.observation?.name||e.repository_id||"Repositorio raíz")}</span><small>${esc(date(e.created_at))}</small></div>`).join("")||note("Las operaciones Git futuras quedarán registradas aquí sin crear estabilidad automáticamente.")}`;
      return "";
    }
  };
};
