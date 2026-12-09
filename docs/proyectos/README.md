# Organización y gestión de proyectos en ProjectBench

Documento de referencia de la estructura de proyectos, su identificación, los archivos que interactúan con el programa y sus datos intermedios. Revisado el 9 de diciembre de 2026 contra el código de ProjectBench 0.1.1.

Ampliación planteada el 9 de diciembre: [correcciones de identidad, GitHub y Victor.dev](correcciones-publicacion-requisitos.md) y [plan de aplicación](publicacion-plan.md). Son requisitos pendientes; no describen una integración de publicación ya implementada.

## 1. Alcance y estado de las definiciones

Este README reúne el diseño planteado y el comportamiento disponible. **Implementado** significa presente en el código; **acordado** expresa una decisión del proyecto; **propuesto** es una organización recomendada todavía no aplicada automáticamente; **pendiente** requiere concretar el contrato o desarrollar la función.

El árbol de ejemplo no obliga a reorganizar proyectos existentes. Incorporar una carpeta no debe renombrar sus archivos ni instalar o compilar herramientas por sí solo.

## 2. Modelo de organización

Un proyecto representa una unidad de trabajo con una carpeta raíz, identidad estable, ficha, versión general y partes. Puede mezclar software, electrónica, firmware y PCB. Cada parte identifica un componente lógico con ruta relativa, tipo y versión propios.

Ejemplo: una estación de medida puede contener una aplicación, el firmware de un controlador, el firmware de sensores y una placa principal. Las partes permiten asociar documentación y necesidades de material a cada componente, conservando una visión conjunta del proyecto.

| Elemento | Responsabilidad | Identificación y persistencia |
| --- | --- | --- |
| Proyecto | Agrupar trabajo y localizar su carpeta raíz | ID interno en SQLite; identidad portable en el manifiesto |
| Parte | Describir un componente del proyecto | ID propio, `project_id` y `relative_path` |
| Relación entre partes | Expresar vínculos entre componentes | Origen, destino y tipo de relación en `part_relations` |
| Versión | Identificar una revisión elegida por el usuario | Tres enteros A.B.C y registro histórico |
| Documento | Asociar un archivo o enlace con una ficha | ID, propietario, modo y hash cuando se copia |
| Receta y perfil | Definir acciones y sus configuraciones | `metadata.automation`, exportable al manifiesto |
| Ejecución | Registrar un lanzamiento concreto de herramientas | ID, registro JSON, salida y evento |
| Necesidad de material | Declarar lo requerido para un montaje | Proyecto, parte opcional, variante y cantidad |
| Movimiento | Explicar cambios físicos de existencias | ID, origen, destino, estado, cantidad y motivo |

Los nombres y las rutas no sustituyen a los IDs. La base impide registrar dos proyectos con la misma raíz y dos partes del mismo proyecto con la misma ruta relativa. El modelo de partes admite `parent_id`; el manifiesto portable actual no define una exportación completa de esa jerarquía ni de las relaciones entre partes.

## 3. Árbol recomendado para un proyecto mixto

**Propuesto**, salvo los archivos y convenciones identificados como implementados en la tabla siguiente. Los nombres de las partes se adaptan al proyecto.

```text
MiProyecto/
├── README.md                         # Descripción y guía humana del proyecto
├── .project/
│   ├── projectbench.json             # Manifiesto portable propio: implementado
│   ├── project.json                  # Solo si existe un manifiesto de ProjectDock
│   ├── recipes/                      # Recetas heredadas de ProjectDock, si existen
│   │   └── <receta>.json
│   └── profiles/                     # Perfiles heredados de ProjectDock, si existen
│       └── <perfil>.json
├── .docs/                            # Copias documentales administradas por el programa
│   └── <id-documento>-<nombre>        # Nombre generado actualmente al copiar
├── docs/                             # Documentación propia mantenida por el equipo
│   ├── requisitos.md
│   ├── arquitectura.md
│   └── decisiones/
├── programa/                         # Parte: software de escritorio o servicio
│   ├── src/
│   └── tests/
├── app-movil/                        # Parte: cliente móvil, si procede
├── firmware-controlador/             # Parte: firmware de la unidad principal
├── firmware-sensor/                  # Parte: firmware de sensores
├── pcb-principal/                    # Parte: esquemas y diseño de placa
├── shared/                           # Protocolos, recursos o contratos compartidos
├── build/                            # Intermedios de compilación; dependen de la herramienta
├── dist/                             # Entregables generados; dependen de la herramienta
└── .gitignore                        # Exclusiones ajustadas a las herramientas utilizadas
```

