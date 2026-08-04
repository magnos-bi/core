#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generar_subagentes.py — convierte el tier de cada agente en CONFIGURACIÓN, no en prosa.

Por qué existe
--------------
El ADR-001 asigna un modelo a cada agente en el frontmatter de su `.md`
(`model: sonnet`, `escalation: [opus]`). Pero esos ficheros son documentación del
framework: Claude Code no los conoce, así que **nadie aplicaba el tier**. En la
práctica todo corría al modelo de la sesión — la configuración más cara posible y
la que menos enseña, porque la escalera de escalada nunca se ejercitaba.

Este script genera `<repo>/.claude/agents/<nombre>.md`, que Claude Code SÍ lee, con
el `model` tomado del agente real. Cada fichero generado es un **envoltorio fino**:
su cuerpo manda leer el `.md` del framework por ruta absoluta. Así no se duplica
una línea de instrucciones y no puede haber deriva entre las dos copias — el
problema clásico de "lo cambié en un sitio y no en el otro".

Uso
---
  py generar_subagentes.py <repo destino>        # p.ej. .../requerimientos
  py generar_subagentes.py <repo destino> --check  # solo comprueba si están al día

Exit: 0 si todo generado/al día; 1 con --check si algo está desactualizado.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AGENTES = AQUI.parent / "03_agentes"
TIERS_VALIDOS = {"haiku", "sonnet", "opus", "fable"}

# El ORQUESTADOR no se registra como subagente: es la sesion principal, la que
# habla con el humano. Lanzarlo aislado seria un coordinador que no puede
# preguntar nada, y su trabajo incluye pararse en los gates humanos. Su tier
# se elige en la sesion (/model), no aqui.
NO_SUBAGENTE = ("orquestador",)


def frontmatter(texto):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", texto, re.S)
    if not m:
        return {}, texto
    fm = {}
    for ln in m.group(1).splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            # se recorta el comentario en linea: escalation: [] # no escala...
            fm[k.strip()] = v.split("#")[0].strip()
    return fm, texto[m.end():]


def primera_frase(cuerpo):
    """Deriva una descripción USABLE: una frase completa, no un corte a media frase.

    Prefiere terminar en un punto/dos-puntos; si no lo hay en un rango razonable,
    corta en frontera de palabra. Antes truncaba a 200 chars a pelo y salían
    descripciones cortadas ('…de la base de origen antes de') — lo cazó el Curador
    auditando fabric-stack.
    """
    bloque = []
    for ln in cuerpo.splitlines():
        s = ln.strip()
        if not s or s[0] in "#>|" or s.startswith("---"):
            if bloque:          # fin del primer bloque de prosa
                break
            continue            # aún no ha empezado: saltar cabeceras/blancos
        s = re.sub(r"^[-*]\s+", "", s)     # quitar viñeta si la hay
        bloque.append(s)
    txt = re.sub(r"[*`\[\]]", "", " ".join(bloque))
    txt = re.sub(r"\s+", " ", txt).strip()
    if not txt:
        return ""
    # Cierra en PUNTO, no en dos-puntos: un ':' suele ser interno ('Título: def')
    # y cortar ahí deja la descripción colgando ('...se confunden siempre:').
    m = re.search(r"^(.{40,300}?\.)(\s|$)", txt + " ")     # primera frase completa
    if m:
        return m.group(1).strip()
    return txt if len(txt) <= 300 else txt[:300].rsplit(" ", 1)[0] + "…"


