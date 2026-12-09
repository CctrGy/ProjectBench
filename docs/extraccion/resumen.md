# Resultado de la extracción técnica

Actualizado el 8 de diciembre de 2026. Se han documentado los contratos observados de los tres originales antes de trasladar lógica a la aplicación principal.

## Entregables

- 01-projectdock.md: catálogo, manifiestos, recetas, opciones, perfiles, herramientas, planes, confianza, procesos, logs, lanzadores, Lua e informe de adopción.
- 02-projectmanager.md: ficha de proyecto, plantilla, preferencias, traducciones, dependencias, puente JS, tareas y Git.
- 03-electrostock.md: ficha completa, especificaciones, base JSON, Stock, Calendar, Error e Image.
- formatos-extraidos.json: 30 formatos/estructuras con campos, productores, lectores y límites.
- ../utilidades/fichas-extraidas.json: 29 grupos de utilidades con entradas, salidas, efectos, errores, dependencias y adaptación propuesta.
- indice-produccion.json: 35 archivos Python propios, firmas, campos, imports, claves literales y hashes.
- conectores-originales.json: los 15 conectores declarativos de ProjectDock, como datos sin ejecutar.
- ../utilidades/matriz-reutilizacion.md: equivalencias y tratamiento propuesto.

## Decisiones cerradas durante esta revisión

- ProjectBench como proyecto de ejemplo.
- Versiones generales y por parte: a.b.c, cada campo uint8 (0–255), edición manual sin acarreo.
- Una sola base SQLite con tablas separadas.
- Prototipo HTML para comunicación y adaptación de navegador/dispositivo, con servidor de prueba aislado.

## Hallazgos principales

1. Ningún original implementa el modelo completo de partes, versiones uint8 y material por variante/ubicación/estado.
2. El motor de ProjectDock es la base más completa para recetas, planes, procesos y logs; sus interfaces son adaptadores de referencia.
3. ProjectManajer tiene generación y traducciones útiles; su puente depende de una ventana y no es una API web.
4. ElectroStock aporta 62 campos descriptivos; su serialización e imports están incompletos y sus cantidades no ofrecen las invariantes acordadas.
5. La descripción inicial de selección Python en ProjectDock contradice el motor actual; la sección final de documentación sí coincide.
6. La modificación de requirements.txt de ProjectManajer precede al resultado de pip. La nueva gestión necesita estado consistente entre ejecución y declaración.

## Cobertura y límites

La lectura semántica cubre los módulos de producción y formatos relacionados; el índice automático también localiza helpers internos. Empaquetado, entradas y presentación se revisan como flujos auxiliares. No es una auditoría exhaustiva de instaladores, de seguridad o de terceros.

Las 45 funciones de prueba de ProjectDock se han inventariado; no se ejecutan pruebas o comandos de los originales. No se garantiza reutilización sin modificaciones por el hecho de documentar un contrato.

Los comprimidos originales permanecen sin cambios. Los hashes de copias de producción se contrastan con archivos.json cuando figuran allí. El original program.rar no está disponible en su ruta; se usa su copia extraída previamente.

## Pendiente antes de implementar cada área

| Decisión | Propuesta para resolverla | Bloquea |
| --- | --- | --- |
| Campos obligatorios y duplicados | Partir de Element/Specs; exigir mínimos de identidad y revisar coincidencias | Formularios/importación |
| Estados, consumo y ajustes | Revisar ejemplo de movimiento y categorías operativas | Esquema de inventario |
| Recetas y manifiesto por parte | Preservar recetas y separar versión de formato de versión a.b.c | Migración/automatización |
| Herramientas de progreso | Elegir qué muestran Gource, diagrama, ejecución o vista de producto | Adaptadores visuales |
| Git por raíz o parte | Usar ProjectBench para decidir repositorio y versiones | Integración Git |
| Directorio de datos y copias | Confirmar naturaleza de U: y destino separado de backup | Instalación/restauración |
| HTTP y autenticación definitivos | Evaluar framework, sesiones y HTTPS tras el prototipo | Uso real por red local |
| Licencia y repositorio | Elegir condiciones antes de distribuir código reutilizado | Publicación |

Estas decisiones no impiden continuar la documentación del esquema y contratos. La única implementación nueva es el prototipo web explícitamente solicitado.
