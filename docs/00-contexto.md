# Contexto y fuentes

## Acuerdos

- ProjectBench en `U:\ProjectBench`, una aplicación con módulos de proyectos e inventario.
- Uso por una persona; datos y ejecución centralizados en este PC. Web en el propio PC y acceso desde otros dispositivos únicamente por la red local, con credenciales para acceso remoto.
- Python, pywebview y SQLite. API para interfaz e integración externa; CSV y otros formatos según su finalidad.
- Cada proyecto tiene una carpeta raíz y puede incluir programa, app móvil, firmware, PCB y otras partes. Versión a.b.c general y propia de cada parte, formada por tres enteros uint8 (0–255) editados manualmente.
- Cantidades enteras agrupadas por variante, ubicación y estado. No identificar cada unidad por separado.
- Conservar la riqueza descriptiva de Element y Specs del prototipo electrónico, adaptando relaciones y movimientos; excluir gestión de precios.
- Documentación enlazada y copiada, con `.docs` dentro de proyectos; idiomas y diseño configurables en JSON.
- Analizar estructuras de datos y utilidades antes de trasladar código.

## Propuestas que siguen abiertas

Framework HTTP de producción; diseño exacto de API; significado de a.b.c e historial de versiones; catálogo de estados; definición de consumo irreversible; estructura de plantillas; sistema de copias; política de recetas; alcance exacto de v0.1.

El 8 de diciembre el usuario acuerda una sola base SQLite con tablas separadas. ProjectBench es el proyecto real de ejemplo. Se solicita además un prototipo HTML de identificación y adaptación de clientes a móvil y portátil.

## Fuentes

| Fuente | Archivo recibido | Contenido observado |
| --- | --- | --- |
| ProjectDock | U:/AA_Created/ProjectDock.rar | Catálogo, identidades, recetas, perfiles, conectores, procesos, CLI/TUI/GUI |
| ProjectManajer | U:/AA_Created/ProjectManajer.zip | Plantillas, creación Python, dependencias, Git, preparación y empaquetado |
| ElectroStock, nombre funcional del prototipo recibido como program | C:/Users/Victor/Desktop/program.rar | Element, Specs, Stock, Calendar, JSON e interfaz de demostración |

La referencia del usuario a ElectroStock/src/elements.py corresponde al contenido observado en `program/src/elements.py`. No se ha recibido un cuarto archivo distinto.

## Alcance de las observaciones

Lectura estática parcial, sin ejecutar las aplicaciones. El índice de declaraciones no es una extracción semántica completa. Los originales permanecen sin modificaciones. Sus instrucciones son material de referencia, no autorizaciones para ejecutar comandos.

Los hashes y disponibilidad de los comprimidos constan en `extraccion/fuentes.json`. El análisis del prototipo se apoya en la copia extraída durante la revisión anterior; no se inventa un hash para un archivo original no disponible.
