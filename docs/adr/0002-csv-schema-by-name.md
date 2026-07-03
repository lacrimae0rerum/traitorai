# ADR-0002: Esquema del CSV de contornos por nombre, no por posición

- **Status:** Proposed
- **Fecha:** 2026-07-01
- **Origen:** Auditoría de arquitectura de `traitor`

## Contexto

Las etapas `measure` y `shape` reconstruyen los contornos leyendo el CSV **por
posición**: asumen que las coordenadas son "las últimas N*2 columnas" del
DataFrame. Esto crea dos acoplamientos frágiles:

1. **Acoplamiento posicional.** Añadir, quitar o reordenar cualquier columna de
   metadatos rompe la reconstrucción del contorno **en silencio**: el código lee
   columnas equivocadas como si fueran coordenadas y produce formas basura sin
   ningún error.

2. **Acoplamiento por constante implícita.** `align` resamplea a
   `DEFAULT_N_POLYGON_VERTICES` (500 vértices) y `measure` a
   `DEFAULT_N_CONTOUR_VERTICES` (50 vértices). Ambos números deben mantenerse
   coherentes *por convención*, pero nada en el código expresa su relación: son
   dos constantes independientes que "hay que acordarse" de alinear.

Acoplamiento temporal y semántico a la vez. Si no está documentado, no existe.

## Decisión

**Identificar las columnas de contorno por nombre/prefijo, no por posición.**

- Emitir las coordenadas con un esquema de nombres explícito: `x_0, y_0, x_1,
  y_1, …, x_{n-1}, y_{n-1}`.
- Al leer, seleccionar las columnas por prefijo (`x_`, `y_`) y ordenarlas por su
  índice numérico, en lugar de por su posición en el DataFrame.
- **Validar el esquema al leer:** comprobar que existen pares `x_i`/`y_i`
  completos y contiguos; si falta alguno, fallar con un error explícito en vez de
  producir formas silenciosamente incorrectas.
- **Documentar la relación entre las dos constantes** (`DEFAULT_N_POLYGON_VERTICES`
  vs `DEFAULT_N_CONTOUR_VERTICES`) en `defaults`: qué representa cada una, por qué
  difieren (muestreo denso en `align` vs. reducido en `measure`) y qué invariante
  deben respetar.

## Consecuencias

**Positivas:**
- Añadir columnas de metadatos deja de ser peligroso: no afecta a la lectura.
- Los fallos de esquema se detectan al leer, con mensaje claro (errores nunca en
  silencio).
- La intención del formato queda autodocumentada en las cabeceras del CSV.

**Negativas / coste:**
- Ligero coste de parsing/validación al leer (selección por prefijo + orden).
  Despreciable frente al cómputo morfométrico.
- Los CSV ya generados con el formato antiguo pueden requerir regeneración o una
  ruta de compatibilidad temporal.

## Alternativas consideradas

1. **Seguir leyendo por posición (no hacer nada).** Rápido, cero cambios, pero
   mantiene la rotura silenciosa. Rechazada.
2. **Bloque de coordenadas en un fichero aparte (p. ej. `.npy`) separado de los
   metadatos.** Elimina la ambigüedad posicional, pero fragmenta el artefacto por
   muestra y complica el layout del pipeline (ADR-0001). Rechazada por ahora.
3. **Columnas con nombre + validación de esquema al leer (elegida).** Robusto,
   autodocumentado, sin ficheros extra, compatible con `pandas`.
