# Modelo preliminar de datos

## Requisitos que condicionan el modelo

Una carpeta raíz por proyecto; partes relacionadas y versiones generales y por parte; cantidades enteras por variante, ubicación y estado; necesidades independientes del uso físico; devolución y consumo; sin gestión de precios. Una sola base SQLite con tablas separadas confirmada. Modelo propuesto, pendiente de cerrar esquemas.

| Entidad | Propietario | Campos candidatos | Regla |
| --- | --- | --- | --- |
| Proyecto | Proyectos | id, nombre, descripción, tipo, estado, carpeta_raíz, fechas | Nombre y ruta no son identidad |
| Parte de proyecto | Proyectos | id, proyecto_id, parte_padre_id, tipo, nombre, ruta_relativa | Pertenece a una raíz; política de jerarquía por definir |
| Relación entre partes | Proyectos | origen_id, destino_id, tipo | Firmware para módulo, PCB para montaje, app que controla firmware |
| Versión | Proyectos | propietario, a, b, c, fecha, referencia_git | Tres enteros uint8 (0–255) editados manualmente; ámbito proyecto o parte |
| Plantilla | Proyectos | id, tipo, versión, entradas, archivos, recetas | Vista previa; no sobrescribir sin confirmar |
| Familia de componente | Inventario | id, nombre, categoría, subcategoría, etiquetas | Agrupa variantes; estructura exacta pendiente |
| Variante | Inventario | id, familia_id, referencia, fabricante, encapsulado, specs | Diferencias técnicas explícitas; identidad independiente del estado |
| Ubicación | Inventario | id, nombre, padre_id, clase, proyecto_id, parte_id | Almacén, caja, banco o montaje; política editable |
| Estado de material | Inventario | id, nombre, utilizable | Nuevo, usado, averiado, desgastado; catálogo por concretar |
| Existencia | Inventario | variante_id, ubicación_id, estado_id, cantidad, verificación | Cantidad entera; sin ficha individual por pieza |
| Movimiento | Inventario/Materiales | id, variante_id, cantidad, origen, destino, estados, fecha, motivo, proyecto_id, parte_id | Operación atómica; historial y reversión explícita |
| Material requerido | Materiales | id, proyecto_id, parte_id opcional, variante_id, cantidad | No mueve existencias; variantes alternativas por decidir |
| Uso o asignación | Materiales | id, proyecto_id, parte_id, variante_id, ubicación, estado, cantidad, movimiento_id | Apoyado en movimientos, no otro saldo editable independiente |
| Reserva opcional | Materiales | necesidad_id, cantidad, ubicación, estado | Pendiente de decidir; no obligatoria para el recorrido |
| Documento | Documentos | id, ruta/url, nombre, tipo, modo, hash | Modo enlace o copia, tratamiento de faltantes |
| Relación documental | Documentos | documento_id, tipo_propietario, propietario_id | Proyecto, parte, variante, ubicación, movimiento u otra ficha permitida |
| Receta y ejecución | Automatización | propietario, comando, argumentos, herramientas, riesgo, resultado, log | Dirigidas a proyecto o parte |
| Evento de negocio | Eventos | id, operación, entidad, fecha, datos, correlación | Comprometido con el cambio y exportable a .log |

## Reglas propuestas

- Existencia definida por variante + ubicación + estado; la condición de un grupo no se atribuye a todas las unidades de esa variante.
- Un cambio de estado parcial divide cantidades: de cinco nuevas, una averiada deja cuatro nuevas y una averiada.
- Mover al proyecto conserva propiedad total y reduce stock disponible en almacén.
- Lo montado recuperable sigue registrado; consumo irreversible y baja se distinguen de montaje.
- Necesidad del proyecto permanece al desmontar; no es una asignación física.
- No se ha aprobado stock negativo. Propuesta: impedir salidas mayores que el saldo y permitir ajustes justificados.
- No se fuerza identidad individual, lotes o número de serie por unidad.
- Las cantidades son int; voltaje, corriente y otras especificaciones admiten valores decimales con su unidad.
- Archivar no borra movimientos ni devuelve automáticamente materiales.

Detalle de movimientos en materiales-y-movimientos.md; mapeo íntegro del prototipo en mapeo-elements.md.
