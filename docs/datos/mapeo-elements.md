# Mapeo de Element y Specs

Fuente observada: `program/src/elements.py`, identificada por el usuario como ElectroStock/src/elements.py. Mapeo propuesto a partir de sus requisitos. No es código de migración ni esquema final.

Cantidades enteras no significa redondear voltajes, corrientes o potencias. Los campos originales se conservan en este inventario incluso cuando el usuario excluye su función.

| Clase y campo | Tipo original | Línea | Destino propuesto | Tratamiento |
| --- | --- | --- | --- | --- |
| Specs.pin_count | `int` | 15 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.voltage | `float` | 17 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.voltage_min | `float` | 18 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.voltage_max | `float` | 19 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.voltage_power | `float` | 20 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.voltage_signal | `float` | 21 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.current_max | `float` | 22 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.power_max | `float` | 23 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.cores | `int` | 25 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.controller | `str` | 26 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.flash_mb | `int` | 28 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.ram_mb | `int` | 29 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.psram_mb | `int` | 30 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.wifi | `bool` | 32 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.bluetooth | `bool` | 33 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.usb | `bool` | 34 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.spi | `int` | 36 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.uart | `int` | 37 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.i2c | `int` | 38 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.can | `int` | 39 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.pwm | `int` | 40 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.adc | `int` | 42 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.adc_resolution | `int` | 43 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.resolution | `str` | 45 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Specs.interfaces | `list[str]` | 47 | Especificaciones de variante | Conservar nombre y tipo de origen; definir unidad, ausencia y validación. No usar 0 como “desconocido” por defecto sin decidirlo. |
| Element.id | `str` | 56 | Variante/registro de origen | Conservar ID original como clave de importación; resolver identidad final. |
| Element.name | `str` | 57 | Familia/variante | Nombre visible; no es clave única. |
| Element.part_number | `str` | 58 | Variante | Referencia fabricante; revisar duplicados con fabricante y specs. |
| Element.supplier | `str` | 59 | Proveedor/origen de entrada | Conservar información; decidir atributo simple o dato por entrada. |
| Element.manufacturer | `str` | 60 | Variante | Fabricante, separado del proveedor. |
| Element.lcsc_code | `str` | 61 | Variante/referencia externa | Código externo con su procedencia. |
| Element.barcode | `str` | 62 | Variante/referencia externa | Código opcional del tipo; no exige identidad por pieza. |
| Element.category | `str` | 66 | Clasificación | Catálogo editable con referencias estables. |
| Element.subcategory | `str` | 67 | Clasificación | Relación con categoría por definir. |
| Element.package | `str` | 68 | Variante | Encapsulado o tipo de módulo; relevante para diferencias. |
| Element.tags | `list[str]` | 69 | Etiquetas de catálogo | Lista normalizada para búsqueda. |
| Element.stock | `Stock` | 73 | Existencia por variante/ubicación/estado | Cantidad int; saldo derivado de movimientos, no otro contador paralelo. |
| Element.reserved_stock | `Stock` | 74 | Reserva opcional | Pendiente: no activar como requisito confirmado. |
| Element.minimum_stock | `Stock` | 75 | Política de mínimo | Conservar como posibilidad; alertas y alcance pendientes. |
| Element.location | `str` | 76 | Ubicación y existencia | Sustituir cadena global por referencia a ubicación; puede repartirse. |
| Element.state | `str` | 77 | Estado y existencia | No fijar un único estado global a todas las unidades. |
| Element.verified | `bool` | 78 | Verificación de existencia/grupo | Definir qué cantidad fue verificada; no identidad individual. |
| Element.purchase_date | `Calendar` | 82 | Entrada/origen de material | Fecha sin gestión de precios; múltiples compras requieren entradas. |
| Element.creation_date | `Calendar` | 83 | Auditoría de ficha | Fecha de alta y procedencia. |
| Element.last_update | `Calendar` | 84 | Auditoría de entidad | Actualización automática coherente con operación. |
| Element.last_inventory_check | `Calendar` | 85 | Verificación de existencia | Asociar al alcance real del recuento. |
| Element.purchase_price | `float` | 89 | Excluido por petición | Solo documentado en origen; no incorporar precio al producto. |
| Element.estimated_price | `float` | 90 | Excluido por petición | Sin valoración económica en ProjectBench. |
| Element.currency | `str` | 91 | Excluido por petición | No necesaria sin gestión de precios. |
| Element.url_shop | `str` | 95 | Referencia externa | Enlace informativo opcional, sin compras/precios implícitos. |
| Element.url_specs | `str` | 96 | Documento/referencia externa | Datasheet en línea o documentación técnica. |
| Element.images | `Images` | 100 | Documentos asociados | Imágenes enlazadas o copiadas; normalizar tipo. |
| Element.datasheets | `list[str]` | 101 | Documentos asociados | Adjuntos del componente y copia opcional a .docs del proyecto. |
| Element.files | `list[str]` | 102 | Documentos asociados | Esquemas, pinouts, manuales y otros formatos; vista previa según soporte. |
| Element.description | `str` | 106 | Familia/variante | Descripción libre; definir búsqueda e idioma del contenido. |
| Element.references | `list[str]` | 107 | Referencias alternativas | Alias y referencias de búsqueda; no equivalencia técnica automática. |
| Element.specs | `Specs` | 111 | Especificaciones por variante | Conservar campos de Specs y permitir ampliar mediante esquema validado. |
| Element.project_use | `bool` | 115 | Dato derivado | Hay existencias asignadas a proyectos; no booleano editable independiente. |
| Element.project_stock | `Stock` | 116 | Asignaciones y movimientos | Agrupar cantidades realmente en uso por proyecto/parte/estado. |
| Element.project_date | `Calendar` | 117 | Movimiento/asignación | Fecha por operación; puede haber múltiples usos. |
| Element.project_name | `str` | 118 | Relación por ID de proyecto | Nombre se consulta; no duplicarlo como identidad. |
| Element.projects | `list[str]` | 119 | Relaciones y movimientos por proyecto | Distinguir necesario, en uso y relación histórica. |

## Revisión necesaria antes del esquema

- Diferenciar dato desconocido de valor cero y de no aplicable; el prototipo usa ceros de forma amplia.
- Documentar unidad de voltage, voltage_power, voltage_signal, current_max y power_max; no deducir semántica solo por nombre.
- Flash/RAM/PSRAM y límites de medida deben validar rangos y unidades sin perder datos de variantes.
- Listas, fechas, Stock y objetos anidados necesitan serialización y reconstrucción explícitas.
- No fusionar automáticamente variantes por nombre, alias, encapsulado o coincidencia parcial de specs.
- El proveedor y fecha de compra pueden variar entre entradas de la misma variante; decidir antes de fijarlos en una ficha global.
- Ninguna exclusión funcional borra el archivo original ni sus datos.
