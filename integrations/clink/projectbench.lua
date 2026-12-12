-- ProjectBench CLI completion for Clink 1.3.12+ (cmd.exe).
-- Source of truth: src/projectbench/cli.py and launcher.py.
-- This file describes arguments only; it never runs ProjectBench.
if not clink or not clink.argmatcher then
    return
end

local function help(matcher)
    return matcher:addflags('-h', '--help'):adddescriptions({
        ['-h'] = 'Mostrar ayuda',
        ['--help'] = 'Mostrar ayuda',
    })
end

local dirs = clink.argmatcher():addarg(clink.dirmatches)
local files = clink.argmatcher():addarg(clink.filematches)
local ports = clink.argmatcher():addarg({ '8765', '8766', fromhistory = true }):nofiles()
local hosts = clink.argmatcher():addarg({ '127.0.0.1', 'localhost', '::1', '0.0.0.0' }):nofiles()

local init = help(clink.argmatcher())
    :addflags('--register-self' .. dirs)
    :adddescriptions({
        ['--register-self'] = { ' CARPETA', 'Registrar ProjectBench como proyecto, sin asignar version' },
    }):nofiles()

local serve = help(clink.argmatcher())
    :addflags('--host' .. hosts, '--port' .. ports, '--cert' .. files, '--key' .. files)
    :adddescriptions({
        ['--host'] = { ' HOST', 'Direccion de escucha; el acceso LAN necesita credenciales configuradas' },
        ['--port'] = { ' PUERTO', 'Puerto HTTP; 8765 por defecto' },
        ['--cert'] = { ' ARCHIVO', 'Certificado TLS; requiere --key' },
        ['--key'] = { ' ARCHIVO', 'Clave TLS; requiere --cert' },
    }):nofiles()

local backup = help(clink.argmatcher()):nofiles()
local check = help(clink.argmatcher()):nofiles()
local restore = help(clink.argmatcher())
    :addarg(clink.filematches)
    :addarg(clink.dirmatches)
    :nofiles()

help(clink.argmatcher('projectbench', 'projectbench.exe'))
    :addflags('--data-dir' .. dirs)
    :addarg({
        'init' .. init,
        'serve' .. serve,
        'backup' .. backup,
        'check' .. check,
        'restore' .. restore,
    })
    :adddescriptions({
        ['--data-dir'] = { ' CARPETA', 'Directorio de datos; se indica antes del subcomando' },
        ['init'] = 'Crear o migrar la base de datos',
        ['serve'] = 'Iniciar el backend y servir la interfaz web',
        ['backup'] = 'Crear una copia de SQLite y documentos copiados',
        ['check'] = 'Comprobar integridad y concordancia del stock',
        ['restore'] = { ' ARCHIVO DESTINO', 'Restaurar una copia en una carpeta nueva' },
    })
    :setflagsanywhere(false)
    :nofiles()

-- The development launcher has a different interface from the backend CLI.
help(clink.argmatcher('project_start', 'project_start.cmd'))
    :addflags('--data-dir' .. dirs, '--host' .. hosts, '--port' .. ports, '--no-browser')
    :adddescriptions({
        ['--data-dir'] = { ' CARPETA', 'Directorio de datos alternativo' },
        ['--host'] = { ' HOST', 'Direccion de escucha' },
        ['--port'] = { ' PUERTO', 'Puerto del servidor; 8765 por defecto' },
        ['--no-browser'] = 'Iniciar sin abrir el navegador',
    }):nofiles()
