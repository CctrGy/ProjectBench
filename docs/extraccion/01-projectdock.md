# Extracción técnica de ProjectDock

Revisión estática del 8 de diciembre de 2026. Se distinguen formatos observados de adaptaciones propuestas. Las referencias son rutas internas de la fuente y líneas de la copia revisada.

## Formatos observados

### PD01 · Catálogo de proyectos

Ubicación: `projects.db; JSON`.

Productores o constructores: `src/projectdock/storage.py:115` · `register`; `src/projectdock/storage.py:143` · `change_catalog`

Lectores: `src/projectdock/storage.py:101` · `catalog`; `src/projectdock/storage.py:107` · `validate_catalog`; `src/projectdock/storage.py:130` · `resolve_project`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| schema | integer | 1 | Formato admitido 1; separado de versión del producto. |
| projects | array de objetos | obligatorio | Cada fila conserva name, path, project_id e instance_id no vacíos. |
| projects[].name | string | obligatorio | Alias visible, puede resultar ambiguo. |
| projects[].path | string | obligatorio | Ruta de carpeta; registro usa ruta resuelta. |
| projects[].project_id | string | obligatorio | Identidad lógica del proyecto. |
| projects[].instance_id | string | obligatorio | Identidad de la copia local. |

- Es JSON aunque el nombre termine en .db. Escritura por reemplazo atómico y bloqueo del catálogo.
- resolve_project compara nombre e instance_id; el texto de ayuda que menciona ID no equivale a buscar directamente project_id.
- Una ruta desaparecida puede recuperarse al registrar la misma instance_id en otra ruta; una copia coexistente recibe otra instance_id.

### PD02 · Manifiesto local de proyecto

Ubicación: `.project/project.json`.

Productores o constructores: `src/projectdock/project.py:83` · `initialize`

Lectores: `src/projectdock/project.py:27` · `load`; `src/projectdock/validation.py:50` · `project`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| schema | integer | 1 | Validación exige valor 1; no valida tipo exacto con type(...). |
| id, instance_id | strings | obligatorios | Identidades del proyecto y de la copia, UUID al crear. |
| name | string | obligatorio | Texto no vacío; no se exige nombre técnico de receta. |
| languages | array de strings | obligatorio, no vacío | Detección por archivos, sin ejecutar fuentes. |
| default_action | string | start o vacío | Nombre de receta; puede quedar vacío si no hay arranque conocido. |
| default_profile | string | development | Nombre técnico; el archivo debe existir al planificar. |
| python | string | python | Ruta explícita prevalece; con python busca .venv, .venv311 y PATH. |
| tools | object | obligatorio, inicial {} | Configuraciones por herramienta; ver PD07. |
| environment | object | opcional {} | Variables de entorno; capas se resuelven al planificar. |
| logs | object | keep_runs=100 | max_bytes_per_run usado con defecto de 10 MiB; positivos si presentes. |
| trusted | boolean de intención | false al crear | No concede autorización; la confianza real es local externa. |
| portability | string | system-dependent | Descriptivo; no prueba portabilidad. |
| version | string | vacío | Sin contrato de versión uint8; requiere nuevo formato/conversión explícita. |
| launcher_version | string | versión de ProjectDock | Independiente de versión del proyecto y de schema. |

- El validador acepta campos adicionales; no convierte el documento a un objeto canónico cerrado.
- initialize conserva configuración existente; crea recetas por detección. El caso LANCTL es específico y debe separarse en una plantilla/adaptador.

### PD03 · Receta ejecutable o grupo

Ubicación: `.project/recipes/*.json`.

Productores o constructores: `src/projectdock/project.py:52` · `save_recipe`; `src/projectdock/project.py:68` · `enable_tool`