`.docs/` y `docs/` tienen funciones distintas: la primera recibe copias registradas desde ProjectBench; la segunda puede contener documentación mantenida directamente con el proyecto. El diseño inicial contemplaba `.docs/hardware/` y `.docs/software/`, pero el copiador actual guarda los archivos directamente con prefijo de ID. No existe todavía una `.docs` independiente administrada para cada parte: los documentos de partes también se copian a la raíz `.docs` del proyecto.

`shared/`, `build/` y `dist/` son recomendaciones, no carpetas creadas o interpretadas universalmente por ProjectBench. Una herramienta puede usar otros nombres. Un README tampoco se convierte automáticamente en una ficha importable.

## 4. Archivos y puntos de interacción con el programa

| Ruta o recurso | Cómo interactúa ProjectBench | Estado |
| --- | --- | --- |
| `.project/projectbench.json` | Detectar ficha, previsualizar, cargar y exportar metadatos | Implementado |
| `.project/project.json` | Lectura compatible del manifiesto de ProjectDock cuando no existe el propio | Implementado; no se sobrescribe |
| `.project/recipes/*.json` | Descubrimiento de recetas compatibles de ProjectDock | Implementado con límites de compatibilidad |
| `.project/profiles/*.json` | Lectura de perfiles de ejecución heredados | Implementado con límites de compatibilidad |
| `.docs/<id>-<nombre>` | Copiar documentos, registrar propietario y SHA-256, descargar | Implementado |
| `VERSION`, `package.json`, `pyproject.toml` y otras fuentes admitidas | Lectura estática de versiones y presentación de propuestas | Implementado |
| Repositorio Git local | Rama, cambios, diferencias, commits, etiquetas y mapa gráfico | Implementado; la consulta no sincroniza remotos |
| Archivos de herramientas conocidas | Detección de acciones disponibles según archivos y ejecutables | Implementado; disponibilidad variable |
| Acceso directo `.url` descargado | Abrir la ventana web del proyecto | Implementado; depende de la dirección del servidor |
| Plantillas de proyecto o parte | Generar una estructura a partir de entradas y recursos | Propuesto; contrato pendiente |

El explorador web navega dentro de la raíz, ofrece vista previa UTF-8 de hasta 256 KiB y descarga. Rechaza enlaces que salgan de esa raíz. Abrir el Explorador de Windows es una acción del PC servidor; otro dispositivo usa la navegación web.

## 5. Metadatos de identificación portables

El formato propio es JSON con `format = projectbench.project` y `schema = 1`. Su versión de formato es independiente de la versión del programa, la versión del esquema SQLite y las versiones de los proyectos.

Ejemplo ilustrativo del formato actual; los IDs deben ser propios de cada proyecto y parte:

```json
{
  "format": "projectbench.project",
  "schema": 1,
  "id": "b4508dc9-8acf-4b54-a520-560b896d39f0",
  "name": "Estación de medida",
  "kind": "software",
  "content_types": ["software", "firmware", "pcb"],
  "status": "active",
  "description": "Aplicación, controlador y placa de adquisición.",
  "version": {"a": 1, "b": 2, "c": 0},
  "parts": [
    {
      "id": "c478a550-bf85-4503-ab73-20a8d52cfe24",
      "name": "Controlador",
      "relative_path": "firmware-controlador",
      "kind": "firmware",
      "description": "Adquisición y comunicación con la aplicación.",
      "version": {"a": 0, "b": 4, "c": 2}
    }
  ],
  "automation": {
    "recipes": [
      {
        "name": "test",
        "label": "Probar aplicación",
        "command": ["{python}", "-m", "pytest"],
        "cwd": "programa",
        "timeout": 300
      }
    ],
    "profiles": {
      "development": {"environment": {}, "args": {"test": ["-q"]}}
    }
  },
  "version_sources": ["VERSION"]
}
```

La receta es un ejemplo: requiere un intérprete y un entorno con pytest y pruebas reales en la carpeta indicada. Guardarla no la ejecuta.

