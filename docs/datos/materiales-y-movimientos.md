# Materiales y movimientos

## Cuatro conceptos distintos

| Concepto | Qué expresa | Efecto sobre existencias |
| --- | --- | --- |
| Necesario | Cantidad para construir o volver a montar el proyecto | Ninguno |
| En uso | Material situado o montado en un proyecto/parte | Sale de almacén y permanece registrado en el proyecto |
| Consumido o baja | Material que ya no existe como pieza reutilizable, o se retira definitivamente | Reduce el material recuperable; conserva trazabilidad |
| Reserva opcional | Material apartado pero todavía en almacén | Reduce disponibilidad comprometible, sin movimiento físico |

Usar una placa o soldarla no implica que haya desaparecido. Se propone representar montaje, consumo irreversible y baja como operaciones diferentes; sus nombres finales y casos concretos siguen pendientes.

## Identificación confirmada

Se gestionan cantidades por variante, ubicación y estado. No se crea una identidad individual por módulo. Es posible saber que un proyecto usa dos unidades de una variante y que una está averiada, sin números de serie físicos.

## Operaciones propuestas

| Operación | Ejemplo | Resultado |
| --- | --- | --- |
| Entrada | Llegan cinco módulos | Aumenta saldo en ubicación y estado elegidos |
| Traslado | Dos módulos pasan de caja A a banco | Disminuye origen y aumenta destino, en una operación |
| Asignación/montaje | Dos módulos van al prototipo del proyecto | Registra destino y vínculo a proyecto/parte |
| Cambio de estado | Una placa montada se avería | Una unidad pasa a averiada en el mismo destino |
| Devolución | Retirar placas del prototipo | Vuelven a ubicación elegida con su estado real |
| Consumo irreversible | Un consumible queda agotado | Se registra la cantidad consumida y el motivo |
| Baja | Una pieza se desecha | Descuenta la existencia recuperable conservando el historial |
| Ajuste | Recuento físico diferente | Corrección explícita con motivo, no edición silenciosa |
| Reversión | Corregir un movimiento erróneo | Movimiento compensatorio, conservando el original |

## Ejemplo completo

1. En almacén hay cinco placas de una variante, todas nuevas.
2. Un proyecto necesita dos: sigue habiendo cinco en almacén.
3. Se montan dos: almacén 3, proyecto 2, total poseído 5.
4. Una montada se avería: almacén 3 nuevas; proyecto 1 operativa y 1 averiada; total poseído 5.
5. Se pausa y desmonta: revisar lista y destinos. Devolver una operativa y otra averiada deja cinco en almacén, con los estados conservados.
6. Si la averiada se desecha en vez de devolverse, registrar una baja: total poseído 4. No simular una devolución que no ocurrió.
7. El proyecto conserva su necesidad de dos placas aunque ya no tenga ninguna montada.

La cobertura de la necesidad considera material operativo y compatible en uso. El material averiado no cubre automáticamente una necesidad operativa. Sustituciones y desgastes admisibles deben definirse.

## Desmontaje de un proyecto

Propuesta de acción: mostrar materiales actualmente asignados, cantidades, estado y destino; permitir devolución, transferencia a otro proyecto, consumo/baja o mantener una parte montada. Confirmar los cambios como un lote coherente. No basta con pasar el proyecto a “paralizado”.

## Invariantes propuestas

- Cantidad de operación: entero positivo; ceros y negativos inválidos para transferir. Los ajustes expresan por separado dirección y cantidad.
- Suma de saldos conservada en traslados y cambios de estado; entradas/bajas/consumos explican diferencias globales.
- No transferir más unidades que las existentes en el origen y estado indicado.
- Comprobación y escritura atómicas; reintentos de la misma petición no deben duplicar el movimiento.
- Al mover material entre proyectos se actualizan ambos vínculos o ninguno.
- No borrar una variante, ubicación o proyecto con historial; definir archivo o reasignación.
- Verificación y fechas pueden pertenecer a la existencia, grupo o movimiento; no convertirlas automáticamente en atributos globales de variante.

## Asuntos pendientes

Definición exacta de consumo, estados y usabilidad, reservas opcionales, ajustes negativos excepcionales, grupos por lote/proveedor, sustitutos, montaje repetido y restricciones y transacciones en la base SQLite única.
