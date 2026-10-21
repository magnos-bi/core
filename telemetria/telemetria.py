#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
telemetria.py — Telemetría de los frameworks agénticos BI (log + resumen).

Cierra el pendiente del ADR-001 ("requiere medir la frecuencia de escalada") y
cuantifica la curva de aprendizaje de los agentes: intervenciones humanas por
requerimiento, escaladas por agente, errores por regla, tasa de gates a la primera.

Determinista, stdlib, un JSONL como única fuente (contrato: evento.schema.json).

Uso — registrar (lo llaman los agentes en cada hito):
  python telemetria.py log --req 2026-07_gestion-diaria --tipo intervencion_humana \
      --agente data-viz --causa "leyenda fija vs popover: decisión de usuario"
  python telemetria.py log --req S103 --tipo escalada --agente 08_medidas_dax \
      --tier-de haiku --tier-a sonnet --causa "medida con context transition"
  python telemetria.py log --req S103 --tipo gate --gate G0 --resultado rechazado \
      --regla E2 --intento 1

Uso — analizar (lo llama el humano o el agente auditor):
  python telemetria.py resumen [--json]
  python telemetria.py resumen --req S103
  python telemetria.py resumen --base "C:/.../requerimientos/**/eventos.jsonl" --base "C:/.../S103/eventos.jsonl"

