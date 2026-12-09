# Pantallas, API y confirmaciones

## Accesos

Una interfaz web compartida entre navegador y pywebview. Uso en el PC sin requisito de credenciales expresado por el usuario; acceso desde otros dispositivos de la red local con credenciales. La autorización de acciones sigue siendo necesaria aunque no haya login local.

## Pantallas propuestas

| Pantalla | Acciones | Estados relevantes |
| --- | --- | --- |
| Proyectos | Crear/importar, buscar, abrir, archivar | Carpeta movida, relaciones o datos incompletos |
| Proyecto y partes | Versiones, materiales, .docs, tareas, Git | Parte sin herramientas, necesidad sin material, cambios sin guardar |
| Inventario | Alta, variantes, filtros y existencias | Duplicado posible, variantes técnicas similares |
| Variante | Ficha completa, specs, ubicaciones, estados, documentos | Stock en taller y en proyectos; averiados visibles |
| Movimientos | Entrada, traslado, uso, devolución, baja, ajuste | Origen insuficiente, cambio concurrente |
| Desmontaje | Revisar materiales, destinos y estados | Piezas consumidas/no recuperables, devolución parcial |
| Herramientas y progreso | Ejecutar, probar, compilar, logs y Git | Ejecución activa, error, cancelación y confirmación |
| Configuración | Idiomas, tema, rutas, API, copias | JSON inválido, acceso remoto, restauración |

## Servicios propuestos

API HTTP versionada, candidata `/api/v1`. Los nombres y rutas siguientes no son una implementación. Todos los cambios pasan por los mismos servicios, desde web, escritorio o cliente externo.

| Caso de uso | Entrada principal | Resultado | Errores |
| --- | --- | --- | --- |
| crear_proyecto | carpeta raíz, nombre, datos, plantilla opcional | proyecto con ID | ruta inválida, colisión |
| crear_parte | proyecto, tipo, ruta relativa, versión | parte y relación | ruta fuera de raíz, referencia inválida |
| registrar_version | proyecto/parte, a, b, c, referencia Git opcional | versión | fuera de uint8 (0–255), repetición según política |
| registrar_variante | identidad, clasificación y specs | variante y posibles duplicados | formato inválido |
| agregar_necesidad | proyecto/parte, variante, cantidad | material requerido | entidad inexistente |
| mover_material | origen/destino, variante, cantidad, estados, motivo | movimiento y saldos | stock insuficiente, conflicto |
| desmontar | lista de movimientos revisada | operación y resumen | lote inválido, conflicto |
| cambiar_estado | saldo de origen, cantidad, estado destino | movimiento de estado | cantidad insuficiente |
| enlazar_documento | propietario, ruta o URL | vínculo | origen inexistente o inválido |
| copiar_documento | propietario, archivo, destino | copia y metadatos | colisión, falta de espacio |
| ejecutar_receta | proyecto/parte, receta, parámetros | ejecución | herramienta ausente, confirmación pendiente |
| buscar | recurso, filtros tipados, texto, orden, página | resultados y capacidades | filtro o formato no soportado |
| importar/exportar | formato y versión, datos u opciones | informe y registros | datos inválidos, duplicados |

Requisitos de contrato: validación de tipos, errores estables, paginación, correlación de operación y deduplicación de cambios ante reintentos. Progreso de tareas asíncronas con ID de ejecución; transporte de eventos por elegir.

## Confirmaciones propuestas

El usuario pide confirmar acciones de mayor impacto; la siguiente clasificación debe revisarse por herramienta.

| Acción | Tratamiento propuesto |
| --- | --- |
| Consultar, filtrar, previsualizar plan | Sin confirmación adicional |
| Trasladar material o devolver lote | Formulario con cantidades y destino; confirmar envío |
| Baja, ajuste, sobrescritura, restauración, borrado | Resumen de cambios y confirmación explícita |
| Instalar dependencias, flashear firmware, alterar Git | Mostrar objetivo, comando, archivos y efecto; confirmar según riesgo |
| Push, reset, clean, rebase u otra operación de amplio efecto | Confirmación específica y alcance visible |

Una autorización anterior deja de ser válida si cambia el plan o receta que se va a ejecutar. La API no acepta un booleano de confirmación como permiso universal para cualquier comando. Si se usa confirmación en dos pasos, vincularla al plan concreto y su vigencia.

## Archivos y acciones desde navegador remoto

“Abrir carpeta” en escritorio puede abrir el explorador de este PC; desde otro dispositivo debe distinguirse de listar/descargar archivos por web. Subida y copia remota no presuponen que el navegador pueda leer rutas de este PC. La API valida permisos y rutas, y no expone una consola arbitraria como sustituto de recetas.

## Búsqueda y compatibilidad

Filtrar campos del catálogo, specs, ubicaciones, estados y vínculos. Combinar texto con filtros tipados y AND/OR según esquema. Buscar dentro de documentos es una capacidad distinta: declarar lectores disponibles y tipos compatibles; no prometer comprensión de todo formato, OCR o previsualización universal.

Cada pantalla necesita ficha con objetivo, campos, acciones, estados vacíos, errores, servicio, confirmación y criterio de aceptación.
