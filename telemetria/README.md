# Telemetría y evals — instrumentación de los frameworks agénticos

Cierra el pendiente explícito del **ADR-001** de Cognos2PBI ("requiere medir la frecuencia de escalada: si un Haiku escala seguido entre informes, se promociona su tier base") y convierte el argumento cualitativo "los agentes necesitan más casuísticas" en **series de datos**: la curva de intervenciones humanas por requerimiento es el criterio de salida de la Fase 2 (ver `requerimientos/workflow_agentes_linux.html`, sección 3).

Compartida por los tres frameworks (`requerimientos`, `Framework_Cognos2PBI`, `AuditoriasBI`). Todo stdlib, determinista.

**Dónde viven los datos (trabajo simultáneo en varios proyectos):** el *script* es compartido; los *eventos* viven en cada proyecto — cada repo registra a su propio `eventos.jsonl` con `--base` (así se versionan en git con el proyecto, viajan entre máquinas y nunca se mezclan clientes). El `resumen` acepta varios `--base` y globs, y agrega al leer:

```bash
py telemetria.py --base "C:/.../S103/eventos.jsonl" --base "C:/.../requerimientos/telemetria/eventos.jsonl" resumen
py telemetria.py --base "C:/Users/PC/Documents/AI_BI/**/eventos.jsonl" resumen   # todo el parque
```

Sin `--base`, usa `eventos.jsonl` junto al script (modo simple, un solo proyecto activo).

## Piezas

| Pieza | Qué es |
|---|---|
| `evento.schema.json` | Contrato del evento (mismo patrón contratos-como-frontera de los frameworks) |
| `telemetria.py log` | Registrar un evento — lo llaman los **agentes** en cada hito |
| `telemetria.py resumen` | Las métricas — lo llama el humano o el agente auditor (`14_auditor_proceso` / A0) |
| `evals/eval_validadores.py` | Harness de evals: casos con mutaciones + reglas esperadas → score |
| `evals/casos_validadores.jsonl` | 7 casos sobre el fixture ControlDocumental (score actual: 7/7) |
| `eventos_demo.jsonl` | Datos de ejemplo (historia reconstruida) para ver el resumen — **no son datos reales** |

## Qué se registra (los 3 eventos que importan)

1. **`intervencion_humana`** — la métrica reina. Cada vez que el humano corrige o redirige a un agente. Con `--causa` (texto corto) y `--regla` si existe. La curva de esto por requerimiento decide cuándo migrar a Linux.
2. **`escalada`** — cada subida de tier (ADR-001). Con `--tier-de/--tier-a` y `--agente`. Su frecuencia por agente decide promociones de tier base.
3. **`gate`** — resultado de cada gate con `--intento`. La tasa "a la primera" mide si los agentes construyen bien o iteran.

(`error_detectado`, `correccion`, `hito` completan el cuadro pero son secundarios.)

## Integración por framework

**requerimientos** — en `_agente/ESTADO.md` ya existe la tabla de Escaladas; ahora cada fila de esa tabla se registra además con:
```bash
py ../telemetria/telemetria.py log --req <slug> --tipo escalada --agente <agente> --tier-de haiku --tier-a sonnet --causa "..."
```
Y toda corrección que el usuario dicte al agente:
```bash
py ../telemetria/telemetria.py log --req <slug> --tipo intervencion_humana --agente <agente> --causa "..." [--regla E2]
```

**Framework_Cognos2PBI** — `00_orquestador.md` y `12_corrector.md` registran cada escalada (además de anotarla en `ESTADO_ANALISIS.md`); `14_auditor_proceso` ejecuta `resumen` al cierre de cada informe y adjunta el JSON al entregable. Sección añadida en `CLAUDE.md`.

**AuditoriasBI** — A0 registra `hito` inicio/fin por auditoría y A6v registra `error_detectado` por hallazgo verificado; `resumen` da el ranking de reglas más encontradas entre auditorías (qué enseñar a los desarrolladores).

## Evals — el patrón

Cada caso: **fixture + mutación + reglas esperadas/prohibidas**. El runner ejecuta las herramientas reales y puntúa binario. Hoy cubre los validadores G0 (determinístico puro); el mismo patrón se extiende a agentes LLM: caso = insumo golden (un XML de Cognos, un req.txt) + aserciones sobre el contrato de salida (campos, valores clave), corriendo N veces para medir varianza.

```bash
python3 evals/eval_validadores.py           # → SCORE: 7/7
```

Regla de mantenimiento: **cada bug nuevo de un validador se convierte primero en caso de eval (que falla), después se corrige** — así el harness solo crece.

## Los umbrales (criterio de salida Fase 2, medible)

- Curva de intervenciones humanas: decreciente sostenida; último requerimiento ≤ 2–3
- Ningún `--regla` repetida entre 2 requerimientos sin regla codificada que la capture
- Gates G0 a la primera ≥ 80% en el último requerimiento
- Evals de validadores: 100% antes de cada release del framework
