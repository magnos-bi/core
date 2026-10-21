#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lanzar_reglas_bi.py — lanzador del servidor MCP `reglas-bi` para el plugin magnos-core.

Por qué existe: el servidor y su base viven en `pbi-core` (repo privado de conocimiento,
NO viaja dentro del plugin — regla del Canon: el conocimiento se consume, no se copia).
Pero la DECLARACIÓN del servidor sí puede viajar con el plugin (.mcp.json): instalar
magnos-core = tener el RAG, sin editar configuración de usuario a mano.

Este lanzador localiza pbi-core y ejecuta el servidor real. Orden de resolución:
  1. Variable de entorno PBI_CORE_ROOT (para máquinas con otra disposición).
  2. Ruta por defecto del ecosistema: <raiz-del-ecosistema>/pbi-core

Uso:  py lanzar_reglas_bi.py [--dry-run]   (--dry-run: imprime la ruta resuelta y sale)
"""
import os
import runpy
import sys

CANDIDATOS = [
    os.environ.get("PBI_CORE_ROOT", ""),
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "pbi-core"),
]


def resolver():
    for c in CANDIDATOS:
        if c and os.path.isfile(os.path.join(c, "mcp", "reglas_bi_mcp.py")):
            return c
    return None


def main():
    core = resolver()
    if "--dry-run" in sys.argv:
        print(f"pbi-core: {core or 'NO RESUELTO'}")
        return 0 if core else 1
    if core is None:
        print("reglas-bi: no se encontró pbi-core (define PBI_CORE_ROOT)", file=sys.stderr)
        return 1
    servidor = os.path.join(core, "mcp", "reglas_bi_mcp.py")
    sys.path.insert(0, os.path.join(core, "scripts"))
    sys.argv = [servidor]
    runpy.run_path(servidor, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
