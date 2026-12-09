# Fuentes públicas opcionales para Victor.dev

Implementado el 9 de diciembre de 2026. Convención: [reglas aportadas](reglas-web-victordev.md).

## Uso en ProjectBench

Abre un proyecto y entra en **Web pública**. Consultar esta sección no crea archivos. Pulsa **Preparar .web** solo para los proyectos que quieras presentar. Edita nombre, slug, resumen, madurez y los tres textos Markdown. La configuración avanzada permite declarar enlaces, licencia, tecnologías, plataformas, idiomas, imágenes y una entrega seleccionada. No se extrae automáticamente la descripción privada del proyecto.

**Guardar fuentes .web** escribe únicamente las fuentes públicas; los cambios externos desde que se abrió el editor impiden sobrescribirlas. El editor inicial ofrece textos pendientes: revísalos antes de importar. El contenido debe redactarse expresamente para publicación. La revisión de textos de la pestaña muestra Markdown como texto seguro, sin ejecutar HTML.

**Exportar fuentes .web (ZIP)** valida de nuevo y descarga únicamente publication.json, las instrucciones de mantenimiento y los textos e imágenes declarados. La exportación es reproducible y no escribe en el repositorio de Victor.dev. Se excluyen otros archivos, aunque estén dentro de .web/. Las imágenes seleccionadas se copian manualmente a .web/assets/; no hay carga automática desde documentos privados.

## Contrato de versión 1

El esquema está en [publication.schema.json](publication.schema.json) y en `GET /api/v1/publication-schema`. Los modelos Pydantic generan ese esquema y validan las operaciones de lectura y escritura. Los objetos rechazan claves desconocidas. Los campos obligatorios, tipos, límites, patrón de slug y valores permitidos están definidos en él. Las rutas se validan además contra el sistema de archivos: textos dentro de content/ y recursos dentro de assets/, sin escapar mediante rutas o enlaces. Cada archivo está limitado a 8 MiB y cada texto escrito a 1 MiB.

El idioma de respaldo debe existir y cada idioma declarado debe disponer de sus tres textos. Las capturas se declaran como objetos `{ "path": "assets/screenshots/vista.png", "alt": "Descripción de la captura" }`. Icono y canales desconocidos admiten null. No se asigna ninguna licencia por defecto. Los enlaces son HTTP/HTTPS declarados; esta función no los verifica en Internet ni consulta GitHub Releases. Una release opcional conserva tag, URL, prerelease y archivos seleccionados con plataforma, arquitectura y referencia a hashes cuando existan.

La identidad de .project tiene prioridad cuando existe; el registro portable local se usa en los demás casos. Las discrepancias impiden guardar/exportar. La escritura de .project conserva su identidad existente y comprueba su coincidencia con .web. La conciliación de un proyecto externo que solo tiene .web requiere revisar y adoptar su identidad antes de continuar; no se fusiona silenciosamente.

API por proyecto: GET/PUT `/api/v1/projects/{id}/publication`, GET `/api/v1/projects/{id}/publication/export`. PUT recibe publication, contents (mapa ruta → texto) y fingerprint (null en la primera creación).

## La web de ProjectBench

El propio proyecto incluye .web/publication.json y presentación, especificaciones e instalación en español. Usa la identidad existente de .project. El slug ProjectBench es una propuesta por confirmar al integrarlo. No se ha acreditado una URL pública previa, repositorio remoto, licencia ni release: esos campos permanecen null. No se inventan capturas ni traducciones.

## Integración que corresponde a Victor.dev

Este repositorio prepara las fuentes. No contiene el sitio Victor.dev ni su catálogo y no genera sus páginas finales. En `CctrGy/cctrgy.github.io` sigue pendiente el importador, el catálogo por identidad, el registro de repositorio/commit, el renderizado Markdown con transformación de enlaces y recursos, el idioma de respaldo y la adaptación de las plantillas y traducciones compartidas. Antes de publicar ProjectBench debe confirmarse su slug, generar la vista previa con esas plantillas e incorporarlo a projects.html. Se conserva cualquier publicación manual existente.

La madurez pública y la entrega seleccionada son independientes del estado y versión locales. Placement es una solicitud editorial y no una orden de publicación. Guardar o exportar no realiza push ni despliegue.

## Incorporación piloto a Victor.dev preparada

Se ha preparado además una rama revisable del repositorio web con las tres páginas de ProjectBench, su entrada en el listado, plantillas compartidas, generador piloto, catálogo por ID e inventario de salidas. Se mantiene la procedencia local sin commit como dato pendiente, dado que esta carpeta no es un repositorio Git y no se ha localizado un repositorio remoto ProjectBench accesible. Esto no sustituye al futuro importador general ni acredita un despliegue.

Borrador de integración en Victor.dev: [PR #2](https://github.com/CctrGy/cctrgy.github.io/pull/2). No fusionado ni desplegado.
