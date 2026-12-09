# Backend de datos de ProjectBench 0.1.1

Implementación inicial del 8 de diciembre de 2026. Código en src/projectbench, migración SQLite en migrations/001_initial.sql y pruebas en tests. Una persona, un servicio y una base local. Los IDs son estables e independientes de nombres y rutas.

## Persistencia

Base en `%LOCALAPPDATA%/ProjectBench/data/projectbench.sqlite3`, configurable mediante --data-dir o PROJECTBENCH_DATA_DIR. Tablas STRICT, claves foráneas activas por conexión, restricciones de rango y migración versionada. Rechaza una base con schema superior al soportado.

Cada escritura usa BEGIN IMMEDIATE. Movimientos, saldos, evento y clave de idempotencia se confirman juntos. Los lotes se aplican completos o se revierten. No hay cantidades negativas ni modificación/borrado de movimientos; una reversión es un movimiento compensatorio que comprueba existencias actuales.

GET /api/v1/integrity comprueba SQLite, relaciones y concordancia de saldos con el historial. Las copias se cancelan si la comprobación falla.

| Área | Tablas |
| --- | --- |
| Proyectos | projects, parts, part_relations, version_history |
| Inventario | variants, locations, conditions, balances |
| Materiales | material_needs, movements |
| Documentos | documents, con FK al propietario |
| Historial y configuración | events, idempotency, settings, schema_migrations |

Una existencia agrupa variante, ubicación y estado. No hay identidad individual por pieza. stock_summary informa total poseído, en proyectos, disponible utilizable y no utilizable.

## Proyectos y versiones

- GET/POST /api/v1/projects; GET/PATCH /api/v1/projects/{id}.
- POST /api/v1/projects/{id}/parts; GET/PATCH /api/v1/parts/{id}.
- POST /api/v1/part-relations, entre partes del mismo proyecto.
- GET /api/v1/projects/{id}/versions y /api/v1/parts/{id}/versions.

La carpeta raíz debe ser absoluta y existir. Partes usan rutas relativas dentro de la raíz; se rechaza escape por .. o por enlaces que salgan del proyecto. Cada proyecto y parte recibe una ubicación lógica para material.

Versión sin asignar si no se proporciona. Formato manual: {a,b,c}, cada campo entero estricto 0–255. Booleanos, floats, strings y fuera de rango se rechazan. Sin incrementos ni acarreo. La versión del backend y schema de SQLite son conceptos independientes.

PATCH requiere expected_revision. Una revisión antigua devuelve 409 para evitar sobrescribir cambios de otra ventana. Desde 0.1.1, PATCH no admite cambiar ni borrar la versión: devuelve 409 version_locked. La versión inicial puede declararse al crear por API; la web deja la versión sin asignar hasta gestionarla expresamente.

Cambiar una versión existente requiere dos pasos: POST /api/v1/projects/{id}/version/preview y POST /api/v1/projects/{id}/version (o /parts/{id}/version). Ambos reciben el mismo cuerpo:

```json
{"expected_revision":1,"version":{"a":0,"b":1,"c":1},"reason":"Entrega revisada"}
```

La previsualización no deja cambios. La aplicación exige Idempotency-Key y el X-Confirmation-Token devuelto, ligado al cuerpo y válido cinco minutos. Se revalida la revisión, se guarda el historial y un evento version.changed con motivo. La versión instalada de ProjectBench es de solo lectura; la entrega 0.1.1 incrementa el último campo respecto a 0.1.0. El arranque no modifica versiones de proyectos.

Archivar: status=archived en proyecto o archived=true en variante. No borra necesidades, stock ni historial. Nombres de estado y metadata permiten ampliar la descripción.

## Variantes, estados y ubicaciones

- GET/POST /api/v1/variants; GET/PATCH /api/v1/variants/{id}.
- GET/POST /api/v1/conditions; PUT /api/v1/conditions/{id}.
- GET/POST /api/v1/locations; PUT /api/v1/locations/{id}.
- GET /api/v1/balances; POST /api/v1/balances/verify.

Una variante incluye nombre, familia, referencia, fabricante/proveedor, LCSC/barcode, clasificación, encapsulado, etiquetas, referencias, descripción, enlaces, mínimo de stock, fecha de compra informativa, specs y metadata. Documentos se relacionan separadamente. No se aceptan precios.

