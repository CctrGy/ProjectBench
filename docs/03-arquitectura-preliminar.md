# Arquitectura preliminar

## Dirección confirmada y diseño propuesto

Confirmados: Python, SQLite, pywebview, web local, API y acceso desde la red local. Propuesto: un servicio Python propietario de datos y ejecución; navegador y pywebview cargan la misma interfaz web y usan la misma API HTTP. Framework y despliegue aún por seleccionar.

```text
Navegador en el PC ──────────┐
Ventana pywebview ───────────┼── Interfaz web / API ── Servicios Python en este PC
Navegador de la red local ───┘                            │
  con credenciales                               Proyectos / Inventario
                                               Materiales / Automatización
                                               Documentos / Configuración
                                                        │
                                              SQLite + archivos locales
```

pywebview es una ventana de acceso al servicio; no debe ser la única vía para funciones que necesita el navegador. Los clientes no abren SQLite ni ejecutan procesos directamente. Varias ventanas del mismo usuario pueden enviar operaciones concurrentes.

## Estructura futura del código

```text
src/projectbench/
  main.py
  server/          # HTTP, sesiones y arranque del servicio
  api/             # Contratos versionados y validación de peticiones
  projects/        # Proyectos, partes, versiones y plantillas
  inventory/       # Catálogo, variantes, ubicaciones, estados y existencias
  materials/       # Necesidades, asignaciones y movimientos por proyecto/parte
  automation/      # Recetas, herramientas, procesos y Git
  documents/       # Enlaces, copias, .docs y metadatos de adjuntos
  persistence/     # Repositorios, transacciones y migraciones
  events/          # Eventos, exportación a .log y retención
  settings/        # Preferencias, idiomas y temas JSON
  web/             # Interfaz compartida por navegador y escritorio
  desktop/         # Ventana pywebview y funciones propias del PC
tests/
docs/
```

Se mantienen dos módulos de negocio principales. Materiales es la capa que conecta proyectos e inventario; no un tercer programa. Todavía no se crean estas carpetas ni se seleccionan bibliotecas.

## Propiedad de la información

- Proyectos define identidad, carpeta raíz, partes y versiones.
- Inventario define variantes, estados, ubicaciones y saldos.
- Materiales vincula necesidades y uso a IDs de proyectos/partes, sin copiar sus fichas.
- Automatización registra acciones y resultados; no modifica stock.
- Documentos administra adjuntos y sus propietarios.
- API y web llaman a servicios; no escriben tablas ni calculan stock por su cuenta.

## SQLite acordado

El 8 de diciembre de 2026 el usuario elige **una sola base SQLite con tablas separadas** para proyectos, partes, variantes, existencias, movimientos y vínculos. Sustituye la preferencia inicial por dos archivos.

Los módulos siguen siendo independientes en servicios y responsabilidad. Operaciones de material y relación con proyecto se confirman dentro de la misma transacción; claves foráneas, restricciones e historial deben diseñarse explícitamente. Las copias incluyen esta base y sus documentos copiados.

El archivo JSON llamado projects.db de ProjectDock requiere importación, no apertura como SQLite.

## Formatos con una responsabilidad definida

| Formato | Finalidad | Regla |
| --- | --- | --- |
| SQLite | Registros y relaciones del taller, movimientos y eventos de negocio | Fuente autoritativa propuesta para cambios transaccionales |
| JSON | Idiomas, tema, preferencias, manifiestos y recetas | Esquemas y versiones; no duplicar saldos editables |
| .log | Historial legible y salida de herramientas | Exportar eventos confirmados; una línea de log no debe ser el único registro de un movimiento |
| CSV | Intercambio tabular | Formato declarado, IDs estables y validación de importación |
| Archivos originales | Datasheets, imágenes, diseños, código y documentos | Metadatos de propietario, copia/enlace y destino |

No se adopta event sourcing completo por el mero uso de logs. Si SQLite registra el evento de negocio dentro de la transacción, su exportación pendiente a .log puede reintentarse sin duplicar movimientos. Rotación y retención por decidir.

## Acceso local y por red

El servicio reside en este PC y se instala normalmente. El acceso desde otros dispositivos se limita a la red local y exige credenciales. Definir arranque, interfaz de escucha, transporte de credenciales y sesiones al diseñar el despliegue. No se abre ningún puerto ni se cambia firewall en esta fase.

Aunque el acceso local no tenga login según la preferencia expresada, las peticiones deben proceder del cliente autorizado: definir protección frente a peticiones de otros sitios y validación de acciones. Distinguir acción de abrir carpeta en este PC de navegar archivos desde un cliente remoto.