Lectores: `src/projectdock/validation.py:71` · `recipe`; `src/projectdock/engine.py:106` · `plan`; `src/projectdock/engine.py:356` · `run`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| name | string técnico | opcional, nombre del archivo | No reservado; caracteres alfanuméricos, guion y guion bajo. |
| command | array de strings | obligatorio para hoja | No vacío; argumentos estructurados, sin shell implícito. |
| steps | array de strings | obligatorio para grupo | No vacío; incompatible con command no vacío. |
| mode | enum | sequence | sequence o parallel; válido para grupo. |
| args | array de strings | [] | Perfil puede reemplazar; argumentos extra se añaden o sustituyen según opción. |
| cwd | string | {root} | Resuelto a directorio existente; ruta relativa se refiere a raíz. |
| environment | object | {} | Sobrescribe entorno del proyecto antes de aplicar el perfil. |
| instance | enum | block | block o allow para instancias de la misma acción. |
| resources | array de nombres | [] | Exclusión por recursos dentro del mismo proyecto. |
| timeout | número finito | 0 | Segundos >=0; cero desactiva límite. |
| io | enum | captured | captured o inherit; el motor admite interactive como compatibilidad si no hay io. |
| interactive | boolean | opcional | Con true y sin io el motor hereda terminal; no equivale a PTY web. |
| tool | string | opcional | El plan exige habilitación de la herramienta; no validado específicamente en recipe(). |
| lua | string ruta | opcional | El motor restringe a .project/rules y exige autorización. |
| options | object | {} | Esquemas de opciones por nombre; ver PD04. |

- preflight revisa existencia y ciclos del grafo antes de lanzar; las hojas se resuelven al ejecutarlas porque un paso previo puede preparar su entorno.
- Secuencia detiene al fallar; paralelo usa hasta 16 workers y solicita cancelación. No hay transacción de efectos externos del grupo.
- Metacaracteres CMD/BAT se rechazan al planificar en Windows.

### PD04 · Opción tipada de receta

Ubicación: `recipe.options.<nombre>`.

Productores o constructores: Declaración/entrada externa; no hay escritor separado identificado.

Lectores: `src/projectdock/validation.py:71` · `recipe`; `src/projectdock/engine.py:106` · `plan`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| type | enum | string | string, integer o boolean; comprobación exacta de tipo al planificar. |
| flag | string | -- seguido del nombre | Debe empezar por guion y no duplicarse entre opciones. |
| default | valor según type | opcional | Valores predeterminados antes de perfil y CLI. |
| required | valor de verdad | opcional | Si falta el valor, el plan emite error cuando es requerido. |
| choices | array | opcional | Validador comprueba array; motor comprueba pertenencia del valor. |
| conflicts | array de nombres | [] | Los nombres deben existir; el motor comprueba valores activados. |

- Prioridad observada: default, perfil, CLI. Las flags tipadas no deben repetirse en args de perfil/receta.
- La comparación de conflictos usa False/None; revisar el caso de entero 0 al definir el contrato nuevo.

### PD05 · Perfil

Ubicación: `.project/profiles/*.json`.

Productores o constructores: `src/projectdock/project.py:83` · `initialize`

Lectores: `src/projectdock/validation.py:122` · `profile`; `src/projectdock/engine.py:106` · `plan`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| environment | object | {} | Última capa de entorno. |
| args | object receta -> array strings | {} | Sustituye la lista args de la receta. |
| tools | object herramienta -> configuración | {} | Ajusta valores por herramienta, conservando el resto. |
| options | object receta -> object | {} | Valores tipados que sobrescriben los defaults. |

- El validador comprueba estructura; opciones inexistentes y tipos finales se rechazan en el plan.

### PD06 · Conector declarativo

Ubicación: `BUILTINS, configuración compartida o .project/connectors/*.json`.

Productores o constructores: `src/projectdock/project.py:42` · `available_connectors`

Lectores: `src/projectdock/validation.py:135` · `connector`; `src/projectdock/project.py:68` · `enable_tool`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| languages | array strings | obligatorio no vacío | [*] permite cualquier lenguaje. |
| executable | string | obligatorio | Puede estar vacío en extensión todavía sin configurar. |
| recipes | object nombre -> command | {} | Cada entrada se valida como receta hoja. |
| description | string | opcional observado | Informativo; no validado específicamente. |

- Orden: incorporados < compartidos < locales; se sustituyen definiciones por nombre.
- Habilitar crea recetas faltantes y no instala la herramienta. Deshabilitar conserva las recetas.

### PD07 · Configuración de herramienta

Ubicación: `project.tools.<nombre> o profile.tools.<nombre>`.

Productores o constructores: `src/projectdock/project.py:68` · `enable_tool`

Lectores: `src/projectdock/validation.py:37` · `tools`; `src/projectdock/engine.py:66` · `expand`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| enabled | boolean | opcional | El motor lo necesita verdadero para resolver tool. |
| executable | string | opcional | Ruta/nombre con {root} o {python}; vacío produce error al usar. |
| priority | enum | local-first | local-first, global-first o manual. |

- Búsqueda local bajo .project/tools/NOMBRE; global usa PATH del entorno resuelto. manual usa ruta absoluta o relativa a raíz.

