# ProjectBench

Aplicación personal para gestionar el taller: proyectos de software, electrónica y PCB, sus partes, herramientas, documentación y materiales.

## Estado al 9 de diciembre de 2026

Versión 0.1.1: interfaz web conectada a la API y a una base SQLite para proyectos e inventario. Incluye formularios de proyectos y partes, catálogo completo de módulos, necesidades, movimientos, documentos y gestión del almacén. Diseño adaptable a ordenador y móvil.

Actualización del 9 de diciembre: Resumen y Proyectos comparten accesos Abrir, Carpeta, Git y Actividad. La página del proyecto usa la pantalla completa y reúne sus datos, archivos, Git con línea temporal, herramientas/recetas confirmadas, consola, materiales y documentos. Sus secciones tienen URL propia, navegación atrás/adelante y retorno a la vista de origen. Consulta `docs/interfaces/ventana-proyecto.md` para compatibilidad con ProjectDock y límites de las herramientas.

Incluye también mapa Git mediante git-big-picture con estilo ProjectBench y exportación SVG/PNG, detección estática de versiones y metadatos portables en `.project/projectbench.json`. Estado, ámbitos Software/Hardware, tipos de parte y lenguajes se presentan por separado. Los proyectos pueden combinar programa de PC, web, app móvil, firmware, PCB y otros tipos mediante sus partes; la ficha agrega sus ámbitos, tipos y lenguajes.

La pestaña **Vinculación** ofrece QR, URL por `ProjectBench.lan`, alternativa mDNS e IP actuales y activación confirmada de acceso LAN. Consulta [Vinculación LAN](docs/interfaces/vinculacion-lan.md) para el registro DNS en core.lan, DHCP, credenciales e inicio automático.

## Web pública de los proyectos

Cada proyecto dispone de **Web pública** para preparar opcionalmente sus fuentes `.web/`, revisar la ficha y los textos y exportarlos en ZIP para Victor.dev. Gestionar un proyecto no lo publica. ProjectBench incluye sus propias fuentes públicas en `.web/`; el catálogo y las páginas finales requieren integración en el repositorio de Victor.dev. Consulta [uso, contrato y límites](docs/proyectos/web-publica.md).

## Arrancar

El entorno .venv ya está preparado en este ordenador.

Haz doble clic en **project_start.cmd** para abrir la interfaz. Si el backend ya está activo en segundo plano, abre su web sin duplicarlo. Si no está activo, este archivo también permite arrancarlo en una consola; en ese caso, mantén la consola abierta y usa Ctrl+C para detener esa instancia.

```powershell
.\project_start.cmd
# Opcionales:
.\project_start.cmd --port 8766
.\project_start.cmd --no-browser
```

Web: http://127.0.0.1:8765/ · API interactiva: http://127.0.0.1:8765/docs · Contrato: http://127.0.0.1:8765/openapi.json

El lanzador acepta --data-dir para un directorio alternativo y --host 0.0.0.0 para la red local (exige PROJECTBENCH_PASSWORD). Para opciones avanzadas de TLS, sigue disponible run.cmd --cert RUTA --key RUTA.

Desde la web puedes crear y editar proyectos y módulos, registrar entradas, montajes, devoluciones, consumos y cambios de estado. Todos los movimientos se revisan antes de confirmar. Las cantidades se actualizan desde el historial, nunca editando saldos directamente.

Los dos botones ⚙ abren **Configuración de ProjectBench**: preferencias, diseño e idioma JSON, conexión, vinculación LAN, copias y diagnóstico técnico. El menú principal incluye **Almacén** para existencias, ubicaciones, estados e importación/exportación. Las versiones y el historial de cada proyecto están en su propia página.

La versión de la aplicación es de solo lectura y cambia con una entrega del software. Las versiones de proyectos y partes se gestionan por separado: tres enteros 0–255, motivo obligatorio, revisión y confirmación vinculada al cambio. No se pueden modificar desde el formulario ordinario ni mediante PATCH directo. Consulta `docs/interfaces/gestion-web.md`.

## Instalación y desarrollo

Python 3.11+ con SQLite >=3.37. Las dependencias probadas están fijadas en los archivos lock.

```powershell
.\setup.ps1
# Para desarrollar:
.\setup.ps1 -Dev
# Instalar sin modificar el inicio automatico:
.\setup.ps1 -NoAutoStart
.\.venv\Scripts\python.exe -m pytest -q
```

## Inicio automático con Windows

Desde el 9 de diciembre de 2026, setup.ps1 activa el backend en segundo plano al terminar la instalación. Arranca al iniciar sesión con tu usuario de Windows, sin abrir consola ni navegador. Cerrar la web no detiene el backend. No necesita guardar tu contraseña de Windows.

