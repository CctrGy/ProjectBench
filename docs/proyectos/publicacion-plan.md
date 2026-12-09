# Plan de correcciones: identidad, GitHub y publicación

Fecha: 9 de diciembre de 2026. Estado: propuesta de diseño, pendiente de implementación. Fuente: [correcciones aportadas por el usuario](correcciones-publicacion-requisitos.md), conservadas como documento independiente.

Este plan concreta el encaje en ProjectBench sin modificar código, datos del taller, repositorios externos ni Victor.dev. No implica cambiar el nombre o la versión del programa. La guía «Integración de nuevos proyectos en Victor.dev» se menciona en la fuente, pero no se ha aportado ni revisado en este trabajo; el contrato final de intercambio queda pendiente de contrastarla.

## 1. Modelo de un solo proyecto

Un único proyecto reúne una identidad portable estable, su registro local, una raíz local y referencias externas opcionales. GitHub y Victor.dev son ámbitos de ese proyecto; no originan fichas de proyecto duplicadas.

La raíz, el nombre, las URL y el slug pueden cambiar sin regenerar la identidad portable. El slug conserva mayúsculas y minúsculas. No se usa el slug, el nombre ni una URL como clave de identidad. Debe revisarse la incorporación de un manifiesto con identidad ya conocida: ofrecer reconciliar el registro y la raíz mediante revisión; no fusionar ni duplicar silenciosamente. Varias copias de trabajo simultáneas son un caso pendiente de definir.

Separar de forma explícita:

| Ámbito | Qué representa | Qué acredita su estado |
| --- | --- | --- |
| Trabajo local | Archivos, cambios, rama, HEAD y versión A.B.C del taller | Registro del taller y observación local fechada |
| Código compartido | Referencias locales de seguimiento o datos obtenidos del remoto | Origen de la consulta y fecha; un push finalizado solo acredita esa operación |
| Publicación | Una release concreta, etiqueta original, commit y archivos | Declaración manual identificada o consulta remota de la release |
| Presentación pública | Página y versión anunciada en Victor.dev | Referencia configurada o comprobación de contenido fechada, diferenciadas |

Un commit, un push o una etiqueta local no acreditan una release. La exportación de una ficha no acredita un cambio en Victor.dev.

## 2. Contraste con la implementación actual

| Requisito | Situación observada | Cambio necesario |
| --- | --- | --- |
| ID local e identidad portable | `projects.id` y `metadata.portable_id`; manifiesto propio | Consolidar reglas de conciliación y continuidad al trasladar carpetas |
| Versiones A.B.C y referencias completas | Versión manual protegida y detección estática con sufijos y fuentes configurables | Mantenerlas; añadir referencias de releases sin convertirlas en A.B.C |
| Estado de trabajo | Campo `status` existente | Conservar significado; añadir madurez pública independiente |
| Referencias y ficha pública | Metadatos extensibles, sin contrato funcional específico | Modelos validados, persistencia, carga/exportación y edición |
| Git local | Rama, commits, cambios, ramas y etiquetas; acciones confirmadas | Añadir seguimiento, adelanto/retraso y procedencia local explícita |
| Releases remotas | No se ha identificado una consulta estructurada de releases en los componentes revisados | Consulta independiente con estados de error y fecha |
| Publicación en Victor.dev | Sin integración revisada en este trabajo | Preparación y exportación manual revisable; sin publicación automática |
| Metadatos portables | Conservación de campos adicionales y operaciones revisadas | Mapear los nuevos campos en ambos sentidos; conservar campos ajenos |

Componentes contrastados: `models.py`, `store.py`, `project_identity.py`, `project_tools.py`, `project-workspace.js` y la documentación de proyectos. Conservar una clave desconocida en el JSON no la convierte en campo operativo de la aplicación.

## 3. Contrato candidato de datos

Los nombres y límites de esta sección son propuestas técnicas para la siguiente implementación; todavía no son claves reconocidas funcionalmente por ProjectBench.

### Datos declarados portables

Propuesta: agruparlos en `publication` dentro del manifiesto y en `metadata.publication` dentro de SQLite, utilizando un modelo validado común. Mantener el ID portable en el campo existente; no duplicarlo dentro de publicación.

