# Registro de decisiones

## Identidad, memoria y autoría — 9 de diciembre de 2026

Solicitado como diseño, pendiente de implementación: identificador por cuenta, nickname elegido por el propio usuario, datos persistentes vinculados a cada usuario, vínculo con GitHub para ayudar a identificar modificaciones en el diagrama y requisito de acceso para cada acción ejecutable. El identificador empresarial se plantea como posibilidad; no se da por obligatorio. Se mantiene la fase inicial de un único nivel completo; los distintos niveles corresponden a su evolución.

Propuesta: separar ID interno, nickname, referencia de empleado e identidades externas; centralizar la política de autorización y distinguir auditoría de ProjectBench de autoría Git. El detalle, los límites de atribución y el orden propuesto se recogen en [Cuentas y permisos](../interfaces/cuentas-y-permisos.md#identidad-propia-empresa-y-github). Esta anotación no implementa autenticación ni cambia los accesos actuales.

Actualizado el 8 de diciembre de 2026. Acordado significa expresado por el usuario; propuesto no autoriza a dar el detalle por cerrado.

| ID | Tema | Estado | Decisión o propuesta | Consecuencia |
| --- | --- | --- | --- | --- |
| D001 | Nombre | Acordado | ProjectBench | U:/ProjectBench |
| D002 | Producto | Acordado | Una aplicación, proyectos e inventario | Interfaz compartida |
| D003 | Preparación | Acordado | Documentar estructuras y utilidades antes de trasladar código | Extracción con fuentes |
| D004 | Lenguaje | Acordado | Python | Versión mínima por seleccionar |
| D005 | Interfaz | Acordado | Web y pywebview | Funciones necesarias también disponibles por navegador |
| D006 | Persistencia | Acordado en tecnología | SQLite | Esquemas y migraciones pendientes |
| D007 | Comunicación | Actualizado por requisito web | API HTTP y servicios internos | Sustituye la propuesta anterior de no HTTP inicial |
| D008 | Uso y alcance de red | Acordado | Una persona, PC central, acceso solo por red local | Credenciales remotas; sin Internet público |
| D009 | Proyecto y partes | Acordado | Carpeta raíz, partes software/firmware/PCB/otras | Identidad, rutas y relaciones explícitas |
| D010 | Versiones | Acordado en formato y ámbito | Tres enteros uint8 (0–255), manuales, general y por parte | Significado y tags pendientes |
| D011 | Existencias | Acordado | Cantidades enteras por variante/ubicación/estado | Sin identificación individual por pieza |
| D012 | Necesidades y uso | Acordado | Independientes; devolver piezas de proyectos | Movimientos y lista persistente |
| D013 | Reservas | Pendiente | Explicación aportada; opción sin aprobar | No condicionar el flujo básico a reservar |
| D014 | Precios | Excluido por petición | No gestionar precios | Documentar origen, excluir de modelo funcional |
| D015 | Documentos | Acordado | Enlace y copia, .docs en proyectos | Propiedad y destino explícitos |
| D016 | Idioma y diseño | Acordado | Español principal y JSON editables | Esquemas, claves y valores predeterminados |
| D017 | Herramientas | Acordado como dirección | Acciones y herramientas de los originales | Inventario antes de seleccionar adaptación |
| D018 | Acciones de impacto | Acordado | Confirmación según efectos | Clasificación concreta propuesta |
| D019 | Git | Acordado | Evolución periódica y push de versiones estables | Sin commits/push automáticos acordados |
| D020 | Historial | Acordado en salida | Eventos y .log | Propuesta: evento transaccional y exportación a log |
| D021 | Número de bases | Acordado el 8 de diciembre | Una sola base SQLite con tablas separadas | Sustituye preferencia inicial; transacción para movimientos y vínculos |
| D022 | Intercambio | Acordado | API, CSV y otros formatos adecuados | Esquemas y validaciones |
| D023 | Distribución | Acordado como intención | Instalación normal y código en GitHub | Licencia/visibilidad y datos privados por decidir |
| D024 | Primera entrega | Propuesto | Recorrido de registro completo en alcance-v01 | Revisar con un proyecto real |
| D025 | Evolución | Acordado | Mantener funciones útiles en estudio | Priorizar sin descartarlas automáticamente |
| D026 | Ejemplo | Acordado | El propio ProjectBench | Partes servidor/web/escritorio propuestas |
| D027 | Desbordamiento de versión | Acordado | Solo edición manual, cada campo 0–255 | Rechazo de fuera de rango; sin acarreo automático |
| D028 | Prototipo web | Implementado | HTML con comunicación y adaptación de clientes | Servido también desde backend; versión de prueba independiente |
| D029 | Backend de datos | Solicitado e implementado | Proyectos y módulos guardados, vínculos y movimientos | Código en src/projectbench |
| D030 | Framework HTTP | Elección técnica inicial | FastAPI y Pydantic con validación estricta | Contrato OpenAPI y pruebas HTTP |
| D031 | Ubicación de datos | Valor inicial configurable | LOCALAPPDATA/ProjectBench/data | Separado de código y Git; --data-dir permite cambiarlo |

## Detalles pendientes antes de implementar sus áreas

1. Esquema, restricciones y recuperación de operaciones en la base única.
2. Historial de a.b.c manual uint8, versiones publicadas y Git por raíz/parte.
3. Campos mínimos, reglas de duplicados, estados y consumo.
4. Reserva opcional, stock negativo, sustitutos y montajes repetidos.
5. Qué representa la previsualización de progreso y qué herramientas la producen.
6. Ruta de datos, arranque, copias, formato de importación y licencia.

La revisión del código y de sus estructuras puede continuar sin cerrar todas estas decisiones.

## Ficha para nuevas decisiones

ID, fecha, requisito de origen, pregunta, alternativas, decisión, motivo, consecuencias, ejemplos de aceptación y archivos afectados.


## Cuentas y navegación — 9 de diciembre de 2026

Requisito solicitado, pendiente de implementación: cuentas con usuario, contraseña y nivel numérico; menor número implica mayor acceso. Inicialmente habrá un solo nivel con capacidad completa, sin filtros. El valor 0 es la propuesta técnica inicial.

El usuario solicita entradas del menú «Cuentas» y «Settings» según permisos, más una opción autorizada para gestionar los niveles requeridos por opción. El icono superior derecho abrirá los datos personales del usuario conectado; el pie lateral sustituirá «Configuración y gestión» por la identificación de versión. Detalle y puntos abiertos en [Cuentas y permisos](../interfaces/cuentas-y-permisos.md).


### QR personal para vincular el móvil — 9 de diciembre de 2026

Solicitado, pendiente de implementar: trasladar el QR a las opciones del usuario conectado y utilizarlo para añadir el navegador móvil a su cuenta sin escribir USERNAME/PASSWORD en el móvil. La sesión vinculada utilizará la identidad y los permisos vigentes del mismo usuario. Se propone un código temporal de un solo uso y sesiones independientes revocables; sus parámetros y flujo técnico siguen pendientes. Véase [diseño de cuentas y QR](../interfaces/cuentas-y-permisos.md#vincular-un-móvil-a-la-cuenta-mediante-qr).


## Correcciones de identidad, GitHub y Victor.dev — 9 de diciembre de 2026

El usuario solicita plantear las correcciones aportadas: un proyecto con identidad portable única, referencias locales/remotas/públicas separadas, estado de trabajo y madurez independientes, releases con etiqueta completa, observaciones fechadas y exportación manual revisable de ficha pública. Estado: requisitos planteados, implementación pendiente. El [documento fuente](../proyectos/correcciones-publicacion-requisitos.md) se conserva íntegro; el [plan técnico](../proyectos/publicacion-plan.md) distingue lo existente, contratos candidatos, fases y decisiones abiertas. No se introduce publicación automática ni se modifica Victor.dev.
