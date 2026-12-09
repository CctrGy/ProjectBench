# Extracción técnica de ProjectManajer

Revisión estática del 8 de diciembre de 2026. Se distinguen formatos observados de adaptaciones propuestas. Las referencias son rutas internas de la fuente y líneas de la copia revisada.

## Formatos observados

### PM01 · Configuración del proyecto

Ubicación: `project.json`.

Productores o constructores: `app/scaffolder.py:16` · `create_project`

Lectores: `app/project.py:21` · `Project.load`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| name | string | nombre de carpeta si falta | Ficha visible; constructor hace str(). |
| version | integer | 1 | Escalar heredado, significado de versión de producto no establecido; no convertir a a.b.c automáticamente. |
| gui | boolean | detección de carpeta gui | Constructor hace bool(); cuidado con strings de configuración. |
| commands | boolean | true al generar | No consumido por Project.load; no representa disponibilidad real. |
| dependencies | array | [] | Escritor produce objetos name/version; anotación dataclass dice list[str]. |

- JSON inexistente/corrupto vuelve a configuración vacía; la conversión de version puede lanzar ValueError.
- No hay ID estable, partes, movimientos ni versión uint8.

### PM02 · Vista del proyecto para interfaz

Ubicación: `objeto Project.to_dict`.

Productores o constructores: `app/project.py:47` · `Project.to_dict`

Lectores: `app/api.py:41` · `ProjectManagerApi.initial_state`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| name, version, path | string, integer, string | siempre | Ficha y ruta serializada. |
| git, main, gui | boolean | siempre | .git existente, main.py existente y opción GUI. |
| dependencies | array | siempre | Puede contener strings u objetos heredados. |
| commands | object | setup/compile/run=true | Se emiten como verdaderos incluso sin scripts; ejecución real usa actions.py. |

- has_git comprueba existencia de .git, no estado del repositorio ni sus remotos.

### PM03 · Preferencias

Ubicación: `data/ProjectManager/preferences.settings; JSON`.

Productores o constructores: `app/settings.py:209` · `save_options`; `app/settings.py:183` · `ensure_data_files`

Lectores: `app/settings.py:200` · `load_options`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| gui_library | string | pywebview | Se recorta; API exige texto no vacío. |
| gui_requires_folder | boolean | true | Conversión por bool(), no validación estricta de entrada. |
| url_opener | string | vacío | Ejecutable para abrir enlaces; vacío usa navegador Windows. |

- options.config es formato legado: se renombra si no existe preferences.settings. No es un formato INI.
- El contenido recibido incluye ambos archivos; se usa preferences.settings. Escritura directa sin bloqueo.

### PM04 · Textos de idioma

Ubicación: `data/ProjectManager/language.json`.

Productores o constructores: `app/settings.py:183` · `ensure_data_files`

Lectores: `app/settings.py:234` · `load_language`; `app/settings.py:243` · `text`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| app, common, welcome, create, manager, git, settings, requirements, messages | objetos anidados de textos | idioma español incorporado | Claves con rutas por puntos y marcadores {nombre}. |

- Archivo recibido con 121 valores hoja. Python usa fallback de DEFAULT_LANGUAGE por clave; JavaScript recibe una copia al abrir y puede mostrar la propia clave si falta.
- No hay selección de múltiples idiomas ni tema JSON completo; son adaptaciones necesarias.

### PM05 · Catálogo de librerías instaladas

Ubicación: `data/ProjectManager/libraries_pip.json`.

Productores o constructores: `app/settings.py:255` · `scan_installed_libraries`

Lectores: `app/settings.py:278` · `load_libraries`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| updated_at | datetime UTC string | siempre | Instante de escaneo. |
| python | string | siempre | Versión del intérprete que ejecuta el gestor. |
| libraries | array objetos | siempre | name y version; deduplicado casefold y ordenado por nombre. |

- Es el entorno del gestor, distinto del .venv del proyecto. No lista el índice completo de PyPI ni versiones disponibles.

### PM06 · Respuestas del puente pywebview

Ubicación: `dict retornado por ProjectManagerApi`.

Productores o constructores: `app/api.py:34` · `ProjectManagerApi._ok`; `app/api.py:38` · `ProjectManagerApi._error`; `app/api.py:127` · `ProjectManagerApi.poll_folder_picker`; `app/api.py:231` · `ProjectManagerApi.action_status`

