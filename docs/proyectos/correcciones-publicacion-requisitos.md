# Correcciones propuestas para ProjectBench

Documento de requisitos para relacionar la gestión local de proyectos con su repositorio en GitHub y su presentación pública en Victor.dev.

Fecha: 9 de diciembre de 2026.

## 1. Objetivo y alcance

Ampliar la ficha y el modelo de ProjectBench para distinguir el trabajo local, el código compartido en GitHub y las versiones publicadas, manteniendo una única identidad portable por proyecto.

Este documento describe cambios propuestos. No acredita su implementación ni modifica el código. Se basa en los documentos «Organización y gestión de proyectos en ProjectBench» e «Integración de nuevos proyectos en Victor.dev», y en las aclaraciones posteriores.

La referencia de partida describe ProjectBench 0.1.1. El nombre ProjectBench se conserva aquí; estas correcciones no implican un cambio de nombre ni una versión 2 del programa.

## 2. Corrección del modelo conceptual

Un proyecto debe tener una identidad estable y referencias a sus distintos ámbitos. No se crearán dos proyectos independientes para representar la copia local y el contenido de GitHub.

| Concepto | Significado |
| --- | --- |
| Identidad portable | Identifica el mismo proyecto aunque cambien su nombre, carpeta o direcciones externas. |
| ID local | Identifica su registro en la base SQLite del taller. Puede diferir de la identidad portable, como ya contempla el modelo actual. |
| Raíz local | Ubicación del proyecto en un ordenador concreto. No forma parte de su identidad portable. |
| Repositorio remoto | Referencia al repositorio donde se comparte código. |
| Publicación | Una entrega concreta con etiqueta, referencia de código y, cuando existan, archivos descargables. |
| Página pública | Presentación del proyecto en Victor.dev. |

Cambiar una ruta o URL actualizará una referencia y conservará la identidad del proyecto. La identidad portable no debe deducirse del nombre, del slug web ni de la URL de GitHub.

## 3. Separar trabajo local, GitHub y publicación

La interfaz y la documentación deben distinguir tres situaciones:

1. **Trabajo local:** archivos, cambios sin commit, commits locales y versión registrada en ProjectBench.
2. **Código compartido:** commits y ramas que se han enviado al repositorio remoto.
3. **Versión publicada:** entrega que se ofrece a usuarios, con sus notas y descargas disponibles.

Un commit subido a GitHub no equivale a una release. Una etiqueta Git tampoco acredita por sí sola que exista una release o un paquete descargable. La actualización de Victor.dev es otro paso, con su propio resultado.

Ejemplo válido:

| Dato | Valor de ejemplo |
| --- | --- |
| Versión de trabajo registrada | `0.4.0` |
| Estado local | Cambios pendientes de commit |
| Código en GitHub | Avances de la rama de desarrollo |
| Última versión estable publicada | `0.3.2` |
| Versión anunciada en Victor.dev | `0.3.2` |

ProjectBench debe mostrar estas diferencias sin sobrescribir automáticamente la versión registrada ni asumir que representan un error.

## 4. Separar estado de trabajo y madurez pública

El estado actual de ProjectBench describe la actividad del taller. Se propone añadir un campo independiente para la madurez pública.

| Campo | Valores propuestos | Responsabilidad |
| --- | --- | --- |
| Estado de trabajo | Activo, pausado, inactivo | Indicar cómo se gestiona actualmente el proyecto. |
| Madurez pública | Sin definir, desarrollo, beta, estable | Describir la madurez que se comunica a los usuarios. |

Debe poder existir un proyecto pausado con una versión estable publicada, o uno activo cuya presentación pública siga indicando desarrollo.

La madurez general no sustituye al estado de cada release. Un proyecto puede mantener una entrega estable y ofrecer también una versión preliminar.

## 5. Datos que debe incorporar la ficha

### Referencias externas

Se propone comenzar con un repositorio principal por proyecto y dejar explícitamente pendiente el soporte completo de varios repositorios y repositorios por parte.

| Dato | Uso |
| --- | --- |
| URL del repositorio principal | Abrir y vincular el código compartido. |
| URL de publicaciones | Acceder a las releases disponibles. |
| URL pública del proyecto | Abrir su presentación en Victor.dev. |
| Carpeta o slug web | Mantener una ruta pública estable, respetando mayúsculas y minúsculas. |
| URL de incidencias | Enlazar el canal público correspondiente. |
| URL de conversaciones | Enlace opcional, solo si existe ese canal. |