| Campo candidato | Tipo y finalidad |
| --- | --- |
| `maturity` | `undefined`, `development`, `beta` o `stable`; valor inicial `undefined` |
| `links.repository` | URL opcional del repositorio principal |
| `links.releases` | URL opcional de la página de releases |
| `links.website` | URL opcional de la página pública |
| `links.issues` | URL opcional de incidencias |
| `links.discussions` | URL opcional; sin generar un canal inexistente |
| `web_path` | Slug o ruta relativa de la página, preservando el uso de mayúsculas |
| `profile.summary` | Descripción pública corta |
| `profile.problem` / `profile.audience` | Problema que resuelve y público objetivo |
| `profile.features` | Lista de funcionalidades |
| `profile.technologies` / `profile.platforms` | Listas declaradas; se pueden proponer a partir de la clasificación, sin sobrescribir preferencias públicas |
| `profile.requirements` / `profile.license` | Requisitos y licencia declarada; no inferir una licencia por defecto |
| `profile.icon` / `profile.screenshots` | Recursos seleccionados explícitamente para uso público |
| `profile.featured` / `profile.fair` | Indicadores de propuesta para portada o Feria; no acreditan su inclusión real |

Propuesta inicial de límites para validar: URL hasta 2048 caracteres; ruta hasta 500; descripción corta hasta 300; textos largos hasta 10000; listas hasta 50 elementos de 500 caracteres; capturas hasta 20. Un valor ausente se representa como no configurado, distinto de un fallo de consulta. Los límites deberán contrastarse con el contrato de Victor.dev antes de cerrarlos.

Validar referencias web HTTP/HTTPS sin credenciales embebidas. La selección de repositorio público se guarda separada de los remotos operativos Git, que pueden utilizar SSH; editar esta referencia no ejecuta `git remote set-url`. Para `web_path`, proponer rutas relativas sin segmentos `..`, sin normalizar su capitalización. Los recursos deben ser referencias públicas o archivos aprobados para exportar, nunca publicación automática de `.docs`.

### Referencias declaradas y observaciones locales

Propuesta: separar registros de releases declaradas manualmente de observaciones obtenidas de Git/GitHub/web. Ninguno debe confundirse con un dato portable siempre actualizado.

Una referencia de release contempla etiqueta original, URL, commit si se conoce, `prerelease` y enlaces de archivos; distinguir estable y preliminar. Lo desconocido debe admitir `null`: no tratar como estable una release cuyo carácter preliminar no se conoce. No inferir el tipo de entrega solo por convertir su etiqueta en números.

Una observación contempla ámbito (`local_git`, `github` o `website`), fuente, resultado, fecha de intento, fecha del último éxito y datos obtenidos. Para GitHub, proponer estados diferenciados `not_configured`, `not_checked`, `ok`, `unreachable`, `unauthorized` y `error`; una lista vacía solo acredita ausencia en el alcance de una consulta correcta y completa. Definir paginación antes de afirmar cuál es la última entrega estable.

La versión anunciada en la web se registra como declaración manual o comprobación fechada, incluyendo fuente y referencia de versión. Configurar la URL no equivale a comprobar su contenido. Una consulta fallida conserva el último resultado correcto y lo muestra como anterior; no lo sustituye por vacío ni actualiza su fecha de éxito.

Las credenciales permanecen en la configuración local de acceso y no forman parte del manifiesto ni de la ficha pública exportada.

## 4. Persistencia y compatibilidad

Propuesta de evolución:

1. Añadir modelos opcionales y validados para datos declarados. Proyectos antiguos reciben valores ausentes sin tener que completar fichas.
2. Guardar la ficha pública en SQLite con revisión del proyecto. Si se usa `metadata.publication`, conservar las demás claves al editar y definir la diferencia entre campo omitido y borrado explícito.
3. Diseñar tablas locales para referencias y observaciones con propietario, origen y fechas; su creación exige migración, política de copias y pruebas de actualización desde una base existente.
4. Incorporar lectura y escritura explícitas en `ProjectIdentity.build/apply`, además de los modelos del manifiesto. Previsualizar cambios y resolver conflictos mediante revisión.
5. Mantener `status` y `version` con su significado actual. Una importación no adopta versiones ni modifica stock, herramientas, remotos o contenido público.
6. Decidir la versión del manifiesto tras cerrar el contrato. La tolerancia actual a claves adicionales no garantiza que lectores antiguos las apliquen: documentar conservación frente a uso funcional. No incrementar el esquema por anticipado ni dar por garantizada su compatibilidad.

Antes de escribir un manifiesto, distinguir el dato autoritativo en SQLite de una extensión existente en el archivo. Evitar que una exportación con una ficha vacía borre campos públicos todavía no cargados; ese caso necesita previsualización y una política de combinación explícita.

## 5. Consulta Git y acciones

La sección Git conserva su alcance local. Añadir rama de seguimiento, HEAD observado, fecha y contadores de adelanto/retraso cuando haya referencias suficientes. Mostrar «No determinado» cuando no exista upstream, referencia válida o información suficiente, en lugar de un cero engañoso.

