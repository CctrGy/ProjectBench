# Cuestionario de definición

Actualizado el 8 de diciembre de 2026 con las respuestas del usuario y las aclaraciones sobre red local, cantidades agrupadas y versiones por parte. No hace falta repetir lo ya respondido. “Parcial” identifica solamente el detalle que queda abierto.

## Producto y proyectos

### Q01 · ¿Solo lo usarás tú en un ordenador o también en varios equipos/personas?

Estado: **Respondida**

Respuesta registrada: Uso personal en este PC, con web local y acceso desde otros dispositivos solo en la red local.

Detalle o asunto pendiente: Credenciales para acceso remoto. No se solicita acceso por Internet.

### Q02 · Describe un proyecto real que quieras gestionar y el recorrido que harías al abrir ProjectBench.

Estado: **Respondida**

Respuesta registrada: El propio ProjectBench será el proyecto de ejemplo.

Detalle o asunto pendiente: Partes servidor/API, web y ventana pywebview propuestas en ejemplos/projectbench.md.

### Q03 · ¿Habrá proyectos solo de software, solo de electrónica y mixtos?

Estado: **Respondida**

Respuesta registrada: Proyectos solo de software, electrónica con chips programables y PCB ligados a proyectos de microcontroladores.

Detalle o asunto pendiente: Se requiere relación entre partes de software, firmware y PCB.

### Q04 · ¿Un proyecto necesita carpeta? ¿Puede tener varias carpetas o clones?

Estado: **Respondida**

Respuesta registrada: Cada proyecto tiene una carpeta raíz y puede dividirse en programa, app móvil, uno o varios firmwares, PCB y otras partes.

Detalle o asunto pendiente: Una carpeta raíz no impide subcarpetas y relaciones entre partes. Política de clones pendiente.

### Q05 · ¿Qué tres acciones son imprescindibles para considerar útil la primera versión?

Estado: **Pendiente**

Respuesta registrada: El usuario todavía no sabe escoger tres acciones imprescindibles.

Detalle o asunto pendiente: Se propone aceptar un recorrido completo de registro de materiales y proyectos; no reducirlo arbitrariamente a tres botones.

### Q06 · ¿Crear proyectos nuevos desde plantillas entra en v0.1 o basta con registrar los existentes?

Estado: **Parcial**

Respuesta registrada: Plantillas según punto de partida; versiones a.b.c con tres enteros uint8 (0–255), edición manual.

Detalle o asunto pendiente: Versión general y por parte confirmadas. Falta catálogo de plantillas y política de versiones publicadas.

### Q07 · ¿Qué acciones de software necesitas primero: abrir carpeta, ejecutar, probar, compilar o Git?

Estado: **Respondida**

Respuesta registrada: Abrir carpeta, ejecutar, probar, compilar y Git; también herramientas de progreso y otras de ProjectDock.

Detalle o asunto pendiente: Inventariar todas las herramientas antes de priorizar. El detalle de la previsualización queda pendiente.

### Q08 · ¿Qué datos reales de los originales necesitas conservar? ¿Existen además de los incluidos en los comprimidos?

Estado: **Parcial**

Respuesta registrada: Vincular chips y módulos definidos en el prototipo electrónico y conservar sus datos descriptivos.

Detalle o asunto pendiente: No se ha especificado si existen bases reales adicionales fuera de los archivos recibidos.

## Inventario y materiales

### Q09 · ¿Qué guardarás: componentes, placas, cables, herramientas, consumibles o montajes?

Estado: **Parcial**

Respuesta registrada: Chips, módulos y componentes electrónicos usados en los proyectos.

Detalle o asunto pendiente: El catálogo de categorías se basará en elements.py. Herramientas, consumibles y montajes propios por concretar.

### Q10 · ¿Qué campos mínimos quieres rellenar al crear un componente?

Estado: **Parcial**

Respuesta registrada: La descripción de los elementos debe partir de Element y Specs en el archivo original.

Detalle o asunto pendiente: No se ha fijado qué campos son obligatorios al dar de alta; no sustituir la ficha por una versión reducida.

### Q11 · ¿Las cantidades son unidades enteras o también metros, gramos y otras fracciones?

Estado: **Respondida**

Respuesta registrada: Cantidades principales expresadas como int, en unidades enteras.

Detalle o asunto pendiente: Esto no convierte voltajes o corrientes en enteros: las especificaciones conservan sus unidades y precisión.

### Q12 · ¿Un componente puede estar repartido entre varias cajas o ubicaciones?

Estado: **Respondida**