### Información pública

Incorporar una sección de ficha pública con descripción corta, problema que resuelve, público objetivo, funcionalidades, tecnologías, plataformas, requisitos, licencia, icono y capturas. Permitir indicar si se propone destacar el proyecto en portada o incluirlo en Feria.

Estos datos preparan contenido para la web. Guardarlos en ProjectBench no debe interpretarse como una modificación o publicación de Victor.dev.

### Referencias de publicación

Registrar, cuando estén disponibles, la etiqueta original de la entrega, su URL, el commit asociado, su carácter preliminar y los enlaces de sus archivos. Distinguir la última entrega estable de las preliminares cuando se implemente su consulta.

Si se guarda qué versión anuncia la web, presentarlo como un dato declarado o comprobado en una fecha concreta. No afirmar que está actualizado sin evidencia.

## 6. Versiones y trazabilidad

Conservar las versiones A.B.C de proyectos y partes, con las reglas actuales: tres enteros de 0 a 255, elección manual y ausencia de SemVer implícito.

Añadir referencias de publicación sin forzarlas a ese formato. Una etiqueta como `v0.4.0-beta.2` debe conservarse completa; su base numérica no debe presentarse como una entrega estable.

Mantener separados:

- Versión de trabajo registrada en ProjectBench.
- Versión detectada en archivos o etiquetas, como propuesta pendiente de aceptación.
- Referencia de código: commit y rama, indicando el alcance de la observación.
- Publicaciones disponibles y sus etiquetas originales.
- Versión anunciada en la web, si se conoce.

La composición exacta de versiones de las partes de una entrega sigue siendo un requisito pendiente del diseño original. No debe suponerse resuelta al añadir enlaces de GitHub.

## 7. Consulta Git y frescura de los datos

La referencia actual indica que ProjectBench consulta Git localmente y no sincroniza remotos durante esa consulta. Debe conservarse esa distinción.

Las referencias remotas conocidas por Git local pueden estar desactualizadas. Para mostrar adelanto o retraso de una rama, indicar la rama de seguimiento y que la comparación utiliza las referencias disponibles localmente. Sin rama de seguimiento o sin datos suficientes, mostrar «No determinado».

Una consulta futura a GitHub deberá distinguir datos consultados en remoto de datos locales y mostrar la fecha de comprobación. La falta de credenciales, conectividad o permisos no debe interpretarse como ausencia de releases o de repositorio.

Configurar una URL no ejecutará fetch, pull, push, commits, creación de releases ni cambios en la web. Las acciones de ejecución mantendrán el flujo de revisión y confirmación de ProjectBench.

## 8. Persistencia y manifiesto portable

### Datos portables

Podrían viajar en `.project/projectbench.json` las referencias públicas, la madurez declarada y el contenido de la ficha pública. Deben definirse nombres, tipos, límites, validaciones y reglas de importación antes de implementar el contrato.

El formato actual admite extensiones y conserva campos adicionales, pero esa conservación no les da comportamiento funcional. No basta con añadir claves para que ProjectBench o Victor.dev las interpreten.

### Datos locales y derivados

Las rutas absolutas, credenciales, resultados de comprobaciones, referencias Git observadas y fechas de consulta pertenecen al entorno local o al registro de observaciones. No deben convertirse en afirmaciones portables permanentemente actualizadas.

Mantener SQLite como base autoritativa del taller y la carga/exportación del manifiesto mediante revisión, sin introducir sincronización bidireccional continua.

### Compatibilidad

Los proyectos existentes deben seguir abriéndose sin referencias públicas. Los nuevos campos serán opcionales; su ausencia se representará como «Sin configurar» o «Sin definir».

No reutilizar el campo `status` para la madurez pública ni cambiar el significado de `version`. La evolución del contrato deberá decidir si requiere una nueva versión de esquema según las reglas de compatibilidad que se establezcan.

## 9. Documentación y estructura de carpetas

La organización propuesta de ProjectBench es compatible con la documentación recomendada para Victor.dev. No hace falta reorganizar automáticamente proyectos existentes.

