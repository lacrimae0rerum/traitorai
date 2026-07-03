# ADR-0003: Separar núcleo puro de infraestructura (hexagonal ligera)

- **Status:** Proposed
- **Fecha:** 2026-07-01
- **Origen:** Auditoría de arquitectura de `traitor`

## Contexto

Las funciones `run_single` de `measure` (~180 líneas) y `shape` (~170 líneas)
mezclan, en un mismo cuerpo, responsabilidades muy distintas:

- Lectura de ficheros de entrada (I/O).
- Cómputo morfométrico (lógica de dominio).
- Escritura de resultados (I/O).
- `plt.show()` **bloqueante** (efecto colateral de UI que detiene el pipeline
  esperando interacción del usuario).

Además, el andamiaje de paralelismo (`multiprocessing.Pool` + `tqdm`) está
**duplicado en las cuatro etapas** con pequeñas variaciones.

Si necesitas "y" para describir lo que hace una función —lee **y** calcula **y**
escribe **y** dibuja— es que son varias funciones. Separación de
responsabilidades. No es negociable. Y esa mezcla es exactamente lo que impide
escribir tests unitarios del cómputo sin tocar el disco ni abrir ventanas.

## Decisión

Aplicar una **hexagonal ligera**: dependencias de fuera hacia dentro, con la
lógica de dominio sin conocimiento de infraestructura.

1. **Extraer funciones puras** que reciban datos (arrays/estructuras en memoria)
   y devuelvan datos, sin I/O ni efectos colaterales. Ahí vive la morfometría.
2. **Adaptadores de I/O** finos que lean del disco, invoquen la función pura y
   escriban el resultado (usando el contrato de ADR-0001 y el esquema de ADR-0002).
3. **Capa CLI** que orquesta: parsea argumentos, resuelve rutas y llama a los
   adaptadores.
4. **Sustituir `plt.show()` bloqueante** por guardar la figura a disco por
   defecto, con un flag `--show` opt-in para inspección interactiva. El pipeline
   deja de bloquearse.
5. (Habilitado por lo anterior) Factorizar el andamiaje `Pool + tqdm` duplicado
   en un único helper reutilizable de "ejecutar `run_single` sobre N muestras".

## Consecuencias

**Positivas:**
- **Habilita el testing unitario** del cómputo con datos en memoria: sin disco,
  sin ventanas, rápido y determinista. Este es el beneficio clave.
- El pipeline se vuelve ejecutable de forma no interactiva (batch/CI).
- Elimina duplicación del andamiaje de paralelismo.

**Negativas / coste:**
- Más funciones y ficheros; hay que trazar bien la frontera pura/impura.
- Las funciones puras deben permanecer *picklables* para `multiprocessing`
  (relacionado con ADR-0005).
- El cambio de `plt.show()` a guardar figura altera el comportamiento por defecto;
  documentar en el changelog para no sorprender a quien lo use interactivamente.

## Alternativas consideradas

1. **No hacer nada.** Se mantiene el código intestable y el bloqueo de UI.
   Rechazada.
2. **Solo mover `plt.show()` a un flag, sin separar puro/impuro.** Arregla el
   bloqueo pero deja el cómputo enredado con el I/O y sin tests. Insuficiente.
3. **Hexagonal completa con puertos/adaptadores formales e inyección de
   dependencias.** La arquitectura hexagonal resuelve esto… en teoría, pero para
   una CLI de cuatro etapas es sobreingeniería. Rechazada a favor de la versión
   ligera (funciones puras + adaptadores).
