# Prototipo de cohesión de proyectos

Abrir `preview/index.html` después de generar la instantánea. Funciona directamente desde disco, sin servidor ni dependencias web.

Desde la raíz de ProjectBench:

```powershell
.\.venv\Scripts\python.exe prototypes/cohesion/build.py
Start-Process prototypes/cohesion/preview/index.html
```

`--database RUTA` permite elegir otra SQLite existente; `--output RUTA` cambia el destino. La conexión es de solo lectura y las tablas se leen dentro de una transacción coherente. Los manifiestos se leen después; no hay una transacción conjunta entre SQLite y archivos.

Reúne las tablas de proyectos, partes, relaciones, versiones, catálogo, condiciones, ubicaciones, saldos, movimientos, necesidades, documentos y eventos. Conserva todos sus campos, incluidos metadatos JSON. No incluye configuración, credenciales de conexión ni registros de idempotencia. Los datos y las rutas locales de la instantánea son privados; la salida se excluye de Git.

La ficha relaciona registros mediante sus IDs y permite revisar los datos completos del taller. Los documentos se incluyen como referencias, sin copiar sus archivos. Lee también `.project/projectbench.json`, `.project/hardware.local.json` y `.version` cuando están disponibles. No explora carpetas desconocidas ni descubre repositorios adicionales; no realiza importaciones, correcciones ni escrituras sobre los proyectos.

La revisión de cohesión compara identidad, nombre, descripción, tipo, estado, versión, clasificación y tipos de contenido entre ficha y manifiesto. Señala descripciones vacías y carpetas no disponibles; no es una validación exhaustiva del contrato portable. Los formatos futuros de repositorios múltiples y compatibilidad no se inventan: `.version` se muestra tal como está almacenado.

`preview/snapshot.json` contiene la misma captura que el HTML. Regenerar para incorporar cambios del programa. La fecha visible identifica la captura; no se presenta como información en directo.
