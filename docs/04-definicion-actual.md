# Definición actual de ProjectBench

## Producto acordado

Un taller digital personal instalado en este PC para registrar y gestionar proyectos, sus partes de software/electrónica/PCB, los materiales y herramientas que utilizan y su documentación. Se accede mediante web local o ventana pywebview. Desde otros dispositivos se accede solo por la red local, con credenciales.

La gestión se inspira en los tres originales, pero no se presupone que cualquier función esté completa o sea reutilizable sin revisión.

## Requisitos registrados

| ID | Requisito | Estado | Detalle técnico |
| --- | --- | --- | --- |
| R01 | Una aplicación y dos módulos principales | Acordado | Proyectos e inventario con servicios compartidos |
| R02 | Uso personal, PC central y web | Acordado | Mismo estado desde navegador y escritorio |
| R03 | Acceso remoto solo en red local | Acordado | Credenciales remotas; no publicar en Internet |
| R04 | Python, pywebview, SQLite y API | Acordado | FastAPI implementado; contratos en docs/backend/guia.md |
| R05 | Carpeta raíz por proyecto | Acordado | Subcarpetas y partes relacionadas |
| R06 | Software, electrónica y PCB | Acordado | Tipos y relaciones editables según esquema |
| R07 | Partes: programa, móvil, firmware, PCB y otras | Acordado | Modelo de parte y dependencias por concretar |
| R08 | Versión general y por parte con tres enteros uint8 a.b.c | Acordado | Rango 0–255, edición exclusivamente manual |
| R09 | Plantillas según punto de partida | Acordado como dirección | Catálogo y entradas por definir |
| R10 | Ficha rica de componentes basada en Element y Specs | Acordado | Mapeo completo en datos/mapeo-elements.md |
| R11 | Cantidades enteras por variante, ubicación y estado | Acordado | Sin identidad individual por pieza |
| R12 | Detectar duplicados y diferencias técnicas | Acordado | Detección asistida; no fusionar por nombre |
| R13 | Distinguir necesidad de uso físico | Acordado | Necesidades no descuentan stock |
| R14 | Mover, usar, devolver, consumir y cambiar estado | Acordado | Registros trazables, sin perder cantidades |
| R15 | Desmontar prototipo y devolver piezas recuperadas | Acordado | Mantener necesidades y revisar bajas |
| R16 | Prescindir de precios | Acordado | Sin valoración ni campos comerciales de importe |
| R17 | Documentos para componentes, proyectos y otras fichas | Acordado | Adjuntos comunes con propietario explícito |
| R18 | Enlaces y copia de archivos; .docs por proyecto | Acordado | Colisiones y documentos faltantes controlados |
| R19 | Abrir, ejecutar, probar, compilar y Git | Acordado | Tareas por proyecto o parte |
| R20 | Herramientas y visualización de progreso de ProjectDock | Acordado como dirección | Inventariar y aclarar el resultado visual esperado |
| R21 | Arduino, Python, C/C++, Java, JS, HTML y CSS | Acordado | Recetas según herramientas externas |
| R22 | Confirmar acciones de impacto | Acordado | Política concreta propuesta en interfaces |
| R23 | Git para evolución y push de versiones estables | Acordado | Automatización periódica sin decidir |
| R24 | Filtros amplios y búsquedas en diversos formatos | Acordado como dirección | Cobertura y capacidades se especificarán |
| R25 | Español e idiomas JSON | Acordado | Claves estables y recuperación de faltantes |
| R26 | Tema y configuración editables en JSON | Acordado | Validación y versión de esquema |
| R27 | Instalación normal y datos en este PC | Acordado | Ruta concreta y arranque pendientes |
| R28 | Historial de eventos y archivos .log | Acordado | Fuente transaccional y proyección .log propuestas |
| R29 | Una base SQLite con tablas separadas | Acordado el 8 de diciembre | Cambios y vínculos dentro de una transacción |
| R30 | Intercambio CSV, JSON y API | Acordado | Formatos versionados y validación |
| R31 | Código destinado a GitHub | Acordado | Licencia, visibilidad y datos privados por separar |
| R32 | Primera versión útil para registro completo | Acordado como objetivo | Alcance verificable propuesto, todavía revisable |
| R33 | No descartar funciones útiles sin revisarlas | Acordado | Hoja de evolución; entrega por etapas |

## Proyecto real de ejemplo

El propio ProjectBench, con partes propuestas de servidor/API, interfaz web y ventana pywebview. Ver ejemplos/projectbench.md.

## Escenario ficticio para validar inventario

Un proyecto tiene una app móvil, firmware para una placa y una PCB. Su lista requiere dos módulos de una variante concreta. Hay cinco unidades de esa variante en almacén. Tras montar dos, quedan tres en almacén y dos en el prototipo; la propiedad total sigue siendo cinco. Si una se avería, cambia su estado y puede permanecer en el prototipo. Al desmontar, se devuelven las piezas recuperadas con su estado real; la lista del proyecto sigue indicando qué necesitaría para montarse de nuevo.

## Reserva explicada

Reservar es apartar material para un proyecto sin moverlo del almacén: “de estas cinco placas, guarda dos para este montaje”. Es una opción propuesta, no una decisión del usuario. La aplicación debe funcionar con **necesario**, **en uso** y **devuelto** aunque nunca se utilicen reservas.

## Decisiones aún abiertas

- Esquema y restricciones de la base única acordada.
- Significado e historial de versiones manuales y plantillas de partida.
- Catálogo de estados, consumo irreversible, sustituciones y múltiples montajes.
- Qué herramientas muestran progreso y en qué formato.
- Campos obligatorios, reglas de duplicados y formatos de búsqueda con contenido.
- Backups, política de archivos movidos, licencia y volúmenes esperados.

Backend de datos implementado y probado: SQLite, API, movimientos, documentos, intercambio y copias. La web sigue como prototipo de conexión hasta integrar los formularios finales. ProjectBench es el proyecto de ejemplo; ver backend/guia.md y ejemplos/projectbench.md.
