# ADR-0001: Contrato del pipeline centralizado en un módulo `layout`

- **Status:** Proposed
- **Fecha:** 2026-07-01
- **Origen:** Auditoría de arquitectura de `traitor`

## Contexto

El pipeline `extract → align → measure → shape` se comunica a través de ficheros
en disco. El "contrato" entre etapas (dónde escribe una, dónde lee la siguiente)
está codificado como *magic strings* repartidas y copiadas a mano por las etapas:

- Sufijos: `_mask.png`, `_contour.csv`.
- Directorios: `extractions/`, `masks/`, `contours/`.

Estas cadenas aparecen duplicadas en `extract.py`, `align.py` y `measure.py`.
No hay una única fuente de verdad: cambiar un nombre en una etapa (p. ej. renombrar
`masks/` o el sufijo `_mask.png`) **rompe el pipeline en silencio**, porque la
etapa consumidora sigue buscando el nombre antiguo y simplemente no encuentra
ficheros (o los ignora). No hay error explícito, solo resultados vacíos.

Acoplamiento por convención implícita. Lo huelo desde aquí.

## Decisión

Introducir un módulo `traitor/layout.py` como **única fuente de verdad** del
contrato de nombres del pipeline:

- Constantes de directorios (`EXTRACTIONS_DIR`, `MASKS_DIR`, `CONTOURS_DIR`).
- Constantes de sufijos (`MASK_SUFFIX = "_mask.png"`, `CONTOUR_SUFFIX = "_contour.csv"`).
- Funciones auxiliares para construir/derivar rutas a partir de un `stem` y una
  raíz de trabajo (p. ej. `mask_path(root, stem)`, `contour_path(root, stem)`).

Todas las etapas importan de `layout` en lugar de reescribir las cadenas. El
contrato deja de ser una convención tácita y pasa a ser código versionado y
tipado en un solo sitio.

## Consecuencias

**Positivas:**
- Cambiar un nombre del pipeline es una edición en un único fichero.
- El grafo de datos entre etapas se lee de un vistazo en `layout.py`.
- Habilita futura validación temprana (existencia de directorios esperados).

**Negativas / coste:**
- Un módulo más que importar; ligero acoplamiento de todas las etapas a `layout`.
  Aceptable: es acoplamiento *hacia el contrato*, que es precisamente lo que
  queremos estable.

**Migración incremental (sin big-bang):**
1. Crear `layout.py` con las constantes actuales (valores idénticos a los magic
   strings existentes).
2. Sustituir las cadenas etapa por etapa (`extract` → `align` → `measure`),
   verificando el pipeline tras cada paso.
3. `grep` final de los literales para confirmar que no quedan usos sueltos.

**Riesgos:**
- Un literal olvidado en el `grep` seguiría roto en silencio; mitigar con una
  búsqueda exhaustiva de cada cadena antes de cerrar la migración.

## Alternativas consideradas

1. **Dejarlo como está (no hacer nada).** Coste cero hoy, pero cada cambio futuro
   arrastra el mismo riesgo de rotura silenciosa. Rechazada: la deuda solo crece.
2. **Fichero de configuración externo (YAML/TOML) con los nombres.** Más flexible
   en teoría, pero introduce parsing, validación y un punto de fallo en runtime
   para algo que no necesita cambiar en caliente. Sobreingeniería. Rechazada.
3. **Módulo `layout.py` con constantes y helpers (elegida).** Simple, tipado,
   sin dependencias nuevas, greppable y testeable.