Specs conserva los grupos del prototipo y usa null para desconocido; extra admite ampliaciones. Magnitudes técnicas admiten decimales; cantidades de material son enteras. Flash/RAM/PSRAM permiten fracciones de MB, una adaptación al modelo original. No se impone semántica nueva a voltage_power o voltage_signal sin especificación del usuario.

Duplicado exacto: referencia (o nombre si no hay referencia), fabricante, encapsulado y especificaciones iguales. Devuelve 409 con el ID existente. Diferencias técnicas permiten variantes distintas; alias no implica equivalencia eléctrica.

Filtros: q, category, tag, spec_key/spec_value, archived, limit y offset. Ejemplo: `/api/v1/variants?spec_key=voltage&spec_value=3.3`. spec_value se interpreta como JSON simple si es posible. Listados de proyectos, variantes, movimientos y eventos admiten límites y paginación. Búsqueda en contenido de PDF u otros formatos pendiente.

Estados iniciales: new, used, worn y broken. Los tres primeros son utilizables por defecto. Cambiar usable afecta a la cobertura calculada de todas las existencias en ese estado. Ubicaciones permiten jerarquía sin ciclos y vínculos a proyecto/parte. Cambiar nombre/padre no sustituye un traslado ni cambia propietario.

## Necesidades y material en uso

- POST /api/v1/projects/{id}/needs; PUT/DELETE /api/v1/needs/{id}.
- GET /api/v1/projects/{id}/materials devuelve necesidades, cobertura utilizable, faltantes y material asignado.

Una necesidad no descuenta stock. La cobertura se calcula en su ámbito exacto (proyecto general o parte), evitando contar dos veces el mismo material entre necesidades generales y de parte. Asignar o devolver es trasladar entre almacén y ubicación del proyecto/parte. Desmontar usa un lote revisado de traslados; mantiene necesidades. Reservas opcionales todavía no se implementan.

## Movimientos y confirmación

Tipos: entry, transfer, condition, consume, discard, adjustment. Cantidad entera positiva. El tipo y la presencia de origen/destino se validan. condition conserva ubicación; transfer puede cambiar ubicación y estado si se indica.

```json
{
  "variant_id":"ID_VARIANTE",
  "quantity":2,
  "kind":"transfer",
  "source":{"location_id":"ID_ALMACEN","condition_id":"new"},
  "destination":{"location_id":"ID_PROYECTO","condition_id":"new"},
  "reason":"Montaje de prototipo"
}
```

POST /api/v1/movements exige Idempotency-Key (1–128 caracteres) como cabecera. Repetir clave y cuerpo devuelve el mismo movimiento; reutilizar clave con otro cuerpo da 409.

Consumo, baja y ajuste requieren previsualización:

1. POST /api/v1/movements/preview con el cuerpo definitivo.
2. Revisar el plan. Valida saldos sin dejar escrituras.
3. Enviar el mismo cuerpo a /movements con Idempotency-Key y X-Confirmation-Token devuelto.

El token está firmado, ligado al plan y caduca a los cinco minutos. Cambiar el cuerpo lo invalida. Al aplicar se revalidan los saldos actuales.

Lotes: /movements/batch/preview y /movements/batch, cuerpo `{"movements":[...]}`, máximo 500. Un token se liga al lote completo cuando contiene acciones de impacto.

Reversión: /movements/{id}/reverse/preview y /reverse, cuerpo `{"reason":"Corrección"}`. Solo una reversión directa por movimiento. Conserva el original y puede fallar si el material ya no está en el destino.

## Documentos

- POST /api/v1/documents: owner_type (project, part, variant, movement), owner_id, label, mode (link/copy), source (archivo local o URL HTTP(S) para enlaces).
- POST /api/v1/documents/upload: body binario application/octet-stream y query owner_type, owner_id, label, filename. Adecuado para portátil/móvil, sin rutas del servidor.
- GET /api/v1/documents?owner_type=project&owner_id=...
- GET /api/v1/documents/{id}/file: descarga como adjunto de un archivo registrado.

