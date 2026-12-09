# Proyecto a pantalla completa y accesos rápidos

Actualización del 9 de diciembre de 2026. Resumen y Proyectos comparten los accesos Abrir, Carpeta, Git y Actividad. Abrir lleva a una página de proyecto que utiliza el ancho de la pantalla; los demás accesos seleccionan su sección directamente. No utiliza un diálogo ni fondo desenfocado. La navegación principal deja espacio al proyecto y «Volver» retorna a la vista desde la que se abrió; «Todos los proyectos» permite ir al listado.

La URL guarda el proyecto y la sección: `#proyecto/ID/resumen`, `#proyecto/ID/herramientas`, etc. Se puede recargar, compartir el enlace y usar Atrás/Adelante del navegador. Los enlaces antiguos `#proyecto/ID` siguen abriendo Resumen.

Los formularios de editar, versiones, documentación y confirmación siguen siendo diálogos sobre la página. Guardar o cancelar conserva la sección activa. Los campos en línea tienen identificadores propios para convivir con sus editores. En móvil, «Detalles técnicos y carpeta» se puede desplegar para consultar tipos, lenguajes y ruta; las pestañas tienen su propio desplazamiento horizontal y el contenido de la página se adapta al ancho.

## Secciones

- Resumen: estado, tipo, versión protegida, carpeta, descripción, partes y cifras de material.
- Carpeta: navegación dentro de la raíz con migas de ruta, tabla de repositorio al estilo GitHub, lista o cuadrícula. Incluye búsqueda por nombre, orden por nombre/fecha/tamaño, filtro de archivos/carpetas y controles independientes para ocultar carpetas o archivos que empiezan por punto. Las carpetas con punto se ocultan inicialmente; los archivos con punto permanecen visibles. Las preferencias de presentación se guardan en este navegador. Vista previa UTF-8 hasta 256 KiB y descarga como adjunto; los enlaces que salgan de la raíz se rechazan. Desde este PC se puede abrir el Explorador; desde otro dispositivo se usa la vista web. Se cargan hasta 500 entradas por carpeta, con aviso si el resultado está limitado; los filtros operan sobre esas entradas.
- Git: rama, cambios locales, diferencias resumidas, hasta 60 commits, línea temporal y actividad por día de los commits cargados. La consulta no hace fetch, pull ni push. Esas operaciones se ejecutan como recetas confirmadas.
- Herramientas: acciones agrupadas por ejecución/dispositivos, compilación, pruebas/calidad, Git/colaboración, entorno/dependencias y otras herramientas. Conserva las categorías personalizadas, permite buscar y filtrar grupos, y muestra las no disponibles al solicitarlo, con su motivo. El origen de cada receta se indica en su tarjeta. El entorno, la consola y el historial tienen secciones propias. Conserva la edición de recetas/perfiles y el flujo de revisión, confirmación y seguimiento de tareas.
- Materiales: necesidades, cobertura y unidades en uso. Módulo y destino comienzan sin seleccionar; «Añadir» se habilita cuando ambos se eligen explícitamente y la cantidad es válida. Tras guardar vuelven a quedar vacíos. «Proyecto general» es un destino explícito, distinto de no haber elegido uno.
- Documentos: enlaces, copias, subida y descarga.
- Versiones: vista del conjunto y sus partes organizada según su relación superior y carpeta. Cada ámbito tiene su versión registrada, fuentes detectadas, edición protegida e historial propios. Al crear una parte se puede elegir su parte superior. Cambiar una versión no propaga cambios al resto. Los valores siguen siendo tres enteros A.B.C entre 0 y 255 y requieren motivo, revisión y confirmación; no se modifican las declaraciones de los archivos fuente.
- Metadatos: fuentes de versión y manifiesto portable `.project` con previsualización y confirmación.
- Actividad: últimos 200 eventos del proyecto, partes, documentación, material y ejecuciones.

La cabecera distingue Estado, Ámbitos y Versión general, y presenta Tipos de parte y Lenguajes en campos propios. Los estados de trabajo son Activo, Inactivo y Pausado; los estados antiguos siguen siendo legibles. Los dos ámbitos son Software y Hardware, combinables. Programa de PC, web, app móvil y firmware pertenecen a software; PCB, electrónica y diseño mecánico a hardware. Bibliotecas y servicios/API también son partes de software. Los lenguajes se declaran por separado, con una lista libre por proyecto y por parte. La ficha general agrega ámbitos, tipos y lenguajes de las partes. La edición del proyecto conserva únicamente lo declarado a nivel general; cambiar una parte recalcula el resumen. Un registro antiguo de software no se convierte automáticamente en programa de PC. «No registrada» significa que no hay una versión guardada en ProjectBench; las versiones detectadas se muestran como propuestas separadas.

La cabecera conserva editar ficha, «Versiones del proyecto» para abrir la vista de ámbitos, historial general, mover material y descargar un acceso directo .url al proyecto. Las nueve pestañas permanecen accesibles al desplazar la página. La consola sigue las tareas mientras se ve Herramientas, y las tareas continúan al salir del proyecto.

