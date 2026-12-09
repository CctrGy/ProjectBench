# Plan de extracción técnica

## Alcance actual

Se conserva un índice automático de clases, funciones y campos anotados en `declaraciones.json`, acompañado de un inventario de archivos y hashes. Los índices se generan leyendo el código, sin importarlo. No incluyen todas las claves de diccionarios, formatos JSON, efectos ni reglas de negocio. La extracción semántica inicial de producción se documenta ahora en resumen.md y los tres dossiers; siguen pendientes decisiones de adaptación y validación dinámica.

## Proceso

1. Registrar comprimido, hash, tamaño y rutas internas. No ejecutar instaladores ni scripts.
2. Separar código propio, dependencias, cachés, compilados, documentación y datos de usuario.
3. Inventariar clases, funciones, dataclasses, configuraciones, plantillas y formatos persistidos.
4. Completar una ficha por entidad y utilidad, con archivo y símbolo de origen.
5. Leer consumidores y productores de cada formato para documentar comportamiento real.
6. Comparar duplicados entre los tres proyectos, sin escoger solo por similitud de nombres.
7. Registrar incompatibilidades, licencias, dependencias y pruebas disponibles.
8. Decidir qué conservar, adaptar, sustituir o descartar; vincular a un caso de uso.
9. Diseñar conversiones y ejemplos antes de migrar datos reales.

## Fuentes de la revisión

- ProjectDock: esquemas en validation.py; catálogo y settings en storage.py; recetas, perfiles, conectores, reglas, permisos, logs y formato de identidad. Contrastar documentación con código.
- ProjectManajer: project.json, dependencias, preferencias, opciones, lenguaje, plantillas, puente webview y procesos de instalación/compilación.
- program: todos los campos de Element y Specs, Stock, Calendar, Image y serialización. Confirmar semántica de asignaciones y cantidades.

## Riesgos ya observados

- ProjectDock guarda JSON en un archivo llamado projects.db; no asumir SQLite por extensión.
- ProjectManajer declara dependencies como list[str], pero el generador admite diccionarios con nombre y versión: normalizar formato.
- program importa src.calendar, pero el archivo recibido es calendar.pt.py.
- program importa Images, pero images.py declara Image.
- program usa `from sys import frozen`, que puede fallar en ejecución normal.
- Element.from_json solo pasa el diccionario al constructor; no reconstruye objetos anidados. asdict no convierte automáticamente clases ordinarias Stock.
- Stock.add permite valores negativos y remove recorta a cero; revisar reglas antes de reutilizar.

Son hallazgos de lectura, no resultados de ejecución.

## Actualización tras las respuestas del usuario

El mapeo preliminar de todos los campos de Element y Specs está en `../datos/mapeo-elements.md`. La validación dinámica y la adaptación de las tres aplicaciones siguen pendientes.

Prioridad de revisión:

1. ProjectDock: esquemas reales de catálogo, identidad, recetas, perfiles, conectores, herramientas, confianza, planes, procesos y logs; distinguir capacidad implementada de puntos de extensión.
2. ProjectManajer: plantillas y puntos de partida, creación de carpetas, project.json, dependencias y flujos Git; separar puente pywebview de servicios reutilizables por HTTP.
3. ElectroStock/program: mapear campos a variantes/existencias/movimientos, contratos de Stock y fechas, documentos y persistencia; revisar coherencia con el mapeo preliminar.
4. Comparar utilidades duplicadas y documentar entradas, salidas, efectos y dependencias antes de seleccionar una.
5. Inventariar datos de configuración y ejemplos; no basta con el índice AST de clases y funciones.

Los diccionarios de producción, fichas de utilidades y matriz de equivalencias se entregan en esta revisión. Las decisiones finales y validación de comportamiento siguen pendientes. No trasladar el código a src sin revisar su ficha y contrato de destino.

## Resultado del 8 de diciembre de 2026

Consultar resumen.md para formatos, utilidades, cobertura y decisiones. El índice inicial se conserva como evidencia histórica; indice-produccion.json es el índice específico del corpus de producción revisado.
