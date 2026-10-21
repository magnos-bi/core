#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_manifiesto.py — Candado C (Contexto): produce la LISTA CANÓNICA de
lectura obligatoria del framework, con sha256 de cada fichero.

El agente, antes de poder MUTAR nada (contratos, modelo por TOM, reporte por
pbir), debe producir `_agente/onboarding.json` cubriendo el 100% de esta lista
con hashes que coincidan con el estado ACTUAL de cada fichero (hook_onboarding).
Sin eso, hook_onboarding bloquea toda acción mutante. No es confianza: el sha256
obliga a abrir el fichero; el resumen (que exige el hook) obliga a entenderlo.

Alcance (decisión humana 2026-07-19: "todo pbi-stack entero"): toda la
documentación de gobierno y contratos + scripts del framework. Se EXCLUYE lo
que no se lee sino que se consulta/ejecuta: las bibliotecas .jsonl de reglas
(se consultan por el MCP reglas-bi, no se leen enteras), binarios, cachés.

Uso:  py generar_manifiesto.py <raiz-del-framework> [salida.json]   (default: <raiz>/MANIFIESTO.json)
Exit: 0 siempre (herramienta de generación).
"""
import hashlib
import json
import sys
from pathlib import Path

for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8")
    except Exception:
        pass

# Version canonica de core/: el framework objetivo se pasa como PRIMER argumento
# (este script ya no vive dentro de un framework, asi que no puede deducirlo).
#   py core/scripts/generar_manifiesto.py <raiz-del-framework> [salida.json]
RAIZ = None  # se fija en main() desde argv[1]
# Patrones de inclusión (relativos a la raíz de pbi-stack)
INCLUIR_SUFIJOS = {".md", ".py", ".json"}
EXCLUIR_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
                ".pytest_cache", ".mypy_cache", "scratchpad",
                # assets de copia-pega de los catálogos/templates (PBIR de referencia):
                # se COPIAN y reparametrizan, no se "leen para entender el framework".
                # El README del catálogo sí queda (es la lectura). Ver panel-filtros-dinamico/.
                "bookmarks", "visuals"}
EXCLUIR_SUFIJOS = {".jsonl"}                          # datos que se consultan, no se leen
EXCLUIR_NOMBRES = {"MANIFIESTO.json", "onboarding.json", "settings.local.json",
                   "package-lock.json"}


def incluir(p: Path) -> bool:
    if p.suffix.lower() not in INCLUIR_SUFIJOS:
        return False
    if p.suffix.lower() in EXCLUIR_SUFIJOS:
        return False
    if p.name in EXCLUIR_NOMBRES:
        return False
    if any(parte in EXCLUIR_DIRS for parte in p.relative_to(RAIZ).parts):
        return False
    return True


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    global RAIZ
    if len(sys.argv) < 2:
        sys.exit("uso: generar_manifiesto.py <raiz-del-framework> [salida.json]")
    RAIZ = Path(sys.argv[1]).resolve()
    if not RAIZ.is_dir():
        sys.exit(f"no existe la raiz del framework: {RAIZ}")
    # default v2.0: el manifiesto vive en la RAÍZ del framework (anatomía plana,
    # CANON-STRUCT-004); el viejo default `agente/MANIFIESTO.json` era ruta enterrada
    salida = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / "MANIFIESTO.json"
    ficheros = []
    for p in sorted(RAIZ.rglob("*")):
        if p.is_file() and incluir(p):
            rel = p.relative_to(RAIZ).as_posix()
            ficheros.append({"ruta": rel, "sha256": sha(p), "bytes": p.stat().st_size})
    obj = {
        "generado_desde": RAIZ.name,
        "nota": "Lectura obligatoria antes de mutar (Candado C). Los .jsonl de "
                "reglas se consultan por el MCP reglas-bi, no se leen; por eso no "
                "están aquí.",
        "total": len(ficheros),
        "ficheros": ficheros,
    }
    salida.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"MANIFIESTO -> {salida} ({len(ficheros)} ficheros, "
          f"{sum(f['bytes'] for f in ficheros)} bytes)")


if __name__ == "__main__":
    main()
