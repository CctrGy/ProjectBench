# Primera versión útil propuesta

## Objetivo del usuario

Una versión completamente útil para registrar material y proyectos del taller, con margen para evolucionar sin descartar funciones útiles. La primera versión no equivale a implementar de una vez todas las herramientas posibles.

## Alcance candidato para v0.1

1. Alta y edición de proyectos con carpeta raíz, partes software/firmware/PCB, relaciones y versiones a.b.c generales y por parte, tres enteros uint8 editados manualmente.
2. Alta de componentes y variantes conservando los grupos descriptivos de Element y Specs, sin precios; definir campos obligatorios antes de implementar formularios.
3. Existencias enteras por variante, ubicación y estado; entradas, traslados, asignación a proyectos/partes, devolución, baja/consumo y ajustes con historial.
4. Lista de materiales necesarios independiente de lo que está en uso; desmontaje revisado y devolución con estados.
5. Documentación enlazada y copiada; .docs por proyecto y datasheets asociados a variantes.
6. Filtros por campos principales y especificaciones; exportación/importación CSV o JSON con esquema y revisión de conflictos.
7. API y web en este PC; mismo acceso desde pywebview. Acceso autenticado desde la red local como parte del objetivo de despliegue.
8. Acciones básicas configurables de abrir, ejecutar, probar y compilar; Git para consultar cambios, registrar evolución y push con confirmaciones apropiadas.
9. Español en JSON, tema JSON validado, eventos/logs y copia/restauración verificable.

Es una propuesta de alcance, no un compromiso ya aceptado. Plantillas iniciales, detalle de Git y herramientas visuales necesitan concretarse mediante extracción del código y ejemplos de uso.

## Entregas de construcción propuestas

| Etapa | Resultado verificable |
| --- | --- |
| Definición e inventario | Formatos, entidades y utilidades trazados a fuentes, decisiones abiertas identificadas |
| Registro | Proyectos, partes, variantes y documentos guardados y recuperados |
| Taller | Movimientos, necesidades, uso, devolución, estados y desmontaje consistentes |
| Uso completo | Web/pywebview, API, filtros, intercambio y herramientas básicas |
| Entrega instalada | Red local con credenciales, configuración, logs y restauración probada |

Cada etapa es una entrega intermedia; la aceptación de v0.1 depende del recorrido completo que se acuerde.

## Recorrido de aceptación propuesto

1. Crear un proyecto con carpeta raíz y tres partes: app, firmware y PCB; guardar versiones general y por parte.
2. Registrar dos variantes casi iguales con diferencias de specs. No fusionarlas por nombre.
3. Dar entrada a cinco unidades nuevas de una variante en una caja y registrar otra ubicación.
4. Definir una necesidad de dos sin alterar las existencias.
5. Asignar dos a una parte: almacén 3, proyecto 2, total poseído 5.
6. Marcar una de las dos como averiada: conservar saldo e historial, diferenciar cobertura de la necesidad.
7. Pausar y desmontar, devolver lo recuperado con estado y destino. Mantener la lista necesaria.
8. Adjuntar un datasheet por enlace y copiarlo a .docs; resolver nombres repetidos sin sobrescritura silenciosa.
9. Buscar por voltaje, variante, estado y proyecto; exportar e importar una copia con informe y control de duplicados.
10. Ejecutar una tarea de prueba/compilación en una parte y ver resultado y log; registrar cambios Git y confirmar push si se solicita.
11. Abrir la misma información en pywebview y navegador; desde otro dispositivo de la red exigir credenciales. Ningún doble clic/reintento duplica movimientos.
12. Reiniciar y verificar persistencia; crear una copia, restaurar en destino de prueba y comprobar registros y documentos copiados. Los enlaces a archivos externos deben identificarse como tales.

## Evolución que se conserva

Conectores y recetas avanzados de ProjectDock, plantillas especializadas, Gource/otras visualizaciones, búsqueda dentro de más formatos, personalización ampliada y herramientas adicionales. Nada de ello se elimina por no ser imprescindible para el primer recorrido.

No se solicitan precios ni acceso desde Internet. Reservas opcionales, compras y automatización periódica siguen sin decidir; no introducirlos como requisitos aprobados.