## git-big-picture y versiones detectadas

Git incluye un mapa de ramas, etiquetas, raíces, uniones y bifurcaciones generado mediante el CLI de git-big-picture 1.4.2 y Graphviz. La presentación usa fondos oscuros, tarjetas redondeadas, tipografía y acento del tema de ProjectBench. Tiene zoom, tamaño real, ajuste y descarga SVG/PNG. Solo consulta el repositorio local: no hace fetch ni ejecuta un visor configurado en Git. La caché gráfica está en el directorio de datos.

El visor tiene un tamaño independiente del tamaño del diagrama. La rueda, los botones y el pellizco de dos punteros amplían la imagen dentro de él; el arrastre desplaza su contenido. El gesto no cambia las dimensiones del cuadro ni desplaza la página. Las restricciones táctiles se aplican solo al área del diagrama. Al salir de la sección se liberan los controladores y el observador de tamaño.

Metadatos muestra versiones de etiquetas Git y archivos VERSION, package.json, pyproject.toml, Cargo.toml, pom.xml, setup.cfg, CMakeLists.txt y declaraciones estáticas Python/C/C++ reconocidas. No importa ni ejecuta código para obtenerlas. Distingue el archivo de trabajo del contenido confirmado en HEAD y detecta discrepancias. Examina hasta 40 archivos candidatos, priorizando fuentes explícitas y de la raíz.

La versión registrada sigue siendo tres enteros A.B.C de 0 a 255. Para valores como 0.3.4-alpha.8 se conserva la referencia original y se propone únicamente la base numérica 0.3.4, sin atribuirle el significado de una release estable. Elegir una propuesta abre el flujo existente de revisión, motivo y confirmación; detectar no cambia versiones.

La clasificación se guarda en `metadata.classification` con `domains`, `deliverables` y `languages`. La API devuelve `classification` como resumen calculado y mantiene `kind`/`content_types` para compatibilidad. El manifiesto `.project/projectbench.json` incluye la clasificación general declarada y la propia de cada parte, evitando confundir datos agregados con declaraciones del proyecto. Los metadatos anteriores se siguen leyendo.

## Metadatos portables .project

El archivo propio es .project/projectbench.json, con format=projectbench.project y schema=1. Incluye identidad portable, nombre, tipos, estado, descripción, versión, partes y recetas/perfiles. Las rutas de partes son relativas; no se exporta la raíz absoluta del PC. Se conservan campos adicionales del manifiesto propio y no se sobrescribe .project/project.json de ProjectDock.

Crear/actualizar y cargar exigen previsualización y confirmación, con detección de cambios del archivo y las revisiones. Cargar actualiza la ficha y las partes coincidentes o crea partes nuevas; no elimina partes existentes ni cambia versiones registradas de proyectos o partes. Estas versiones se proponen por separado para su adopción explícita. Los campos de entorno con nombres de secreto se excluyen al exportar recetas.

Al incorporar una carpeta, «Detectar datos de .project» permite rellenar la ficha antes de guardar. Dentro del proyecto se pueden revisar y cargar sus partes y recetas. ProjectBench incluye su propio manifiesto como proyecto de ejemplo. Las versiones del formato y de la aplicación son independientes.