### PD08 · Preferencia de catálogo

Ubicación: `settings.json fuera del proyecto`.

Productores o constructores: `src/projectdock/storage.py:143` · `change_catalog`

Lectores: `src/projectdock/storage.py:91` · `catalog_path`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| catalog | string ruta | opcional | Default Documents/ProjectDock/projects.db; PROJECTDOCK_CATALOG prevalece. |

- PROJECTDOCK_HOME cambia directorio de settings/trust/conectores; no se debe trasladar directamente a la configuración de ProjectBench.

### PD09 · Autorizaciones locales

Ubicación: `trust.json fuera del proyecto`.

Productores o constructores: `src/projectdock/engine.py:40` · `grant_trust`

Lectores: `src/projectdock/engine.py:49` · `require_trust`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| <ruta absoluta> | string digest SHA256 | entrada por proyecto | Hash de manifiesto sin trusted, recetas, perfiles, reglas, scripts y conectores locales/compartidos. |

- No es login web ni autorización remota. No fija binarios externos ni código del proyecto y no elimina carreras entre comprobación y ejecución.

### PD10 · Plan de ejecución y proyección pública

Ubicación: `objeto en memoria`.

Productores o constructores: `src/projectdock/engine.py:106` · `plan`; `src/projectdock/engine.py:245` · `public_plan`

Lectores: `src/projectdock/engine.py:356` · `run`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| action, profile | strings | siempre | Identifican receta y perfil elegidos. |
| command, cwd | array strings y string | hojas | Comando y directorio resueltos. |
| environment | object | interno en hojas | Entorno completo; no exportar como respuesta pública. |
| secrets | array strings | interno en hojas | Valores usados para redacción; no exponer. |
| recipe | object | interno | Receta expandida para control de ejecución. |
| steps, mode | array strings y enum | grupos | Plan de composición sin comando hoja. |

- public_plan solo conserva action, profile, command, cwd, steps y mode; redacta valores de secretos. No publicar el plan interno.

### PD11 · Estado y resultado de ejecución

Ubicación: `.project/state/ID.json y .project/logs/ID.json`.

Productores o constructores: `src/projectdock/engine.py:356` · `run`

Lectores: `src/projectdock/engine.py:305` · `stop`; `src/projectdock/project.py:148` · `generate_launcher`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| id, action, profile | strings | siempre | ID aleatorio por ejecución y nombres. |
| resources | array strings | [] | Recursos reclamados durante ejecución. |
| status | enum | STARTING | STARTING, RUNNING, STOPPED, EXITED o FAILED. |
| pid, created | integer y número | siempre | PID y tiempo de creación del supervisor; evita reutilización de PID. |
| started | string datetime UTC | siempre | Marca de inicio; duración se mide por reloj monotónico. |
| child_pid | integer | tras Popen | Proceso hijo, si se creó. |
| reason | string | opcional | cancelled, timeout o error redactado. |
| exit_code | integer | al finalizar | 0 éxito, 124 timeout, 130 cancelación o código externo. |
| duration | número segundos | al finalizar | Redondeado a 3 decimales; no hay finished explícito. |

- Salida textual separada en ID.log. Retención por logs.keep_runs y límite de bytes UTF-8.
- STOPPED solo se asigna a código 130; timeout termina como FAILED. Captured combina stdout/stderr; inherit no captura la sesión.

### PD12 · Solicitud de parada

Ubicación: `.project/state/ID.stop`.

Productores o constructores: `src/projectdock/engine.py:305` · `stop`

Lectores: `src/projectdock/engine.py:356` · `run`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| stop | boolean | true | La existencia de este archivo es la señal leída por el supervisor. |

- El motor no necesita inspeccionar el valor para detectar parada; elimina la señal al finalizar.

### PD13 · Marcador de lanzador

Ubicación: `.project/launcher.json`.

Productores o constructores: `src/projectdock/project.py:148` · `generate_launcher`

Lectores: `src/projectdock/project.py:148` · `generate_launcher`; `src/projectdock/cli.py:20` · `delegate`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| version | string | versión del runtime | Independiente de producto y esquema. |
| engine | string ruta | .project/runtime/ProjectDock.exe | Referencia descriptiva; launcher.py usa ruta fija. |
| sha256 | string | al generar | Hash de run.exe propio para no reemplazar otro binario. |

- Generación prepara staging, conserva runtime previo y revierte fallos de metadatos. Requiere distribución compilada. No trasplantar el runtime Tkinter al servidor web sin rediseño.

