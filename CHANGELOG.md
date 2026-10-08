# Changelog — magnos-core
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
