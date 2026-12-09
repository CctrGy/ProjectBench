# Prototipo de cliente web

HTML autocontenido y servidor Python de prueba, sin dependencias externas. Datos en memoria; cerrar el servicio reinicia la versión de ejemplo. No es la aplicación completa.

## Probar en este PC

En PowerShell:

```powershell
python 'U:\ProjectBench\prototypes\cliente-web\server.py'
```

Abrir http://127.0.0.1:8765/ en el navegador. Ctrl+C detiene el servicio. Cambiar ancho de la ventana o elegir Vista compacta para explorar el diseño. Abrir solo index.html permite ver la interfaz, pero no comunicar con el servicio.

## Probar desde portátil o móvil en la misma red

```powershell
$env:PROJECTBENCH_DEMO_PASSWORD = Read-Host 'Clave temporal para esta prueba'
python 'U:\ProjectBench\prototypes\cliente-web\server.py' --host 0.0.0.0
```

En el otro dispositivo, abrir `http://IP_LOCAL_DEL_PC:8765/`. Usuario: `taller`; contraseña: la clave temporal elegida. No usar localhost desde el móvil: apuntaría al propio teléfono. Windows puede requerir permitir la conexión en la red privada; este prototipo no modifica el firewall.

Para TLS, añadir `--cert RUTA_CERTIFICADO --key RUTA_CLAVE`. Basic sobre HTTP no cifra credenciales: usar únicamente una clave temporal de demostración. La autenticación final del producto será un diseño aparte.

## Archivos

- index.html: interfaz, estilos, detección de capacidades y cliente HTTP.
- server.py: endpoints de prueba y validación.
- ../../docs/interfaces/cliente-web.md: contrato y límites de la prueba, desde la raíz del proyecto consultar docs/interfaces/cliente-web.md.

La identidad aleatoria del navegador se usa para la presentación. No sustituye a credenciales de acceso remoto. Ningún ejemplo modifica inventario o versiones oficiales de ProjectBench.