Lectores: Sin consumidor completo implementado en la fuente.

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| ok | boolean | siempre | Éxito o error. |
| error, message | strings | según resultado | Error legible o confirmación de inicio. |
| project, options, language, catalog | objects | según operación | Datos de dominio o configuración. |
| pending | boolean | tareas/selector | Sigue en curso o termina. |
| cancelled | boolean | selector cancelado | ok=false, pending=false, cancelled=true. |
| token, name | strings | tareas rastreadas | UUID hexadecimal y acción/paquete. |
| exit_code | integer | tarea finalizada | El token se elimina tras consultar resultado final. |
| path, mode | strings | selector/lanzador | mode project, parent o url_opener. |
| remote, remote_name, web_url | strings | Git | Consulta origen o primer remoto; URL web solo GitHub. |
| items, installed, environment_ready | array, array, bool | requirements | Declarado en archivo y realmente instalado en .venv. |

- Es un puente Python-JS, no una API HTTP. current_project y tokens son estado de una ventana.
- Algunas acciones Git solo confirman lanzamiento sin token ni seguimiento de resultado.

### PM07 · Dependencia seleccionada

Ubicación: `entrada de create_project y requirements.txt`.

Productores o constructores: `app/scaffolder.py:16` · `create_project`

Lectores: `app/api.py:154` · `ProjectManagerApi.create_project`; `app/project_worker.py:10` · `setup`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| name | string | obligatorio | Nombre de paquete con letras/dígitos/_.-; deduplicado casefold. |
| version | string | latest | Vacío/latest genera nombre sin pin; otro valor genera name==version. |
| entrada heredada | string | admitida | Se convierte a name y latest. |

- La versión elegida en scaffolder no tiene validación fuerte. La API de instalación admite nombre o nombre==versión, no toda la gramática requirements.
- GUI añade installed como metadato de selección; el scaffolder conserva solo name y version.

### PM08 · Plantilla y archivos generados

Ubicación: `main.txt + constantes templates.py`.

Productores o constructores: `app/scaffolder.py:16` · `create_project`

Lectores: `app/settings.py:229` · `load_main_template`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| main.txt | texto Python | plantilla por defecto | main vacío con guardia __main__. |
| LAUNCHER, GITIGNORE | strings | usados al crear | launcher.cmd y .gitignore excluyen configuración local. |
| SETUP, RUN, COMPILE | strings CMD | definidos | No se escriben por el scaffolder actual. |
| include_gui | boolean | parámetro | Crea gui si configuración lo pide y añade librería GUI. |
| include_cmd | boolean | parámetro heredado | No afecta al cuerpo actual de create_project. |

- Crea app, data/NOMBRE, main.py, requirements.txt, .gitignore, launcher.cmd y project.json. No crea servidor, contenido GUI ni catálogo de múltiples puntos de partida.
- No hay rollback de generación parcial: se escriben carpetas/main antes de validar todas las dependencias.

## Utilidades y contratos agrupados

### U15 · Modelo de proyecto

Fuentes: `app/project.py:13` · `Project`; `app/project.py:62` · `detect_initial_project`

- **Entradas:** Carpeta solicitada o cwd
- **Salidas:** Project o None y vista PM02
- **Efectos:** Lectura de project.json y comprobación de archivos
- **Errores y límites:** Defaults silenciosos por JSON roto; conversión int puede fallar
- **Dependencias:** dataclasses, pathlib, JSON
- **Adaptación propuesta:** Adaptar identidad, partes y versión. No conservar defaults silenciosos que oculten datos corruptos.

### U16 · Generación desde plantilla

Fuentes: `app/scaffolder.py:16` · `create_project`

- **Entradas:** Padre, nombre, include_gui, include_cmd, dependencias
- **Salidas:** Project cargado; archivos base
- **Efectos:** mkdir y múltiples escrituras; incluye PyInstaller y launcher
- **Errores y límites:** ProjectCreationError; posible generación parcial
- **Dependencias:** templates, settings, Project
- **Adaptación propuesta:** Adaptar a plan previsualizado con validación previa y puntos de partida declarativos.

### U17 · Comandos y entorno

Fuentes: `app/actions.py:12` · `hidden_process`; `app/actions.py:23` · `python_launcher`; `app/actions.py:27` · `venv_python`; `app/actions.py:33` · `project_command`; `app/actions.py:68` · `start_project_action`

- **Entradas:** Raíz y setup/run/compile
- **Salidas:** argv o Popen
- **Efectos:** Ejecuta en segundo plano y descarta stdin/out/err
- **Errores y límites:** ValueError para acción desconocida, FileNotFoundError si falta .venv
- **Dependencias:** subprocess, sys
- **Adaptación propuesta:** Convertir en recetas del motor común para conservar logs y seguimiento.

### U18 · Preparación Python

Fuentes: `app/project_worker.py:10` · `setup`; `app/project_worker.py:37` · `main`

- **Entradas:** Carpeta de proyecto
- **Salidas:** Código de salida
- **Efectos:** Crea .venv e instala requirements y PyInstaller
- **Errores y límites:** Devuelve código del comando fallido; errores I/O no encapsulados
- **Dependencias:** py/python3, venv, pip
- **Adaptación propuesta:** Adaptar a recetas separadas y confirmadas; no instalar sin acción explícita.

