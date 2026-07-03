# ADR-0005: Estrategia explícita de imports diferidos

- **Status:** Proposed
- **Fecha:** 2026-07-01
- **Origen:** Auditoría de arquitectura de `traitor`

## Contexto

Varias funciones importan dependencias pesadas (`numpy`, `sklearn`, `pyefd`)
**dentro del cuerpo de la función** en lugar de a nivel de módulo. Esto tiene una
motivación real y deliberada:

- **Arranque rápido de la CLI:** no pagar el coste de importar `sklearn`/`pyefd`
  al ejecutar un subcomando que no los necesita (p. ej. mostrar `--help`).
- **`multiprocessing`:** minimizar lo que se importa a nivel de módulo puede
  reducir el coste de arranque de los procesos hijos y evitar problemas de
  pickling en el andamiaje `Pool`.

El problema no es la técnica, es que **parece accidental**: un import diferido
sin comentario es indistinguible de un import mal colocado. Oculta el grafo de
dependencias del módulo y hace dudar en cada revisión si es intencional o un
descuido.

## Decisión

**Convertir el patrón implícito en una convención explícita y documentada:**

1. **Mantener los imports diferidos donde aportan valor** (arranque de CLI,
   procesos hijos de `multiprocessing`), pero **anotarlos** con un comentario
   breve y estandarizado que indique el porqué, p. ej.:
   `# deferred: heavy import, keep out of CLI startup / picklable worker`.
2. **Revertir a import de nivel de módulo** los casos donde el diferimiento **no
   aporta nada** (la dependencia ya se carga en otro punto del mismo camino, o el
   módulo es siempre pesado de todos modos).
3. Dejar la **convención escrita** (en este ADR y/o en el CONTRIBUTING/README de
   desarrollo) para que futuras incorporaciones sepan cuándo diferir y cuándo no.

## Consecuencias

**Positivas:**
- La intención queda explícita: un import diferido anotado ya no se confunde con
  un error.
- El grafo de dependencias "real" del módulo se recupera para los imports que sí
  suben a nivel de módulo.
- Se preserva el beneficio medido de arranque rápido de CLI y el pickling de
  workers.

**Negativas / coste:**
- Requiere una pasada de revisión función a función para clasificar cada import
  (diferir justificado vs. revertir).
- La convención hay que mantenerla viva; sin disciplina, el patrón vuelve a
  parecer accidental.

**Nota de verificación:** si se decide revertir algún import a nivel de módulo,
conviene confirmar que no rompe el pickling de los workers de `multiprocessing`
(relacionado con ADR-0003) antes de darlo por bueno. Honestidad operativa: no
declarar "sigue funcionando" sin ejecutar el pipeline paralelo.

## Alternativas consideradas

1. **Subir todos los imports a nivel de módulo.** Grafo de dependencias limpio,
   pero se pierde el arranque rápido de CLI y se arriesga el pickling de workers.
   Rechazada: descarta un beneficio real.
2. **Dejarlos diferidos sin documentar (statu quo).** Mantiene el beneficio pero
   perpetúa la ambigüedad "¿intencional o descuido?". Rechazada.
3. **Diferidos justificados + anotados, revirtiendo los inútiles (elegida).**
   Conserva el beneficio, elimina la ambigüedad y limpia los casos sin sentido.
