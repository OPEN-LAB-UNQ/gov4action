"""Conexiones: las piezas de código común que usan los prototipos (1/12/2026).

El JSON lo escribe scripts/componentes_compartidos.py leyendo los sitios de prototipos; la producción sólo lee el JSON.
«Comparten código» no es «comparten datos»: los textos no pueden prometer más que eso.
"""
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from services import conexiones_codigo_texto as ct
from services import prototipos_incubadora as pi

RAIZ = Path(__file__).resolve().parent.parent
JSON = RAIZ / "services" / "componentes_compartidos.json"
PIEZAS_DEL_SITIO = {"bases", "ia", "normativa", "texto", "trazas", "visitante"}


def _script():
    spec = importlib.util.spec_from_file_location("componentes_compartidos", RAIZ / "scripts" / "componentes_compartidos.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _p(i):
    return SimpleNamespace(id=i, titulo="")


def test_el_json_tiene_el_formato_esperado():
    datos = json.loads(JSON.read_text(encoding="utf-8"))
    assert datos["formato"] == 1 and set(datos["sitios"]) == {"sitio_a", "sitio_b"}
    tablas = {"sitio_a": pi.PROTOTIPOS, "sitio_b": pi.PROTOTIPOS_GRUPO_B}
    for clave, sitio in datos["sitios"].items():
        assert set(sitio["piezas"]) == PIEZAS_DEL_SITIO
        assert sitio["total"] + len(sitio["sin_carpeta"]) == len(tablas[clave])
        for nombre, pieza in sitio["piezas"].items():
            assert pieza["cantidad"] == len(pieza["ids"]) == len(set(pieza["ids"])), nombre
            assert set(pieza["ids"]) <= set(tablas[clave]), nombre  # sólo proyectos con prototipo enlazado
        assert set(map(int, sitio["por_proyecto"])) <= set(tablas[clave])
        # lo que dice cada pieza y lo que dice cada proyecto es lo mismo, dicho de dos maneras
        for nombre, pieza in sitio["piezas"].items():
            assert sorted(pieza["ids"]) == sorted(int(i) for i, usadas in sitio["por_proyecto"].items() if nombre in usadas)


def test_el_json_coincide_con_lo_que_detecta_el_script():
    """Sólo corre donde están los dos sitios (el servidor de pruebas). Tolera ids que ya no existen en la tabla:
    se compara lo que el JSON afirma contra lo que el script detecta hoy, no al revés."""
    script = _script()
    if not all((ruta / "comun").is_dir() for ruta, _ in script.SITIOS.values()):
        pytest.skip("los sitios de prototipos no están en esta máquina")
    hoy, _ = script.construir({clave: ruta for clave, (ruta, _) in script.SITIOS.items()})
    guardado = json.loads(JSON.read_text(encoding="utf-8"))
    for clave, sitio in guardado["sitios"].items():
        for nombre, pieza in sitio["piezas"].items():
            detectado = set(hoy["sitios"][clave]["piezas"].get(nombre, {}).get("ids", []))
            assert set(pieza["ids"]) <= detectado | set(sitio["sin_carpeta"]), (clave, nombre)


def _sitio_falso(tmp_path, apps):
    (tmp_path / "comun").mkdir()
    for pieza in ("ia", "bases", "texto"):
        (tmp_path / "comun" / f"{pieza}.py").write_text("", encoding="utf-8")
    (tmp_path / "comun" / "__init__.py").write_text("", encoding="utf-8")
    for app, archivos in apps.items():
        carpeta = tmp_path / "apps" / app
        carpeta.mkdir(parents=True)
        for nombre, fuente in archivos.items():
            (carpeta / nombre).write_text(fuente, encoding="utf-8")
    return tmp_path


def test_el_script_lee_importaciones_sin_ejecutar_nada(tmp_path):
    script = _script()
    sitio = _sitio_falso(tmp_path, {
        "uno_dos": {"__init__.py": "from comun import ia, bases\n", "reglas.py": "from comun.texto import normalizar\n"},
        "tres": {"__init__.py": "import comun.ia\nraise SystemExit('no se ejecuta')\n"},
        "cuatro": {"__init__.py": "def f():\n    from comun import texto\n", "roto.py": "def (:\n"},
        "cinco": {"__init__.py": "from otra import ia\nfrom . import comun\n"},
    })
    tabla = {1: "uno-dos", 2: "tres", 3: "cuatro", 4: "cinco", 5: "no-existe"}
    datos, avisos = script.analizar(sitio, tabla)
    assert datos["piezas"]["ia"]["ids"] == [1, 2]
    assert datos["piezas"]["texto"]["ids"] == [1, 3]
    assert datos["piezas"]["bases"]["ids"] == [1]
    assert datos["por_proyecto"]["4"] == []  # no importa de comun: no usa nada
    assert datos["sin_carpeta"] == [5] and datos["total"] == 4
    assert any("proyecto 5" in a for a in avisos)


def test_conexiones_suma_las_piezas_de_codigo_de_los_dos_sitios():
    r = pi.conexiones([_p(66), _p(72), _p(81), _p(84), _p(999)])
    codigo = {c["clave"]: c for c in r["componentes"] if c.get("tipo") == "codigo"}
    assert {"ia", "trazas", "bases", "visitante"} <= set(codigo)
    ia = codigo["ia"]
    assert ia["nombre"] == "Propuestas de la IA que las reglas verifican"
    assert [c["id"] for c in ia["casos"]] == [66, 72, 81, 84]  # primero el sitio de proyectos, después el otro
    assert ia["cantidad"] == 4 and ia["total"] == 4 and ia["compartido_por"] == "4 de 4 prototipos"
    assert ia["casos"][0]["url"].startswith(pi.SITIO + "/") and ia["casos"][2]["url"].startswith(pi.SITIO_GRUPO_B + "/")
    assert r["aviso_codigo"] == ct.AVISO_CODIGO and "no que compartan datos" in r["aviso_codigo"]
    # los componentes escritos a mano siguen, con su forma de siempre
    assert any(c["nombre"] == "Una sola base de normas" and "tipo" not in c for c in r["componentes"])


def test_el_recuento_respeta_lo_que_la_persona_puede_ver():
    r = pi.conexiones([_p(60), _p(61), _p(66)])
    texto = {c["clave"]: c for c in r["componentes"] if c.get("tipo") == "codigo"}["texto"]
    detectado = json.loads(JSON.read_text(encoding="utf-8"))["sitios"]
    esperados = {i for s in detectado.values() for i in s["piezas"]["texto"]["ids"]} & {60, 61, 66}
    assert len(esperados) >= 2
    assert {c["id"] for c in texto["casos"]} == esperados and texto["total"] == 3
    # con un solo prototipo visible no hay nada que comparta con otro
    assert [c for c in pi.conexiones([_p(66)])["componentes"] if c.get("tipo") == "codigo"] == []
    assert "aviso_codigo" not in pi.conexiones([_p(66)])


def test_sin_el_json_no_se_rompe(monkeypatch):
    monkeypatch.setattr(pi, "ARCHIVO_COMPARTIDOS", RAIZ / "no-esta.json")
    pi._compartidos.cache_clear()
    try:
        r = pi.conexiones([_p(66), _p(72), _p(81)])
        assert all(c.get("tipo") != "codigo" for c in r["componentes"]) and "aviso_codigo" not in r
    finally:
        pi._compartidos.cache_clear()


def test_las_piezas_con_texto_existen_en_el_json():
    datos = json.loads(JSON.read_text(encoding="utf-8"))
    for sitio in datos["sitios"].values():
        assert set(ct.PIEZAS) <= set(sitio["piezas"])
    assert "normativa" not in ct.PIEZAS  # ya la cuenta, a mano, «Una sola base de normas»


PROHIBIDAS = ("grupo_b", "econom", "ministerio", "datos reales", "api", "json", "sqlite", "token", "endpoint", "backend",
              "módulo", "repositorio", "framework")


def test_los_textos_no_usan_jerga_ni_prometen_datos_compartidos():
    textos = [ct.AVISO_CODIGO] + [t for par in ct.PIEZAS.values() for t in par]
    for texto in textos:
        bajo = texto.lower()
        for palabra in PROHIBIDAS:
            assert not re.search(rf"\b{re.escape(palabra)}", bajo), (palabra, texto)
        assert "comparten datos" not in bajo or "no que compartan datos" in bajo
    assert all(len(t) <= 330 for _, t in ct.PIEZAS.values())
    assert "ficticio" in pi.AVISO_CONEXIONES or "ficticios" in pi.AVISO_CONEXIONES


def test_los_archivos_nuevos_no_traen_nombres_del_area():
    for archivo in (JSON, RAIZ / "services" / "conexiones_codigo_texto.py", RAIZ / "tests" / "conexiones_prototipos_ui.cjs"):
        fuente = archivo.read_text(encoding="utf-8").lower()
        assert not any(p in fuente for p in ("grupo_b", "econom", "ministerio")), archivo.name
