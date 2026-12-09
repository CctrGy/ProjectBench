# Versiones, plantillas y configuración

## Versiones acordadas

Cada proyecto tiene versión general y cada parte tiene su propia versión. Toda versión contiene tres enteros a.b.c, cada uno uint8 de 0 a 255, editados manualmente. Almacenarlos por separado permite ordenar 1.10.0 después de 1.9.9.

No se ha decidido que a.b.c signifique SemVer. El usuario elige manualmente los tres números. Se acuerda edición exclusivamente manual; no aplicar reinicios, acarreos ni incrementos automáticos. La versión de ProjectBench, la versión del esquema de datos y las versiones de proyectos/partes son conceptos independientes.

Actualización del 8 de diciembre de 2026: el usuario pide incrementar la entrega de ProjectBench de 0.1.0 a 0.1.1 y proteger la versión frente a edición casual. Implementado: la versión del programa es de solo lectura; los proyectos y partes tienen un flujo separado con motivo, previsualización y confirmación firmada. PATCH ordinario y el antiguo editor del prototipo no pueden modificar versiones. El flujo conserva el rango uint8, el historial y el control de revisión.

Propuesta: una versión general guarda qué versiones de partes la componen. Un commit o hash identifica código concreto, pero no sustituye a a.b.c. Definir si los tags marcan versiones, si se permite repetir números y qué ocurre con cambios sin publicar.

## Ejemplo de carpeta propuesto

```text
MiProyecto/
  .project/              # Manifiesto, partes y recetas; formato por definir
  .docs/                 # Documentación copiada al proyecto
    hardware/
    software/
  programa/
  app-movil/
  firmware-controlador/
  firmware-sensor/
  pcb-principal/
```

Los nombres son ejemplos, no obligatorios. Las partes tienen ID estable, tipo, ruta relativa y versión. No renombrar carpetas existentes al importar. Definir si cada parte puede tener .docs propia; la raíz .docs está confirmada.

## Plantillas

Puntos de partida candidatos: carpeta existente, proyecto vacío, Python, web, Arduino/firmware, PCB y proyecto mixto. Por definir cuáles llegan a la primera entrega.

Ficha por plantilla: ID y versión de formato; tipo de proyecto o parte; campos requeridos; estructura generada; archivos y recursos; herramientas externas; recetas; dependencias; versión inicial propuesta; vista previa de cambios y política de colisiones.

Elegir plantilla no ejecuta automáticamente instalación o compilación. Separar generar archivos de preparar herramientas y confirmar acciones con impacto.

## Idiomas JSON

Español principal. Propuesta: un archivo por idioma con claves estables, por ejemplo `project.open`, `inventory.move` y `errors.stock_insufficient`. Texto faltante usa idioma predeterminado. Validar formato, parámetros y duplicados antes de activar cambios.

## Tema y preferencias JSON

Propuesta de tokens de tema: colores, tipografía, tamaño, espaciado y densidad. Definir esquema, valores permitidos, versión y restauración del tema predeterminado. JSON no es un sustituto de HTML/CSS para modificar cualquier estructura arbitraria.

La intención de ampliar la personalización se conserva. Reglas de integridad, credenciales y saldos no deben convertirse en campos de tema o datos editables sin validación.

## Git y evolución

Registrar evolución periódica y hacer push de versiones relativamente estables, según preferencia del usuario. No se han acordado commits ni push automáticos. Definir unidad de repositorio, archivos incluidos, exclusiones de datos privados, tags y herramientas de visualización.

En ProjectDock se observa un conector Gource y un punto de extensión Archify sin proveedor incorporado. No afirmar que existe una previsualización web completa. Decidir si progreso significa historial Git, estado de tareas, diagramas, vista del producto o varias de estas opciones.