Respuesta registrada: Gestionar movimientos de material a cualquier ubicación.

Detalle o asunto pendiente: Confirmado después: cantidades agrupadas por variante, ubicación y estado. Las ubicaciones se modelarán explícitamente.

### Q13 · ¿Necesitas distinguir lotes, números de serie, estado nuevo/usado o proveedor?

Estado: **Parcial**

Respuesta registrada: Distinguir estado del producto, desgaste y averías.

Detalle o asunto pendiente: No se quiere identificación individual: solo cantidades por variante, ubicación y estado. Lotes y proveedor por compra pendientes.

### Q14 · ¿Qué identifica un duplicado y qué diferencias crean una variante distinta?

Estado: **Parcial**

Respuesta registrada: Identificar duplicados y variantes de módulos casi iguales con especificaciones diferentes.

Detalle o asunto pendiente: No fusionar por nombre. Pendiente: conjunto de atributos que define identidad y reglas de combinación.

### Q15 · ¿Qué significa reservar y cuándo debe liberarse una reserva?

Estado: **Por explicar**

Respuesta registrada: El usuario no conocía el significado de reservar.

Detalle o asunto pendiente: Reserva = apartar stock que sigue en almacén para un proyecto. No se da por aprobada; no es necesaria para registrar necesidades o uso.

### Q16 · ¿Qué significa consumir: soldar, montar, entregar o retirar del almacén?

Estado: **Parcial**

Respuesta registrada: Algunos módulos pueden soldarse y usarse en montajes, consumiendo componentes.

Detalle o asunto pendiente: Distinguir montado recuperable de consumido de forma irreversible; soldar no implica borrar la propiedad del material.

### Q17 · ¿Quieres devolver componentes de un proyecto al inventario? ¿Y registrar pérdidas o averías?

Estado: **Respondida**

Respuesta registrada: Permitir devolver elementos retirados de un proyecto; mantener su lista de materiales necesarios aunque no estén en uso.

Detalle o asunto pendiente: Modelar movimientos de vuelta y estado del material devuelto; una avería no equivale por sí sola a una baja.

### Q18 · ¿Permitirás stock negativo o reservas por encima del disponible?

Estado: **Pendiente**

Respuesta registrada: Se pide flexibilidad para movimientos y gestión de material.

Detalle o asunto pendiente: No se ha autorizado stock negativo. Propuesta: impedir salidas superiores al saldo y permitir ajustes explícitos con motivo.

### Q19 · ¿Qué ocurre con las reservas al archivar o cancelar un proyecto?

Estado: **Parcial**

Respuesta registrada: Al paralizar y desmontar un prototipo, las piezas recuperadas vuelven al almacén.

Detalle o asunto pendiente: No inferir que cambiar el estado del proyecto devuelve material automáticamente. Reservas aún no decididas.

### Q20 · ¿Necesitas cantidades previstas, reservadas, utilizadas y pendientes por separado?

Estado: **Parcial**

Respuesta registrada: Separar lo que un proyecto necesita de lo que está realmente en uso.

Detalle o asunto pendiente: Cantidades requeridas y en uso acordadas. Reservas opcionales y definición de faltante por concretar.

### Q21 · ¿Habrá sustitutos equivalentes o varias unidades del mismo montaje?

Estado: **Parcial**

Respuesta registrada: Hay módulos similares con especificaciones distintas.

Detalle o asunto pendiente: Distinguir variante no significa que se autoricen sustitutos; equivalencias y múltiples montajes por confirmar.

### Q22 · ¿Precios, monedas, stock mínimo y lista de compra son necesarios en v0.1?

Estado: **Parcial**

Respuesta registrada: No se quiere gestión de precios.

Detalle o asunto pendiente: Excluir precios y valoración del producto. Stock mínimo, alertas y lista de compra siguen por decidir.

## Proyectos y ejecución

### Q23 · ¿Qué estados tendrá un proyecto y cuándo puede archivarse o borrarse?

Estado: **Parcial**

Respuesta registrada: Se contempla paralizar y desmontar proyectos.

Detalle o asunto pendiente: Pendiente catálogo de estados y reglas de archivo/borrado. Paralizado y desmontado no son sinónimos.

### Q24 · ¿Qué documentos y adjuntos se asociarán al proyecto y al componente?

Estado: **Respondida**

Respuesta registrada: Datasheets y documentación en elementos; carpeta .docs en proyectos. Adjuntar documentación donde tenga sentido.

Detalle o asunto pendiente: Incluir partes, variantes y movimientos cuando proceda; definir propiedad y destino de archivos.

