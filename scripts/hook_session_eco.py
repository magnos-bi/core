#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hook_session_eco.py — SessionStart global (plugin magnos-core).

AUTO-LIMITADO: solo habla si la sesión arranca DENTRO del ecosistema (detecta
`canon/CANON.md` en el proyecto o en un ancestro cercano). En cualquier otra carpeta,
silencio absoluto y exit 0 — un hook global que molesta fuera de su casa es ruido.

Qué aporta: una línea de contexto al agente al abrir sesión — versión del Canon vigente
y recordatorio de las puertas del ecosistema. SessionStart añade su stdout como contexto.
"""
import os
import re
import sys


def main():
    proyecto = os.environ.get("CLAUDE_PROJECT_DIR", "") or os.getcwd()
    raiz = None
    p = os.path.abspath(proyecto)
    for _ in range(4):  # el proyecto puede ser la raíz, un motor o un caso (casos/<x>)
        if os.path.isfile(os.path.join(p, "canon", "CANON.md")):
            raiz = p
            break
        padre = os.path.dirname(p)
        if padre == p:
            break
        p = padre
    if raiz is None:
        return 0  # fuera del ecosistema: ni una palabra

    version = "?"
    try:
        with open(os.path.join(raiz, "canon", "CANON.md"), encoding="utf-8") as f:
            m = re.search(r"\*\*Versi[oó]n:\*\*\s*([\d.]+)", f.read(3000))
            if m:
                version = m.group(1)
    except Exception:
        pass
    print(f"[magnos-core] Sesión dentro del ecosistema (Canon v{version}). "
          f"Gobernanza: /canon:auditar <fm> · las desviaciones se declaran en "
          f".canon/deviations.md · los casos llevan .canon/caso.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
