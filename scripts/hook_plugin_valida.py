#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
hook_plugin_valida.py — Hook PostToolUse: valida el plugin con el validador OFICIAL.

Se dispara tras cada Write/Edit. Si lo escrito es un componente del plugin
(agents/, commands/, hooks/, skills/, .claude-plugin/), ejecuta
`claude plugin validate <raíz del plugin>` y bloquea (exit 2) si falla.

Por qué existe (CANON-QUAL-004, casuística CAS-19)
--------------------------------------------------
Un `description:` con ': ' dentro, sin comillas, ROMPE el parseo del
frontmatter: el fichero se lee perfecto a la vista, pero el runtime carga el
agente con **metadata vacía** y se pierde el tier del ADR-001 — en silencio.
Pasó con 3 agentes que llevaban tiempo corriendo sin su tier. La
autocomprobación del generador no lo vio porque miraba SUPERFICIE ("¿están las
claves?") en vez de PARSEAR, que es lo que hace el consumidor real.

Norma que impone: si la plataforma ofrece un validador oficial, ESE es el gate
(QUAL-004); y una norma verificable se impone por máquina, no por buena
voluntad (QUAL-003). Cubre lo que el generador no produce: todo lo escrito a
mano.

Fallo-seguro: si `claude` no está en el PATH, no bloquea (avisa por stdout).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

# Forzar UTF-8 en stdio: en Windows el default cp1252 mutila rutas con acentos
# al leer el payload, deshabilitando el enforcement en silencio.
for _s in ("stdin", "stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8")
    except Exception:
        pass

# Carpetas cuyo contenido consume Claude Code y que el validador oficial revisa.
COMPONENTES = ("agents", "commands", "hooks", "skills", ".claude-plugin")


def raiz_plugin(fichero: Path):
    """Sube desde el fichero hasta encontrar la raíz del plugin (.claude-plugin/)."""
    for padre in fichero.parents:
        if (padre / ".claude-plugin" / "plugin.json").is_file():
            return padre
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        # Payload ilegible: no bloquear por ello, pero dejar rastro.
        print("hook_plugin_valida: payload no legible; no se valida.")
        return 0

    ruta = (payload.get("tool_input") or {}).get("file_path")
    if not ruta:
        return 0
    fichero = Path(ruta)

    raiz = raiz_plugin(fichero)
    if raiz is None:
        return 0  # no está dentro de un plugin: no intervenir

    # ¿Toca un componente que el validador revisa?
    try:
        rel = fichero.resolve().relative_to(raiz.resolve())
    except Exception:
        return 0
    if not rel.parts or rel.parts[0] not in COMPONENTES:
        return 0

    # Usar la RUTA RESUELTA, no el nombre: en Windows `claude` es un shim
    # `claude.CMD` y subprocess (sin shell) no lo encuentra por nombre —
    # WinError 2 aunque `which` sí lo localice.
    exe = shutil.which("claude")
    if exe is None:
        print("hook_plugin_valida: 'claude' no está en el PATH; no se valida.")
        return 0

    try:
        r = subprocess.run([exe, "plugin", "validate", str(raiz)],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=90)
    except Exception as e:
        # Fallo-seguro: si el validador no se puede ejecutar, no se bloquea el
        # trabajo — pero se avisa, para que la ausencia de candado no pase
        # inadvertida.
        print(f"hook_plugin_valida: no se pudo ejecutar el validador ({e}); no se valida.")
        return 0

    if r.returncode == 0:
        return 0

    detalle = ((r.stdout or "") + (r.stderr or "")).strip()[:1500]
    print("BLOQUEADO — el plugin NO valida tras tu escritura "
          f"({fichero.name}).\n\n{detalle}\n\n"
          "CANON-QUAL-004: el validador oficial de la plataforma es el gate. "
          "Un frontmatter que no parsea carga con metadata VACIA (se pierde el "
          "tier) sin dar error en runtime. Causa típica: un valor YAML sin "
          'comillas que contiene ": " o empieza por "[". Entrecomíllalo '
          '(description: "texto: con dos puntos") y reintenta.',
          file=sys.stderr)
    return 2  # 2 = bloqueante: Claude recibe el detalle y debe corregir


if __name__ == "__main__":
    sys.exit(main())
