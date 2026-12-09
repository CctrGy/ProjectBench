# Cuentas, niveles de acceso y navegación

Requisitos anotados el 9 de diciembre de 2026 a petición del usuario. Estado: diseño solicitado, pendiente de implementación. Esta anotación no modifica cuentas, autenticación, permisos ni interfaz.

## Identificación y niveles

- Incorporar usuario, contraseña y `LEVEL_ACCESS` por cuenta.
- Cuanto menor sea el número de `LEVEL_ACCESS`, mayor será la capacidad de acceso.
- Primera fase: un único nivel con acceso completo y sin filtros por nivel. Se propone el valor `0` como nivel mínimo; la numeración concreta procede de la propuesta técnica anterior.
- La existencia de un solo nivel no limita el sistema a una sola cuenta.
- Las restricciones y umbrales por opción corresponden a una fase posterior; documentarlos ahora no activa filtros.

## Menú lateral

La barra lateral constituye el menú principal. Mantener sus accesos funcionales y prever estas entradas adicionales:

| Entrada | Finalidad | Visibilidad futura |
| --- | --- | --- |
| Cuentas | Gestionar las cuentas de los usuarios | Usuarios con permiso para gestionar cuentas |
| Settings | Modificar la configuración general de ProjectBench | Usuarios con permiso para configurar el programa |
| Permisos (nombre propuesto) | Gestionar el nivel requerido para acceder a cada opción o acción | Usuarios con permiso para gestionar niveles y requisitos de acceso |

La gestión de permisos debe permitir asociar opciones o acciones con el nivel requerido. La ubicación exacta de su pantalla, su nombre definitivo y el catálogo de acciones están pendientes. La visibilidad del menú y la autorización de las operaciones deberán usar la misma política cuando se implementen los filtros.

## Opciones de la cuenta actual

El icono situado arriba a la derecha, que actualmente abre la configuración general, pasará a abrir las opciones de la cuenta del usuario que está usando el programa.

Permitirá personalizar determinados datos de su propia cuenta. Queda pendiente concretar los campos editables y las preferencias personales. Este acceso no debe confundirse con la gestión de todas las cuentas ni con Settings. Cambiar datos propios no debe permitir asignarse otro nivel de acceso.

El nickname elegido por el propio usuario se incorpora como requisito el 9 de diciembre de 2026. Como propuesta técnica para concretar después: contraseña y preferencias personales de idioma o apariencia. Estos últimos campos no se dan por acordados ni implementados.

## Vincular un móvil a la cuenta mediante QR

Requisito añadido por el usuario el 9 de diciembre de 2026. El QR estará en las opciones de la cuenta del usuario conectado, dentro de una sección «Dispositivos» o «Vincular móvil» (nombres propuestos).

Su finalidad será añadir el navegador del móvil a esa misma cuenta y permitir usar ProjectBench sin introducir USERNAME/PASSWORD en el móvil. El QR actual, que solo contiene la URL del servidor, deberá evolucionar para completar esta vinculación autenticada. No debe incorporar el usuario y la contraseña en el código.

Flujo funcional previsto:

1. El usuario abre sus opciones de cuenta desde una sesión ya autenticada.
2. Solicita «Vincular móvil» y se muestra un QR correspondiente a su cuenta.
3. Escanea el QR con el móvil y abre ProjectBench en su navegador.
4. El servidor valida la vinculación y establece una sesión propia en ese navegador móvil, asociada al mismo usuario, sin pedirle escribir usuario/contraseña.
5. El móvil usa el nivel y los permisos vigentes de la cuenta; vincularlo no eleva privilegios.

Propuesta técnica pendiente de implementación: código aleatorio de un solo uso, de corta duración, vinculado a la cuenta y canjeable por una sesión independiente. El consumo debe ser atómico para impedir un segundo canje; un código caducado o invalidado no inicia sesión. La duración concreta y la eventual confirmación adicional desde el dispositivo de origen quedan pendientes de definir.

Propuesta de gestión: listar los navegadores/dispositivos vinculados y permitir revocar uno desde la cuenta. Cada sesión debe poder invalidarse independientemente; compartir cuenta no implica compartir el mismo token de sesión. El QR es temporal, no una credencial permanente reutilizable.

Alcance: se vincula una sesión del navegador del móvil, no se registra una identidad física infalible del teléfono. Borrar sus datos o cambiar de navegador puede requerir una nueva vinculación. La conectividad LAN, dirección del servidor y transporte son configuración general de Settings; el QR de cuenta no activa ni publica por sí mismo el servidor en Internet.

Pendiente concretar: persistencia y caducidad de sesiones móviles, revocación tras cambio de contraseña o desactivación de cuenta, transporte protegido y transición desde HTTP Basic. El flujo de vinculación deberá poder completarse antes de que la autenticación LAN antigua solicite credenciales, sin abrir el resto de la API al acceso anónimo. La validación del código deberá ocurrir antes de crear cualquier sesión autenticada.

