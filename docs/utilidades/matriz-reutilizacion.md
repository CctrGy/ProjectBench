# Matriz de reutilización propuesta

Decisiones técnicas preliminares, sujetas a contratos y validación. Los originales no se modifican.

| Capacidad | Origen preferente | Destino | Tratamiento |
| --- | --- | --- | --- |
| Identidad y registro | ProjectDock | projects + SQLite | Mantener ID lógico; decidir copia/instancia; importar catálogo |
| Partes, vínculos y versiones uint8 | Requisito nuevo | projects | Diseñar; no fingir compatibilidad con versión escalar/string heredada |
| Detección de lenguajes | ProjectDock | projects/automation | Ampliar a Arduino/Java; heurísticas explícitas |
| Generación de proyectos | ProjectManajer | projects/templates | Declarativa, validación previa y vista de archivos |
| Recetas, perfiles y conectores | ProjectDock | automation | Preferir motor común; adaptar propietario proyecto/parte |
| Entornos Python y PyInstaller | Ambos | recetas comunes | Reconciliar .venv y .project/python; no duplicar ejecución |
| Planes y opciones tipadas | ProjectDock | automation/API | Separar proyección pública de entorno/secretos internos |
| Control de procesos y logs | ProjectDock | servicio | Persistencia de tareas, no dependencia de ventana abierta |
| Git e interfaz de remotos | Ambos | automation | Contratos explícitos, seguimiento del resultado y confirmación |
| Historial visual | Conectores Gource/Archify | herramientas | Verificar proveedor y forma de integración web |
| Catálogo y ficha electrónica | ElectroStock | inventory | Conservar todos los grupos técnicos, excluir precios |
| Cantidades y vínculos físicos | Requisito nuevo, Stock como referencia | materials/inventory | Movimientos atómicos; sin recorte silencioso ni contadores duplicados |
| JSON de datos | Los tres | importadores/config | SQLite autoritativo para taller; JSON versionado para configuración |
| Traducciones | ProjectManajer | settings/web | Reutilizar claves y placeholders; ampliar selección y validación |
| Tema editable | Requisito nuevo | settings/web | Tokens JSON validados; estilos de muestras son constantes |
| Adjuntos y .docs | Prototipo electrónico + requisito | documents | Implementar contratos de enlace/copia; Image es incompleto |
| Fechas y errores | ElectroStock + DockError | servicios/API | Unificar instantes, fechas y códigos de error |
| Web, identificación y red local | Requisito nuevo | server/api/web | Prototipo aislado en prototypes/cliente-web |
| CSV, backups y migraciones | Requisito nuevo | persistence/interchange | Diseñar formatos, conflictos y restauración conjunta |
| Instalación | ProjectDock como referencia | distribución | Ajustar nombres, servicio y datos de usuario |

## Utilidades que se sustituyen al trasladar

- DB.save como almacén autoritativo: sin atomicidad, unicidad ni transacciones.
- Stock.remove que recorta a cero y add que admite negativos: incoherentes con movimientos trazables.
- hidden_process que descarta toda salida como ruta principal de ejecución: usar motor con logs.
- current_project global de la ventana como contexto compartido de API: cada petición debe indicar proyecto/parte.

Sustituir estas implementaciones no elimina sus funciones de producto.