### PD14 · Intercambio con worker Lua

Ubicación: `stdin/stdout JSON del subproceso`.

Productores o constructores: `src/projectdock/engine.py:106` · `plan`

Lectores: `src/projectdock/engine.py:257` · `lua_worker`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| source | string código | entrada | Regla local autorizada. |
| context | object | entrada | system, profile, options y args. |
| resultado | array strings | salida | Nuevos argumentos; el padre comprueba tipo de lista y elementos. |

- Worker con límite de 3 segundos y memoria Lua 8 MiB; se retiran bibliotecas de acceso externo. Es un mecanismo observado, no una certificación de sandbox.

### PD15 · Informe de migración

Ubicación: `objeto JSON, solo lectura`.

Productores o constructores: `src/projectdock/migration.py:9` · `preview`

Lectores: `src/projectdock/cli.py:90` · `main`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| root, read_only, languages, configured | string, bool, array, bool | siempre | Carpeta y situación de adopción. |
| wrappers | array objetos | [] | file, sha256, decision para run.cmd/bat/ps1/exe existentes. |
| gitignore_suggested, gitignore_note | array y string | siempre | Sugerencias literales; no evalúa reglas completas Git. |
| checks | array strings | siempre | Comprobaciones de compatibilidad pendientes. |

- No escribe manifiestos, no ejecuta scripts ni elimina wrappers.

## Utilidades y contratos agrupados

### U01 · JSON y bloqueo

Fuentes: `src/projectdock/storage.py:17` · `read_json`; `src/projectdock/storage.py:28` · `write_json`; `src/projectdock/storage.py:43` · `lock`

- **Entradas:** Path y valor/default
- **Salidas:** Objeto JSON; escritura sin retorno; context manager
- **Efectos:** Lectura, mkdir, temporal, fsync, replace y bloqueo OS hasta 10 s
- **Errores y límites:** DockError por JSON inválido/no finito, I/O u ocupado
- **Dependencias:** stdlib; msvcrt/fcntl
- **Adaptación propuesta:** Adaptar a configuración/importación; SQLite será dueño de los registros del taller.

### U02 · Catálogo e identidad

Fuentes: `src/projectdock/storage.py:78` · `documents`; `src/projectdock/storage.py:86` · `settings_path`; `src/projectdock/storage.py:91` · `catalog_path`; `src/projectdock/storage.py:101` · `catalog`; `src/projectdock/storage.py:107` · `validate_catalog`; `src/projectdock/storage.py:115` · `register`; `src/projectdock/storage.py:130` · `resolve_project`; `src/projectdock/storage.py:143` · `change_catalog`; `src/projectdock/storage.py:161` · `new_id`

- **Entradas:** Rutas, configuración e identificador/nombre
- **Salidas:** Catálogo/Path/UUID; registro por ruta o instance_id movida
- **Efectos:** Lee entorno y settings; escribe catálogo/settings bajo bloqueo de catálogo
- **Errores y límites:** No encontrado, ambiguo, desconectado, catálogo inválido, destino existente
- **Dependencias:** stdlib Windows shell32 y JSON
- **Adaptación propuesta:** Adaptar IDs y resolución a repositorios SQLite; conservar importador de catálogo.

### U03 · Validación

Fuentes: `src/projectdock/validation.py:10` · `mapping`; `src/projectdock/validation.py:16` · `strings`; `src/projectdock/validation.py:21` · `name`; `src/projectdock/validation.py:28` · `environment`; `src/projectdock/validation.py:37` · `tools`; `src/projectdock/validation.py:50` · `project`; `src/projectdock/validation.py:71` · `recipe`; `src/projectdock/validation.py:122` · `profile`; `src/projectdock/validation.py:135` · `connector`

- **Entradas:** Valores Python deserializados
- **Salidas:** Mismo objeto en validadores compuestos; helpers sin retorno
- **Efectos:** Sin escritura ni procesos
- **Errores y límites:** DockError de formato, nombres, opciones, conflictos o versión
- **Dependencias:** re, math, DockError
- **Adaptación propuesta:** Reutilizar reglas tras revisión; separar formato heredado y nuevo contrato versionado.

### U04 · Registro y recetas

Fuentes: `src/projectdock/project.py:17` · `detect`; `src/projectdock/project.py:27` · `load`; `src/projectdock/project.py:31` · `recipes`; `src/projectdock/project.py:42` · `available_connectors`; `src/projectdock/project.py:52` · `save_recipe`; `src/projectdock/project.py:68` · `enable_tool`; `src/projectdock/project.py:83` · `initialize`

