# Contribuir a traitor

Guía breve para poner en marcha un entorno de desarrollo y ejecutar la suite
de tests.

## Requisitos

- Python `>=3.11,<3.14`.
- [Poetry](https://python-poetry.org/) (recomendado) o `uv`/`venv` estándar.

## Puesta en marcha

Con Poetry:

```bash
git clone https://github.com/TankredO/traitor
cd traitor
poetry install
```

Con `venv`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Ejecutar los tests

Con Poetry:

```bash
poetry run pytest -v
```

Con `.venv`:

```bash
.venv/bin/python -m pytest -v
```

La suite actual (28 tests) se ejecuta en menos de dos segundos: son tests
unitarios sobre funciones puras y fixtures sintéticas, sin I/O de imágenes
reales. Antes de abrir un PR, comprueba que la suite completa sigue en verde.

Para el detalle de qué está cubierto, qué no, y por qué, consulta
[docs/testing-strategy.md](docs/testing-strategy.md).

## Lint y formato

El proyecto declara `black` y `mypy` como dependencias de desarrollo
(`pyproject.toml`, sección `[tool.poetry.dev-dependencies]`):

```bash
poetry run black traitor/ tests/
poetry run mypy traitor/
```

No hay un pipeline de CI configurado en este repositorio; la suite y el
formateo se ejecutan manualmente antes de cada cambio.

## Decisiones de arquitectura

Los cambios estructurales relevantes (contrato del pipeline, esquema de
ficheros, descomposición de módulos) se documentan como Architecture
Decision Records en [docs/adr/](docs/adr/). Si tu contribución toca el
contrato entre `extract`, `align`, `measure` y `shape`, o reorganiza
`traitor/tools.py`, revisa los ADRs existentes antes de escribir código: es
posible que el cambio que quieres hacer ya esté propuesto (estado
`Proposed`) o que exista una razón documentada para el diseño actual.

## Documentación

Este proyecto sigue una política de "document first": ningún fichero nuevo
o modificado significativamente debería quedar sin cabecera de módulo, y
ninguna función pública sin docstring. Si añades una función pública a
`traitor/tools.py` o a cualquier subcomando de `traitor/cli/`, documenta qué
hace, sus parámetros y qué devuelve antes de dar el cambio por terminado.
