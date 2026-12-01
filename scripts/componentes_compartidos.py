#!/usr/bin/env python3
"""Qué piezas de código común usa cada prototipo (sólo lectura de los repositorios, sin red).

Los dos sitios de prototipos tienen una carpeta ``comun/`` con las mismas piezas (IA con tope, bases, trazas,
texto, visitante, normativa) y una carpeta ``apps/<slug_con_guiones_bajos>/`` por prototipo. Este script lee los
archivos ``.py`` de cada app con ``ast`` (no ejecuta nada, no importa nada) y anota, por sitio y por pieza, qué
prototipos la importan *directamente* (``from comun import ia``, ``from comun.texto import normalizar``,
``import comun.bases``). No cuenta lo que una pieza usa por dentro de otra.

El número de proyecto de cada prototipo sale de ``services.prototipos_incubadora`` (``PROTOTIPOS`` y
``PROTOTIPOS_GRUPO_B``: dirección -> módulo cambiando guiones por guiones bajos) y se cruza con el ``origen``
(«incubadora-NN») del catálogo de cada sitio; si no coinciden o falta la carpeta, se avisa y no se inventa nada.

La producción NO lee los repositorios de los sitios: lee ``services/componentes_compartidos.json``, que escribe
este script. Se corre a mano cuando cambian las apps de los sitios (o se enlaza un prototipo nuevo):

    python scripts/componentes_compartidos.py            # reescribe el JSON
    python scripts/componentes_compartidos.py --check    # sólo compara; sale con 1 si el JSON quedó viejo

Las rutas de los sitios se pueden cambiar con --sitio-a / --sitio-b (por defecto, las del servidor de pruebas).
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "services" / "componentes_compartidos.json"


def tabla_de(nombre: str) -> dict[int, str]:
    """Una tabla de ``services/prototipos_incubadora.py``, leída sin importar el módulo (que pide la configuración)."""
    arbol = ast.parse((RAIZ / "services" / "prototipos_incubadora.py").read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.AnnAssign) and getattr(nodo.target, "id", "") == nombre and nodo.value is not None:
            return ast.literal_eval(nodo.value)
    raise SystemExit(f"No encuentro {nombre} en services/prototipos_incubadora.py")


SITIOS = {
    "sitio_a": (Path("/home/proyectos"), "PROTOTIPOS"),
    "sitio_b": (Path("/home/proyectosgrupo_b"), "PROTOTIPOS_GRUPO_B"),
}
FORMATO = 1


def piezas_de(carpeta: Path) -> set[str]:
    """Piezas que ofrece ``comun/``: un archivo .py por pieza (sin ``__init__``)."""
    return {p.stem for p in (carpeta / "comun").glob("*.py") if p.stem != "__init__"}


def importa(archivo: Path, piezas: set[str]) -> set[str]:
    """Piezas de ``comun`` que importa un archivo, leyendo su árbol sintáctico."""
    try:
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()
    usadas: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            partes = nodo.module.split(".")
            if partes[0] != "comun":
                continue
            if len(partes) > 1:
                usadas.add(partes[1])
            else:
                usadas.update(a.name for a in nodo.names)
        elif isinstance(nodo, ast.Import):
            for a in nodo.names:
                partes = a.name.split(".")
                if partes[0] == "comun" and len(partes) > 1:
                    usadas.add(partes[1])
    return usadas & piezas


def origenes(carpeta: Path) -> dict[str, str]:
    """slug -> «incubadora-NN» del catálogo del sitio (para cruzar con la tabla de Gov4Action)."""
    try:
        arbol = ast.parse((carpeta / "catalogo.py").read_text(encoding="utf-8"))
        for nodo in arbol.body:
            if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", "") == "FICHAS":
                return {f["slug"]: str(f.get("origen", "")) for f in ast.literal_eval(nodo.value)}
    except (OSError, SyntaxError, ValueError, KeyError):
        pass
    return {}


def analizar(carpeta: Path, tabla: dict[int, str]) -> tuple[dict, list[str]]:
    """Datos de un sitio y las advertencias (carpeta que falta, origen que no coincide)."""
    avisos: list[str] = []
    piezas = piezas_de(carpeta)
    ficha_origen = origenes(carpeta)
    por_pieza: dict[str, list[int]] = {p: [] for p in sorted(piezas)}
    sin_carpeta: list[int] = []
    por_proyecto: dict[str, list[str]] = {}
    for pid, slug in sorted(tabla.items()):
        app = carpeta / "apps" / slug.replace("-", "_")
        if not app.is_dir():
            sin_carpeta.append(pid)
            avisos.append(f"proyecto {pid}: no hay carpeta {app}")
            continue
        origen = ficha_origen.get(slug)
        if origen is not None and origen != f"incubadora-{pid}":
            avisos.append(f"proyecto {pid}: el catálogo dice {origen} para {slug}")
        usadas: set[str] = set()
        for archivo in sorted(app.rglob("*.py")):
            usadas |= importa(archivo, piezas)
        por_proyecto[str(pid)] = sorted(usadas)
        for pieza in usadas:
            por_pieza[pieza].append(pid)
    return ({"total": len(tabla) - len(sin_carpeta),
             "piezas": {p: {"cantidad": len(ids), "ids": ids} for p, ids in por_pieza.items()},
             "por_proyecto": por_proyecto,
             "sin_carpeta": sin_carpeta}, avisos)


def construir(rutas: dict[str, Path]) -> tuple[dict, list[str]]:
    sitios, avisos = {}, []
    for clave, (_, nombre_tabla) in SITIOS.items():
        sitios[clave], av = analizar(rutas[clave], tabla_de(nombre_tabla))
        avisos += [f"{clave}: {a}" for a in av]
    return {"formato": FORMATO, "origen": "scripts/componentes_compartidos.py", "sitios": sitios}, avisos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sitio-a", type=Path, default=SITIOS["sitio_a"][0])
    ap.add_argument("--sitio-b", type=Path, default=SITIOS["sitio_b"][0])
    ap.add_argument("--salida", type=Path, default=SALIDA)
    ap.add_argument("--check", action="store_true", help="no escribe: sale con 1 si el JSON no coincide")
    args = ap.parse_args(argv)
    datos, avisos = construir({"sitio_a": args.sitio_a, "sitio_b": args.sitio_b})
    texto = json.dumps(datos, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    for a in avisos:
        print("AVISO", a, file=sys.stderr)
    if args.check:
        actual = args.salida.read_text(encoding="utf-8") if args.salida.exists() else ""
        if actual != texto:
            print("El JSON está desactualizado: corré scripts/componentes_compartidos.py", file=sys.stderr)
            return 1
        print("El JSON coincide con los sitios.")
        return 0
    args.salida.write_text(texto, encoding="utf-8")
    for clave, s in datos["sitios"].items():
        print(clave, f"({s['total']} prototipos):", ", ".join(f"{p}={v['cantidad']}" for p, v in s["piezas"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