Eventos: cada PROYECTO registra a su propio eventos.jsonl (dentro de su repo,
versionado en git) vía --base. El resumen acepta varios --base y globs (**) y
agrega todo — así trabajar en dos proyectos simultáneos nunca mezcla archivos,
y la curva global se calcula al leer, no al escribir.
Sin --base: eventos.jsonl junto a este script (modo simple, un solo proyecto).
"""
import argparse
import glob as _glob
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE_DEFAULT = Path(__file__).resolve().parent / "eventos.jsonl"
TIPOS = ["intervencion_humana", "escalada", "gate", "error_detectado", "correccion", "hito", "tarea"]
TIERS = ["script", "haiku", "sonnet", "opus", "humano"]

# Candado A (Aprendizaje): un fix/hallazgo no se registra sin su patrón documentado.
EXIGEN_PATRON = {"correccion", "error_detectado"}
# Este motor vive en core/telemetria/ -> la raiz del ecosistema esta DOS niveles arriba.
_AIBI = Path(__file__).resolve().parents[2]              # …/magnos-bi (raiz del ecosistema)
PATRONES_POR_FRAMEWORK = {
    "requerimientos": _AIBI / "pbi-stack" / "normas" / "patrones.md",
    "cognos2pbi": _AIBI / "cognos-pbi" / "normas" / "patrones.md",   # antes apuntaba a pbi-stack: cognos-pbi no podia citar sus patrones (S103_02, 20/10)
    "auditorias": _AIBI / "auditorias-bi" / "normas" / "patrones.md",
}


# ---------------------------------------------------------------- log

# Consola Windows en cp1252: los símbolos del log (✔ · ▲) rompían el registro (S103_02, 2026-10-20)
for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8")
    except Exception:
        pass

def _exigir_patron(args):
    """Candado A: correccion/error_detectado exigen --patron y que exista en patrones.md."""
    if args.tipo not in EXIGEN_PATRON:
        return
    if not args.patron:
        sys.exit(f"✘ Candado A (R0): --tipo {args.tipo} EXIGE --patron Pxx. "
                 "Un fix/hallazgo no se registra sin su patrón (elemento·síntoma·causa·fix) "
                 "en patrones.md. Documenta el patrón EN EL MOMENTO y reintenta.")
    pf = Path(args.patrones) if args.patrones else \
        PATRONES_POR_FRAMEWORK.get(args.framework or "requerimientos")
    if pf is None or not pf.exists():
        sys.exit(f"✘ Candado A: no encuentro patrones.md ({pf}). Pasa --patrones <ruta>.")
    txt = pf.read_text(encoding="utf-8")
    if not re.search(rf"(?<![\w.]){re.escape(args.patron)}(?![\w])", txt):
        sys.exit(f"✘ Candado A (R0): el patrón '{args.patron}' NO existe en {pf.name}. "
                 "Escribe el patrón ANTES de registrar la corrección — documentar no es "
                 "opcional, es la condición para avanzar.")


def cmd_log(args):
    _exigir_patron(args)
    ev = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
          "requerimiento": args.req, "tipo": args.tipo}
    for campo, valor in [("framework", args.framework), ("agente", args.agente),
                         ("gate", args.gate), ("regla", args.regla), ("causa", args.causa),
                         ("tier_de", args.tier_de), ("tier_a", args.tier_a),
                         ("resultado", args.resultado), ("detalle", args.detalle),
                         ("patron", args.patron)]:
        if valor:
            ev[campo] = valor
    if args.intento:
        ev["intento"] = args.intento
    base = Path(args.base[0] if isinstance(args.base, list) else args.base)
    base.parent.mkdir(parents=True, exist_ok=True)
    with open(base, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
    print(f"✔ evento registrado en {base.name}: {args.tipo} · {args.req}")


# ---------------------------------------------------------------- resumen
def _expandir_bases(bases):
    """Cada --base puede ser ruta directa o glob (** soportado). Devuelve rutas únicas."""
    rutas = []
    for b in bases:
        encontradas = [Path(p) for p in _glob.glob(str(b), recursive=True)]
        rutas.extend(encontradas if encontradas else [Path(b)])
    unicas = []
    for r in rutas:
        if r not in unicas:
            unicas.append(r)
    return unicas


def cargar(bases, req=None):
    existentes = [b for b in bases if b.exists()]
    if not existentes:
        sys.exit(f"No existe ningún archivo de eventos en: {', '.join(map(str, bases))}")
    evs = []
    for base in existentes:
        for i, linea in enumerate(base.read_text(encoding="utf-8").splitlines(), 1):
            if not linea.strip():
                continue
            try:
                ev = json.loads(linea)
            except json.JSONDecodeError:
                print(f"▲ {base.name}:{i} inválida, ignorada", file=sys.stderr)
                continue
            if req and ev.get("requerimiento") != req:
                continue
            evs.append(ev)
    evs.sort(key=lambda e: e.get("ts", ""))
    return evs


def cmd_resumen(args):
    bases = _expandir_bases(args.base if isinstance(args.base, list) else [args.base])
    evs = cargar(bases, args.req)
    if len(bases) > 1:
        print(f"· agregando {len(bases)} archivos de eventos\n", file=sys.stderr)
    if not evs:
        sys.exit("Sin eventos que resumir.")

    # orden cronológico de requerimientos (por primer evento)
    primer_ts = {}
    for e in evs:
        r = e["requerimiento"]
        primer_ts[r] = min(primer_ts.get(r, e["ts"]), e["ts"])
    reqs = sorted(primer_ts, key=primer_ts.get)

    por_req = {}
    for r in reqs:
        de = [e for e in evs if e["requerimiento"] == r]
        gates = [e for e in de if e["tipo"] == "gate"]
        # gates a la primera: por gate, ¿el intento 1 fue aprobado?
        primera = defaultdict(dict)
        for g in gates:
            primera[g.get("gate", "?")][g.get("intento", 1)] = g.get("resultado")
        a_la_primera = sum(1 for g, ints in primera.items() if ints.get(1) == "aprobado")
        por_req[r] = {
            "intervenciones_humanas": sum(1 for e in de if e["tipo"] == "intervencion_humana"),
            "escaladas": sum(1 for e in de if e["tipo"] == "escalada"),
            "errores_detectados": sum(1 for e in de if e["tipo"] == "error_detectado"),
            "gates_evaluados": len(primera),
            "gates_a_la_primera": a_la_primera,
            "eventos": len(de),
        }

    escaladas_por_agente = Counter(e.get("agente", "?") for e in evs if e["tipo"] == "escalada")
    errores_por_regla = Counter(e.get("regla", "?") for e in evs
                                if e["tipo"] in ("error_detectado", "gate")
                                and e.get("resultado") != "aprobado" and e.get("regla"))
    causas_intervencion = Counter(e.get("causa", "?") for e in evs if e["tipo"] == "intervencion_humana")

    salida = {
        "requerimientos": [{"requerimiento": r, **por_req[r]} for r in reqs],
        "curva_intervenciones": [por_req[r]["intervenciones_humanas"] for r in reqs],
        "escaladas_por_agente": dict(escaladas_por_agente.most_common()),
        "errores_por_regla": dict(errores_por_regla.most_common(10)),
        "top_causas_intervencion": dict(causas_intervencion.most_common(5)),
    }

    if args.json:
        print(json.dumps(salida, ensure_ascii=False, indent=2))
        return

    print("══ telemetría ══ curva por requerimiento (orden cronológico)\n")
    print(f'{"requerimiento":<32}{"interv.humanas":>15}{"escaladas":>11}{"errores":>9}{"gates 1ª":>10}')
    for r in reqs:
        d = por_req[r]
        g = f'{d["gates_a_la_primera"]}/{d["gates_evaluados"]}' if d["gates_evaluados"] else "—"
        print(f'{r:<32}{d["intervenciones_humanas"]:>15}{d["escaladas"]:>11}{d["errores_detectados"]:>9}{g:>10}')

    curva = salida["curva_intervenciones"]
    if len(curva) >= 2:
        tend = "↓ DECRECIENTE (los agentes aprenden)" if curva[-1] < curva[0] else \
               "→ SIN MEJORA (revisar qué errores no se están codificando)"
        print(f"\nCurva de intervenciones: {' → '.join(map(str, curva))}   {tend}")

    if escaladas_por_agente:
        print("\nEscaladas por agente (ADR-001 — candidatos a subir de tier base):")
        for a, n in escaladas_por_agente.most_common(5):
            print(f"   {a}: {n}")
    if errores_por_regla:
        print("\nErrores por regla (si una se repite entre requerimientos → falta codificarla):")
        for k, n in list(errores_por_regla.items())[:8]:
            print(f"   {k}: {n}")
    if causas_intervencion:
        print("\nTop causas de intervención humana (la cola de trabajo para afinar agentes):")
        for c, n in causas_intervencion.most_common(5):
            print(f"   [{n}] {c}")


# ---------------------------------------------------------------- main
# ---------------------------------------------------------------- reloj
# Un cronometro por tarea. Existe porque hasta ahora la telemetria registraba
# QUE fallo pero no CUANTO costo: al preguntar "donde se va el tiempo" no habia
# con que responder, solo opiniones. El estado vive en un fichero al lado del
# JSONL para que el inicio y el fin puedan estar en llamadas distintas (que es
# como trabaja un agente) e incluso en sesiones distintas.
def _ruta_reloj(base):
    return Path(base).with_suffix(".reloj.json")


def _leer_reloj(base):
    f = _ruta_reloj(base)
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _escribir_reloj(base, d):
    _ruta_reloj(base).write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def _hhmmss(seg):
    seg = int(seg)
    h, r = divmod(seg, 3600)
    m, s = divmod(r, 60)
    return f"{h}h{m:02d}m" if h else (f"{m}m{s:02d}s" if m else f"{s}s")


def cmd_tarea(args):
    base = Path(args.base[0] if isinstance(args.base, list) else args.base)
    base.parent.mkdir(parents=True, exist_ok=True)
    reloj = _leer_reloj(base)
    clave = f"{args.req}::{args.tarea}"
    ahora = datetime.now(timezone.utc)

    if args.accion == "inicio":
        if clave in reloj:
            print(f"AVISO: '{args.tarea}' ya estaba en marcha desde {reloj[clave]['ts']}; se reinicia")
        reloj[clave] = {"ts": ahora.isoformat(timespec="seconds"),
                        "agente": args.agente, "paso": args.paso, "bloque": args.bloque}
        _escribir_reloj(base, reloj)
        print(f"reloj EN MARCHA · {args.tarea} ({args.agente or 'sin agente'})")
        return

    abierta = reloj.pop(clave, None)
    if abierta is None:
        print(f"AVISO: '{args.tarea}' no tenia reloj en marcha; se registra sin duracion")
        seg = None
        ts_ini = None
    else:
        ts_ini = abierta["ts"]
        seg = int((ahora - datetime.fromisoformat(ts_ini)).total_seconds())
    _escribir_reloj(base, reloj)

    ev = {"ts": ahora.isoformat(timespec="seconds"), "requerimiento": args.req,
          "tipo": "tarea", "tarea": args.tarea}
    for k, v in (("framework", args.framework),
                 ("agente", args.agente or (abierta or {}).get("agente")),
                 ("paso", args.paso or (abierta or {}).get("paso")),
                 ("bloque", args.bloque or (abierta or {}).get("bloque")),
                 ("resultado", args.resultado), ("detalle", args.detalle),
                 ("ts_inicio", ts_ini)):
        if v:
            ev[k] = v
    if seg is not None:
        ev["segundos"] = seg
    with open(base, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + chr(10))
    print(f"reloj PARADO · {args.tarea}: {_hhmmss(seg) if seg is not None else 's/d'}")


def cmd_tiempos(args):
    ev = [e for e in cargar(_expandir_bases(args.base), args.req) if e.get("tipo") == "tarea" and "segundos" in e]
    if not ev:
        print("Sin tareas cronometradas todavia. Usa: telemetria.py tarea inicio|fin --tarea <id>")
        return
    total = sum(e["segundos"] for e in ev)
    por_agente, por_paso, por_bloque = defaultdict(int), defaultdict(int), defaultdict(int)
    for e in ev:
        por_agente[e.get("agente", "?")] += e["segundos"]
        por_paso[e.get("paso", "?")] += e["segundos"]
        por_bloque[e.get("bloque", "?")] += e["segundos"]
    if args.json:
        print(json.dumps({"tareas": len(ev), "total_segundos": total,
                          "por_agente": dict(por_agente), "por_paso": dict(por_paso),
                          "por_bloque": dict(por_bloque),
                          "mas_lentas": [{"tarea": e["tarea"], "segundos": e["segundos"],
                                          "agente": e.get("agente")}
                                         for e in sorted(ev, key=lambda x: -x["segundos"])[:10]]},
                         ensure_ascii=False, indent=2))
        return
    print(f"== reloj == {len(ev)} tarea(s) cronometrada(s) · total {_hhmmss(total)}")
    for titulo, d in (("por agente", por_agente), ("por paso", por_paso), ("por bloque", por_bloque)):
        if len(d) > 1 or "?" not in d:
            print(chr(10) + "  " + titulo + ":")
            for k, v in sorted(d.items(), key=lambda x: -x[1]):
                print(f"    {_hhmmss(v):>8}  {(v*100/total if total else 0):4.0f}%  {k}")
    print(chr(10) + "  las mas lentas:")
    for e in sorted(ev, key=lambda x: -x["segundos"])[:8]:
        print(f"    {_hhmmss(e['segundos']):>8}  {e['tarea']:<10} {e.get('agente','?')}")
    abiertas = _leer_reloj(args.base[0] if isinstance(args.base, list) else args.base)
    if abiertas:
        vivas = ", ".join(k.split("::")[1] for k in abiertas)
        print(chr(10) + f"  EN MARCHA ahora: {vivas}")


def main():
    ap = argparse.ArgumentParser(description="Telemetría de frameworks agénticos BI")
    ap.add_argument("--base", action="append", default=None,
                    help="Ruta del JSONL de eventos. En resumen: repetible y acepta globs (**). "
                         "log escribe solo en la primera.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    lg = sub.add_parser("log", help="Registrar un evento")
    lg.add_argument("--req", required=True, help="Slug del requerimiento/informe")
    lg.add_argument("--tipo", required=True, choices=TIPOS)
    lg.add_argument("--framework", choices=["requerimientos", "cognos2pbi", "auditorias", "otro"])
    lg.add_argument("--agente")
    lg.add_argument("--gate")
    lg.add_argument("--regla")
    lg.add_argument("--causa")
    lg.add_argument("--tier-de", dest="tier_de", choices=TIERS)
    lg.add_argument("--tier-a", dest="tier_a", choices=TIERS)
    lg.add_argument("--resultado", choices=["aprobado", "rechazado", "corregido", "pendiente", "inicio", "fin"])
    lg.add_argument("--intento", type=int)
    lg.add_argument("--detalle")
    lg.add_argument("--patron", help="Id del patrón (Pxx) que documenta este fix — "
                                     "OBLIGATORIO para correccion/error_detectado (Candado A)")
    lg.add_argument("--patrones", help="Ruta a patrones.md (default por --framework)")
    lg.set_defaults(fn=cmd_log)

    tk = sub.add_parser("tarea", help="Cronometro por tarea (inicio/fin)")
    tk.add_argument("accion", choices=["inicio", "fin"])
    tk.add_argument("--req", required=True)
    tk.add_argument("--tarea", required=True, help="Id de la tarea (T-19) o etiqueta corta")
    tk.add_argument("--agente")
    tk.add_argument("--paso", help="PASO del pipeline (1, 3, 5...)")
    tk.add_argument("--bloque", help="Bloque de construccion (B1, B2...)")
    tk.add_argument("--framework", choices=["requerimientos", "cognos2pbi", "auditorias", "otro"])
    tk.add_argument("--resultado", choices=["ok", "fallo", "parcial"])
    tk.add_argument("--detalle")
    tk.set_defaults(fn=cmd_tarea)

    tp = sub.add_parser("tiempos", help="Donde se va el reloj: por agente, paso y bloque")
    tp.add_argument("--req")
    tp.add_argument("--json", action="store_true")
    tp.set_defaults(fn=cmd_tiempos)

    rs = sub.add_parser("resumen", help="Métricas agregadas")
    rs.add_argument("--req", help="Filtrar a un requerimiento")
    rs.add_argument("--json", action="store_true")
    rs.set_defaults(fn=cmd_resumen)

    args = ap.parse_args()
    if not args.base:
        args.base = [str(BASE_DEFAULT)]
    args.fn(args)


if __name__ == "__main__":
    main()