Copias de proyecto/parte van a .docs de la raíz con nombre único. Copias de variante/movimiento van al directorio de datos. Se guarda SHA-256. URLs se enlazan, sin descarga automática. Límite documental 50 MiB; peticiones generales 10 MiB. Fallar la escritura revierte la copia propia; no sobrescribe archivos existentes.

## Eventos, configuración e intercambio

- GET /api/v1/events?after=SECUENCIA, cursor de eventos confirmados. latest=true selecciona los últimos limit eventos y mantiene el resultado en orden ascendente de secuencia; la web lo usa para actividad reciente.
- GET/PUT /api/v1/settings/{locale|theme|preferences}, configuración JSON sin credenciales.
- GET /api/v1/summary y /api/v1/integrity.
- GET /api/v1/exports/catalog.json, catálogo de proyectos raíz y variantes, formato 1.
- GET /api/v1/exports/variants.csv, UTF-8 con BOM, specs/tags/references como JSON en celdas.
- POST /api/v1/imports/catalog/preview y /imports/catalog, alta atómica con token e Idempotency-Key.
- POST /api/v1/imports/variants-csv/preview con text/csv, devuelve validación, payload canónico y token para aplicar por imports/catalog.

El catálogo crea IDs nuevos y no es una copia completa: partes, saldos e historial se preservan mediante backup. Importar detecta duplicados y falla sin altas parciales. Los tres formatos heredados de los comprimidos necesitan adaptadores específicos; no se convierten silenciosamente.

Eventos se guardan con el cambio y se proyectan a logs/events.log. Si falla el log, permanecen pendientes en SQLite. Una caída tras escribir y antes de marcar puede repetir un ID en el log; el lector debe deduplicar por ID. El .log no decide saldos.

## Copias y restauración

POST /api/v1/backups; GET /api/v1/backups/{id}/file. CLI: projectbench backup y projectbench restore COPIA DESTINO_NUEVO.

Instantánea coherente mediante backup SQLite. ZIP con base, manifiesto y documentos copiados, incluidos .docs. Enlaces externos se enumeran, sin empaquetar su contenido. Carpetas de código quedan bajo gestión del proyecto/Git.

Restaurar exige carpeta nueva y valida integridad, relaciones, concordancia de stock y hashes. Remapea documentos copiados al nuevo directorio; no sobrescribe la base en uso ni las raíces originales. Contraseñas remotas y clave de confirmación no se exportan.

## Acceso

Loopback por defecto. Red local exige PROJECTBENCH_PASSWORD; usuario PROJECTBENCH_USERNAME (default taller). Basic sobre HTTP no cifra credenciales: usar HTTPS con --cert/--key para acceso cifrado. Proxy headers desactivados para distinguir acceso remoto real. Host y origen se validan; CORS no se habilita indiscriminadamente.

Los endpoints /api/prototype/hello y /health conservan compatibilidad con el intercambio de capacidades del navegador. La respuesta identifica la aplicación y su versión; el nombre de ruta es heredado. /api/prototype/version está retirado y devuelve 409: el editor libre de prueba ya no puede cambiar versiones.

Swagger /docs permite probar la API; su interfaz predeterminada carga recursos de CDN. /openapi.json y la página de conexión funcionan sin esos recursos externos.

## Alcance actual

Implementados backend persistente, API, copias, intercambio y web conectada con formularios de proyectos, partes, módulos y movimientos. La web también gestiona necesidades, adjuntos, ubicaciones, estados, versiones protegidas y configuración. Conserva el diagnóstico del cliente en la ventana de opciones. La ventana de proyecto incorpora recetas confirmadas, consola, consulta/operaciones Git, mapa git-big-picture, versiones detectadas y metadatos .project. La clasificación distingue ámbitos Software/Hardware, tipos de parte y lenguajes; se guarda en metadata.classification y se agrega para los listados y fichas. Consulta [Ventana de proyecto](../interfaces/ventana-proyecto.md). Plantillas, importadores específicos de los originales y ventana pywebview siguen pendientes.

Referencias: [FastAPI](https://fastapi.tiangolo.com/tutorial/bigger-applications/), [Pydantic](https://pydantic.dev/docs/validation/latest/api/pydantic/standard_library_types/), [transacciones SQLite](https://www.sqlite.org/lang_transaction.html), [cliente de pruebas Starlette](https://starlette.dev/testclient/).
