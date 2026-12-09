window.createLinkingPanel = function (ctx) {
  "use strict";
  const { api, esc, feedback } = ctx;
  let formRevision = 0;
  let serial = 0,
    timer,
    pending,
    data,
    root,
    selection = "lan";
  function cancel() {
    serial++;
    clearTimeout(timer);
    pending = null;
    root = null;
  }
  const active = (epoch) => epoch === serial && root?.isConnected;
  function urlFor(value) {
    if (value === "lan") return data.preferred_url;
    if (value === "stable") return data.stable_url;
    return data.addresses.find((item) => item.address === value)?.url;
  }
  function updateLinks() {
    if (!root?.isConnected) return;
    const picker = root.querySelector("#linkTarget");
    if (!urlFor(selection)) selection = "lan";
    picker.innerHTML = `<option value="lan">ProjectBench.lan · DNS de la LAN</option><option value="stable">${esc(data.stable_hostname)} · mDNS automático</option>${data.addresses.map((item) => `<option value="${esc(item.address)}">${esc(item.address)} · ${esc(item.adapter)}</option>`).join("")}`;
    picker.value = selection;
    const url = urlFor(selection);
    root.querySelector("#linkUrl").value = url;
    root.querySelector("#linkQr").src =
      "/api/v1/network/qr.svg?" +
      (selection === "lan"
        ? "target=lan"
        : selection === "stable"
          ? "target=stable"
          : "target=ipv4&address=" + encodeURIComponent(selection)) +
      "&t=" +
      Date.now();
    root.querySelector("#linkQrDownload").href =
      root.querySelector("#linkQr").src;
    root.querySelector("#linkStatus").textContent = data.active
      ? "Acceso LAN activo"
      : data.enabled
        ? "Activación pendiente de reinicio"
        : "Acceso LAN desactivado";
    root.querySelector("#linkHint").textContent =
      selection === "lan"
        ? "Este nombre requiere un registro DNS en core.lan. Una vez configurado, escanea el QR e inicia sesión."
        : selection === "stable"
          ? data.mdns === "advertised"
            ? "Nombre anunciado en tu red. Funciona cuando el dispositivo y la red admiten mDNS."
            : "El anuncio mDNS estará disponible al activar la LAN. Si la red lo bloquea, utiliza una IP o el DNS de core.lan."
          : "Esta URL contiene la IP actual. Si cambia por DHCP, actualiza el QR o utiliza el nombre interno.";
    root.querySelector("#linkAddresses").innerHTML =
      data.addresses
        .map(
          (item) =>
            `<div class="simple-row"><div class="row-main"><strong>${esc(item.address)}</strong><small>${esc(item.adapter)}</small></div></div>`,
        )
        .join("") ||
      '<p class="notice">No se ha detectado una interfaz IPv4 privada conectada.</p>';
  }
  async function refresh(epoch) {
    try {
      const latest = await api("/api/v1/network");
      if (!active(epoch)) return;
      data = latest;
      updateLinks();
    } catch (error) {
      if (active(epoch)) feedback(error.message, true);
    }
    if (active(epoch)) timer = setTimeout(() => refresh(epoch), 15000);
  }
  async function render(target) {
    cancel();
    root = target;
    const epoch = serial;
    try {
      data = await api("/api/v1/network");
      formRevision = data.revision;
      if (!active(epoch)) return;
      root.innerHTML = `<div class="linking-grid"><section class="option-section"><div class="linking-heading"><h3>Vincula tu taller</h3><span class="tag" id="linkStatus"></span></div><p class="notice">Conecta el móvil o portátil a la misma LAN. El QR abre la interfaz web adaptable y el acceso utiliza tus credenciales.</p><label class="field"><span>Dirección del QR</span><select id="linkTarget" aria-label="Dirección del QR"></select></label><div class="linking-qr"><img id="linkQr" alt="QR de acceso a ProjectBench" width="240" height="240"></div><label class="field"><span>URL de acceso</span><input id="linkUrl" readonly aria-label="URL de acceso"></label><div class="actions linking-actions"><button class="button primary" type="button" id="linkCopy">Copiar URL</button><a class="button" id="linkQrDownload" download="ProjectBench-vinculacion.svg">Descargar QR</a><button type="button" class="button" id="linkRefresh">Actualizar</button></div><p class="notice" id="linkHint"></p></section><div class="option-panel"><section class="option-section"><h3>Acceso desde otros dispositivos</h3>${data.can_manage ? `<form id="networkForm" class="form-grid"><label class="check-field field full"><input id="networkEnabled" type="checkbox" ${data.enabled ? "checked" : ""}>Activar el acceso en la red local</label><label class="field"><span>Usuario remoto</span><input id="networkUsername" value="${esc(data.username)}" required pattern="[A-Za-z0-9._-]{1,60}" autocomplete="username"></label><label class="field"><span>${data.has_password ? "Nueva contraseña (opcional)" : "Contraseña remota"}</span><input id="networkPassword" type="password" minlength="12" maxlength="256" autocomplete="new-password"></label><label class="field full"><span>Repetir contraseña</span><input id="networkPasswordAgain" type="password" maxlength="256" autocomplete="new-password"></label><p class="notice field full">Mínimo 12 caracteres. La contraseña se guarda como una huella protegida. El QR contiene únicamente la URL.</p><button class="button" type="submit">Revisar vinculación</button></form><div id="networkReview" class="review-box" hidden></div>` : `<p class="notice">${data.external_configuration ? "Las credenciales de este arranque se gestionan mediante variables de entorno." : "Abre esta pestaña desde 127.0.0.1 en el PC servidor para configurar el acceso."}</p>`}<p class="notice">${data.transport === "https" ? "Conexión HTTPS." : "Acceso HTTP en tu red de confianza; el tráfico no está cifrado."} El PC servidor debe permanecer encendido.</p></section><section class="option-section"><h3>ProjectBench.lan y DHCP</h3><p class="notice">En el DNS de tu RPi5 (core.lan), crea un registro A llamado <strong>ProjectBench.lan</strong> que apunte a la IP de este PC en la red del taller. Reserva esa IP en el servidor DHCP que gestiona esa red.</p><p class="notice">DHCP puede seguir activo. La reserva mantiene la dirección; el DNS permite usar el mismo nombre desde móvil y portátil. Como alternativa, el nombre .local se actualiza al detectar cambios de IP.</p><h4>Direcciones actuales del servidor</h4><div id="linkAddresses"></div><p class="notice">Todos los clientes deben usar el DNS de core.lan. Si no conecta, revisa el permiso de ProjectBench en el firewall de Windows para redes privadas y el aislamiento de la Wi-Fi de invitados.</p></section></div></div>`;
      updateLinks();
      root.querySelector("#linkTarget").onchange = (event) => {
        selection = event.target.value;
        updateLinks();
      };
      root.querySelector("#linkRefresh").onclick = () => {
        clearTimeout(timer);
        refresh(epoch);
      };
      root.querySelector("#linkCopy").onclick = async () => {
        const input = root.querySelector("#linkUrl");
        try {
          if (navigator.clipboard?.writeText)
            await navigator.clipboard.writeText(input.value);
          else {
            input.select();
            if (!document.execCommand("copy")) throw new Error();
          }
          feedback("URL copiada.");
        } catch {
          input.select();
          feedback("URL seleccionada. Puedes copiarla manualmente.");
        }
      };
      const form = root.querySelector("#networkForm");
      if (form) {
        form.oninput = () => {
          pending = null;
          root.querySelector("#networkReview").hidden = true;
        };
        form.onsubmit = async (event) => {
          event.preventDefault();
          const submit = form.querySelector('button[type="submit"]');
          submit.disabled = true;
          try {
            const password = root.querySelector("#networkPassword").value;
            if (password !== root.querySelector("#networkPasswordAgain").value)
              throw new Error("Las contraseñas no coinciden.");
            const change = {
              expected_revision: formRevision,
              enabled: root.querySelector("#networkEnabled").checked,
              username: root.querySelector("#networkUsername").value,
            };
            if (password) change.password = password;
            const preview = await api("/api/v1/network/preview", {
              method: "POST",
              body: change,
            });
            if (!active(epoch)) return;
            pending = { change, token: preview.confirmation_token };
            const review = root.querySelector("#networkReview");
            review.hidden = false;
            review.innerHTML = `<strong>${preview.plan.enabled ? "Activar acceso desde tu LAN" : "Desactivar acceso desde la LAN"}</strong><p>Usuario: ${esc(preview.plan.username)}. ${preview.plan.password_changed ? "Se actualizará la contraseña." : "Se conserva la contraseña guardada."}</p><p>${preview.plan.restart_required ? (data.managed ? "El servicio se reiniciará automáticamente. La web recuperará la conexión." : "Guarda y reinicia ProjectBench para aplicar la escucha de red.") : "El cambio de credenciales se aplica al confirmar."}</p><button class="button primary" id="networkConfirm" type="button">Confirmar vinculación</button>`;
            review.querySelector("#networkConfirm").onclick = () =>
              apply(epoch);
          } catch (error) {
            feedback(error.message, true);
          } finally {
            submit.disabled = false;
          }
        };
      }
      timer = setTimeout(() => refresh(epoch), 15000);
    } catch (error) {
      if (active(epoch)) {
        root.textContent = error.message;
      }
    }
  }
  async function apply(epoch) {
    if (!pending) return;
    const button = root.querySelector("#networkConfirm");
    button.disabled = true;
    const request = pending;
    pending = null;
    try {
      const result = await api("/api/v1/network", {
        method: "PUT",
        body: request.change,
        headers: { "X-Confirmation-Token": request.token },
      });
      request.change.password = undefined;
      formRevision = request.change.expected_revision + 1;
      if (!active(epoch)) return;
      root.querySelector("#networkPassword").value = "";
      root.querySelector("#networkPasswordAgain").value = "";
      root.querySelector("#networkReview").hidden = true;
      feedback(
        result.restart_required
          ? result.managed
            ? "Vinculación guardada. El servicio está reiniciándose; espera unos segundos y pulsa Actualizar."
            : "Vinculación guardada. Reinicia ProjectBench para aplicar el acceso LAN."
          : "Vinculación guardada.",
      );
      clearTimeout(timer);
      timer = setTimeout(() => refresh(epoch), 8000);
    } catch (error) {
      if (active(epoch)) feedback(error.message, true);
    } finally {
      request.change.password = undefined;
      if (button.isConnected) button.disabled = false;
    }
  }
  return { render, cancel };
};
