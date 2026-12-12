window.createAccountManager = function ({ api, esc, view, toast }) {
  let session = null, serial = 0, pairingExpiry = null;
  const can = (action) => session?.capabilities.includes(action) || false;
  const field = (name, title, value = "", type = "text", extra = "") => `<label class="field"><span>${title}</span><input name="${name}" type="${type}" value="${esc(value)}" ${extra}></label>`;
  const message = (root, text, error = false) => {
    const target = root.querySelector('[data-feedback]');
    if (target) { target.textContent = text; target.setAttribute('role', error ? 'alert' : 'status'); }
  };
  const wrap = (title, body) => `<section class="heading"><div><div class="eyebrow">CUENTA Y ACCESO</div><h1>${title}</h1></div></section><section class="card"><div class="card-body">${body}<p data-feedback role="status"></p></div></section>`;
  const values = (form) => Object.fromEntries(new FormData(form));
  const bind = (root, selector, handler) => {
    root.querySelector(selector)?.addEventListener('submit', async (event) => {
      event.preventDefault(); const submit = event.submitter; if (submit) submit.disabled = true;
      try { await handler(values(event.target), event.target); }
      catch (error) { message(root, error.message, true); }
      finally { if (submit?.isConnected) submit.disabled = false; }
    });
  };
  async function refresh() { session = await api('/api/v1/auth/session'); return session; }
  function loginScreen(root = view()) {
    document.title = 'Iniciar sesión · ProjectBench';
    const crumb = document.getElementById('crumb'); if (crumb) crumb.textContent = 'Iniciar sesión';
    root.setAttribute('aria-busy','false');
    root.innerHTML = wrap('Iniciar sesión', `<form id="accountLogin" class="form-grid">${field('username','Usuario','','text','required maxlength="60" autocomplete="username"')}${field('password','Contraseña','','password','required maxlength="256" autocomplete="current-password"')}<button class="button primary" type="submit">Entrar</button></form><p class="notice">Las cuentas personales tienen sesiones independientes. El acceso local de confianza y la vinculación de red se mantienen separados.</p>${session?.local_connection ? '<button class="button" id="accountLocalOwner">Usar el acceso local de confianza</button>' : ''}`);
    const localOwner = root.querySelector('#accountLocalOwner');
    if (session?.local_connection && localOwner) localOwner.onclick = async () => {
      try { await api('/api/v1/auth/logout', {method:'POST'}); location.hash='#resumen'; location.reload(); }
      catch(error) { message(root,error.message,true); }
    };
    bind(root, '#accountLogin', async (body) => {
      await api('/api/v1/auth/login', { method:'POST', body });
      location.hash = '#cuenta'; location.reload();
    });
  }
  async function start() {
    await refresh();
    if (location.hash.startsWith('#vincular/')) {
      const token = location.hash.slice('#vincular/'.length);
      history.replaceState(null, '', location.pathname + '#cuenta');
      const root = view();
      root.innerHTML = wrap('Vincular este navegador', '<p>Se abrirá una sesión independiente en la cuenta que generó el enlace. El código caduca en dos minutos y solo sirve una vez.</p><button id="redeemAccount" class="button primary">Vincular este navegador</button><p><a href="#acceso">Entrar con otra cuenta</a></p>');
      root.querySelector('#redeemAccount').onclick = async (event) => {
        event.target.disabled = true;
        try { await api('/api/v1/auth/redeem', {method:'POST',body:{token,label:'Navegador vinculado'}}); location.reload(); }
        catch (error) { message(root,error.message,true); }
      };
      return false;
    }
    if (!session.authenticated || location.hash === '#acceso') { loginScreen(); return false; }
    return true;
  }
  async function render(root, page) {
    const renderId = ++serial;
    clearTimeout(pairingExpiry);
    root.innerHTML = wrap('Cuenta y acceso', '<p>Cargando…</p>');
    try {
      await refresh();
      if (renderId !== serial || !root.isConnected) return;
      if (page === 'acceso') { loginScreen(root); return; }
      if (page === 'cuentas') {
        if (!can('account.manage')) throw new Error('No tienes permiso para administrar cuentas.');
        const users = await api('/api/v1/accounts');
        if (renderId !== serial) return;
        root.innerHTML = wrap('Cuentas', `<p>El nombre de usuario es único; el nickname no modifica la identidad ni los permisos. Un número menor da mayor acceso.</p><div class="table-wrap"><table class="data-table"><thead><tr><th>Usuario</th><th>Nickname</th><th>Nivel</th><th>Estado</th><th></th></tr></thead><tbody>${users.map(u=>`<tr><td>${esc(u.username)}</td><td>${esc(u.nickname)}</td><td>${u.level_access}</td><td>${u.active?'Activa':'Desactivada'}</td><td><button class="button small" data-edit-user="${u.id}">Editar</button></td></tr>`).join('')}</tbody></table></div><h2>Crear cuenta</h2><form id="accountCreate" class="form-grid">${field('username','Usuario','','text','required pattern="[A-Za-z0-9._-]{1,60}" autocomplete="off"')}${field('nickname','Nickname','','text','required maxlength="100"')}${field('password','Contraseña inicial','','password','required minlength="12" maxlength="256" autocomplete="new-password"')}${field('level_access','Nivel de acceso',0,'number','required min="0" max="255" step="1"')}<button class="button primary" type="submit">Crear cuenta</button></form><div id="accountEditor"></div>`);
        bind(root,'#accountCreate',async body=>{
          body.level_access=Number(body.level_access); await api('/api/v1/accounts',{method:'POST',body}); await render(root,page);
        });
        root.querySelectorAll('[data-edit-user]').forEach(button=>button.onclick=()=>{
          const user=users.find(u=>u.id===button.dataset.editUser), editor=root.querySelector('#accountEditor');
          editor.innerHTML=`<h2>Editar ${esc(user.username)}</h2><form id="accountEdit" class="form-grid">${field('username','Usuario',user.username,'text','required pattern="[A-Za-z0-9._-]{1,60}"')}${field('nickname','Nickname',user.nickname,'text','required maxlength="100"')}${field('level_access','Nivel de acceso',user.level_access,'number','required min="0" max="255" step="1"')}${field('password','Restablecer contraseña (opcional)','','password','minlength="12" maxlength="256" autocomplete="new-password"')}<label class="check-field"><input name="active" type="checkbox" ${user.active?'checked':''}>Cuenta activa</label><p class="notice">Cambiar contraseña, nivel o desactivar la cuenta revoca sus sesiones y enlaces pendientes. La última cuenta activa de nivel 0 está protegida.</p><button class="button primary" type="submit">Guardar cuenta</button></form>`;
          bind(root,'#accountEdit',async (body,form)=>{
            body.expected_revision=user.revision; body.level_access=Number(body.level_access); body.active=form.elements.active.checked;
            if(!body.password) delete body.password;
            await api('/api/v1/accounts/'+user.id,{method:'PATCH',body}); await render(root,page);
          });
        });
      } else if (page === 'permisos') {
        if(!can('permission.manage')) throw new Error('No tienes permiso para administrar niveles.');
        const data=await api('/api/v1/permissions');
        if(renderId!==serial)return;
        root.innerHTML=wrap('Permisos',`<p>Una cuenta activa con nivel N puede ejecutar una acción cuyo umbral sea igual o mayor que N. El nivel 0 conserva acceso completo. Los cambios se aplican también a las peticiones directas a la API.</p><h2>Transición del acceso LAN</h2><form id="legacyPolicy"><label class="check-field"><input name="enabled" type="checkbox" ${data.legacy_basic?'checked':''}>Permitir credencial LAN compartida heredada</label><p class="notice">Esta credencial concede acceso completo sin cuenta personal. Desactívala después de crear y comprobar una cuenta de nivel 0 para que la LAN use exclusivamente sesiones personales. No desactiva la conectividad ni el acceso local de confianza.</p><button class="button" type="submit">Guardar política LAN</button></form><h2>Niveles</h2>${data.levels.map(l=>`<div class="simple-row"><span>${l.level} · ${esc(l.name)}</span>${l.level === 0 ? '<small>Protegido</small>' : `<form class="inline-form" data-rename-level="${l.level}">${field('name','Nombre',l.name,'text','required maxlength="100"')}<button class="button small" type="submit">Renombrar</button></form><button class="button small" data-delete-level="${l.level}">Eliminar nivel sin uso</button>`}</div>`).join('')}<form id="levelCreate" class="inline-form">${field('level','Número','','number','required min="1" max="255" step="1"')}${field('name','Nombre','','text','required maxlength="100"')}<button class="button" type="submit">Añadir nivel</button></form><h2>Requisitos por acción</h2>${data.actions.map(a=>`<form class="permission-row simple-row" data-permission="${a.action}"><div class="row-main"><strong>${esc(a.label)}</strong><small>${a.action}</small></div><label>Nivel máximo <select name="level" aria-label="Nivel máximo para ${esc(a.label)}">${data.levels.map(l=>`<option value="${l.level}" ${l.level===a.level?'selected':''}>${l.level} · ${esc(l.name)}</option>`).join('')}</select></label><button class="button small" type="submit">Guardar</button></form>`).join('')}`);
        bind(root,'#legacyPolicy',async (body,form)=>{
          await api('/api/v1/permissions/legacy',{method:'PUT',body:{enabled:form.elements.enabled.checked}});message(root,'Política LAN guardada.');
        });
        root.querySelectorAll('[data-rename-level]').forEach(form=>form.onsubmit=async event=>{
          event.preventDefault();
          try {const level=Number(form.dataset.renameLevel);await api('/api/v1/permissions/levels/'+level,{method:'PUT',body:{level,name:form.elements.name.value}});await render(root,page);}
          catch(error){message(root,error.message,true);}
        });
        root.querySelectorAll('[data-delete-level]').forEach(button=>button.onclick=async()=>{
          try{await api('/api/v1/permissions/levels/'+button.dataset.deleteLevel,{method:'DELETE'});await render(root,page);}
          catch(error){message(root,error.message,true);}
        });
        bind(root,'#levelCreate',async body=>{body.level=Number(body.level);await api('/api/v1/permissions/levels',{method:'POST',body});await render(root,page);});
        root.querySelectorAll('[data-permission]').forEach(form=>form.onsubmit=async event=>{
          event.preventDefault();const button=form.querySelector('button');button.disabled=true;
          try {await api('/api/v1/permissions/actions/'+form.dataset.permission,{method:'PUT',body:{level:Number(form.elements.level.value)}});message(root,'Requisito guardado.');}
          catch(error){message(root,error.message,true);}finally{button.disabled=false;}
        });
      } else {
        const user=session.user;
        if(!user){
          root.innerHTML=wrap('Cuenta actual',`<p>${session.trusted_local?'Acceso local de confianza del equipo servidor.':'Acceso LAN heredado mediante credenciales compartidas.'} No representa una cuenta personal.</p><p><a class="button" href="#acceso">Iniciar sesión con una cuenta</a></p>${can('account.manage')?'<p><a href="#cuentas">Administrar cuentas</a></p>':''}`);return;
        }
        const devices=await api('/api/v1/auth/devices');
        if(renderId!==serial)return;
        root.innerHTML=wrap('Mi cuenta',`<p>Usuario: <strong>${esc(user.username)}</strong> · Nivel ${user.level_access}</p><p><small>ID estable: ${user.id}</small></p><form id="profileEdit" class="form-grid">${field('nickname','Nickname',user.nickname,'text','required maxlength="100"')}${field('current_password','Contraseña actual (para cambiarla)','','password','maxlength="256" autocomplete="current-password"')}${field('password','Nueva contraseña (opcional)','','password','minlength="12" maxlength="256" autocomplete="new-password"')}<button class="button primary" type="submit">Guardar mis datos</button></form><h2>Dispositivos y sesiones</h2>${devices.map(d=>`<div class="simple-row"><div class="row-main"><strong>${esc(d.label)}${d.id===user.session_id?' · sesión actual':''}</strong><small>Caduca: ${esc(new Date(d.expires*1000).toLocaleString())}</small></div><button class="button small" data-revoke-session="${d.id}">Revocar</button></div>`).join('')}<button class="button" id="accountPair">Vincular otro navegador</button><div id="accountPairing"></div><p><button class="button" id="accountLogout">Cerrar mi sesión</button></p>`);
        bind(root,'#profileEdit',async body=>{
          body.expected_revision=user.revision;if(!body.password){delete body.password;delete body.current_password;}
          await api('/api/v1/auth/profile',{method:'PATCH',body});if(body.password)location.reload();else await render(root,page);
        });
        root.querySelector('#accountLogout').onclick=async()=>{await api('/api/v1/auth/logout',{method:'POST'});location.reload();};
        root.querySelectorAll('[data-revoke-session]').forEach(button=>button.onclick=async()=>{
          try{await api('/api/v1/auth/devices/'+button.dataset.revokeSession,{method:'DELETE'});if(button.dataset.revokeSession===user.session_id)location.reload();else await render(root,page);}
          catch(error){message(root,error.message,true);}
        });
        root.querySelector('#accountPair').onclick=async()=>{
          try{const pair=await api('/api/v1/auth/pair',{method:'POST'});const box=root.querySelector('#accountPairing');box.innerHTML=`<p>Enlace de un solo uso, válido durante dos minutos. Comparte únicamente con el navegador que deseas vincular. La conectividad depende de Settings → Vinculación.</p><img width="240" height="240" alt="QR temporal para vincular la cuenta"><p><a href="${esc(pair.url)}">Abrir enlace de vinculación</a></p>`;box.querySelector('img').src='data:image/svg+xml;base64,'+pair.qr_base64;clearTimeout(pairingExpiry);pairingExpiry=setTimeout(()=>{if(box.isConnected)box.textContent='El enlace ha caducado. Genera uno nuevo para vincular otro navegador.';},pair.expires_in*1000);}
          catch(error){message(root,error.message,true);}
        };
      }
    } catch(error) {if(renderId===serial)root.innerHTML=wrap('Cuenta y acceso',`<p role="alert">${esc(error.message)}</p><a href="#cuenta">Mi cuenta</a> · <a href="#acceso">Iniciar sesión</a>`);}
  }
  return {start,render,can,refresh,loginScreen,
    authenticated:()=>Boolean(session?.authenticated),
    async optional(action,fn,fallback){if(!can(action))return fallback;try{return await fn();}catch(error){if(error.status===403){await refresh();return fallback;}throw error;}},
    async expired(){await refresh();if(!session.authenticated)loginScreen();},
  };
};