Este requisito sustituye la ubicación y la finalidad previstas para el QR personal; la documentación LAN sigue describiendo el comportamiento actualmente implementado.

## Pie del menú lateral

Eliminar el acceso inferior «Configuración y gestión» como punto de entrada a configuración. El pie lateral quedará reservado a la identificación de la versión del programa, de solo lectura. El acceso a la configuración general estará en Settings, según permiso.

## Separación de ámbitos

- Cuenta actual: datos y preferencias personales del usuario conectado.
- Cuentas: administración de usuarios.
- Settings: configuración compartida del programa.
- Permisos: niveles requeridos por opción o acción.
- Versión del programa: información identificativa, sin edición de versión desde estas opciones.

## Propuesta técnica pendiente

### Identidad propia, empresa y GitHub

Ampliación solicitada el 9 de diciembre de 2026, pendiente de implementación: cada cuenta tendrá un identificador estable, un nickname elegido por su usuario, datos persistentes asociados y posibilidad de vincular su identidad de GitHub. Se deben prever distintos niveles de acceso y un requisito de acceso por acción ejecutable. El identificador de empleado es una posibilidad planteada por el usuario; su formato y obligatoriedad no están cerrados.

Propuesta de separación de datos:

| Dato | Finalidad | Regla propuesta |
| --- | --- | --- |
| `user_id` | Identidad interna de la cuenta | Generado por ProjectBench, único, estable e independiente del nickname y de GitHub |
| `nickname` | Nombre personal visible | Lo elige y puede cambiar el usuario; no modifica la identidad ni los permisos |
| `username` | Identificación para entrar | Único; mantener separado del nickname para evitar ambigüedad |
| `employee_id` | Referencia de trabajador | Opcional, administrada por la empresa; única dentro de su organización cuando exista |
| `organization_id` | Ámbito empresarial | Propuesto para una evolución con varias organizaciones; no implica implementar multitenencia ahora |
| Identidad externa | Vínculo con GitHub | Proveedor, identificador estable de la cuenta, login visible y fecha/método de verificación |
| `LEVEL_ACCESS` | Capacidad de actuación | Administrada por personas autorizadas; no editable como preferencia personal |

No exigir una cuenta de GitHub para disponer de cuenta de ProjectBench. Admitir como evolución varias identidades externas por usuario, por ejemplo una personal y otra de trabajo. Evitar que una misma identidad externa se vincule a usuarios distintos dentro del mismo ámbito. Propuesta: verificar el control de la cuenta antes de dar el vínculo por confirmado; escribir un nickname de GitHub por sí solo no prueba esa identidad. La integración y el método concreto de verificación quedan pendientes de diseño técnico.

El ID interno no debe reutilizarse al desactivar una cuenta. Los cambios de nickname o de empresa no deben reasignar el historial. No guardar credenciales ni tokens externos en campos de perfil o memoria; si la integración los necesita, tendrán almacenamiento y permisos propios.

### Memoria persistente por usuario

Se interpreta «memoria» como datos que ProjectBench conserva entre sesiones y dispositivos para esa cuenta. No se presupone una memoria de IA. La información estructurada de identidad y vínculos debe tener campos y relaciones propios; no guardarla únicamente como notas de texto.

Propuesta de ámbitos:

- Perfil: nickname, datos de identificación y vínculos externos.
- Preferencias: idioma, apariencia y otras opciones personales que se acuerden.
- Estado de trabajo: último proyecto o vistas guardadas, cuando se soliciten esas funciones.
- Notas o recuerdos personales: capacidad futura pendiente de concretar; no implica registrar automáticamente toda la actividad.

Modelo lógico propuesto: `users`, `external_identities` y `user_preferences`; añadir `organization_memberships` si se incorpora el ámbito empresarial y `user_memories` si se acuerdan recuerdos libres. Cada registro personal referencia `user_id`. Para recuerdos libres, prever clave/tipo, contenido, origen y fechas; definir qué se puede consultar, editar, borrar y conservar antes de implementarlos. La memoria personal no sustituye al registro de auditoría ni permite modificar el nivel de acceso. La consulta de datos de otros usuarios requiere una autorización explícita en la política.

### Permisos por acción

Mantener el convenio existente: menor número significa mayor acceso. Un requisito N admite una cuenta activa con `LEVEL_ACCESS <= N`, dentro del ámbito autorizado. Los niveles numéricos forman una jerarquía acumulativa; si después se necesitan funciones independientes como almacén y administración de cuentas, habrá que añadir permisos o roles específicos en vez de forzar esa separación con números.

Propuesta: catálogo central de acciones con identificadores estables y un umbral configurable por acción. Ejemplos iniciales, sin valores de nivel todavía asignados:

