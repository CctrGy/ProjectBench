# ProjectBench como proyecto de ejemplo

El usuario elige el propio ProjectBench. Es un proyecto real de software en definición, con carpeta raíz `U:\ProjectBench`. No se le atribuyen componentes físicos inexistentes.

## Partes propuestas

| Parte | Responsabilidad | Tecnología acordada o propuesta | Versión |
| --- | --- | --- | --- |
| Servidor y API | Módulos proyectos/inventario, materiales, herramientas y persistencia | Python acordado; framework pendiente | Manual a.b.c, sin asignar |
| Interfaz web | Pantallas adaptables a PC, portátil y móvil | HTML/CSS/JS como propuesta basada en muestras | Manual a.b.c, sin asignar |
| Ventana de escritorio | Cargar la misma interfaz en este PC | pywebview acordado | Manual a.b.c, sin asignar |

Estos son componentes del producto de software. Inventario y proyectos son módulos del servidor, no servicios separados ni bases separadas.

## Datos y documentos

Una base SQLite con tablas separadas, decisión del usuario. Directorio de datos personales pendiente; mantenerlo fuera del código destinado a GitHub. Las fuentes y documentación de diseño están en docs; la futura .docs representa documentos de un proyecto gestionado. No renombrar automáticamente la documentación actual.

El prototipo aislado de cliente web vive en prototypes/cliente-web. Las versiones editadas allí son datos efímeros de prueba, no la versión oficial del repositorio.

## Recorrido inicial para gestionar ProjectBench

1. Registrar carpeta raíz y partes; guardar versiones elegidas manualmente.
2. Asociar documentación y recetas de arranque, pruebas y compilación que se acuerden.
3. Abrir la misma ficha desde escritorio y navegador; comprobar adaptación en portátil/móvil.
4. Consultar cambios Git y asociar versiones estables según política por definir.

## Validación de inventario

ProjectBench no necesita chips reales para ejecutarse. Para probar variantes, movimientos y desmontaje se usarán fixtures claramente ficticios en un taller de prueba separado. No crear un stock real ni un proyecto electrónico ficticio en los datos del usuario.
