"""La barra superior tiene que entrar en un celular y «Mi cuenta» tiene que poder leerse."""
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "static" / "styles.css").read_text(encoding="utf-8")


def _celular():
    inicio = CSS.index("/* Encabezado en dos filas cortas")
    return CSS[inicio:CSS.index("/* Sugerencias: botones secundarios", inicio)]


def test_las_acciones_pasan_de_renglon_en_celular():
    bloque = _celular()
    assert "flex-wrap: wrap" in bloque and "flex-wrap: nowrap" not in bloque
    assert ".header-side::after" in bloque


def test_el_panel_de_mi_cuenta_se_ancla_al_encabezado():
    assert ".account-panel { left: auto; right: 12px; top: 100%; }" in CSS


def test_los_textos_del_panel_no_heredan_el_blanco_del_encabezado():
    assert ".app-header .account-panel p { color: var(--gris-700); }" in CSS


def test_las_tablas_de_actividad_se_desplazan_dentro_de_su_tarjeta():
    assert "#actividad-proyectos-ia, #actividad-usuarios, #admin-usuarios, #actividad-informes { overflow-x: auto; }" in CSS