### U19 · Raíces y configuración inicial

Fuentes: `app/settings.py:27` · `application_root`; `app/settings.py:183` · `ensure_data_files`

- **Entradas:** Estado frozen y archivos existentes
- **Salidas:** Path; creación de defaults
- **Efectos:** mkdir, renombrado legado y escaneo de paquetes si faltan archivos
- **Errores y límites:** Errores I/O; no hay rollback de lote
- **Dependencias:** importlib.metadata, sys, pathlib
- **Adaptación propuesta:** Adaptar a datos separados de instalación y migraciones explícitas.

### U20 · Preferencias y plantilla principal

Fuentes: `app/settings.py:200` · `load_options`; `app/settings.py:209` · `save_options`; `app/settings.py:229` · `load_main_template`

- **Entradas:** Opciones y directorio datos
- **Salidas:** Opciones normalizadas/texto
- **Efectos:** Lee/escribe JSON y main.txt
- **Errores y límites:** Fallback JSON roto; objeto no-dict puede fallar al mezclar
- **Dependencias:** JSON, settings defaults
- **Adaptación propuesta:** Adaptar validación y escritura atómica; conservar esquema versionado.

### U21 · Traducciones

Fuentes: `app/settings.py:234` · `load_language`; `app/settings.py:243` · `text`

- **Entradas:** Clave por puntos y parámetros
- **Salidas:** Texto con fallback
- **Efectos:** Lee archivo por llamada; interpolación
- **Errores y límites:** Clave/default faltante o parámetro de formato inválido
- **Dependencias:** JSON, DEFAULT_LANGUAGE
- **Adaptación propuesta:** Reutilizar convención de claves; añadir idiomas múltiples y validación de placeholders.

### U22 · Paquetes disponibles en entorno

Fuentes: `app/settings.py:255` · `scan_installed_libraries`; `app/settings.py:278` · `load_libraries`

- **Entradas:** Intérprete actual
- **Salidas:** PM05
- **Efectos:** Escaneo metadata y JSON
- **Errores y límites:** I/O o payload no esperado al consumir
- **Dependencias:** importlib.metadata
- **Adaptación propuesta:** Adaptar distinguiendo entorno del servidor de entornos de partes.

### U23 · Puente de acciones de ventana

Fuentes: `app/api.py:25` · `ProjectManagerApi`

- **Entradas:** Proyecto actual y llamadas JS
- **Salidas:** PM06, tokens en memoria
- **Efectos:** Selectores Windows, procesos, archivos, pip y Git
- **Errores y límites:** Errores textuales; varias operaciones bloquean hasta terminar
- **Dependencias:** pywebview, PowerShell, actions/settings
- **Adaptación propuesta:** Separar controladores HTTP de servicios; pasar proyecto_id por petición y no un current_project global.

## Operaciones específicas del puente

- Selector: choose_parent_folder/open_project/choose_url_opener inician PowerShell Windows y poll_folder_picker devuelve pendiente/cancelado/seleccionado.
- Proyecto: open_project_path carga una carpeta; create_project genera archivos; make_launcher escribe launcher.cmd.
- Tareas: run_action inicia setup/run/compile, guarda token en memoria y action_status lo retira al devolver resultado final. _is_project_manager_source evita abrir recursivamente el propio gestor mediante una heurística textual.
- Git: open_tohub busca ToGit o ToHub; git_action usa pull --ff-only o herramientas externas set/upload; undo_commits usa revert --no-edit para 1–5 commits. Conflictos no tienen flujo completo de resolución en el puente.
- Remotos: git_remote consulta origin o primer remoto; set_git_remote modifica origin; normalización y apertura web se limitan a GitHub.
- Dependencias: requirements lee líneas declaradas y pip list del .venv; install/uninstall lanzan pip y cambian requirements.txt inmediatamente, antes del resultado. Adaptar para actualizar declaración solo tras resultado confirmado o mantener explícitamente estado pendiente/fallo.

La presentación usa llamadas directas window.pywebview.api, spinners y polling cada 250/500 ms, búsqueda por nombre entre 20 coincidencias y confirmaciones JS para revert/desinstalar. No implementa autenticación, servidor HTTP ni tema JSON.

El empaquetado básico usa pywebview>=5.0 y pyinstaller>=6.0; installer.py copia el ejecutable a LOCALAPPDATA/Programs/ProjectManager y añade PATH de usuario. No es un instalador completo con migración de datos o desinstalación equivalente al Setup de ProjectDock.

No se han localizado pruebas propias en el corpus recibido. No hay licencia explícita localizada. Las funciones internas y métodos adicionales constan con firma y línea en indice-produccion.json.