```text
MiProyecto/
├── README.md
├── LICENSE
├── CHANGELOG.md
├── .project/
│   └── projectbench.json
├── .docs/                       # Copias administradas por ProjectBench
├── docs/                        # Documentación mantenida con el proyecto
│   ├── overview.md
│   ├── architecture.md
│   ├── installation.md
│   └── assets/
├── programa/
├── firmware-controlador/        # Si corresponde
└── pcb-principal/               # Si corresponde
```

Los nombres de documentos son recomendaciones. Los proyectos pueden conservar sus convenciones actuales.

`docs/` puede aportar contenido a la presentación pública. `.docs/` contiene copias registradas por ProjectBench y no debe publicarse en bloque de forma automática. Los adjuntos que se quieran utilizar públicamente deberán seleccionarse explícitamente.

## 10. Exportación de ficha para Victor.dev

Se propone una función «Preparar ficha pública» con el siguiente flujo:

1. Recopilar los campos públicos configurados y las referencias de publicación seleccionadas.
2. Mostrar una vista previa con campos incompletos y el origen de la información relevante.
3. Permitir revisar textos, enlaces e imágenes elegidas.
4. Exportar una ficha para utilizarla en la integración manual de Victor.dev.

El bloque YAML de la guía de Victor.dev puede servir como formato inicial de intercambio manual. Actualmente la web no lo importa. Una importación automática o generación de HTML requerirá un desarrollo posterior y un contrato compartido.

La exportación excluirá por defecto raíces locales, credenciales, inventario, movimientos, eventos, logs y documentos no seleccionados para publicación.

Las páginas públicas seguirán perteneciendo al repositorio `CctrGy/cctrgy.github.io`. El código y los paquetes del programa permanecerán en su repositorio y en sus publicaciones correspondientes.

## 11. Cambios propuestos en la interfaz

Ampliar la ventana del proyecto con una sección «Publicación» que reúna referencias externas, madurez pública, ficha para Victor.dev y publicaciones conocidas.

La sección Git seguirá mostrando el estado del repositorio local. La sección Resumen podrá mostrar una síntesis claramente etiquetada:

```text
Proyecto: Estación de medida
Estado de trabajo: Activo
Versión de trabajo: 0.4.0
Madurez pública: Beta
Última estable publicada: 0.3.2
Página pública: Configurada
```

Cuando un dato provenga de una consulta o de una declaración manual, la interfaz debe permitir reconocer su origen y su fecha. «Página configurada» indica que existe una referencia guardada; no acredita que el enlace funcione ni que su contenido esté actualizado.

## 12. Criterios de aceptación

- Cambiar la carpeta local, el nombre o la URL del repositorio conserva la identidad portable del proyecto.
- Los proyectos anteriores siguen funcionando sin completar la nueva ficha pública.
- Estado de trabajo y madurez pública pueden modificarse de forma independiente.
- Una versión de trabajo distinta de la publicada se muestra sin adoptar ninguna automáticamente.
- Subir commits no marca una release como publicada ni la web como actualizada.
- Las etiquetas de publicación conservan su texto original, incluidas las versiones preliminares.
- Las comparaciones Git identifican el alcance local y los casos sin datos suficientes.
- Una consulta remota fallida no borra información conocida ni acredita que no existan publicaciones.
- La exportación pública permite revisar el contenido y excluye datos internos no seleccionados.
- Configurar referencias o exportar la ficha no realiza push ni modifica Victor.dev.
- La importación y exportación de los nuevos metadatos conservan los controles de revisión existentes.

## 13. Orden recomendado de implementación

1. Definir el contrato de identidad, referencias externas, madurez y ficha pública.
2. Implementar persistencia, validación y compatibilidad con proyectos existentes.
3. Incorporar edición y visualización en la interfaz.
4. Añadir exportación revisable de la ficha pública para la integración manual.
5. Incorporar consultas a GitHub con fecha y origen de los datos.
6. Diseñar posteriormente, si se decide, la generación de contenido o integración automática con Victor.dev.

Quedan fuera de esta primera corrección la publicación automática, el soporte completo de múltiples repositorios y el contrato de composición de entregas por versiones de partes. Son ampliaciones que necesitan diseño propio.
