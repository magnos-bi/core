# core — herramientas compartidas del ecosistema (plugin `magnos-core`)

Fuente única de las herramientas que **todos los frameworks consumen y ninguno copia**
(`CANON-STRUCT-001`). Nació de tres duplicaciones reales: el generador de subagentes
copiado en dos frameworks (con el mismo bug de YAML en ambos — CAS-22), la telemetría
triplicada (CAS-12) y el candado del validador oficial presente en uno solo (CAS-19).

## Qué contiene

| Herramienta | Qué es | Cómo se consume |
|---|---|---|
| `scripts/generar_subagentes.py` | Generador **canónico** de subagentes (frontmatter YAML siempre escapado; modos puntero/`--inline`; `--dir`, `--origen`, `--prefijo`) | Dev-time, por ruta hermana: `py core/scripts/generar_subagentes.py <repo> --origen <agentes/> [--inline --dir agents --prefijo ""]` |
| `scripts/generar_manifiesto.py` | Manifiesto de integridad (sha256) para el Candado C | `py core/scripts/generar_manifiesto.py <raiz-del-framework> [salida.json]` |
| `scripts/hook_plugin_valida.py` | Candado global `QUAL-004`: tras cada Write/Edit sobre un componente de plugin, ejecuta `claude plugin validate` y **bloquea** si no parsea | **Runtime, global**: lo cablea `hooks/hooks.json` de este plugin — instalado, protege TODOS los plugins del ecosistema. Autolimitado: no interviene fuera de árboles de plugin |
| `telemetria/telemetria.py` + `evento.schema.json` | Motor de telemetría (`PROC-001`). Los **eventos** viven en el repo de cada proyecto (`--base`); aquí vive solo el **motor** | `py core/telemetria/telemetria.py log --base <repo> ...` |
| `_transversal/agentes/cronista.md` | Agente transversal compartido (mismo en todos los repos) | Lo inyecta el generador (default `--extra`) |

## Doctrina de consumo (resuelve la tensión STRUCT-001 ↔ STRUCT-006)

- **Herramientas de desarrollo** (generar, manifiesto, telemetría): una sola copia aquí,
  invocada por **ruta hermana** dentro del ecosistema (`core/` convive con los frameworks
  bajo la misma raíz). No se embeben en los plugins.
- **Candados de runtime** (hook del validador): los provee **este plugin instalado**, de
  forma global y autolimitada — un framework no necesita copiar el hook para estar
  protegido.
- **Conocimiento** (RAG de reglas BI): NO vive aquí — vive en `pbi-core` (repo privado,
  copyright) y se consume por el MCP `reglas-bi` (`CANON-STRUCT-005`). `core` = tooling;
  `pbi-core` = conocimiento.

## Instalación del candado global

```
/plugin install magnos-core@magnos-bi
```

## Estado de migración de consumidores

- `cognos-pbi`, `auditorias-bi`: sin generador propio — consumen el de core desde ya.
- `pbi-stack`: conserva su copia local temporalmente (sus hooks/candados internos la
  referencian); migración declarada en su `.canon/deviations.md`.
- `odoo-req` (WSL): generador propio con diseño distinto (roster + `tools` por agente,
  candidato a promoverse al Canon) — desviación declarada; frontera Windows/WSL impide
  la ruta hermana.
- `telemetria/` de la raíz: motor **deprecado** aquí a favor de `core/telemetria/`
  (los datos/evals históricos se quedan allí).