La integración llama la herramienta externa sin copiar ni modificar su código. Proyecto y licencia de git-big-picture: [repositorio oficial](https://github.com/git-big-picture/git-big-picture) (GPL-3.0-or-later). Graphviz debe estar instalado para dibujar imágenes; el resto de la gestión sigue disponible si falta.

## Recetas de ProjectDock

Se leen .project/recipes y .project/profiles sin sobrescribir esos archivos. Se admiten comandos, argumentos, carpeta de trabajo, variables de entorno, tiempo límite y grupos secuenciales o paralelos (hasta cuatro procesos simultáneos). Las recetas con terminal interactiva, opciones tipadas o reglas Lua requieren adaptación explícita antes de ejecutarse desde la web. Las herramientas externas deben estar instaladas.

Las recetas personalizadas se guardan en metadata.automation del proyecto, con control de revisión. Tienen prioridad sobre recetas detectadas o heredadas con el mismo nombre. Su editor usa JSON; guardar una configuración no ejecuta comandos.

Ejemplo:

```json
{
  "recipes": [
    {"name":"start","label":"Iniciar","command":["{python}","{root}/main.py"],"cwd":".","timeout":300}
  ],
  "profiles": {
    "development":{"environment":{},"args":{"start":["--debug"]}}
  }
}
```

Los comandos usan argumentos estructurados. Cada ejecución exige un plan previo y una confirmación vinculada al proyecto, configuración, perfil y argumentos, válida cinco minutos. Cambiar la configuración invalida el plan. La clave de idempotencia evita ejecutar dos veces al reintentar. Solo se permite una tarea activa por proyecto; otros proyectos pueden ejecutarse a la vez.

La tarea permanece en el backend al cerrar su ventana web. Detener afecta al árbol de procesos propio, no a procesos ajenos. El cierre del backend detiene sus tareas; un reinicio marca como interrumpidas las ejecuciones anteriores que quedaron abiertas.

Gource abre su aplicación externa cuando está instalada; la línea temporal web de Git funciona sin Gource. Las consultas de GitHub Actions y la delegación a ToHub requieren sus propios ejecutables y configuración. No se publica ni se hace push automáticamente.

## Registros y límites

Resultados y salida se guardan en project-runs bajo el directorio de datos, con IDs estables, hasta aproximadamente 2 MiB de salida por tarea y consulta de las últimas 50 ejecuciones por proyecto. La consola muestra hasta 100.000 caracteres recientes. Los valores de entorno con nombres de secreto se ocultan en salida y no se incluyen en el plan público. Usa variables de entorno para credenciales; no las pongas en argumentos.

La copia estándar existente cubre SQLite y documentos copiados. Para conservar también las salidas de herramientas, incluye project-runs en una copia del directorio de datos. El evento de cada ejecución queda además en SQLite.

Referencias técnicas: [subprocess de Python](https://docs.python.org/3.11/library/subprocess.html) y [formato estable de git status](https://git-scm.com/docs/git-status).


## Identificación configurable y gestión Git (9 de diciembre de 2026)

La versión detectada conserva el texto completo de la declaración (por ejemplo, `0.3.4-alpha.8`) y se muestra separada de la versión manual A.B.C. Detectar no registra ni modifica una versión. El resumen muestra la referencia completa cuando las fuentes coinciden y la vista de metadatos conserva las fuentes y discrepancias.

`version_sources` admite las rutas anteriores y descriptores con `path`, `format` y `key`. Formatos: `auto` (detectores existentes), `text` (contenido completo), `json` y `toml` (campo con claves separadas por puntos), `python` (constante literal de nivel superior, sin importar ni ejecutar código). Ejemplo:

```json
[
  {"path":"config/release.json","format":"json","key":"release.version"},
  {"path":"src/mi_programa/build_info.py","format":"python","key":"APP_VERSION"}
]
```

Se editan al crear/actualizar `.project` en Metadatos, con previsualización, confirmación y control de revisión. Las fuentes explícitas tienen prioridad de exploración y de referencia completa, con un máximo de 40 archivos candidatos y confinamiento dentro de la raíz. Los cambios numéricos de otras fuentes siguen siendo visibles como discrepancias; elegir una fuente no modifica esas declaraciones. Este contrato mantiene el esquema 1 y las rutas simples existentes.

En LANCTL, la carpeta y rama local `experimental-gui` examinadas declaran `0.3.4-alpha.8` en `pyproject.toml` y `src/lanctl/__init__.py`; `main` declara `0.3.3`. No se altera LANCTL para igualar una versión recordada por el usuario.

El diagrama permite arrastre con ratón o toque, zoom con rueda y botones, doble clic para encajar, navegación con flechas y un visor ampliado. Sigue siendo una imagen del grafo: no convierte sus nodos en botones de edición de commits.

Git ofrece preparar cambios del proyecto, commit de los cambios preparados, cambiar/crear rama, crear etiqueta local, fetch, pull con avance rápido y push. Los formularios de rama, mensaje y etiqueta evitan tener que escribir una lista JSON; otras recetas mantienen argumentos avanzados. La vista lista ramas y etiquetas locales. Las operaciones usan el flujo existente de plan, confirmación, consola e historial; la huella del plan Git incluye HEAD, rama, referencias, estado y diferencias de archivos seguidos para rechazar planes obsoletos. No se hace push, cambio de rama ni etiquetado al consultar una vista.

En una carpeta sin repositorio, «Inicializar Git y preparar .project» abre primero la revisión del manifiesto propio y después la revisión de `git init`. Son dos operaciones confirmadas: cancelar la segunda puede dejar el manifiesto creado sin inicializar Git. No se crea un commit ni se configura un remoto automáticamente. En repositorios existentes, «Guardar base .project de ProjectBench» usa la misma revisión de metadatos.


## Publicación y referencias externas: ampliación planteada

Pendiente de implementar: sección «Publicación» para referencias a GitHub y Victor.dev, madurez pública independiente del estado de trabajo, releases conocidas y preparación de ficha pública exportable. Git conserva su alcance local; los datos declarados y consultados se distinguen con su origen y fecha. Véase el [plan de correcciones](../proyectos/publicacion-plan.md) y los [requisitos aportados](../proyectos/correcciones-publicacion-requisitos.md).


Actualización: la preparación y exportación de fuentes públicas ya está disponible en la pestaña **Web pública**. Véase [implementación y límites](../proyectos/web-publica.md). La consulta remota de releases y la publicación en Victor.dev siguen pendientes.
