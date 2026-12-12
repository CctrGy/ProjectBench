# Autocompletado de ProjectBench para Clink

`projectbench.lua` describe comandos, opciones y argumentos para completar con Tab en cmd.exe con Clink 1.3.12 o posterior. No ejecuta comandos ni forma parte del analizador de argumentos del programa.

## Activar

Desde una terminal cmd.exe con Clink:

```bat
clink installscripts "U:\ProjectBench\programa\integrations\clink"
```

Abrir otra sesión de cmd.exe. `clink info` muestra las rutas de scripts cargadas. Alternativamente, copiar `projectbench.lua` a una ruta de scripts indicada por `clink info`; utilizar un solo método para evitar cargarlo dos veces.

El archivo está preparado en el repositorio; su creación no registra automáticamente esa ruta en Clink.

## Comandos cubiertos

| Entrada | Argumentos |
| --- | --- |
| `projectbench` / `ProjectBench.exe` | `--help`, `--data-dir CARPETA`, `init`, `serve`, `backup`, `check`, `restore` |
| `init` | `--help`, `--register-self CARPETA` |
| `serve` | `--help`, `--host HOST`, `--port PUERTO`, `--cert ARCHIVO`, `--key ARCHIVO` |
| `backup`, `check` | `--help` |
| `restore` | `--help`, archivo de copia, carpeta de destino nueva |
| `project_start.cmd` | `--help`, `--data-dir`, `--host`, `--port`, `--no-browser` |

Se completan rutas de archivos y directorios. Los puertos sugeridos son ejemplos: se pueden escribir otros valores. La carpeta de restauración debe ser nueva, por lo que puede escribirse aunque no aparezca entre los directorios existentes. `--data-dir` es global y debe preceder al subcomando.

```bat
projectbench --data-dir "D:\Taller\datos" check
projectbench serve --port 8766
projectbench restore "D:\Copias\copia.zip" "D:\Taller\restauracion-nueva"
project_start.cmd --no-browser --port 8766
```

El comando de desarrollo se instala con el paquete Python, por ejemplo `setup.ps1`, y debe estar en PATH o invocarse desde su entorno virtual. El futuro `ProjectBench.exe` tendrá estos argumentos si se empaqueta con la entrada `projectbench.cli:main`; no existe todavía una configuración de compilación verificada que lo garantice. El lanzador web `projectbench.launcher:main` tiene otra interfaz y se describe por separado para `project_start.cmd`.

No se registra el autocompletado general de `python` para evitar interferir con otros módulos. Para la CLI actual puede usarse `.venv\Scripts\projectbench.exe` después de instalar el paquete.

## Mantenimiento

Actualizar el script cuando cambien `src/projectbench/cli.py` o `src/projectbench/launcher.py`. Clink no descubre automáticamente nuevos argumentos del ejecutable por tener este archivo.

Validación con el runtime Lua de Clink:

```bat
clink lua -e "assert(loadfile('integrations/clink/projectbench.lua'))"
```

Esta orden comprueba la sintaxis; para comprobar el autocompletado interactivo hay que cargar el script en una sesión Clink.

Referencia oficial: [Clink: autocompletado de argumentos](https://chrisant996.github.io/clink/clink.html#argument-completion).
