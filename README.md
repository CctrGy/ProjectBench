# ProjectBench · Aplicación

Repositorio del backend Python/FastAPI y de la interfaz web de ProjectBench, versión 0.1.1. Ambos forman una sola unidad de distribución.

```text
programa/
  src/projectbench/       Backend, migraciones y recursos web
  tests/                  Pruebas Python y JavaScript
  scripts/                Herramientas de desarrollo y migración
  integrations/           Integraciones específicas, como Clink
  prototypes/             Prototipos de la aplicación
  pyproject.toml          Paquete e instrucciones de herramientas
  requirements*.lock.txt  Dependencias verificadas
  .git/                   Historial del repositorio
  .venv/                  Entorno local de desarrollo, excluido de Git
```

## Desarrollar

Ejecutar desde esta carpeta:

```powershell
.\setup.ps1 -Dev -NoAutoStart
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/js/*.test.cjs
```

`setup.ps1` habilita normalmente el inicio automático, salvo que se indique `-NoAutoStart`. Las comprobaciones de esta reorganización utilizan esa separación y mantienen el servicio detenido.

Para arrancar manualmente: `project_start.cmd`. Para administrar el inicio automático: `project_startup.cmd -Action Status`, `Enable` o `Disable`. Los lanzadores globales de conveniencia están en `../.tools/` cuando este repositorio está dentro de la carpeta de proyecto.

La documentación global se conserva en [`../.docs/`](../.docs/), la ficha en `../.project/`, las composiciones en `../.version` y las fuentes de presentación pública en `../.web/`. Esos archivos pertenecen a la carpeta agrupadora, no se incorporan automáticamente a este repositorio. Una copia independiente del repositorio puede instalarse y probarse sin esos directorios; las pruebas utilizan sus propias fixtures.

La base de datos activa permanece en `%LOCALAPPDATA%\ProjectBench\data`, separada del código. No trasladar esa base al repositorio ni incluir credenciales o datos de uso diario en Git.