- **Entradas:** Carpeta, metadatos, receta/herramienta
- **Salidas:** Lenguajes, manifiesto, diccionarios; registro conservando existentes
- **Efectos:** Crea .project, recetas, perfiles y catálogo; detección no ejecuta
- **Errores y límites:** Carpeta inválida, receta duplicada, herramienta incompatible, configuración inválida
- **Dependencias:** storage, validation, conectores
- **Adaptación propuesta:** Adaptar por parte de proyecto. Separar heurísticas y caso LANCTL de la lógica común.

### U05 · Distribución de lanzador

Fuentes: `src/projectdock/project.py:148` · `generate_launcher`

- **Entradas:** Raíz y distribución portable de origen
- **Salidas:** Path de run.exe
- **Efectos:** Copia runtime; staging, hash y rollback; usa bloqueos y consulta procesos
- **Errores y límites:** Binarios ausentes, archivo ajeno/cambiado, ejecución activa, I/O
- **Dependencias:** shutil, tempfile, hashlib, psutil vía engine
- **Adaptación propuesta:** Conservar el patrón de actualización; decidir si un lanzador a servidor sustituye runtime por proyecto.

### U06 · Confianza local

Fuentes: `src/projectdock/engine.py:23` · `trust_digest`; `src/projectdock/engine.py:40` · `grant_trust`; `src/projectdock/engine.py:49` · `require_trust`

- **Entradas:** Raíz del proyecto
- **Salidas:** Hash o comprobación de autorización
- **Efectos:** Lee configuraciones; grant escribe trust.json bajo bloqueo
- **Errores y límites:** Configuración nueva/modificada o error I/O
- **Dependencias:** hashlib, JSON, storage
- **Adaptación propuesta:** Adaptar a confirmación del plan; no usar como autenticación de red.

### U07 · Planificación y resolución

Fuentes: `src/projectdock/engine.py:55` · `project_python`; `src/projectdock/engine.py:66` · `expand`; `src/projectdock/engine.py:106` · `plan`; `src/projectdock/engine.py:314` · `preflight`

- **Entradas:** Raíz, acción, perfil, extra args y políticas
- **Salidas:** Plan interno hoja/grupo; preflight sin retorno
- **Efectos:** Lee configs, entorno y ejecutables; Lua solo si se pide y autoriza
- **Errores y límites:** Herramienta/entorno ausente, ciclos, tipos/opciones/rutas inválidos
- **Dependencias:** project, validation, shutil, subprocess para Lua
- **Adaptación propuesta:** Base preferente del motor; separar resolver plan, efectos opcionales y respuesta pública.

### U08 · Redacción de datos

Fuentes: `src/projectdock/engine.py:238` · `redact`; `src/projectdock/engine.py:245` · `public_plan`

- **Entradas:** Texto/plan y valores de secretos
- **Salidas:** Texto/plan público filtrado
- **Efectos:** Transformación en memoria
- **Errores y límites:** No captura transformaciones de secretos desconocidas
- **Dependencias:** stdlib
- **Adaptación propuesta:** Adaptar para logs/API; nunca devolver environment ni secrets internos.

### U09 · Worker de reglas

Fuentes: `src/projectdock/engine.py:257` · `lua_worker`

- **Entradas:** JSON stdin con source y context
- **Salidas:** JSON stdout de argumentos
- **Efectos:** Ejecuta Lua en subproceso limitado por el padre
- **Errores y límites:** Error de regla/tipo o timeout manejado por padre
- **Dependencias:** lupa.lua54
- **Adaptación propuesta:** Conservar como función en evolución; revisar límites antes de habilitar en servicio web.

### U10 · Ciclo de ejecución

Fuentes: `src/projectdock/engine.py:275` · `process_alive`; `src/projectdock/engine.py:284` · `terminate_tree`; `src/projectdock/engine.py:305` · `stop`; `src/projectdock/engine.py:328` · `external_terminal`; `src/projectdock/engine.py:356` · `run`

- **Entradas:** Plan/receta, callbacks, cancel Event y recursos
- **Salidas:** Código de salida y registros
- **Efectos:** Procesos, logs/state, cancelación, timeout y retención
- **Errores y límites:** DockError, proceso ausente, conflictos de recurso/instancia
- **Dependencias:** psutil, ProcessTree, threads, subprocess
- **Adaptación propuesta:** Adaptar para supervisor del servicio; cerrar navegador no debe equivaler automáticamente a cerrar tareas.

