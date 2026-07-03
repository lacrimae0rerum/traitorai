# Estrategia de testing — traitor

Autor: qa-engineer (El Rompe-cosas). Última revisión: 2026-07-03.

Este documento describe la estrategia de testing actual del proyecto,
la matriz de riesgo frente a los ADRs de refactorización planificados
(`docs/adr/0001` a `0005`), la cobertura real conseguida en esta iteración
y los huecos conocidos, explícitos y sin maquillar.

## Alcance de esta iteración

Se ha priorizado cobertura rápida y de alto valor sobre las funciones
puras de `traitor/tools.py` y sobre el determinismo/contrato del comando
`shape`, evitando deliberadamente ejecutar el pipeline `extract`/`measure`
sobre las imágenes reales de `images/` (grandes, lentas; un intento previo
de correr el pipeline completo colgó la sesión). No se ha modificado
código de `traitor/`, solo `tests/` y este documento.

## Matriz de riesgo por ADR

| ADR | Qué cambia | Riesgo si se rompe | Test que lo protege | Cobertura |
|-----|-----------|---------------------|----------------------|-----------|
| [0002](adr/0002-csv-schema-by-name.md) — esquema CSV | `measure`/`shape` leen columnas de contorno **por posición** (últimas `N*2`) y metadatos por **nombre** (`image_name`, `image_file`, `mask_file`, `group`) | Un refactor que reordene columnas o cambie el nombrado silenciosamente produce `KeyError` o, peor, mezcla columnas de contorno con columnas de medida sin fallar de forma ruidosa | `tests/test_shape_determinism.py::test_shape_positional_contour_contract` | Parcial — cubre la lectura en `shape.py`; no cubre la escritura en `measure.py::run_single` (líneas 163-196), que no se testea aquí |
| [0003](adr/0003-pure-core-vs-infrastructure.md) — separar núcleo puro de infraestructura | Extraer funciones geométricas puras (`polygon_area`, `resample_polygon`, `reset_starting_point`, `geometric_median`, `get_contours`, etc.) de `tools.py` a un módulo propio | Un refactor "mecánico" que mueva código puede alterar sutilmente el comportamiento (redondeos, orden de argumentos, mutación in-place) sin que ningún test lo note | `tests/test_tools_pure.py` (18 tests) | Buena — cubre inputs típicos, casos límite (punto único, colineal, blob que toca el borde, blob vacío) y una propiedad de invariancia (orden de bobinado) |
| [0003](adr/0003-pure-core-vs-infrastructure.md) — determinismo de `random_state=0` | PCA y KMeans en `shape.py` están sembrados con `random_state=0` para que los resultados sean reproducibles | Un refactor que mueva la inicialización de PCA/KMeans, cambie el orden de las operaciones o pierda el `random_state` produciría clusters distintos entre ejecuciones idénticas sin que nadie lo note hasta producción | `tests/test_shape_determinism.py::test_shape_is_deterministic_across_runs` | Cubierta para `coeffs.csv`, `pcs.csv`, `cl.csv` (comparación byte a byte entre dos ejecuciones). No cubre `pca.pkl`/`km.pkl` byte a byte (los pickles no son deterministas a nivel de bytes aunque el modelo lo sea; se verifica solo su existencia) |
| [0004](adr/0004-decompose-tools-module.md) — descomponer `tools.py` en submódulos | Dividir `tools.py` (464 líneas, funciones de segmentación, geometría, color, alineación mezcladas) en módulos por responsabilidad | Imports rotos, funciones que dependían de un `import` compartido en cabecera dejan de resolver, o una función que se creía pura resulta depender de estado de otro bloque del fichero | Indirecto: la suite completa (28 tests) actúa de red de seguridad — si la descomposición rompe cualquier import usado por `shape.py`, `extract.py`, `align.py` o `tools.py`, algún test fallará | Débil — no hay un test dedicado a "todos los símbolos públicos siguen siendo importables desde donde se esperan"; ver hueco más abajo |
| [0005](adr/0005-deferred-imports-strategy.md) — imports diferidos | Las funciones de CLI importan `numpy`/`pandas`/`sklearn`/etc. dentro del cuerpo de la función, no a nivel de módulo, para arrancar rápido | Un refactor que "limpie" los imports moviéndolos arriba del fichero no rompe funcionalidad pero sí el objetivo de arranque rápido; no hay test de rendimiento de arranque en esta iteración | Ninguno | Sin cobertura — ver huecos conocidos |