| Acción propuesta | Operación |
| --- | --- |
| `project.read` / `project.update` / `project.delete` | Consultar, modificar o eliminar proyectos |
| `inventory.move` | Registrar movimientos de material |
| `tool.execute` | Ejecutar una herramienta autorizada sobre un proyecto |
| `account.manage` | Administrar cuentas |
| `permission.manage` | Modificar requisitos de acceso |
| `settings.manage` | Cambiar configuración compartida |
| `profile.update_self` | Editar los campos personales permitidos de la cuenta actual |

Estos identificadores son ejemplos de diseño, no rutas ni contratos ya implementados. Inventariar todas las operaciones reales antes de activar filtros. La autorización se comprueba en el backend en cada ejecución, tanto por API como por otros puntos de entrada, además de reflejarse en la interfaz. Una acción no registrada o sin política debe denegarse cuando se active el sistema. Comprobar también el recurso y el propietario: poder editar el perfil propio no autoriza a editar otro perfil. Los permisos se reevalúan al ejecutar, aunque antes se haya previsualizado o confirmado la acción.

La primera fase ya acordada conserva un único nivel de acceso completo. El requisito de distintos niveles define la evolución; esta ampliación documental no activa restricciones. Al introducir la gestión de permisos, prever que no se pueda dejar el sistema sin ninguna cuenta activa capaz de administrarlo.

### Autoría y diagrama del proyecto

Objetivo solicitado: poder ver quién realizó cada modificación en el diagrama del proyecto. Propuesta: relacionar los nodos de cambios con las identidades de usuario cuando haya evidencia y distinguir dos fuentes:

- Acciones realizadas en ProjectBench: evento con `actor_user_id`, acción, recurso, fecha, resultado y referencia al cambio. Registrar la acción y su evento de forma coherente; conservar una referencia histórica legible aunque cambie el nickname. Las tareas automáticas se identifican como tales, con su iniciador cuando exista.
- Cambios del repositorio: conservar la autoría original y el identificador del commit; distinguir autor, committer y usuario que inició una operación desde ProjectBench. Vincular a una cuenta solo con evidencia suficiente y registrar el origen de esa asociación. La vinculación de GitHub por sí sola no identifica automáticamente todos los commits de esa persona.

Mostrar «autor sin vincular» si no hay correspondencia fiable. No convertir una coincidencia de nickname o correo en una identidad verificada. Un cambio local sin commit puede no tener autor atribuible: debe mostrarse esa incertidumbre. Desvincular GitHub no debe borrar el historial ni cambiar la autoría original del repositorio.

### Orden de implementación propuesto

1. Identidad interna, nickname y persistencia de perfil; definir alta inicial, recuperación y sesiones, incluida la transición desde Basic.
2. Registrar el actor de las acciones nuevas; conservar los datos antiguos como autor desconocido cuando no exista evidencia.
3. Catalogar acciones y centralizar autorización; mantener inicialmente el único nivel completo acordado.
4. Incorporar varios niveles y administración de sus umbrales, con pruebas de acceso directo a la API.
5. Vincular GitHub con verificación y representar la atribución y su evidencia en el diagrama.

Comprobaciones adicionales para esa implementación: cambiar el nickname conserva el historial; dos nicknames iguales no fusionan usuarios; el identificador empresarial no reemplaza al interno; una cuenta no cambia su nivel editando el perfil; revocar acceso impide ejecutar incluso con una confirmación anterior; un commit sin vínculo fiable sigue sin atribuirse; la memoria de una cuenta no aparece en otra.

Usar un ID estable por usuario, nombre de usuario único y contraseña almacenada mediante hash. Preparar una política de umbral máximo: una acción con nivel requerido N admitiría usuarios con `LEVEL_ACCESS <= N`. La comprobación futura debe realizarse en el backend además de adaptar la interfaz.

Falta decidir el alcance del inicio de sesión local/remoto, las sesiones, el alta inicial y recuperación de acceso, los campos personales, la gestión de cuentas activas y la transición desde las credenciales LAN actuales. El inicio de sesión obligatorio en este PC fue propuesto por el asistente; todavía no está confirmado por el usuario.

## Comprobaciones de aceptación para la implementación futura

1. La cuenta actual dispone de acceso a sus opciones desde la cabecera.
2. El pie lateral muestra la versión y no contiene el antiguo botón de configuración.
3. Cuentas, Settings y la gestión de permisos aparecen de acuerdo con la política de acceso cuando existan filtros.
4. Cada opción configurable puede vincularse a su nivel requerido, dentro del catálogo que se defina.
5. Un número menor representa más permisos; inicialmente todos los usuarios pertenecen al único nivel de acceso completo.
6. Las preferencias personales no cambian la configuración compartida ni permiten elevar el nivel propio.
7. El QR de vinculación se obtiene desde la cuenta y permite iniciar la sesión del móvil sin escribir usuario/contraseña.
8. Cada móvil vinculado usa la misma cuenta y sus permisos actuales; el diseño de un solo uso debe impedir reutilizar un QR ya canjeado.

Referencias: [gestión web actual](gestion-web.md), [vinculación LAN actual](vinculacion-lan.md) y [registro de decisiones](../decisiones/registro.md).