| Campo | Descripción y reglas |
| --- | --- |
| `format`, `schema` | Identifican el contrato reconocido; esquema admitido actualmente: 1 |
| `id` | Identidad portable; puede conservarse en `metadata.portable_id`, separada del ID de la base local |
| `name`, `description` | Nombre visible y explicación del proyecto |
| `kind`, `content_types` | Tipo principal y lista de tipos de contenido; no obligan a generar carpetas |
| `status` | Estado de trabajo; la interfaz distingue activo, inactivo y pausado y conserva lectura de estados anteriores |
| `version` | Objeto `{a,b,c}` o ausencia de versión registrada |
| `parts` | Hasta 100 partes con identidad, nombre, ruta relativa, tipo, descripción y versión opcional |
| `automation` | Configuración portable de recetas y perfiles; se valida al cargar |
| `version_sources` | Hasta 40 rutas de fuentes adicionales para detectar versiones; deben resolverse dentro de la raíz |
| Campos adicionales | El manifiesto propio admite extensiones y conserva campos adicionales; conservarlos no implica que la interfaz les dé comportamiento |

No se exporta la raíz absoluta del ordenador. El manifiesto tampoco incluye una copia íntegra de SQLite, saldos, documentos, eventos, historial de ejecuciones o relaciones entre partes. Transportar el archivo no equivale a transportar todo el taller.

La carga actualiza ficha, partes y recetas tras revisión. Las partes se hacen coincidir por ruta relativa, sin distinguir mayúsculas al comparar; se conserva su ID portable como metadato. No elimina partes existentes ni adopta automáticamente versiones. La escritura y la carga comprueban revisiones y cambios del archivo para evitar aplicar una previsualización obsoleta. No hay sincronización bidireccional continua.

## 6. Datos registrados en SQLite

La base autoritativa del taller está fuera del repositorio. La interfaz y la API solicitan operaciones al backend; no editan directamente tablas o archivos de saldo.

| Grupo | Datos persistidos y relaciones |
| --- | --- |
| `projects` | ID, nombre, raíz absoluta local, descripción, tipo, estado, A/B/C, metadatos JSON, revisión y fechas |
| `parts` | ID, proyecto, padre opcional, nombre, ruta relativa, tipo, descripción, versión, metadatos, revisión y fechas |
| `part_relations` | IDs de origen/destino y clase de relación; ambos extremos deben pertenecer al mismo proyecto |
| `version_history` | ID, propietario proyecto o parte, A/B/C y fecha |
| `documents` | Un propietario entre proyecto, parte, variante o movimiento; etiqueta, modo, origen, ruta copiada, SHA-256, nombre y fecha |
| `material_needs` | Proyecto, parte opcional, variante, cantidad positiva y notas |
| `variants`, `conditions`, `locations` | Catálogo técnico, estados de material y ubicaciones vinculables a proyecto/parte |
| `balances` | Cantidad por variante, ubicación y estado, más datos de verificación |
| `movements` | Operación, cantidad, origen/destino y estados, motivo, metadatos, fecha y eventual movimiento revertido |
| `events` | Secuencia, ID, acción, entidad, datos JSON, fecha e indicador de exportación |
| `idempotency` | Clave de petición, hash de contenido y respuesta para evitar duplicaciones en operaciones que la usan |
| `settings`, `schema_migrations` | Preferencias y seguimiento de migraciones |

Las fechas del backend se generan en UTC con formato ISO 8601. `revision` es un contador para controlar modificaciones concurrentes, distinto de A.B.C. Los cambios protegidos usan la revisión esperada; una revisión desactualizada obliga a recargar.

`metadata` permite guardar datos JSON, incluyendo `portable_id`, tipos de contenido y `automation`. Una extensión JSON necesita un contrato propio para adquirir significado funcional; no basta con añadir una clave para crear una función del programa.

## 7. Versiones y trazabilidad

Cada proyecto y parte puede tener versión propia A.B.C: tres enteros de 0 a 255, elegidos manualmente. No se presupone SemVer ni se aplican incrementos, reinicios o acarreos automáticos. Una versión puede no estar registrada.

El cambio ordinario de ficha no permite alterar la versión. Su gestión usa motivo, previsualización y confirmación vinculada al cambio, con historial y revisión. La versión de ProjectBench es de solo lectura.

