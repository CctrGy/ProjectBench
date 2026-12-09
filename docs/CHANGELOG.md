# Cambios

## Materiales, carpeta, herramientas y versiones · 9 de diciembre de 2026

- Material necesario sin módulo ni destino preseleccionados; alta habilitada solo con elección explícita y cantidad válida.
- Visor Git de tamaño estable: zoom interno con rueda, botones y dos punteros, arrastre y ajuste al cuadro.
- Carpeta con tabla de repositorio, lista/cuadrícula, filtros, ordenación, migas de ruta y ocultación independiente de carpetas/archivos con punto. Preferencias locales al navegador.
- Herramientas agrupadas por función, búsqueda y filtros, origen visible, no disponibles bajo opción, consola e historial separados.
- Nueva sección Versiones con jerarquía general/partes, carpetas, detecciones e historial por ámbito; conserva A.B.C uint8 y la confirmación existente. Al crear partes se puede elegir su parte superior.
- Comprobación en escritorio y móvil con datos de prueba aislados. Sin cambio de versión de la aplicación ni de esquema SQLite.

## Proyecto a pantalla completa · 9 de diciembre de 2026

- La ficha del proyecto pasa a una página que utiliza todo el ancho, con retorno a la vista de origen y enlace al listado.
- Las ocho secciones tienen URL propia y admiten recarga y navegación del navegador.
- Formularios y confirmaciones sobre la página; guardar/cancelar conserva la sección. Campos en línea separados de los editores.
- Cabecera compacta, detalles desplegables en móvil, pestañas fijas y herramientas adaptadas al ancho disponible.
- Se mantiene el seguimiento de tareas al salir y volver al proyecto.


## Configuración del programa y almacén · 9 de diciembre de 2026

- Ambos engranajes abren Configuración de ProjectBench: preferencias, conexión, vinculación, datos/copias y técnico.
- Almacén pasa al menú principal con existencias, ubicaciones, estados e importación/exportación; conserva los flujos confirmados de stock.
- Las versiones y su historial se acceden desde la ventana del proyecto correspondiente.
- Navegación móvil adaptada a los cinco accesos y protección de borradores frente a la actualización periódica.


## Vinculación LAN · 9 de diciembre de 2026

- Nueva pestaña de vinculación con QR local SVG, URL copiable y selección de nombre interno, mDNS o IP.
- Alias preferido ProjectBench.lan y guía para registrarlo en el DNS de core.lan.
- Credenciales locales protegidas por hash, revisión y confirmación; administración solo desde bucle local.
- Inicio de Windows adapta automáticamente la escucha al activar/desactivar LAN.
- mDNS actualiza el anuncio tras cambios de IP; adaptadores y enlaces se refrescan en la interfaz.


## Git, identidad y ámbitos · 9 de diciembre de 2026

- Integración de git-big-picture 1.4.2 y Graphviz con estilo ProjectBench, zoom y exportación SVG/PNG.
- Detección de versiones desde etiquetas y archivos, distinción de HEAD/trabajo y adopción confirmada de A.B.C.
- .project/projectbench.json propio: creación y carga revisadas, identidades portables, partes, recetas y detección al incorporar una carpeta.
- Estado, ámbitos Software/Hardware, tipos de parte y lenguajes identificados por separado; combinación y agregación de partes, compatibilidad con los registros anteriores y estado Inactivo.

## Ventana de proyecto · 9 de diciembre de 2026

- Accesos compartidos Abrir, Carpeta, Git y Actividad en Resumen y Proyectos.
- Ventana ampliada con ocho secciones, archivos, historial real de Git y visualización temporal.
- Detección y lectura de recetas compatibles de ProjectDock, configuración propia, perfiles y grupos.
- Planes confirmados, ejecución en segundo plano, consola, historial, cancelación del árbol propio y control de tiempo.
- Se conservan las funciones de partes, materiales, documentos y versiones protegidas.

## Inicio de Windows · 9 de diciembre de 2026

- setup.ps1 registra y activa por defecto el backend al iniciar la sesión de Windows; -NoAutoStart permite omitir este paso.
- Supervisor sin ventanas ni navegador, registro rotativo, bloqueo de instancia y parada ordenada. Recupera errores de la API; Windows repone el proceso completo si termina.
- project_startup.cmd permite activar, consultar y desactivar el inicio automático, conservando los datos. project_start.cmd sigue abriendo la interfaz y reutiliza el backend activo.

## 0.1.1 · 8 de diciembre de 2026

- Interfaz web conectada al backend y al inventario real; formularios para proyectos, partes, necesidades, módulos y movimientos.
- Entradas, asignaciones, devoluciones, estados, consumos, bajas y correcciones con revisión antes de aplicar y protección frente a reintentos duplicados.
- Documentación enlazada, copiada o subida desde el navegador; gestión de ubicaciones y estados, copias, importación y exportación.
- Opciones y diagnóstico del prototipo trasladados a la ventana «Configuración y gestión», con cinco secciones.
- Versiones de proyectos/partes protegidas por motivo, previsualización, confirmación y revisión. Edición por PATCH y editor libre del prototipo bloqueados. Versión instalada de solo lectura.
- Diseño adaptable a ordenador y móvil, navegación inferior y formularios/diálogos adecuados a pantalla estrecha.
- Actividad reciente consultada desde el final del historial, conservando el cursor de eventos de la API.

## 0.1.0 · 8 de diciembre de 2026

Backend inicial con API, SQLite, catálogo, proyectos, material, documentos, eventos, importación/exportación, copias y protocolo del cliente web.
