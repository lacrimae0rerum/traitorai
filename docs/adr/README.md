# Architecture Decision Records — `traitor`

Registro de decisiones arquitectónicas del pipeline morfométrico `traitor`
(`extract → align → measure → shape`, comunicación entre etapas por ficheros en
disco).

Estos cinco ADRs surgen de la **auditoría de arquitectura** realizada el
**2026-07-01**. Son **propuestas de refactor** (`Status: Proposed`): documentan el
problema y la dirección de la solución, **no** su implementación.

> **Pendientes de aprobación.** Ningún ADR debe implementarse antes de ser
> aceptado. Esta es la gate: diseño aprobado + validación de seguridad antes de
> pasar a desarrollo. No se toca código con un ADR en estado `Proposed`.

## Índice

| ADR | Título | Status | Fecha |
|-----|--------|--------|-------|
| [0001](0001-centralized-pipeline-layout.md) | Contrato del pipeline centralizado en un módulo `layout` | Proposed | 2026-07-01 |
| [0002](0002-csv-schema-by-name.md) | Esquema del CSV de contornos por nombre, no por posición | Proposed | 2026-07-01 |
| [0003](0003-pure-core-vs-infrastructure.md) | Separar núcleo puro de infraestructura (hexagonal ligera) | Proposed | 2026-07-01 |
| [0004](0004-decompose-tools-module.md) | Descomponer `tools.py` por responsabilidad | Proposed | 2026-07-01 |
| [0005](0005-deferred-imports-strategy.md) | Estrategia explícita de imports diferidos | Proposed | 2026-07-01 |

## Grafo de dependencias actual (antes del refactor)

Todo necesita un diagrama. Este es el estado **actual** que motiva los ADRs: las
etapas dependen de un `tools.py` monolítico y de `defaults`/`median_cut`, y el
contrato entre etapas son ficheros en disco con nombres codificados a mano.

```mermaid
flowchart TD
    subgraph CLI["Etapas CLI (cli/*)"]
        E[extract]
        A[align]
        M[measure]
        S[shape]
    end

    subgraph SHARED["Módulos compartidos (estado actual)"]
        T["tools.py<br/>(cajón de sastre ~464 L:<br/>segmentación + geometría<br/>+ alineación + color)"]
        D[defaults]
        MC[median_cut]
    end

    subgraph DISK["Contrato por ficheros en disco<br/>(magic strings duplicadas)"]
        FX["extractions/"]
        FM["masks/ + _mask.png"]
        FC["contours/ + _contour.csv"]
    end

    E --> T
    A --> T
    M --> T
    S --> T
    E --> D
    A --> D
    M --> D
    E --> MC

    E -->|escribe| FX
    E -->|escribe| FM
    A -->|lee| FM
    A -->|escribe| FC
    M -->|lee| FC
    M -->|escribe| FC
    S -->|lee| FC

    classDef smell fill:#ffe0e0,stroke:#c0392b,color:#000;
    class T,FX,FM,FC smell;
```

**Leyenda:**
- **Cajas rojas:** puntos que los ADRs buscan sanear (el monolito `tools.py` y el
  contrato de ficheros con nombres codificados a mano).
- **Flechas `-->`:** dependencia de import.
- **Flechas etiquetadas `lee`/`escribe`:** flujo de datos a través de ficheros en
  disco (el contrato implícito entre etapas).

**Cómo lo reordenan los ADRs:**
- **ADR-0001** convierte el bloque `DISK` (nombres duplicados) en un módulo
  `layout` único.
- **ADR-0002** fija el esquema del `_contour.csv` por nombre de columna.
- **ADR-0003** separa, dentro de cada etapa, el cómputo puro del I/O y la CLI.
- **ADR-0004** descompone `tools.py` en `segmentation`/`geometry`/`alignment`/`color`.
- **ADR-0005** documenta y racionaliza los imports diferidos de dependencias
  pesadas.