### U11 · Árbol de procesos

Fuentes: `src/projectdock/processes.py:7` · `ProcessTree`

- **Entradas:** Popen
- **Salidas:** terminate/close sobre árbol propietario
- **Efectos:** Job Object Windows o grupo POSIX, fallback psutil
- **Errores y límites:** Ventana de carrera al asignar Job; errores de proceso
- **Dependencias:** ctypes, signal, engine
- **Adaptación propuesta:** Adaptar y validar con tareas de prueba; no duplicar esta lógica con hidden_process.

### U12 · Informe de adopción

Fuentes: `src/projectdock/migration.py:9` · `preview`

- **Entradas:** Carpeta existente
- **Salidas:** Informe PD15
- **Efectos:** Lectura y hashes, sin escritura
- **Errores y límites:** DockError si carpeta inexistente
- **Dependencias:** project.detect, hashlib
- **Adaptación propuesta:** Reutilizar enfoque para importación previsualizada de los tres originales.

### U13 · Adaptadores de interfaz

Fuentes: `src/projectdock/cli.py:16` · `print_json`; `src/projectdock/cli.py:20` · `delegate`; `src/projectdock/cli.py:27` · `execution_options`; `src/projectdock/cli.py:39` · `local`; `src/projectdock/cli.py:90` · `main`

- **Entradas:** Argumentos CLI o acciones de interfaz
- **Salidas:** Código de salida y proyección JSON
- **Efectos:** Puede delegar a launcher; invoca motor y GUI/TUI
- **Errores y límites:** Diagnóstico estándar en stderr, retorno 1
- **Dependencias:** argparse, subprocess, engine/project
- **Adaptación propuesta:** Conservar contratos y adaptar a API; Tkinter/TUI quedan como referencia de flujos.

### U14 · Ventana y TUI

Fuentes: `src/projectdock/gui.py:20` · `DockWindow`; `src/projectdock/gui.py:493` · `show`

- **Entradas:** Ventana/proyecto
- **Salidas:** Pantallas y edición de configuraciones
- **Efectos:** Colas/hilos, selector, escritura y motor; cierra sus tareas al cerrar ventana
- **Errores y límites:** guarded captura errores comunes; editor valida formatos conocidos
- **Dependencias:** tkinter, engine, storage
- **Adaptación propuesta:** Extraer casos de uso; sustituir presentación por web adaptable.

## Conectores y distribución

`connectors.py` declara 15 conectores: git, pytest, ruff, coverage, npm, dotnet, cargo, go, cmake, docker, adr, gource, github-actions, archify y tohub. Sus valores literales se conservan en el índice de conectores adjunto. Archify tiene ejecutable vacío y ninguna receta; requiere proveedor. Arduino y Java no tienen adaptador dedicado en este catálogo.

Dependencias declaradas en pyproject.toml: Python >=3.10, lupa >=2.2,<3 y psutil >=6,<8; Tkinter para GUI. requirements-build.txt fija versiones de empaquetado/pruebas del original, no requisitos nuevos de ProjectBench.

build.ps1 prepara entorno, instala dependencias, ejecuta pytest y construye ProjectDock, Launcher y entrada GUI con PyInstaller. package-release.ps1 genera Setup con Inno Setup, ZIP y SHA256SUMS. install.ps1 descarga una release, comprueba hash y ejecuta Setup por usuario. El .iss conserva un registro de la entrada PATH que añade. Son flujos auxiliares de distribución, no utilidades que deba ejecutar el nuevo servidor.

Se han localizado 45 funciones de prueba en los archivos test_*.py. Se registran como evidencia de intención, no como pruebas pasadas en esta extracción. Falta licencia declarada para decidir publicación del código reutilizado.

## Inconsistencias y límites que afectan a la reutilización

- La primera tabla de CONFIGURATION.md afirma que {python} selecciona .project/python; engine.project_python busca .venv y .venv311. La sección final del mismo documento coincide con el código.
- El catálogo de recetas usa command o steps; no confundir “plan” de comandos con previsualización visual del producto.
- El motor guarda estado de sus supervisores en archivos. Un servicio web necesita fijar propiedad de tareas y comportamiento al cerrar clientes.
- Los grupos no revierten efectos de comandos externos ya ejecutados. Recursos bloquean participantes del mismo proyecto que los declaran.
