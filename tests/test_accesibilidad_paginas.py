"""Mejoras de accesibilidad del 28/11/2026 en las páginas públicas."""
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parents[1] / "static"


def _leer(ruta):
    return (STATIC / ruta).read_text(encoding="utf-8")


@pytest.mark.parametrize("ruta", ["presentacion.html", "portal/estado.html", "portal/prototipos.html",
                                  "portal/investigacion.html", "portal/mapa.html"])
def test_enlace_para_ir_al_contenido(ruta):
    html = _leer(ruta)
    assert html.count('<a class="skip" href="#contenido">Ir al contenido</a>') == 1
    assert html.count('id="contenido"') == 1


def test_mapa_nombres_y_estructura():
    html = _leer("portal/mapa.html")
    assert '<svg id="graph" role="group"' in html
    assert html.count("<main ") == 1 and html.count("</main>") == 1
    assert 'id="searchInput" aria-label=' in html
    for boton in ("backBtn", "forwardBtn", "zoomInBtn", "zoomOutBtn"):
        assert f'<button id="{boton}" aria-label=' in html


def test_mapa_teclado_y_movimiento_reducido():
    js = _leer("formacion-assets/mapa.js")
    assert 'wrap.addEventListener("keydown"' in js
    assert "wrap.focus({ preventScroll: true })" in js
    assert 'closest?.("button, a, [role=button]")' in js
    assert "prefers-reduced-motion: reduce" in js
    css = _leer("formacion-assets/mapa.css")
    assert "prefers-reduced-motion:reduce" in css
    assert ".searchbox input:focus-visible" in css
