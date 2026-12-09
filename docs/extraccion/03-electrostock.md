# Extracción técnica de ElectroStock recibido como program

Revisión estática del 8 de diciembre de 2026. Se distinguen formatos observados de adaptaciones propuestas. Las referencias son rutas internas de la fuente y líneas de la copia revisada.

## Formatos observados

### ES01 · Especificaciones técnicas

Ubicación: `src/elements.py; dataclass y JSON`.

Productores o constructores: `src/elements.py:123` · `Element.from_json`

Lectores: `src/elements.py:126` · `Element.to_json`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| pin_count | int | 0 | Anotación original sin validación automática de dominio. |
| voltage | float | 0.0 | Anotación original sin validación automática de dominio. |
| voltage_min | float | 0.0 | Anotación original sin validación automática de dominio. |
| voltage_max | float | 0.0 | Anotación original sin validación automática de dominio. |
| voltage_power | float | 0.0 | Anotación original sin validación automática de dominio. |
| voltage_signal | float | 0.0 | Anotación original sin validación automática de dominio. |
| current_max | float | 0.0 | Anotación original sin validación automática de dominio. |
| power_max | float | 0.0 | Anotación original sin validación automática de dominio. |
| cores | int | 0 | Anotación original sin validación automática de dominio. |
| controller | str | '' | Anotación original sin validación automática de dominio. |
| flash_mb | int | 0 | Anotación original sin validación automática de dominio. |
| ram_mb | int | 0 | Anotación original sin validación automática de dominio. |
| psram_mb | int | 0 | Anotación original sin validación automática de dominio. |
| wifi | bool | False | Anotación original sin validación automática de dominio. |
| bluetooth | bool | False | Anotación original sin validación automática de dominio. |
| usb | bool | False | Anotación original sin validación automática de dominio. |
| spi | int | 0 | Anotación original sin validación automática de dominio. |
| uart | int | 0 | Anotación original sin validación automática de dominio. |
| i2c | int | 0 | Anotación original sin validación automática de dominio. |
| can | int | 0 | Anotación original sin validación automática de dominio. |
| pwm | int | 0 | Anotación original sin validación automática de dominio. |
| adc | int | 0 | Anotación original sin validación automática de dominio. |
| adc_resolution | int | 0 | Anotación original sin validación automática de dominio. |
| resolution | str | '' | Anotación original sin validación automática de dominio. |
| interfaces | list[str] | None | Anotación original sin validación automática de dominio. |

- Conservar inventario original y usar datos/mapeo-elements.md para la separación propuesta.
- Las anotaciones no validan ni reconstruyen tipos anidados. Los precios quedan excluidos del producto por petición del usuario.

### ES02 · Ficha original del elemento

Ubicación: `src/elements.py; dataclass y JSON`.

Productores o constructores: `src/elements.py:123` · `Element.from_json`

Lectores: `src/elements.py:126` · `Element.to_json`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| id | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| name | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| part_number | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| supplier | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| manufacturer | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| lcsc_code | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| barcode | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| category | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| subcategory | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| package | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| tags | list[str] | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| stock | Stock | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| reserved_stock | Stock | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| minimum_stock | Stock | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| location | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| state | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| verified | bool | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| purchase_date | Calendar | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| creation_date | Calendar | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| last_update | Calendar | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| last_inventory_check | Calendar | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| purchase_price | float | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| estimated_price | float | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| currency | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| url_shop | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| url_specs | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| images | Images | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| datasheets | list[str] | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| files | list[str] | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| description | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| references | list[str] | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| specs | Specs | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| project_use | bool | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| project_stock | Stock | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| project_date | Calendar | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| project_name | str | obligatorio en constructor | Anotación original sin validación automática de dominio. |
| projects | list[str] | obligatorio en constructor | Anotación original sin validación automática de dominio. |

- Conservar inventario original y usar datos/mapeo-elements.md para la separación propuesta.
- Las anotaciones no validan ni reconstruyen tipos anidados. Los precios quedan excluidos del producto por petición del usuario.

### ES03 · Base JSON de elementos

Ubicación: `data/edb/database.json`.

Productores o constructores: `src/database.py:28` · `DB.save`

Lectores: `src/database.py:18` · `DB.load`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| raíz | array Element serializado | [] al crear | Sin schema ni metadatos de versión. |
| id | campo de Element | sin unicidad comprobada | get_by_id devuelve la primera coincidencia. |

- Lectura/escritura directa de toda la lista; no hay transacciones, bloqueo, escritura atómica ni movimientos.
- DB.list devuelve la lista mutable interna; modificarla no guarda automáticamente. No trasladar como persistencia central.

### ES04 · Cantidad Stock

Ubicación: `objeto en memoria`.

Productores o constructores: `src/stock.py:12` · `Stock.set`; `src/stock.py:18` · `Stock.add`; `src/stock.py:21` · `Stock.remove`

Lectores: `src/stock.py:9` · `Stock.get`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| _quantity | int por coerción | 0 | set convierte con int y rechaza negativo; add/remove tienen otras reglas. |

- add puede reducir con cantidades negativas. remove limita a cero si falta stock y aumenta al restar un negativo. int acepta/trunca entradas que el contrato nuevo debe rechazar.
- No implementa protocolo de serialización; asdict no convierte automáticamente este objeto ordinario a JSON.

### ES05 · Fechas Calendar

Ubicación: `strings devueltos por helpers`.

Productores o constructores: `src/calendar.pt.py:11` · `Calendar.today`; `src/calendar.pt.py:15` · `Calendar.now`