## Cobertura actual (esta iteración)

28 tests, todos en verde:

- **8 preexistentes** (no tocados): validación de color de fondo en `extract`
  (5), guardia de directorio de salida existente en `shape` (2), rechazo de
  `box_type` desconocido en `rotate_upright` (1).
- **18 nuevos** en `tests/test_tools_pure.py`: funciones geométricas puras
  — `polygon_area` (4), `resample_polygon` (4), `reset_starting_point` (2),
  `geometric_median` (3), `get_contours` (5).
- **2 nuevos** en `tests/test_shape_determinism.py`: contrato posicional
  del CSV de contorno (1) y determinismo de `shape` entre dos ejecuciones
  con `random_state=0` (1).

Todos los tests nuevos son rápidos (CSV/arrays sintéticos en memoria, sin
I/O de imágenes); la suite completa corre en ~1.2s.

## Hallazgo de code review durante esta iteración

- **Ubicación:** `traitor/tools.py:437-463` (`geometric_median`), consumida
  desde `traitor/cli/shape.py:213` y `traitor/cli/shape.py:243`
  (`pca.inverse_transform(med)`).
- **Severidad:** BLOQUEANTE (confianza: 100)
- **Hallazgo:** `geometric_median` devuelve siempre un array 1D de forma
  `(n_dims,)`, nunca `(1, n_dims)` — verificado directamente para 1, 5 y 6
  muestras de entrada. `shape.py` pasa ese resultado a
  `pca.inverse_transform(med)`, que exige un array 2D. Como consecuencia,
  **el comando `shape` falla con `ValueError: Expected 2D array, got 1D
  array instead` en el camino feliz, en cualquier ejecución que llegue a
  la fase de visualización**, con cualquier CSV de entrada válido y
  cualquier valor razonable de `-k`/`-p`. No es un edge case: es el
  comportamiento por defecto reproducido con un fixture sintético de 12
  filas y `k=2` (clusters de 6+6, sin singletons).
- **Razón:** Los cinco ficheros de datos (`pca.pkl`, `km.pkl`, `coeffs.csv`,
  `pcs.csv`, `cl.csv`) sí se escriben correctamente antes del crash, así
  que el comando parece "funcionar a medias": produce salida útil pero
  termina con `exit_code=1` y nunca genera las figuras de visualización
  que son parte de su propósito (el comando está marcado `<EXPERIMENTAL>`
  en su help, lo cual explica parcialmente por qué no se detectó antes).
- **Solución:** en `shape.py:213` y `:243`, envolver `med` con
  `.reshape(1, -1)` antes de `pca.inverse_transform`, o hacer que
  `geometric_median` devuelva consistentemente forma `(1, n_dims)`. Esto
  es responsabilidad de senior-dev; no se ha corregido en esta iteración
  (fuera de mandato de QA).
- Protegido por: `tests/test_shape_determinism.py::test_shape_is_deterministic_across_runs`,
  que fija el contrato **actual** (`exit_code == 1` en ambas ejecuciones,
  ficheros de datos idénticos) para que una corrección futura sea visible
  como cambio de comportamiento explícito, y una regresión que rompiera
  algo *antes* de escribir los ficheros de datos también lo sea.

## Huecos conocidos (no cubiertos, explícitamente)

