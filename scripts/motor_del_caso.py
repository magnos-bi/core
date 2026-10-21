"""¿De qué motor es esta ruta? — fuente única de la regla «los candados se acotan al motor del caso».

Todo caso del ecosistema declara su motor en `.canon/caso.md` (CANON-STRUCT-003), en una línea
`- **Motor:** <motor>@<marketplace> v<versión>`. Un hook (candado) de un framework solo actúa sobre
rutas cuyo caso pertenece a su motor: así un candado de auditorías no bloquea una construcción de
cognos-pbi ni viceversa.

Los hooks viven en la copia instalada de cada plugin y no pueden importar `core`: llevan una copia
literal de `motor_de()` marcada «fuente: core/scripts/motor_del_caso.py». Si cambias esta función,
cambia también esas copias (auditorias-bi/scripts/hook_prohibiciones.py,
pbi-stack/scripts/hook_contrato_pre.py).

Uso CLI:  py motor_del_caso.py <ruta>   → imprime el motor o «(sin caso)»
"""
import re
import sys
from pathlib import Path

_RE_MOTOR = re.compile(r"\*\*Motor:\*\*\s*([A-Za-z0-9_.-]+?)(?:@|\s|$)")


def motor_de(ruta, max_niveles=8):
    """Motor declarado en el `.canon/caso.md` más cercano subiendo desde `ruta`; None si no hay caso."""
    p = Path(ruta).resolve()
    for d in [p, *p.parents][:max_niveles]:
        caso = d / ".canon" / "caso.md"
        if caso.is_file():
            try:
                m = _RE_MOTOR.search(caso.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                return None
            return m.group(1).lower() if m else None
    return None


if __name__ == "__main__":
    print(motor_de(sys.argv[1]) or "(sin caso)")
