# Contrato de versión a.b.c

## Acuerdos del 8 de diciembre de 2026

- Tres campos a, b y c, cada uno equivalente a uint8_t: entero de 0 a 255, ambos incluidos.
- Edición manual de los tres campos. No hay incremento automático, acarreo, vuelta a cero ni truncamiento por desbordamiento.
- Versión general por proyecto y versión propia por parte.
- ProjectBench será el proyecto de ejemplo.

## Representación propuesta

API/JSON: `{"a":0,"b":1,"c":0}`. Texto de presentación: `0.1.0`. El objeto es la representación de intercambio propuesta, no una versión inicial ya asignada.

Python no tiene uint8_t como int ordinario: validar tipo entero y límites antes de guardar. No aplicar módulo 256, saturación ni conversiones silenciosas. Rechazar booleanos, nulos, texto y números con fracción. Propuesta de API estricta: rechazar también floats deserializados aunque sean integrales.

SQLite: tres columnas INTEGER con restricciones de tipo/rango y NOT NULL; el tipo de almacenamiento no ocupa necesariamente tres bytes. La condición uint8 describe valores permitidos, no un formato binario de archivo.

Comparación lexicográfica numérica de (a,b,c), no por texto. Así 1.10.0 es posterior a 1.9.255. La versión de schema y del protocolo/API se gestiona por separado.

| Entrada | Resultado esperado |
| --- | --- |
| 0.0.0 | Válida |
| 0.255.7 | Válida |
| 255.255.255 | Válida |
| Campo -1 o 256 | Rechazo, sin modificar valor previo |
| Campo true, null, texto o 1.5 | Rechazo |
| Guardar manualmente 1.2.255 | Válida; no se convierte a 1.3.0 |

## Pendiente

Significado de cada campo, posibilidad de reducir versión, repetición de números, historial inmutable de versiones publicadas, relación con commits/tags y versiones iniciales de plantillas. El manual de uso puede permitir números sin imponer SemVer.

No convertir automáticamente PM01.version=1 ni PD02.version vacío a un triple: conservar origen y pedir o proponer asignación explícita durante importación.