1. **Pipeline end-to-end con imágenes reales (`extract` → `align` →
   `measure` → `shape` sobre `images/*.png`/`*.jpg`)**: NO cubierto por
   coste. Las imágenes de `images/` son grandes y ejecutar el pipeline
   completo sobre ellas ya causó un cuelgue en un intento anterior de esta
   sesión. No se ha intentado ni siquiera con una imagen sintética mínima
   (60x60) en esta iteración por priorización de tiempo — queda como
   trabajo futuro recomendado, con marker `@pytest.mark.slow` si se aborda
   (el marker no está registrado en `pyproject.toml` porque no ha hecho
   falta usarlo).
2. **Escritura del CSV de `measure`** (`traitor/cli/measure.py::run_single`,
   líneas 163-196): no hay test que verifique que el CSV que *produce*
   `measure` tiene efectivamente el esquema que `shape` espera leer. Solo
   se ha verificado el lado de lectura (`shape`) con un fixture construido
   a mano que replica ese esquema. Si `measure.py` cambia el orden o
   nombrado de columnas, ningún test de esta suite lo detectaría.
3. **`traitor/cli/extract.py` y `traitor/cli/align.py`**: sin tests de
   `run_single` más allá del parseo de `background_color` ya existente.
   La segmentación (`segment_image_adaptive`, `segment_image2`), el
   filtrado de blobs (`filter_bin_image`, `get_minsize_adaptive*`) y la
   alineación de contornos (`align_shapes`, `rotate_upright` salvo el caso
   de `box_type` inválido) no tienen tests directos, aunque las funciones
   geométricas de las que dependen (`get_contours`, `resample_polygon`,
   `reset_starting_point`) sí están cubiertas indirectamente vía
   `test_tools_pure.py`.
4. **CI**: no existe pipeline de integración continua en este repositorio.
   La suite se ejecuta manualmente; no hay garantía de que se ejecute en
   cada cambio.
5. **Rendimiento de arranque** (relevante para ADR-0005, imports
   diferidos): no hay test que mida el tiempo de arranque del CLI ni que
   falle si alguien mueve un import pesado (`sklearn`, `matplotlib`,
   `skimage`) a nivel de módulo.
6. **`traitor/median_cut.py`**: no explorado ni testeado en esta iteración.
7. **Trazabilidad de símbolos tras ADR-0004**: no hay un test que ancle
   "estas funciones deben seguir siendo importables desde `traitor.tools`
   (o desde el módulo destino, una vez decidido)" — cuando se ejecute la
   descomposición, conviene añadir ese test de contrato de imports antes
   de mover código, no después.

## Tipos de test por área (referencia rápida)

| Tipo | Dónde aplica en este proyecto | Estado |
|------|-------------------------------|--------|
| Unitario | Funciones puras de `tools.py` | Cubierto (18 tests) |
| Integración | CLI `shape` con CSV sintético completo (sin mocks, ejecución real de PCA/KMeans/pyefd) | Cubierto parcialmente (2 tests) |
| E2E | `extract` → `align` → `measure` → `shape` sobre imágenes reales | NO cubierto (ver hueco 1) |
| Regresión | Suite completa como red de seguridad para ADR-0003/0004 | Cubierto de forma indirecta |
| Rendimiento | Arranque en frío del CLI (ADR-0005) | NO cubierto (ver hueco 5) |
| Seguridad | Deserialización de pickles (`pca.pkl`/`km.pkl`) — ya hay un comentario `SECURITY (CWE-502)` en `shape.py:157-160` | Fuera de mandato de QA; delegar a security-officer |

## Cómo ejecutar la suite

```bash
cd /Users/fedirosan/Projects/traitorai
.venv/bin/python -m pytest -v
```

28 tests, ~1.2s. `tests/conftest.py` fuerza el backend `Agg` de matplotlib
para evitar que `shape.py` (que llama a `plt.show()` incondicionalmente)
intente abrir una ventana o bloquear el proceso en un entorno sin GUI.