La detección lee etiquetas Git y archivos compatibles, sin importar ni ejecutar código del proyecto. Reconoce, entre otros, VERSION, package.json, pyproject.toml, Cargo.toml, pom.xml, setup.cfg, CMakeLists.txt y declaraciones estáticas Python/C/C++. Distingue contenido de trabajo y HEAD y muestra discrepancias. Examina hasta 40 archivos candidatos. Un valor como `0.3.4-alpha.8` conserva la referencia original y puede proponer la base numérica `0.3.4`; no la convierte en una entrega estable.

**Propuesto:** guardar en cada versión general la composición exacta de versiones de partes. **Pendiente:** contrato de esa composición, política de tags y repetición de números. Un hash Git identifica contenido concreto y complementa la versión manual.

## 8. Recetas, perfiles y ejecución interactiva

Una receta define un comando con argumentos estructurados o un grupo de pasos. Tiene nombre, etiqueta, categoría, carpeta de trabajo, variables de entorno y tiempo límite. Los grupos pueden ser secuenciales o paralelos, con hasta cuatro procesos simultáneos. El modelo actual admite tiempos límite de 1 a 3600 segundos.

Un perfil aporta variables de entorno y argumentos por receta. La configuración personalizada se guarda en `metadata.automation` y tiene prioridad sobre recetas detectadas o heredadas con el mismo nombre. Las recetas de ProjectDock con terminal interactiva, opciones tipadas o reglas Lua requieren adaptación explícita.

Flujo de uso:

1. Detectar herramientas o guardar recetas y perfiles.
2. Elegir acción, perfil y argumentos.
3. Revisar el plan de ejecución generado por el backend.
4. Confirmar ese plan, válido durante cinco minutos y vinculado a la configuración revisada.
5. Consultar consola, resultado y actividad; detener la tarea si procede.

Solo hay una tarea activa por proyecto; distintos proyectos pueden ejecutar tareas a la vez. Cerrar la ventana web no detiene la tarea del backend. Cerrar el backend detiene sus tareas y un reinicio marca como interrumpidas las ejecuciones anteriores que quedaron abiertas.

Las credenciales deben suministrarse mediante el entorno. La exportación filtra variables cuyos nombres parecen secretos y el registro oculta sus valores conocidos; ese filtrado por nombres no sustituye una revisión del contenido compartido. Git se consulta localmente; fetch, pull, push u otras acciones se realizan mediante recetas confirmadas. No hay commits, publicación ni push automáticos acordados.

## 9. Árbol de datos del programa

Ruta predeterminada en Windows: `%LOCALAPPDATA%\ProjectBench\data`. Puede cambiarse con `--data-dir` o `PROJECTBENCH_DATA_DIR`. Los directorios se crean según las operaciones utilizadas.

```text
%LOCALAPPDATA%/ProjectBench/
├── startup.json                      # Configuración del arranque automático, fuera de data
└── data/
    ├── projectbench.sqlite3           # Registros y relaciones del taller
    ├── projectbench.sqlite3-wal       # Auxiliar SQLite; puede existir mientras está en uso
    ├── projectbench.sqlite3-shm       # Auxiliar SQLite; puede existir mientras está en uso
    ├── documents/
    │   └── <id-documento>/
    │       └── <id-documento>-<nombre> # Copias de documentos de variantes/movimientos
    ├── project-runs/
    │   ├── <id-ejecucion>.json        # Registro de ejecución
    │   └── <id-ejecucion>.log         # Salida de herramientas
    ├── cache/
    │   └── git-graphs/               # Gráficos derivados del repositorio local
    ├── logs/                         # Exportación de eventos y diagnóstico del backend
    └── backups/
        └── <id-copia>.zip             # Instantánea SQLite, documentos y manifiesto de copia
```

Los documentos de proyectos/partes están en `<raíz>/.docs/`; sus registros están en SQLite. Los de variantes/movimientos se copian bajo `data/documents/`. Un enlace conserva la referencia original y depende de que su destino siga accesible.

## 10. Datos intermedios y generados

Se consideran intermedios los datos que permiten pasar de la ficha y los archivos originales a una acción, vista o resultado. Conviene distinguir lo regenerable de lo que conserva evidencia histórica.