Los contadores se rotulan como comparación contra referencias disponibles localmente. Su fecha de cálculo no demuestra que esas referencias estén sincronizadas con GitHub. Si se conoce el último fetch, presentarlo por separado. Detectar cambios de rama debe invalidar el contexto mostrado.

Las consultas locales no ejecutan fetch ni credenciales remotas. La consulta de releases será una operación distinta, con origen remoto identificado. Fetch, pull, push, etiquetas y commits mantienen los planes y confirmaciones existentes. Publicación de releases o modificación de Victor.dev quedan fuera de esta corrección.

## 6. Interfaz propuesta

Añadir «Publicación» a las secciones del proyecto, con referencias, madurez, ficha pública, releases declaradas/consultadas y procedencia de la información. Los datos se pueden editar por grupos, con errores asociados al campo, sin obligar a completar todos los apartados.

En Resumen, mostrar por separado estado de trabajo, versión registrada, versión detectada completa, madurez, última estable conocida y página pública. Cuando el contenido web no esté comprobado, utilizar «Referencia configurada». Una versión detectada diferente de una release conocida es una diferencia de ámbito, no necesariamente un error.

Añadir «Preparar ficha pública»: seleccionar los datos, releases y recursos; revisar textos y carencias; exportar. La preparación debe ser útil incluso sin credenciales de GitHub, identificando las declaraciones manuales y datos no comprobados.

## 7. Exportación manual para Victor.dev

Proponer un esquema de intercambio independiente del manifiesto de proyecto. El mapeo YAML se concretará al disponer de la guía de Victor.dev; no afirmar que existe un importador en la web.

La exportación usa una lista explícita de campos públicos y recursos seleccionados. Excluye por defecto raíz local, credenciales, inventario, movimientos, eventos, logs, observaciones internas y adjuntos no elegidos. Revisar también los textos y URL seleccionados para evitar que incluyan rutas internas o credenciales por error.

El resultado será un archivo para integración manual. Si se incluyen imágenes, proponer un paquete con referencias relativas y solo los archivos seleccionados; el formato de ese paquete queda pendiente. No copiar `.docs` en bloque. Las páginas siguen perteneciendo a `CctrGy/cctrgy.github.io`; el código y los paquetes del programa permanecen en su repositorio y sus releases.

## 8. Entregas y comprobaciones

| Fase | Resultado revisable | Comprobación para darla por terminada |
| --- | --- | --- |
| P1. Contrato | Modelos de identidad, referencias, madurez, ficha y observaciones, con ejemplos | Ausencia, borrado, límites y separación de ámbitos definidos; guía web pendiente claramente identificada |
| P2. Datos | Persistencia, migración si corresponde y manifiesto compatible | Proyecto antiguo abre; identidad sobrevive a cambio de raíz/URL; carga/exportación conserva revisiones y campos ajenos |
| P3. Interfaz | Publicación y resumen con datos etiquetados | Estado y madurez independientes; no se adopta una versión por consultar; referencias no se anuncian como verificadas |
| P4. Ficha pública | Preparación y exportación manual | Vista previa; selección de recursos; ausencia de datos internos; sin llamadas de publicación |
| P5. Consultas | Seguimiento Git local y releases remotas con fechas | Sin upstream: no determinado; error remoto conserva último éxito; estable y preliminar distinguidas |
| Posterior | Automatización opcional y varios repositorios | Diseño propio antes de implementarlo |

Cada fase debe mantener operativo el flujo actual. La aceptación completa comprende también los criterios del documento fuente: ni guardar enlaces ni exportar debe hacer push, crear releases o modificar Victor.dev.

## 9. Decisiones abiertas

- Contrato definitivo, límites y ubicación de los datos; política de evolución del manifiesto.
- Conciliación de una identidad portable ya conocida y varias copias de trabajo.
- Campos y formato exactos de intercambio con Victor.dev, rutas de recursos y YAML.
- Métodos de consulta remota y credenciales, paginación, caché y retención de observaciones.
- Repositorios múltiples, repositorios por parte y composición de entregas a partir de versiones de partes.
- Publicación automática: no incluida ni autorizada por este planteamiento.

## Referencias del proyecto

- [Organización y gestión de proyectos](README.md).
- [Ventana del proyecto y Git](../interfaces/ventana-proyecto.md).
- [Versiones y plantillas](../05-versiones-plantillas-y-configuracion.md).
- [Registro de decisiones](../decisiones/registro.md).
- [Modelos actuales](../../src/projectbench/models.py).
- [Identidad y manifiesto](../../src/projectbench/project_identity.py).
- [Persistencia de fichas](../../src/projectbench/store.py).
- [Herramientas y Git](../../src/projectbench/project_tools.py).
