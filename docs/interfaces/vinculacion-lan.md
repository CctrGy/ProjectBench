# Vinculación por LAN

Cambio de diseño solicitado el 9 de diciembre de 2026, pendiente de implementación: el QR pasará a las opciones de la cuenta y servirá para vincular el navegador móvil a ese usuario sin introducir usuario/contraseña. Véase [Cuentas y permisos](cuentas-y-permisos.md#vincular-un-móvil-a-la-cuenta-mediante-qr). El resto de este documento describe la vinculación por URL y autenticación LAN actualmente implementadas.

La pestaña Configuración de ProjectBench → Vinculación permite preparar un QR y copiar la URL para abrir la interfaz adaptable desde un móvil o portátil de la misma red. Se ofrecen tres destinos: `http://ProjectBench.lan:8765/`, un nombre mDNS `.local` y las direcciones IPv4 privadas detectadas en los adaptadores del PC. El puerto se toma del servidor en ejecución. El QR se genera localmente, sin un servicio externo y sin credenciales.

## Activación

Desde `http://127.0.0.1:8765/`, activa el acceso LAN, indica usuario y una contraseña de al menos 12 caracteres, repítela y revisa el cambio. La confirmación guarda la configuración. El backend instalado con inicio de Windows se reinicia automáticamente al cambiar la escucha local/LAN. Se rechaza ese cambio si hay herramientas ejecutándose. Cambiar únicamente las credenciales se aplica sin reiniciar. En un arranque manual con run.cmd se requiere reiniciar el proceso para cambiar la escucha.

El acceso local sigue sin credenciales; los accesos LAN requieren autenticación HTTP Basic. Solo el acceso de bucle local puede configurar la vinculación. Los accesos con las credenciales guardadas se limitan a clientes IPv4 privados. Las variables PROJECTBENCH_USERNAME/PASSWORD mantienen la compatibilidad con los arranques anteriores; si existen, las credenciales se administran fuera de esta pestaña.

La configuración se guarda en `network.json` dentro del directorio de datos, fuera del repositorio y de las exportaciones del inventario. La contraseña se guarda con PBKDF2-SHA256, sal aleatoria y 210.000 iteraciones. No se incluye en el QR, las respuestas de estado ni los eventos. Las copias actuales de SQLite/documentos no incluyen network.json; la activación del acceso es propia de cada instalación.

HTTP no cifra el tráfico: se utiliza en la red local de confianza. El arranque manual admite los parámetros TLS existentes. La interfaz muestra el transporte real. Si Windows bloquea la conexión entrante, permite el ejecutable del backend en el firewall para la red privada; mDNS también necesita UDP 5353. No se abren puertos del router, no se cambian reglas del firewall y no se modifica el DNS de la RPi automáticamente.

## ProjectBench.lan en core.lan

La RPi5 gestiona la LAN del usuario; la documentación existente de LANCTL identifica Pi-hole en ese equipo. El alias de la aplicación ya admite `ProjectBench.lan`, pero su resolución requiere un registro en el DNS que usan los clientes:

| Campo | Valor |
| --- | --- |
| Tipo | A |
| Nombre | ProjectBench.lan |
| Destino | IP del PC servidor en la red del taller |
| URL completa | http://ProjectBench.lan:8765/ |

Selecciona la interfaz del PC que comparte red con core.lan; no uses la dirección de la RPi como destino del registro A. Si el PC recibe su dirección por DHCP, reserva esa IP para su adaptador en el servidor DHCP que gestiona esa red. Los clientes deben consultar el DNS de la RPi. El nombre por sí solo no mantiene actualizado un registro A cuando cambia su IP. Las direcciones actuales de todas las interfaces aparecen en la pestaña para elegir el destino correcto. Un proxy inverso requeriría su propia configuración y no forma parte del registro DNS.

[Microsoft documenta las reservas DHCP](https://learn.microsoft.com/en-us/windows-server/networking/technologies/dhcp/quickstart-install-configure-dhcp-server). Esta actualización prepara la aplicación y documenta el registro; no afirma haber creado ese registro en core.lan.

## Alternativa mDNS y DHCP

Al activar LAN, el backend anuncia un nombre `projectbench-XXXXXXXX.local` y el servicio HTTP/HTTPS con python-zeroconf. La identidad se deriva del directorio de datos de la instalación. Comprueba los adaptadores cada 15 segundos y vuelve a publicar las direcciones si cambian; al cerrar el servicio retira el anuncio. Si falla mDNS, la API y las URLs por IP continúan disponibles. El nombre `.local` depende de que ambos dispositivos y la red permitan multicast y resolución mDNS; no sustituye al DNS que resuelve `.lan`.

[API oficial de python-zeroconf](https://python-zeroconf.readthedocs.io/en/stable/api.html).

La pestaña actualiza las direcciones periódicamente. Si desaparece una IP seleccionada, vuelve a ofrecer el nombre interno; un QR por IP previamente descargado debe regenerarse. Un QR por nombre permanece igual si el DNS o mDNS sigue resolviendo el nombre a la dirección correcta.

## API y comprobaciones

- GET /api/v1/network: disponibilidad, permisos locales, puerto, URLs, adaptadores y estado del anuncio.
- GET /api/v1/network/qr.svg: QR para `target=lan`, `stable` o `ipv4` con una IP actual. Rechaza direcciones arbitrarias o que ya hayan desaparecido.
- POST /api/v1/network/preview y PUT /api/v1/network: revisión, token de cinco minutos vinculado al cambio y control de revisión.

55 pruebas automatizadas superadas. Se verificaron también activación y desactivación reales del supervisor en un directorio aislado, anuncio mDNS y peticiones a la IP LAN del PC: rechazo anónimo y acceso autenticado. La prueba desde el mismo PC no demuestra por sí sola el paso del firewall desde otro dispositivo. Falta la comprobación física con móvil/portátil y la configuración del registro A en el DNS real.