| Dato | Estructura o contenido | Ubicación y ciclo de vida |
| --- | --- | --- |
| Detección de metadatos | Archivo fuente, ficha propuesta, número de partes y versión encontrada | Respuesta de consulta; requiere aceptación para registrar cambios |
| Candidatos de versión | Fuente, valor original, base numérica, ámbito, propietario, origen trabajo/HEAD, seguimiento Git y prioridad | Resultado derivado; detectar no modifica la versión registrada |
| Plan de metadatos | Operación, revisión esperada, contenido y huella del archivo | Previsualización temporal; cambios posteriores invalidan su aplicación |
| Plan de ejecución | Acción, perfil, argumentos y configuración revisada | Confirmación temporal de cinco minutos; no es una receta permanente |
| Registro de ejecución | Identidad, proyecto, estado y datos del lanzamiento/resultado | `project-runs/<id>.json`; historial separado de la ficha |
| Consola | Salida textual de las herramientas | `project-runs/<id>.log`; límite aproximado de 2 MiB por tarea |
| Vista reciente de consola | Fragmento de salida para la interfaz | Hasta 100.000 caracteres recientes; no representa necesariamente toda la salida |
| Lista reciente de ejecuciones | Resumen del historial del proyecto | Consulta de las últimas 50; no implica borrado automático del resto |
| Gráfico Git | Representación de ramas, etiquetas y uniones | Caché en `cache/git-graphs`; requiere git-big-picture y Graphviz |
| Eventos exportados | Representación legible de eventos confirmados | `logs/`; SQLite conserva el evento de negocio original |
| Exportaciones JSON/CSV | Datos serializados con contratos de intercambio | Archivo solicitado por el usuario; validar al importar |
| Intermedios de compilación | Objetos, temporales, mapas, cachés o paquetes de la herramienta | Dentro del proyecto según la receta; ProjectBench no define su esquema universal |
| Entregables | Firmware, aplicación, Gerbers u otros resultados finales | Ubicación definida por la herramienta; no se catalogan automáticamente todos como documentos |

Los archivos auxiliares WAL/SHM pertenecen al funcionamiento de SQLite; no son documentos portables del proyecto. Para copiar una base en uso se debe utilizar el mecanismo de copia del programa o una instantánea coherente.

**Propuesta para artefactos futuros:** si se desea catalogar automáticamente intermedios y entregables, definir un registro con ID de artefacto, proyecto/parte, ejecución de origen, función, ruta relativa, formato, tamaño, SHA-256, fecha, herramienta y versión, referencia Git y política de retención. Este contrato todavía no está implementado como catálogo general ni debe añadirse al manifiesto suponiendo que el programa lo interpretará.

## 11. Materiales asociados al proyecto

La gestión conecta proyectos con el inventario mediante IDs. Una necesidad declara una cantidad; no mueve material. La existencia física se identifica por variante, ubicación y estado, sin número de serie obligatorio por unidad.

Ejemplo: declarar dos placas necesarias deja intacto el almacén; trasladarlas al proyecto reduce el almacén y conserva dos unidades en uso. Si una se avería cambia su estado. Devolverlas conserva sus condiciones reales. Consumir o dar de baja registra una salida irreversible. Pausar un proyecto no devuelve automáticamente sus materiales.

Los movimientos se revisan y confirman, se aplican en transacción y no se editan ni eliminan del historial. Una corrección usa reversión o ajuste justificado. Los saldos no pueden ser negativos. La cobertura distingue material utilizable de averiado.

**Pendientes de ampliar:** reservas, sustitutos compatibles y un flujo integral de desmontaje por lote. No se gestionan precios en este alcance.

## 12. Recorrido de gestión de un proyecto