### Q25 · ¿Los archivos se copian al almacén de ProjectBench o solo se enlazan?

Estado: **Respondida**

Respuesta registrada: Permitir enlaces y un botón para copiar documentos al proyecto.

Detalle o asunto pendiente: Copiar a .docs con tratamiento explícito de nombres duplicados. No confundir copia con enlace vivo.

### Q26 · ¿Cómo gestionarás una carpeta movida, un disco desconectado o dos clones?

Estado: **Pendiente**

Respuesta registrada: No se ha definido qué ocurre al mover carpetas o desconectar discos.

Detalle o asunto pendiente: Usar IDs independientes de rutas es propuesta técnica, no una política completa de recuperación.

### Q27 · ¿Qué lenguajes y herramientas externas usas realmente?

Estado: **Respondida**

Respuesta registrada: Arduino, Python, C/C++, Java, JavaScript, HTML y CSS, entre otros.

Detalle o asunto pendiente: Herramientas, compiladores, rutas y versiones se inventariarán por proyecto y parte.

### Q28 · ¿Las recetas y perfiles seguirán siendo editables en .project/?

Estado: **Parcial**

Respuesta registrada: Se quiere prácticamente toda la configuración editable.

Detalle o asunto pendiente: JSON para idiomas y diseño confirmado; ubicación y esquema de recetas/perfiles por confirmar.

### Q29 · ¿Se permiten acciones en paralelo? ¿Necesitas logs y cancelación?

Estado: **Parcial**

Respuesta registrada: Se busca interacción amplia y herramientas para visualizar progreso.

Detalle o asunto pendiente: Logs sí; política de paralelismo, cancelación y proceso de previsualización por definir.

### Q30 · ¿Se deben revisar y autorizar comandos antes de ejecutarlos por primera vez o tras cambios?

Estado: **Respondida**

Respuesta registrada: Las acciones con mayor impacto deben requerir confirmación.

Detalle o asunto pendiente: Clasificar acciones por efectos; describir lo que cambia antes de confirmar. Detalle de categorías propuesto.

### Q31 · ¿Quieres instalar dependencias desde la aplicación o solo lanzar comandos configurados?

Estado: **Parcial**

Respuesta registrada: Se desea poder interactuar de forma amplia con herramientas y proyectos.

Detalle o asunto pendiente: No implica autorización para instalar automáticamente dependencias; concretar por receta y efecto.

### Q32 · ¿Qué funciones de Git necesitas dentro y cuáles prefieres dejar en herramientas externas?

Estado: **Respondida**

Respuesta registrada: Git para registrar evolución periódica y hacer push con versiones relativamente estables.

Detalle o asunto pendiente: No se han pedido commits o push automáticos. Periodicidad, tags y relación con versiones por concretar.

## Interfaz y operación

### Q33 · ¿Qué pantalla debe abrirse primero y qué información debe mostrar?

Estado: **Pendiente**

Respuesta registrada: No se ha elegido pantalla inicial.

Detalle o asunto pendiente: Propuesta: proyectos o panel de taller configurable.

### Q34 · ¿Qué búsquedas, filtros y operaciones masivas son imprescindibles?

Estado: **Parcial**

Respuesta registrada: Filtros por casi cualquier dato y búsquedas en distintos formatos.

Detalle o asunto pendiente: Separar filtros sobre fichas de búsqueda en contenido de archivos. Lectores, OCR y formatos compatibles por definir.

### Q35 · ¿Solo español? ¿Tema claro/oscuro, tamaño de texto o atajos necesarios?

Estado: **Respondida**

Respuesta registrada: Español principal; textos por idioma en JSON; diseño modificable mediante JSON.

Detalle o asunto pendiente: Definir esquema validado, herencia de valores predeterminados y recuperación de configuraciones inválidas.

### Q36 · ¿Prefieres instalación normal, portable o ambas? ¿Qué versiones de Windows usas?

Estado: **Parcial**

Respuesta registrada: Instalación normal en este ordenador, con acceso web local y desde la red local.

Detalle o asunto pendiente: Pendiente versión concreta de Windows y arranque manual o al iniciar sesión.

### Q37 · ¿Dónde se guardarán los datos? ¿La unidad U: es local, externa o de red?

Estado: **Parcial**

Respuesta registrada: Guardar todos los datos en este PC.

Detalle o asunto pendiente: Directorio de datos y naturaleza de U: pendientes. Código del proyecto y datos personales deben separarse.

