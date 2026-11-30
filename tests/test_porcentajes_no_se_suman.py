"""Una variación en porcentaje no se suma: ni en la lectura con IA ni en la revisión de lectura.

Caso real (28/11/2026): en un cuadro de ingresos con columnas «Variación anual %», la relación «total = suma de sus
filas» se aplicaba también a los porcentajes y daba tres señales altas falsas. En un cuadro de un PDF, «Total v.ia. %»
se tomaba como total de las columnas de importes y marcaba todas las filas.
"""
from services import lector_mapa as lm
from services import ocr_local


def _cuadro():
    """Total = suma de dos partes, con importes (G, H, J), variación en % (I) y participación en % (K)."""
    celdas = {"B1": "En millones de pesos", "G3": "Dato mensual", "I3": "Variación anual", "K3": "Participación",
              "G4": 2026.0, "H4": 2025.0, "I4": "%", "J4": "$", "K4": "%"}
    for f, (g, h, k) in {5: (30.0, 20.0, 100.0), 6: (10.0, 5.0, 33.3), 7: (20.0, 15.0, 66.7)}.items():
        celdas.update({f"G{f}": g, f"H{f}": h, f"I{f}": round(g / h - 1, 6), f"J{f}": g - h, f"K{f}": k})
    return celdas


def _por_columnas(columnas="GHIJK"):
    return dict(tipo="filas", destino=5, expresion="6 + 7", columnas=list(columnas))


def test_la_suma_por_filas_saltea_la_variacion_en_porcentaje():
    v = lm.verificar(_por_columnas(), _cuadro())
    assert v["estado"] == "confirmada" and v["fallas"] == []
    assert v["aplicaciones"] == 4 and "I5" not in v["zona"]


def test_la_participacion_y_la_variacion_en_pesos_se_siguen_controlando():
    celdas = dict(_cuadro(), J6=9.0, K7=60.0)
    assert sorted(f["celda"] for f in lm.verificar(_por_columnas(), celdas)["fallas"]) == ["J5", "K5"]


def test_la_columna_derecha_de_un_grupo_combinado_hereda_el_rotulo():
    celdas = dict(_cuadro(), I3=None, H3="Variación anual", G3="Dato mensual")
    del celdas["I3"]
    assert lm._es_variacion_porcentual(celdas, "I", 5)
    assert not lm._es_variacion_porcentual(celdas, "G", 5)


def test_rotulos_de_variacion():
    for rotulo in ("Total v.ia. %", "Var. %", "Variación porcentual", "% i.a.", "Crecimiento %"):
        assert lm._es_variacion_porcentual({"A1": rotulo, "A2": 1.0}, "A", 2), rotulo
    for rotulo in ("Participación %", "Incidencia en la variación (%)", "Variación (millones)", "%", "Variables %"):
        assert not lm._es_variacion_porcentual({"A1": rotulo, "A2": 1.0}, "A", 2), rotulo


def test_las_marcas_de_sin_dato_no_son_rotulos():
    celdas = {"A1": "Var. %", "A2": 1.0, "A3": "s/d", "A4": "-", "A5": 2.0}
    assert lm._es_variacion_porcentual(celdas, "A", 5)


def test_una_razon_puede_dar_una_variacion():
    rel = dict(tipo="columnas", destino="I", expresion="G / H - 1", filas=[5, 7])
    v = lm.verificar(rel, _cuadro())
    assert v["aplicaciones"] == 3 and v["estado"] == "confirmada"


def test_una_suma_entre_columnas_no_usa_variaciones():
    rel = dict(tipo="columnas", destino="J", expresion="G + I", filas=[5, 7])
    assert lm.verificar(rel, _cuadro())["aplicaciones"] == 0


def test_una_variacion_negativa_no_es_senal_de_plausibilidad():
    celdas = {"A1": "Var. %", "B1": "Monto", **{f"A{f}": -1.0 for f in range(2, 8)}, **{f"B{f}": -1.0 for f in range(2, 8)}}
    v = lm.verificar(dict(tipo="positivo", columnas=["A", "B"], filas=[2, 7]), celdas)
    assert v["aplicaciones"] == 6 and {c[0] for c in v["zona"]} == {"B"}


ENCABEZADO = ["Período", "Total (millones)", "PP (millones)", "MOA (millones)", "Total v.ia. %", "PP v.ia. %"]


def test_la_revision_de_lectura_no_suma_importes_contra_un_total_en_porcentaje():
    filas = [["Enero", "30", "10", "20", "9,3", "-5,7"], ["Febrero", "32", "11", "21", "10,6", "13,1"]]
    assert not [d for d in ocr_local.celdas_dudosas(ENCABEZADO, filas) if d["motivo"].startswith("No suma")]


def test_la_revision_de_lectura_sigue_marcando_un_total_de_importes_que_no_suma():
    filas = [["Enero", "10", "20", "30"], ["Febrero", "11", "21", "99"]]
    marcas = ocr_local.celdas_dudosas(["Período", "PP", "MOA", "Total"], filas)
    assert [(d["fila"], d["columna"]) for d in marcas if d["motivo"].startswith("No suma")] == [(1, 3)]