Lectores: `src/calendar.pt.py:19` · `Calendar.validate`; `src/calendar.pt.py:27` · `Calendar.parse`; `src/calendar.pt.py:31` · `Calendar.compare`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| fecha | string | formato %Y-%m-%d | validate/parse usan strptime; definir forma canónica nueva. |
| instante | ISO string | datetime.now local | Sin zona horaria explícita en now(). |
| comparación | integer | -1, 0 o 1 | Compare parsea ambas fechas. |

- El archivo recibido calendar.pt.py no satisface import src.calendar. La clase es de helpers estáticos; anotaciones Calendar en Element no definen por sí solas el formato persistido.

### ES06 · Error de dominio

Ubicación: `objeto Error`.

Productores o constructores: `src/error.py:5` · `Error.__init__`

Lectores: `src/error.py:12` · `Error.__bool__`; `src/error.py:9` · `Error.__str__`

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| code | integer | -1 | DB usa 100 para elemento inválido y 101 para no encontrado. |
| message | string | Unknown error | str genera [ERR: código] mensaje. |
| booleano | false | siempre | Permite if result, pero debe unificarse con errores de la API nueva. |

- No es excepción; devolver Error no interrumpe por sí mismo la operación.

### ES07 · Referencia Image

Ubicación: `objeto Image`.

Productores o constructores: `src/images.py:7` · `Image.__init__`

Lectores: Sin consumidor completo implementado en la fuente.

| Campo | Tipo observado | Presencia o valor inicial | Regla o significado |
| --- | --- | --- | --- |
| file | Path | parámetro directory | Referencia únicamente; no copia ni valida existencia. |

- Element importa Images, que no está definido en images.py. IMAGES_FOLDER tampoco se crea explícitamente por el constructor.

## Utilidades y contratos agrupados

### U24 · Persistencia y consultas de elementos

Fuentes: `src/database.py:11` · `DB`

- **Entradas:** Element, atributo/valor o ID
- **Salidas:** True/Error, lista, Element o None
- **Efectos:** Carga/guarda lista JSON completa; sin unicidad/transacciones
- **Errores y límites:** Error 100/101; I/O y JSON pueden propagarse
- **Dependencias:** Element, Error, folders
- **Adaptación propuesta:** Conservar solo como referencia de importador; sustituir operaciones centrales por SQLite.

### U25 · Modelo y serialización

Fuentes: `src/elements.py:13` · `Specs`; `src/elements.py:52` · `Element`

- **Entradas:** Campos o dict plano
- **Salidas:** Dataclasses; asdict
- **Efectos:** Conversión en memoria
- **Errores y límites:** Imports rotos y objetos anidados no serializables automáticamente
- **Dependencias:** dataclasses, Stock, Calendar, Images
- **Adaptación propuesta:** Conservar riqueza de campos, normalizar y validar relaciones y objetos anidados.

### U26 · Cantidades

Fuentes: `src/stock.py:3` · `Stock`

- **Entradas:** Cantidad o delta
- **Salidas:** int/string o mutación sin retorno
- **Efectos:** Modifica _quantity
- **Errores y límites:** ValueError si set negativo; add/remove admiten casos incoherentes
- **Dependencias:** stdlib
- **Adaptación propuesta:** Sustituir por cantidades int estrictas y movimientos sin recorte silencioso.

### U27 · Fechas

Fuentes: `src/calendar.pt.py:6` · `Calendar`

- **Entradas:** Strings de fecha
- **Salidas:** Fecha/instante, bool, datetime o -1/0/1
- **Efectos:** Lee reloj local
- **Errores y límites:** validate solo captura ValueError; TypeError puede propagarse
- **Dependencias:** datetime
- **Adaptación propuesta:** Adaptar con fechas e instantes diferenciados y zona explícita.

### U28 · Rutas y adjuntos

Fuentes: `src/folders.py:7` · `get_origin`

- **Entradas:** cwd o ejecutable empaquetado
- **Salidas:** Path raíz
- **Efectos:** El módulo crea data/edb al importar
- **Errores y límites:** from sys import frozen puede fallar en Python normal
- **Dependencias:** pathlib, sys
- **Adaptación propuesta:** Sustituir inicialización implícita por configuración de servicio/documentos.

### U29 · Error y referencia de imagen

Fuentes: `src/error.py:3` · `Error`

- **Entradas:** code y message
- **Salidas:** Objeto falsy y texto
- **Efectos:** Solo memoria
- **Errores y límites:** No es excepción
- **Dependencias:** stdlib
- **Adaptación propuesta:** Unificar códigos de error de API; Image queda como prototipo de documentos, no gestor completo.

## Estado del prototipo

main.py crea una ventana pywebview de 600×400 con HTML/CSS/JS de web.py; muestra texto y un botón de demostración. No hay puente para gestionar inventario desde esa ventana.

Bloqueos observados: import de src.calendar frente a archivo calendar.pt.py; import de Images frente a clase Image; from sys import frozen no existe en Python normal. Incluso resueltos, Element.from_json no reconstruye anidados y Stock no tiene serialización JSON implementada.

Las asignaciones del modelo mezclan booleano, nombre de proyecto, lista y cantidades. ProjectBench las separa en necesidad, movimiento y uso por proyecto/parte. El mapeo de los 62 campos originales ya está en datos/mapeo-elements.md.

No se han localizado pruebas, manifiesto de dependencias ni licencia explícita en este pequeño prototipo. pywebview es una dependencia observada por import, no una versión verificada.