def yaml_escalar(txt):
    """Devuelve el texto como escalar YAML de doble comilla, SIEMPRE entrecomillado.

    Sin comillas, una descripcion con ': ' (dos puntos + espacio) rompe el parseo
    del frontmatter y el agente carga con metadata VACIA -- se pierde el tier del
    ADR-001 y no avisa nadie. Lo cazo `claude plugin validate`, no la
    autocomprobacion de este script (que solo miraba que las claves existieran).
    """
    return '"' + txt.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", help="Repo donde crear .claude/agents/")
    ap.add_argument("--origen", metavar="DIR",
                    help="Carpeta con los .md de agentes (default: los de req-bi en "
                         "pbi-stack/agente/03_agentes)")
    ap.add_argument("--extra", metavar="DIR", action="append", default=None,
                    help="Carpetas de agentes TRANSVERSALES que se registran en TODOS los "
                         "repos (default: core/_transversal/agentes, donde vive el cronista). Conservan su "
                         "nombre sin prefijo, porque son los mismos en todas partes.")
    ap.add_argument("--prefijo", default="req",
                    help="Prefijo del nombre del subagente (req, aud, cog...). Evita "
                         "colisiones entre frameworks que comparten repo.")
    ap.add_argument("--check", action="store_true",
                    help="No escribe: solo informa de lo que falta o está desactualizado")
    ap.add_argument("--inline", action="store_true",
                    help="Emite la doctrina COMPLETA inline (plugin: agents nativos), no un "
                         "puntero. CANON-STRUCT-002/006.")
    ap.add_argument("--dir", default=".claude/agents",
                    help="Subcarpeta de salida relativa al repo (default .claude/agents; "
                         "para plugin usar: agents)")
    args = ap.parse_args()

    destino = Path(args.repo).resolve() / args.dir
    if not args.check:
        destino.mkdir(parents=True, exist_ok=True)

    desactualizados, hechos = [], 0
    origen = Path(args.origen).resolve() if args.origen else AGENTES
    if not origen.is_dir():
        sys.exit(f"No existe la carpeta de agentes {origen}")
    fuentes = [(origen, args.prefijo)]
    # Default de transversales: core/_transversal/agentes (este script vive en core/scripts).
    for e in (args.extra or [Path(__file__).resolve().parents[1] / "_transversal" / "agentes"]):
        d = Path(e).resolve()
        if d.is_dir():
            fuentes.append((d, None))       # None = sin prefijo: es transversal

    for origen_actual, pref in fuentes:
      for src in sorted(origen_actual.glob("*.md")):
          texto = src.read_text(encoding="utf-8")
          fm, cuerpo = frontmatter(texto)
          tier = (fm.get("model") or "").lower()
          if tier not in TIERS_VALIDOS:
              if not args.check:
                  print(f"  (salto {src.name}: model='{tier or 'sin declarar'}' no es un tier "
                        "de subagente — script/none se ejecutan por bash, no por Agent)")
              continue

          if any(x in src.stem.lower() for x in NO_SUBAGENTE):
              if not args.check:
                  print(f"  (salto {src.name}: el orquestador ES la sesion principal, "
                        "no un subagente — su tier se elige con /model)")
              continue

          base_slug = re.sub(r"[^a-z0-9]+", "-", src.stem.lower()).strip("-")
          slug = f"{pref}-{base_slug}" if pref else base_slug
          esc = fm.get("escalation", "")
          # Si la fuente declara su propia description en el frontmatter, se respeta
          # (el autor sabe mejor que una heurística); si no, se deriva una frase completa.
          desc = fm.get("description") or primera_frase(cuerpo)
          # radio de daño (candidato del Canon, patrón de odoo-req): si la fuente
          # declara tools:, viaja al frontmatter generado; sin declarar, no se emite.
          tools_linea = f"tools: {fm['tools']}\n" if fm.get("tools") else ""
          # skills: (campo oficial, soportado en plugins) — precarga reglas/knowledge en
          # el contexto del agente al arrancar. Si la fuente lo declara, viaja verbatim.
          skills_linea = f"skills: {fm['skills']}\n" if fm.get("skills") else ""

          contenido = f"""---
name: {slug}
description: {yaml_escalar(desc)}
{tools_linea}{skills_linea}model: {tier}
---

# {src.stem} (tier {tier}{f' · escala a {esc}' if esc else ''})

Tus instrucciones completas están en el framework, no aquí. **Léelas antes de
actuar** y síguelas al pie de la letra:

    {src.as_posix()}

Este fichero solo existe para que Claude Code aplique tu tier del ADR-001
(`model: {tier}`) de forma automática, sin que el orquestador tenga que acordarse.
No se duplican instrucciones a propósito: la única fuente de verdad es el `.md`
del framework, así que no puede haber deriva entre las dos copias.

Antes de mutar nada, recuerda los candados de máquina (P42): el onboarding
(Candado C) bloquea toda escritura si el recibo no está completo, la telemetría
exige `--patron Pxx` para registrar un fix (Candado A), y el reloj se abre y se
cierra por tarea (P82).
"""
          if args.inline:
              contenido = f"""---
name: {slug}
description: {yaml_escalar(desc)}
{tools_linea}{skills_linea}model: {tier}
---

{cuerpo.strip()}
"""
          fichero = destino / f"{slug}.md"
          nuevo = hashlib.sha256(contenido.encode("utf-8")).hexdigest()
          viejo = (hashlib.sha256(fichero.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
                   if fichero.exists() else None)
          if nuevo != viejo:
              desactualizados.append(slug)
              if not args.check:
                  fichero.write_text(contenido, encoding="utf-8")
          hechos += 1
          if not args.check:
              print(f"  {slug:34s} model={tier}{'  (escala ' + esc + ')' if esc else ''}")

    # Autocomprobacion: el generador VERIFICA lo que escribe. Un frontmatter
    # sangrado, o al que le falte una clave del runtime, no registra NADA -- y eso
    # no se ve leyendo el generador, solo abriendo la salida. Paso el fallo dos
    # veces el mismo dia por generar en lote sin mirar una muestra.
    if not args.check:
        malos = []
        for f in sorted(destino.glob("*.md")):
            lns = f.read_text(encoding="utf-8").splitlines()
            if not lns or lns[0].rstrip() != "---":
                malos.append(f"{f.name}: no empieza por --- en la linea 1")
                continue
            try:
                cierre_fm = lns.index("---", 1)
            except ValueError:
                malos.append(f"{f.name}: frontmatter sin cerrar")
                continue
            fm = lns[1:cierre_fm]
            if any(l != l.lstrip() for l in fm if l.strip()):
                malos.append(f"{f.name}: frontmatter SANGRADO, el runtime no lo parsea")
            claves = {l.split(":", 1)[0].strip() for l in fm if ":" in l}
            faltan = {"name", "description", "model"} - claves
            if faltan:
                malos.append(f"{f.name}: faltan claves {sorted(faltan)}")
            # El frontmatter tiene que PARSEAR como YAML, no solo "tener las claves".
            # Un valor sin comillas con ': ' dentro (muy comun en las descripciones)
            # revienta el parseo y el agente carga con metadata VACIA, en silencio:
            # se pierde el tier del ADR-001 y nadie avisa. Lo caza `claude plugin
            # validate`; aqui se comprueba antes de escribir.
            for l in fm:
                if ":" not in l:
                    continue
                valor = l.split(":", 1)[1].strip()
                if (": " in valor and not (valor.startswith(('"', "'", "["))
                                           and valor.endswith(('"', "'", "]")))):
                    malos.append(f"{f.name}: valor YAML sin comillas con ': ' dentro "
                                 f"-> {l.split(':', 1)[0].strip()} (romperia el parseo)")
        if malos:
            print(chr(10) + "SALIDA INVALIDA. Estos ficheros no registrarian nada:")
            for m in malos:
                print("  X " + m)
            return 1
        print(f"  verificados {len(list(destino.glob(chr(42) + chr(46) + chr(109) + chr(100))))}  ficheros: frontmatter al margen, con name/description/model")
    if args.check:
        if desactualizados:
            print(f"DESACTUALIZADOS ({len(desactualizados)}): {', '.join(desactualizados)}")
            print("Ejecuta: py generar_subagentes.py <repo>")
            return 1
        print(f"subagentes al día ({hechos})")
        return 0
    print(f"\n{hechos} subagentes en {destino}")
    print("El tier del ADR-001 pasa a ser configuración: Claude Code lo aplica solo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
