# ADR-0004: Descomponer `tools.py` por responsabilidad

- **Status:** Proposed
- **Fecha:** 2026-07-01
- **Origen:** Auditoría de arquitectura de `traitor`

## Contexto

`tools.py` (~464 líneas) es un **cajón de sastre**: agrupa por acumulación
histórica funciones de dominios sin relación entre sí:

- Segmentación de imágenes.
- Geometría (contornos, vértices, polígonos).
- Alineación.
- Color.

Además arrastra **variantes muertas o casi-duplicadas** que ensucian la lectura y
la superficie de mantenimiento:

- `segment_image` / `segment_image2` / `_segment_image_approx`.
- `get_minsize_adaptive` / `get_minsize_adaptive2`.

No hay forma de saber, sin leerlo entero, qué hace el módulo ni qué variante es la
"buena". Si no cabe en un diagrama con una responsabilidad por caja, es demasiado
complejo para un solo módulo.

## Decisión

Trocear `tools.py` en módulos cohesivos, **una responsabilidad por módulo**:

- `traitor/segmentation.py` — segmentación de imágenes.
- `traitor/geometry.py` — geometría (contornos, vértices, polígonos, resampleo).
- `traitor/alignment.py` — alineación de formas.
- `traitor/color.py` — extracción/manejo de color.

Y **purgar las variantes no usadas**: identificar qué función es la de producción
mediante rastreo de llamadas, y eliminar las variantes muertas
(`segment_image2`, `_segment_image_approx`, `get_minsize_adaptive2`, etc.) que no
tengan uso real en el pipeline.

## Consecuencias

**Positivas:**
- Cada módulo tiene un propósito legible desde su nombre; el grafo de imports se
  vuelve informativo.
- Menos superficie de código muerto que mantener y menos ambigüedad sobre "cuál
  es la función buena".
- Facilita los tests por dominio (encaja con ADR-0003).

**Negativas / coste:**
- Refactor amplio de imports en las etapas que consumían `tools`.
- Riesgo de borrar una variante que sí se usaba en un camino poco frecuente:
  **antes de purgar**, confirmar los usos con búsqueda estática (`grep`/AST) y con
  la suite de tests existente (que no se modifica, solo se ejecuta).

**Migración incremental:**
1. Crear los cuatro módulos y mover funciones sin cambiar su firma.
2. Redirigir imports en las etapas, verificando el pipeline por módulo.
3. Marcar variantes candidatas a purga; eliminarlas solo tras confirmar cero usos.

## Alternativas consideradas

1. **Dejar `tools.py` como está.** Cero esfuerzo, pero el cajón de sastre sigue
   creciendo y las variantes muertas siguen confundiendo. Rechazada.
2. **Renombrar a `utils.py` sin trocear.** Cosmético; no resuelve la falta de
   cohesión. Rechazada.
3. **Cuatro módulos por dominio + purga de variantes muertas (elegida).** Cohesión
   alta, imports informativos, menos código muerto.