Se registra una tarea propia en el Programador de tareas de Windows: `ProjectBench Backend-<SID del usuario>`. Ejecuta pythonw.exe con el supervisor de ProjectBench, sin límite de duración y también en batería. No cambia la suspensión del PC. Un fallo de Python/API se reintenta a los cinco segundos; si termina el proceso completo, Windows lo vuelve a iniciar en aproximadamente un minuto. Un bloqueo de archivo y la política IgnoreNew evitan supervisores duplicados. Si ya hay una instancia manual en ese puerto, se supervisa su disponibilidad y se repone cuando deja de responder y cierra su puerto.

```powershell
# Activar ahora y en los siguientes inicios de sesion:
.\project_startup.cmd
# Consultar estado:
.\project_startup.cmd -Action Status
# Desactivar y detener la instancia gestionada, conservando todos los datos:
.\project_startup.cmd -Action Disable
```

La tarea usa este mismo usuario y directorio de datos, con la web en http://127.0.0.1:8765/. El inicio automático actual escucha solo en este PC. La configuración de red local se mantiene separada en run.cmd. Para opciones de instalación, `windows_startup.ps1` acepta -DataDirectory y -Port.

Registros rotativos: `%LOCALAPPDATA%\ProjectBench\data\logs\backend.log` (hasta cuatro archivos de 2 MiB). La configuración de arranque está en `%LOCALAPPDATA%\ProjectBench\startup.json`; no contiene credenciales. Mantén la carpeta del programa accesible en la ruta donde lo instalaste; si la mueves, vuelve a ejecutar project_startup.cmd desde su nueva ubicación.

Este arranque corresponde al inicio de sesión del usuario. No es un servicio que se ejecute antes de iniciar sesión. Mientras el equipo está apagado o suspendido, la web no responde; se recupera al volver a estar disponible la sesión.

## Datos y copias

Base predeterminada: `%LOCALAPPDATA%\ProjectBench\data\projectbench.sqlite3`. Directorio configurable con --data-dir antes del subcomando o PROJECTBENCH_DATA_DIR. Los datos se guardan fuera del código. No se añaden componentes ficticios al almacén real.

```powershell
.\.venv\Scripts\projectbench.exe check
.\.venv\Scripts\projectbench.exe backup
.\.venv\Scripts\projectbench.exe restore 'RUTA\copia.zip' 'RUTA\destino-nuevo'
```

La copia incluye SQLite y documentos copiados; enumera los enlaces externos. Restauración solo en un directorio nuevo. Los documentos de proyectos se copian a su .docs; otros documentos se almacenan bajo el directorio de datos.

## Red local

```powershell
$env:PROJECTBENCH_PASSWORD = Read-Host 'Contraseña para acceso remoto'
.\run.cmd --host 0.0.0.0
```

En otro dispositivo abrir `http://IP_LOCAL_DEL_PC:8765/`, usuario taller. Para cifrar credenciales usar --cert/--key y HTTPS: Basic sobre HTTP no cifra la contraseña. El servidor no modifica el firewall ni publica el servicio en Internet.

Guía de contratos, ejemplos y alcance: `docs/backend/guia.md`.

## Lectura recomendada

1. `docs/extraccion/resumen.md`: resultados de extracción y próximos pasos.
2. `docs/04-definicion-actual.md`: resumen de requisitos y cuestiones abiertas.
3. `docs/01-cuestionario.md`: respuestas y asuntos que todavía no se han contestado.
4. `docs/datos/materiales-y-movimientos.md`: necesario, en uso, consumido y devuelto.
5. `docs/datos/mapeo-elements.md`: destino propuesto de todos los campos originales de Element y Specs.
6. `docs/02-alcance-v01.md`: propuesta de primera versión utilizable.
7. `docs/extraccion/plan.md`: siguiente trabajo de análisis antes de reutilizar código.

## Mapa de documentación

- `docs/proyectos/publicacion-plan.md`: propuesta de correcciones para identidad, GitHub, releases y ficha pública de Victor.dev.

- `docs/interfaces/cuentas-y-permisos.md`: requisitos pendientes de cuentas, niveles, opciones personales y menú según permisos.

- `docs/proyectos/README.md`: estructura de proyectos, manifiesto, partes, gestión, datos intermedios y copias.

- `docs/00-contexto.md`: acuerdos, fuentes y límites de la revisión.
- `docs/03-arquitectura-preliminar.md`: servicio Python, web, pywebview y módulos.
- `docs/05-versiones-plantillas-y-configuracion.md`: versiones a.b.c, carpetas, idiomas y temas.
- `docs/datos/`: modelo, ficha de entidad, inventario original y mapeo.
- `docs/utilidades/`: inventario y fichas de funciones que se evaluarán.
- `docs/interfaces/`: pantallas, API y política de confirmación.
- `docs/extraccion/`: índices estáticos y trazabilidad de los tres originales.
- `docs/decisiones/`: acuerdos, recomendaciones y decisiones pendientes.
- `docs/validacion/`: comprobaciones y escenarios de aceptación.

Estados: **acordado** por el usuario; **observado** en fuentes; **propuesto** por concretar; **pendiente** sin respuesta; **excluido por petición** cuando el usuario no lo quiere. Una función pendiente sigue en la hoja de evolución; no se considera descartada.
