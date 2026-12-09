# Plan de validación

## Documentación

- Toda decisión distingue acuerdos de propuestas y pendientes.
- Cada campo de Element y Specs tiene un destino propuesto o exclusión justificada; no omitir especificaciones técnicas.
- Todos los formatos y utilidades seleccionados tienen fuente y consumidor identificado.
- Las capacidades documentadas de los originales se contrastan con implementación y ejemplos; un conector no prueba una visualización completa.

## Material y movimientos

- Enteros en cantidades, sin bool aceptado accidentalmente como int; especificaciones decimales válidas.
- Saldos agrupados por variante/ubicación/estado; cambio de estado parcial no afecta otras unidades.
- Necesidad no altera existencias. Asignación conserva el total poseído; consumo irreversible/baja lo cambia explícitamente.
- Devolución y desmontaje conservan lista de necesidades y condición real.
- Peticiones concurrentes, doble clic y reintentos no duplican salidas.
- Fallo entre movimiento y vínculo: rollback o recuperación definida, en la base única acordada.
- Borrado/archivo no deja vínculos huérfanos ni elimina historial.

## Proyectos, versiones y documentos

- Carpeta raíz y rutas de partes válidas sin sobrescribir existentes.
- Versiones general y por parte con tres enteros uint8 (0–255), edición manual y orden numérico correcto.
- Adjuntos enlazados/copias distinguibles; .docs conserva copias y maneja colisiones.
- Documento faltante, ruta movida, extensión no previsualizable y copia fallida tienen estados visibles.

## Interfaz, API y red

- Mismo caso de uso desde pywebview y navegador sobre el mismo estado.
- Acceso de red local con credenciales; sesión y confirmación de acción son conceptos separados.
- Comandos de impacto describen objetivo y cambios antes de ejecutar; cambios al plan invalidan confirmación anterior.
- API valida filtros, cantidades, rutas y permisos; errores estables y tareas rastreables por ID.
- Textos faltantes y JSON de tema inválido recuperan valores predeterminados.
- Localizar registros no implica poder buscar texto de cualquier formato sin lector instalado.

## Historial, intercambio y copias

- Evento de negocio y movimiento coherentes; fallo al exportar .log no pierde ni duplica el cambio.
- Importación validada en copia de prueba: IDs, duplicados, ausentes, formato/versiones desconocidas y objetos anidados.
- CSV no degrada tipos, caracteres ni relaciones; definir formato de listas y specs si se exportan.
- Restauración incluye todas las bases y documentos copiados; enlaces externos tienen referencias y límites explícitos.
- Copia de la base única y adjuntos representa un estado consistente y recuperable.

## Entrega

Recorrido completo de docs/02-alcance-v01.md en Windows objetivo sin depender del entorno de desarrollo. Comprobar herramientas externas y licencias; separar datos del taller y credenciales del código destinado a GitHub.
