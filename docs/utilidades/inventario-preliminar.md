# Inventario preliminar de utilidades

Índice inicial conservado como orientación. Los contratos extraídos están en fichas-extraidas.json, los tres dossiers de extraccion/ y matriz-reutilizacion.md. Revisarlos antes de reutilizar.

| Fuente y archivo | Utilidad observada | Destino candidato | Decisión |
| --- | --- | --- | --- |
| ProjectDock/src/projectdock/project.py | Detección, inicialización, recetas, herramientas | projects / automation | Pendiente |
| ProjectDock/src/projectdock/validation.py | Validación de formatos | Propietario de cada formato | Pendiente |
| ProjectDock/src/projectdock/storage.py | Catálogo JSON y escritura | persistence | Adaptar a decisión de almacenamiento |
| ProjectDock/src/projectdock/engine.py y processes.py | Planificación y ejecución | automation | Pendiente |
| ProjectDock/src/projectdock/connectors.py | Integraciones declarativas | automation | Posponer alcance avanzado |
| ProjectManajer/app/scaffolder.py y templates.py | Creación de proyectos y plantillas | projects | Confirmar inclusión en v0.1 |
| ProjectManajer/app/actions.py y project_worker.py | Entorno, arranque y empaquetado | automation | Comparar con ProjectDock |
| ProjectManajer/app/api.py | Puente de interfaz, Git, dependencias | ui y servicios separados | Revisar responsabilidades |
| ProjectManajer/app/settings.py | Opciones, idioma y catálogo de librerías | settings | Pendiente |
| program/src/database.py | Lectura, escritura y búsqueda JSON | Importador / persistence | Revisar serialización |
| program/src/stock.py | Cantidades | inventory | Redefinir invariantes |
| program/src/calendar.pt.py | Fechas y validación | Según consumidor | Evaluar biblioteca estándar |
| program/src/folders.py | Rutas y directorios | settings / attachments | Corregir importación y efectos |
| program/src/images.py | Referencia a imagen | attachments | Prototipo incompleto |

Para cada fila: completar entradas, salidas, efectos, dependencias, errores y pruebas usando ficha-utilidad.md.

## Actualización de destinos y utilidades transversales

- API de ProjectManajer: extraer lógica de negocio antes de adaptar; el puente pywebview no cubre por sí solo navegador y clientes externos.
- Lectores/escritores JSON de los originales: separar configuración, importación y saldos autoritativos SQLite.
- Stock: sustituir reglas que recortan silenciosamente salidas por invariantes de movimientos por variante/ubicación/estado.
- Archivos, imágenes y rutas: normalizar en documents, con enlace/copia y .docs; interfaz remota requiere contratos distintos de abrir explorador local.
- Logs: distinguir salida de herramientas, eventos confirmados y datos para recuperación.
- Gource observado como conector; Archify observado como extensión sin proveedor configurado. No asumir que sus visualizaciones funcionarán dentro de la web sin integración adicional.
- Versiones, temas/idiomas JSON, filtros, transacciones, exportación CSV y autenticación de red requieren fichas propias; no asumir que ya están implementados en las fuentes.
