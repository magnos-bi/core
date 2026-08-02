# Desviaciones declaradas — core (`magnos-core`)

> Canal de declaración del Canon (`canon/CANON.md`).

**Contexto:** `core` no es un framework (no tiene pipeline ni agentes de trabajo): es la
**capa de herramientas compartidas** del ecosistema. Se empaqueta como plugin
(`magnos-core`) para poder distribuir su candado global de runtime, pero varias reglas de
la anatomía de frameworks no le aplican.

| Regla | Situación | Estado | Motivo |
|---|---|---|---|
| `CANON-STRUCT-004` (anatomía de framework) | No tiene `agentes/`, `contratos/`, `normas/patrones.md` ni orquestador. | declarada (no aplica) | No es un motor: no ejecuta pipelines. Tiene la anatomía de una **librería**: `scripts/`, `telemetria/`, `hooks/`, README. |
| `CANON-BEHAV-002` (tier por agente) | Sin agentes propios (solo el transversal `cronista`, cuya doctrina vive aquí y se inyecta vía generador). | declarada (no aplica) | — |
| `CANON-PROC-001` (telemetría) | El motor vive AQUÍ; core no emite eventos propios. | conforme (es el proveedor) | — |
| Duplicación transitoria del generador | `pbi-stack` conserva su copia local del generador y del hook validador mientras migra. | declarada | Sus candados internos (Candado C/onboarding) referencian sus scripts; migrar es un ciclo aparte (un factor por ciclo, BEHAV-001). La copia de core es la **canónica** desde ya. |
| Duplicación transitoria de telemetría | `magnos-bi/telemetria/` (raíz) queda como deprecado con datos históricos; `requerimientos/telemetria/` y `odoo-req/telemetria/` siguen siendo copias. | declarada | Migrar consumidores de telemetría es un ciclo aparte; el motor canónico es `core/telemetria/`. |
