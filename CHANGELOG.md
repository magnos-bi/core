# Changelog — magnos-core
## 0.2.9 (2026-10-20)
- `telemetria.py`: el Candado A del framework `cognos2pbi` valida contra `cognos-pbi/normas/patrones.md` (apuntaba a pbi-stack: ninguna corrección de cognos-pbi podía citar su patrón). Formato aceptado: el nombre tal como aparece en el fichero (`P86`, `PATRÓN 43`).
## 0.2.8 (2026-10-20)
- `telemetria.py` fuerza UTF-8 en stdout/stderr: en consola Windows (cp1252) el `✔` del log hacía fallar el registro del evento (S103_02).
## 0.2.7 (2026-10-18)
- **+`scripts/motor_del_caso.py`** (`motor_de(ruta)`): fuente única de CANON-BEHAV-004 — de qué motor es una ruta según el `.canon/caso.md` más cercano. Los hooks de los plugins llevan una copia literal porque la copia instalada no ve `core`.

## 0.2.6 (2026-10-08)
- **Retirada del `cronista`** (ADR-006 de cognos-pbi): se borra `_transversal/agentes/cronista.md` y
  la carpeta `_transversal/`; fuera de `README.md`. `canon/scripts/verificar_referencias.py` deja de
  tratarlo como stem.

## 0.2.5 (2026-08-04)
- Generador: passthrough del campo skills: al frontmatter generado (como tools:). Habilita enganchar reglas/knowledge a los agentes por preload.
## 0.2.4 (2026-08-02)
- **Generador — descripción usable, no cortada a media frase:** `primera_frase()` junta el primer bloque de prosa y corta en frontera de frase (punto/dos-puntos); antes truncaba a 200 chars a pelo y salían descripciones como «…de la base de origen antes de». Además respeta el `description:` de la fuente si lo declara. Lo cazó el Curador auditando fabric-stack.
- **Cronista con radio de daño explícito:** `_transversal/agentes/cronista.md` declara `tools:` (BEHAV-003); antes viajaba sin acotar.
## 0.2.0 (2026-08-02)
- **El RAG viaja con el plugin:** `.mcp.json` declara `reglas-bi` (lanzador que resuelve pbi-core; `PBI_CORE_ROOT` para otras máquinas).
- Hook global `SessionStart` (auto-limitado al ecosistema): contexto del Canon al abrir sesión.
- Generador: passthrough de `tools:` (radio de daño) de la fuente al frontmatter generado.
- Manifiesto enriquecido (license).
## 0.1.0 — herramientas compartidas: generador canónico, manifiestos, telemetría, candado global QUAL-004.
