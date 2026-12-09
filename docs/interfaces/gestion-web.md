# Gestión web · 0.1.1

La página se sirve desde el mismo servicio FastAPI y utiliza la API real. Los contadores, fichas, saldos y actividad se leen de SQLite. No incluye datos ficticios en la base de uso diario.

Las funciones de la página de proyecto, Git, herramientas y metadatos están descritas en [Ventana de proyecto](ventana-proyecto.md).

## Proyectos

Crear y editar nombre, carpeta existente en el PC servidor, tipo, estado y descripción. Una raíz debe existir; el registro no genera ni renombra carpetas. En la ficha se añaden o editan partes con ruta relativa, tipo y descripción, y se consultan sus versiones.

El material necesario se define para el proyecto general o una parte. Editar o quitar una necesidad no mueve existencias. La ficha muestra necesario, en uso y pendiente. Un traslado desde almacén monta el material; el traslado inverso lo devuelve. Al pausar un proyecto, la devolución se registra expresamente: cambiar el estado no desmonta el material automáticamente.

## Módulos y stock

Catálogo por variante con identificación, etiquetas, referencias, proveedor, ficha técnica completa, interfaces y datos adicionales JSON. Las especificaciones vacías son desconocidas. Al crear una variante, «Stock inicial» permite indicar las unidades que ya tienes. Si la cantidad es positiva, guardar la ficha abre la entrada con esa cantidad para seleccionar estado y ubicación y revisar antes de confirmar. Cancelar ese paso conserva la ficha sin registrar stock. Una variante archivada se puede recuperar mediante el filtro «Archivados también» y su casilla de archivo.

Registrar movimiento permite entrada, traslado/montaje/devolución, cambio de estado, consumo, baja y ajuste. Selecciona variante, cantidad entera, ubicaciones, estados y motivo. «Revisar movimiento» valida el plan; «Confirmar movimiento» lo aplica. El backend vuelve a comprobar existencias y evita duplicados al reintentar con la misma clave.

Corregir genera un movimiento compensatorio confirmado y conserva el original. Puede fallar si ya no quedan unidades en el destino. No se permite editar ni borrar un movimiento aplicado.

## Documentación

Las fichas de proyectos y módulos permiten enlazar URL/archivo del PC, copiar un archivo existente del PC servidor o subir un archivo desde el navegador del ordenador/móvil. Los adjuntos copiados de proyectos se guardan en .docs. Límite 50 MiB. El enlace a un archivo del PC solo se podrá resolver mientras siga disponible allí.

## Configuración de ProjectBench

Diseño solicitado el 9 de diciembre: separar cuenta personal, Cuentas, Settings y gestión de permisos; sustituir el botón inferior por la versión del programa. Pendiente de implementar; consultar [Cuentas y permisos](cuentas-y-permisos.md).

Los dos engranajes (barra lateral y cabecera) abren exclusivamente la configuración del programa. La ventana se llama «Configuración de ProjectBench» y contiene cinco secciones:

- General: distribución, diseño editable e idioma mediante JSON.
- Conexión: capacidades y diagnóstico del navegador conectado a esta instancia.
- Vinculación: URL, QR y credenciales LAN de ProjectBench. Consulta [Vinculación LAN](vinculacion-lan.md).
- Datos y copias: copia completa de los datos de la aplicación y comprobación de integridad.
- Técnico: versión instalada de solo lectura, esquema SQLite, información de la aplicación, API y diagnóstico de conexión.

La ventana no contiene formularios para editar proyectos, sus versiones ni el inventario. La configuración de diseño e idioma se guarda en SQLite; las credenciales de vinculación utilizan su archivo y su flujo propios.

## Almacén

El menú principal incluye un acceso «Almacén», disponible también en la navegación móvil. Sus secciones son:

- Existencias: cantidades totales y disponibles, unidades en proyectos, búsqueda por módulo/ubicación/estado y filtro de ubicación. Cada grupo ofrece Ver módulo, Añadir stock y Mover.
- Ubicaciones: creación y edición de almacenes, bancos y ubicaciones vinculadas a proyectos, con jerarquía. Editar no mueve las unidades.
- Estados del material: creación y edición de la clasificación y de su disponibilidad. Cambiar el estado de algunas unidades requiere un movimiento.
- Importar / exportar: los flujos existentes de CSV y catálogo JSON con revisión antes de confirmar la importación.

Cada sección tiene enlace propio: `#almacen`, `#almacen/ubicaciones`, `#almacen/estados` y `#almacen/intercambio`. Los borradores de ubicaciones y los archivos seleccionados para importar evitan la recarga periódica que podría descartarlos.

Las tarjetas de Módulos conservan sus accesos de stock. Movimientos mantiene su sección principal. Las versiones y su historial se consultan desde la página de cada proyecto; ya no hay un selector global de proyectos en la configuración del programa.

## Versiones protegidas

A, B y C son enteros independientes 0–255. Para proyectos/partes, abrir «Gestionar versión», introducir los campos y un motivo, revisar y confirmar. El token del backend dura cinco minutos; cambiar el plan obliga a revisarlo otra vez. Una revisión antigua se rechaza para evitar sobrescrituras. El formulario ordinario no permite editar la versión. No hay incrementos ni acarreos automáticos de proyectos.

La aplicación instala la versión 0.1.1. El arranque la lee del código, sin editar versiones de proyectos ni de sus partes. El proyecto de ejemplo ProjectBench registra esta entrega explícitamente en su historial.

## Adaptación y límites actuales

Escritorio con barra lateral; móvil con navegación inferior, formularios en una columna, tablas de movimientos convertidas a fichas y diálogos desplazables. La identificación del cliente negocia capacidades sin depender de un nombre de dispositivo. El servidor de este PC continúa siendo el propietario de datos y rutas.

Se cargan todos los proyectos/variantes y los últimos 1.000 movimientos y eventos para consulta rápida; la API ofrece paginación para el historial completo. Las búsquedas web abarcan los datos cargados; no buscan contenido dentro de PDFs. Ejecutar, compilar, probar y operaciones Git están disponibles como recetas revisadas y confirmadas en la página de proyecto. Plantillas y la ventana pywebview siguen en la hoja de evolución.


## Acceso directo al stock (9 de diciembre de 2026)

Las tarjetas ofrecen «Ver stock» y «Añadir stock». La edición se accede desde «Ver módulo → Editar ficha». El desglose identifica ubicación, proyecto asociado, estado y unidades.

«Añadir stock» registra una entrada con cantidad, estado, ubicación y motivo. Permite crear una ubicación de almacén o banco de trabajo dentro del mismo formulario. La ubicación se crea al revisar y permanece disponible si después se cancela la entrada; las unidades solo cambian al confirmar. También pueden elegirse ubicaciones existentes de proyectos.

Si no hay almacenes o bancos se propone crear una ubicación; si solo hay uno se selecciona. El estado inicial es Nuevo, la entrada rápida comienza con una unidad y el alta de un módulo comienza con cero unidades para no inventar existencias. Cambiar datos invalida la revisión anterior.