1. **Incorporar:** seleccionar una raíz existente o crear la ficha; detectar `.project` si existe y revisar lo encontrado.
2. **Identificar:** registrar nombre, descripción, estado, tipos y carpeta. Conservar el ID aunque cambie el nombre.
3. **Descomponer:** registrar partes con rutas relativas, versiones opcionales y vínculos cuando corresponda.
4. **Documentar:** adjuntar enlaces o copias al proyecto o a sus partes, manteniendo su propietario.
5. **Preparar:** revisar herramientas detectadas, recetas y perfiles. Instalar dependencias solo mediante una acción explícita.
6. **Trabajar:** ejecutar planes confirmados y consultar resultados, Git y actividad.
7. **Gestionar material:** declarar necesidades y registrar entradas, asignaciones, cambios de estado, devoluciones o consumo.
8. **Versionar:** revisar propuestas detectadas o introducir la versión manualmente y confirmar su cambio con motivo.
9. **Transportar:** exportar el manifiesto y copiar los archivos del proyecto; en otro ordenador registrar su nueva raíz y revisar la carga.
10. **Conservar:** respaldar el taller, el código y los archivos externos necesarios; revisar por separado los materiales al pausar o dejar inactivo.

La ventana reúne Resumen, Carpeta, Git, Herramientas, Materiales, Documentos y Actividad. Los accesos Abrir, Carpeta, Git y Actividad llevan a la sección correspondiente. Actividad muestra los últimos 200 eventos del proyecto y sus ámbitos relacionados.

## 13. Portabilidad, copias y recuperación

Hay tres ámbitos complementarios de conservación:

- **Carpeta del proyecto:** fuentes, diseños, manifiesto, documentación propia y copias `.docs`. Git puede conservar los archivos elegidos, según `.gitignore`.
- **Base del taller:** fichas, vínculos, versiones, inventario, movimientos y eventos. El manifiesto no sustituye esta base.
- **Resultados y referencias externas:** ejecuciones, archivos enlazados y otros recursos que pueden quedar fuera de una copia estándar.

La copia estándar genera un ZIP con instantánea de SQLite, documentos registrados en modo copia y un manifiesto con hashes y enlaces externos. Enumera los enlaces, pero no copia sus destinos. Tampoco copia por completo las carpetas de código ni incluye automáticamente `project-runs` o la caché gráfica. Para conservar salidas de herramientas hay que incluir `project-runs` en una copia adicional del directorio de datos.

La restauración se hace en un directorio nuevo. Tras trasladar proyectos a otro ordenador, deben revisarse raíces, enlaces, ejecutables, perfiles y credenciales locales. Conservar los archivos no garantiza que las herramientas estén instaladas.

## 14. Diseño aún pendiente

| Tema planteado | Qué falta concretar |
| --- | --- |
| Plantillas: vacío, carpeta existente, Python, web, Arduino/firmware, PCB y mixto | Selección, esquema, recursos, vista previa y resolución de colisiones |
| Composición de una versión general | Instantánea de las versiones exactas de cada parte y su relación con Git |
| Jerarquía y relaciones portables | Representación completa de `parent_id` y relaciones entre partes en el manifiesto |
| Documentación por parte | Decidir si una parte tendrá carpeta `.docs` propia |
| Catálogo de artefactos | Metadatos, asociación a ejecuciones, retención y consulta |
| Git y publicación | Unidad de repositorio, tags, versiones repetidas y cambios sin publicar |
| Personalización | Evolución de esquemas de idioma, tema y preferencias JSON |
| Interfaz de escritorio | pywebview está en la dirección acordada; no confundirlo con la interfaz web actual |

## 15. Fuentes y mantenimiento

Para discrepancias sobre el comportamiento implementado, contrastar el código y sus contratos actuales. Los documentos preliminares contienen propuestas y decisiones históricas que pueden haber sido sustituidas.

- [Metadatos, herramientas y ventana de proyecto](../interfaces/ventana-proyecto.md).
- [Versiones, plantillas y configuración](../05-versiones-plantillas-y-configuracion.md).
- [Arquitectura preliminar y responsabilidades](../03-arquitectura-preliminar.md).
- [Modelo preliminar de datos](../datos/modelo-preliminar.md).
- [Materiales y movimientos](../datos/materiales-y-movimientos.md).
- [Guía del backend](../backend/guia.md).
- Contratos ejecutables: [models.py](../../src/projectbench/models.py), [project_identity.py](../../src/projectbench/project_identity.py), [project_tools.py](../../src/projectbench/project_tools.py), [documents.py](../../src/projectbench/documents.py), [esquema SQLite](../../src/projectbench/migrations/001_initial.sql) y [backup.py](../../src/projectbench/backup.py).

Actualizar este README cuando cambien el manifiesto, la persistencia, las rutas administradas o los flujos de gestión; mantener la distinción entre disponible, acordado y propuesto.
