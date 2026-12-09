# Comunicación entre cliente web y servidor

## Alcance del prototipo solicitado

HTML adaptable más servidor Python de prueba en prototypes/cliente-web. Demuestra identificación del navegador, intercambio de capacidades, selección de vista y validación manual de versiones. El almacenamiento es solo memoria del proceso; no implementa todavía inventario o proyectos persistentes.

## Identidad y capacidades

| Dato | Origen | Uso |
| --- | --- | --- |
| client_id | ID aleatorio guardado en localStorage del navegador | Reconocer la instalación del navegador; cambia al borrar almacenamiento |
| tab_id | ID aleatorio por carga | Distinguir la pestaña/conexión actual |
| protocol | Entero de protocolo de prueba, 1 | Rechazar clientes incompatibles |
| viewport | Ancho/alto CSS y pixel_ratio | Adaptación según espacio disponible |
| input | touch, coarse y hover | Adecuar interacción sin adivinar modelo de móvil |
| orientation, language, reduced_motion | Capacidades/preferencias del navegador | Contexto de presentación y accesibilidad |
| requested_layout | auto, compact o wide | Preferencia explícita sobre la vista |

client_id es identificador de presentación, no contraseña, cuenta ni autorización. No recopilar huellas de hardware para resolver diseño adaptable.

## Intercambio implementado en la prueba

- `GET /`: HTML autocontenido, sin CDNs ni recursos de terceros.
- `GET /api/prototype/health`: estado y versión de protocolo.
- `POST /api/prototype/hello`: capacidades; respuesta con identidad de servicio, layout, dimensiones aceptadas, tipo de acceso, hora y versión de ejemplo.
- `POST /api/prototype/version`: valida a/b/c enteros 0–255 y guarda un valor de demostración en memoria.

HTTP JSON en el mismo origen. Actualización por resize/orientación con debounce de 350 ms; latido cada 15 s mientras la página está visible; timeout de 6 s y botón de reconexión. Cambios del navegador se aplican localmente aunque el servidor no responda. La página muestra desconexión real; al abrir como file:// solo funciona el diseño y avisa de que falta servicio.

## Diseño

CSS y lógica local proponen compacta por debajo de 760 px, intermedia por debajo de 1120 px y amplia desde ahí. La preferencia amplia conserva límites de CSS para no forzar columnas ilegibles en pantallas pequeñas. El servidor calcula la misma recomendación por ancho; no devuelve CSS o scripts arbitrarios.

En móvil: navegación inferior, paneles apilados y controles táctiles. En escritorio: navegación lateral y columnas. Reacciona a cambios de tamaño, no solo al primer acceso. El ancho se mide sobre espacio CSS disponible; una pantalla táctil grande puede seguir usando vista amplia.

## Acceso de prueba y acceso futuro

Por defecto, servidor en 127.0.0.1. Para red local se exige contraseña temporal en variable de entorno; usuario de prueba taller mediante autenticación Basic. Puede utilizar --cert/--key para TLS. Sin TLS, Basic viaja sin cifrado: usar solo credencial temporal de demostración, no contraseñas reales. La sesión y el transporte definitivos de ProjectBench siguen pendientes de diseño.

El prototipo valida origen de cambios y nombres de servidor; no habilita CORS ni sirve carpetas arbitrarias. No cambia firewall ni publica en Internet. No requiere abrir o exponer los proyectos reales para mostrar la interfaz.

## Verificación realizada

- HTTP real: página, handshake a 390/900/1440 px, límites de versión, tipos inválidos, origen ajeno y autenticación con/sin credenciales.
- JavaScript: comprobación de sintaxis con Node.
- Navegador: conexión visible, edición de versión y diseños de escritorio/móvil. En vista móvil observada, ancho de contenido 375 px igual al área disponible, sin desbordamiento horizontal.
- No se ha conectado un teléfono físico ni se ha probado acceso entre equipos reales. El acceso de revisión se mantuvo en loopback.
