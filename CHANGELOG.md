# Changelog

Todos los cambios notables de este proyecto se documentan en este fichero.

El formato sigue [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
y este proyecto se adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

### Security

- Cerrado CVE-2023-4863 (desbordamiento de escritura fuera de límites en
  libwebp) subiendo el suelo de `pillow` a `>=10.3.0` y de `opencv-python` a
  `>=4.8.1.78`.
- Cerrado CVE-2023-50447 (ejecución remota de código vía `PIL.ImageMath.eval`)
  subiendo el suelo de `pillow` a `>=10.3.0`.
- Cerrado CVE-2023-25399 (denegación de servicio en `scipy.optimize`) subiendo
  el suelo de `scipy` a `>=1.10.0`.
- Cerrado CVE-2024-34062 (ejecución de código arbitrario vía parámetros de
  CLI manipulados en `tqdm.cli`) subiendo el suelo de `tqdm` a `>=4.66.3`.
- Cerrados CVE-2023-45139 (XXE en la tabla OT-SVG) y CVE-2025-66034
  (denegación de servicio en subsetting/descompresión) subiendo el suelo de
  `fonttools` a `>=4.60.2` (dependencia transitiva de `matplotlib`, ahora
  declarada de forma directa).
- Cerrado CVE-2025-71176 (gestión insegura de `/tmp`, ataque de symlink vía
  ruta predecible `pytest-of-{user}` en UNIX) subiendo el suelo de `pytest`
  (dependencia de desarrollo) a `>=9.0.3`.
- Cerrados PYSEC-2024-48 y CVE-2026-32274 (ReDoS en el manejo de comillas de
  cadenas) subiendo el suelo de `black` (dependencia de desarrollo) a
  `>=24.3.0`.
- Regenerado `poetry.lock` con hashes completos para todas las dependencias.
- Documentado el riesgo CWE-502 (deserialización insegura) de los ficheros
  `pca.pkl` y `km.pkl` que escribe `shape`: son pickles de Python y deben
  cargarse únicamente desde una fuente de confianza generada por uno mismo.

### Changed

- Elevado el suelo de Python del proyecto a `>=3.11,<3.14` (antes soportaba
  3.7-3.11) para poder aplicar los suelos de seguridad anteriores.
- Subido `pillow` a `>=10.3.0`, `opencv-python` a `>=4.8.1.78`, `scipy` a
  `>=1.10.0`, `scikit-learn` a `^1.3.0` y `scikit-image` a `^0.20.0`.
- Fijado `random_state=0` en `PCA` y `KMeans` dentro de `shape.py` para que
  los resultados sean reproducibles entre ejecuciones idénticas.
- Sustituidas excepciones genéricas (`except:` desnudo / `Exception` sin
  especificar) por excepciones específicas donde el código las capturaba.

### Fixed

- `shape` ya no sobrescribe silenciosamente un directorio de salida
  existente: ahora aborta con un mensaje de error si `--out_dir` ya existe.
- `shape` ya no falla con `ValueError: Expected 2D array, got 1D array
  instead` en la fase de visualización: `geometric_median` devuelve un array
  1D `(n_dims,)`, y las llamadas a `pca.inverse_transform` ahora lo
  redimensionan a `(1, n_dims)` antes de usarlo.
- Eliminado un import muerto y un bloque `except` inalcanzable en `shape.py`
  (la captura de `RuntimeWarning` alrededor de `pyefd.elliptic_fourier_descriptors`
  no silenciaba nada, porque `pyefd` no lanza warnings como excepciones sin
  un filtro global que las convierta).

### Added

- Primera suite de tests del proyecto: 28 tests que cubren el parseo de
  `background_color` en `extract`, la guardia de directorio de salida
  existente en `shape`, las funciones geométricas puras de `traitor/tools.py`
  y el determinismo de `shape` entre ejecuciones.
- Cinco ADRs de arquitectura en `docs/adr/` (propuestas de refactor:
  contrato de pipeline centralizado, esquema de CSV por nombre, separación
  de núcleo puro e infraestructura, descomposición de `tools.py`, estrategia
  de imports diferidos).
- Estrategia de testing documentada en `docs/testing-strategy.md`, con matriz
  de riesgo frente a los ADRs y huecos de cobertura explícitos.
- Cabeceras de módulo y docstrings en las funciones públicas de
  `traitor/tools.py`, `traitor/median_cut.py`, `traitor/defaults.py`,
  `traitor/main.py` y los cuatro subcomandos de `traitor/cli/`.