### Q38 · ¿Necesitas trabajar sin conexión y con archivos temporalmente inaccesibles?

Estado: **Parcial**

Respuesta registrada: Alojamiento y uso local.

Detalle o asunto pendiente: Operación sin Internet propuesta para funciones locales; descargas, Git y enlaces externos dependen de sus servicios.

### Q39 · ¿Cada cuánto y dónde quieres copias? ¿Cuánto historial deben conservar?

Estado: **Parcial**

Respuesta registrada: Historial mediante eventos y archivos .log.

Detalle o asunto pendiente: No es una respuesta sobre copias: frecuencia, destino y retención siguen pendientes. Log no sustituye backup.

### Q40 · ¿Qué importaciones y exportaciones necesitas: JSON, CSV u otros formatos?

Estado: **Respondida**

Respuesta registrada: API e intercambio mediante CSV y otros formatos según se necesiten.

Detalle o asunto pendiente: Definir esquemas y versiones de cada formato. Importaciones deben mostrar validación y conflictos.

## Decisiones técnicas y entrega

### Q41 · ¿Confirmamos Python y pywebview o tienes alguna restricción tecnológica?

Estado: **Respondida**

Respuesta registrada: Python y pywebview confirmados.

Detalle o asunto pendiente: La interfaz debe funcionar también en navegador; no depender solo del puente propio de pywebview.

### Q42 · ¿Confirmamos SQLite local? Si habrá varios usuarios, ¿qué acceso necesitan?

Estado: **Respondida**

Respuesta registrada: Una única base SQLite con tablas separadas, confirmado el 8 de diciembre.

Detalle o asunto pendiente: Sustituye la idea inicial de dos bases. Pendiente el esquema concreto.

### Q43 · ¿Qué tamaño aproximado esperas: proyectos, componentes, movimientos y adjuntos?

Estado: **Parcial**

Respuesta registrada: Se prevé que el proyecto crezca mucho.

Detalle o asunto pendiente: No se han dado volúmenes cuantificados de fichas, movimientos o adjuntos.

### Q44 · ¿Habrá contraseñas, tokens o datos privados que requieran tratamiento específico?

Estado: **Respondida**

Respuesta registrada: Credenciales para acceso remoto desde la red local.

Detalle o asunto pendiente: Mantener secretos fuera de idiomas, temas, logs, exportaciones y repositorio público.

### Q45 · ¿Será uso privado o se publicará? ¿Qué licencia y dependencias se pueden distribuir?

Estado: **Parcial**

Respuesta registrada: Código en GitHub; uso principal privado para gestionar el taller.

Detalle o asunto pendiente: Visibilidad del repositorio y licencia por decidir; no publicar inventario, archivos privados ni credenciales.

### Q46 · ¿Qué errores o datos antiguos incompatibles se pueden corregir y cuáles deben preservarse exactamente?

Estado: **Pendiente**

Respuesta registrada: No se han indicado datos antiguos que deban preservarse exactamente.

Detalle o asunto pendiente: Analizar compatibilidad e importación; no asumir que es seguro modificar originales.

### Q47 · ¿Qué escenario concreto usarás para aceptar la primera versión?

Estado: **Parcial**

Respuesta registrada: La primera versión será válida cuando sea completamente útil para registrar materiales y proyectos.

Detalle o asunto pendiente: Traducirlo en un recorrido verificable, incluyendo partes, documentos, movimientos y persistencia.

### Q48 · ¿Qué funciones quedan expresamente fuera hasta una segunda versión?

Estado: **Respondida**

Respuesta registrada: No se quiere descartar nada útil por ahora.

Detalle o asunto pendiente: Conservar ideas en una hoja de evolución. Ordenar entregas no equivale a descartar funciones; precios excluidos explícitamente.

## Aclaraciones posteriores confirmadas

- Acceso desde otros dispositivos: únicamente red local, no Internet.
- Identificación física: cantidades por variante, ubicación y estado; sin ficha individual por cada pieza.
- Versiones: una versión general del proyecto y versiones propias por parte.

## Próximas decisiones de diseño

1. Esquema de SQLite único y restricciones de vínculos y movimientos.
2. Significado de a.b.c manual uint8 y momento de registrar versión/tag.
3. Qué acciones concretas cubre la previsualización de progreso.
4. Campos mínimos obligatorios, definición de duplicados y estados editables.
5. Diferencia entre montado, recuperable y consumido; ajustes y desmontaje.
6. Copias de seguridad y aceptación concreta de la primera versión.

Estos asuntos no impiden continuar el inventario técnico de las fuentes.
