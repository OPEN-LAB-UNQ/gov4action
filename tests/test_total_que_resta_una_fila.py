"""Un resultado que resta una de sus filas no es un total que no cierra.

Origen: control del 28/11/2026. «Resultado según Programa» = resultado − recursos extraordinarios + una medida
cautelar; en los meses sin recursos extraordinarios parecía una suma simple y el único mes con importe salía
señalado con prioridad alta.
"""
from openpyxl import Workbook

from tests.test_controles_tabulares import analizar_libro

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago"]
PRIMARIO = [3125.7, 2980.4, 3411.9, 2875.3, 3050.8, 3302.2, 2790.6, 3188.1]
INTERESES = [2020.5, 1750.1, 2210.7, 1630.9, 1895.4, 2101.3, 1540.2, 1999.9]
CAUTELAR = [59.4, 61.2, 58.7, 63.5, 60.1, 62.8, 57.9, 64.3]


def _libro(extra, ajuste=None):
    w = Workbook()
    s = w.active
    s.title = "Mensual"
    s.append(["Resultado según programa, en millones"])
    s.append(["Concepto", *MESES])
    financiero = [round(p - i, 1) for p, i in zip(PRIMARIO, INTERESES)]
    programa = [round(p - e + c, 1) for p, e, c in zip(PRIMARIO, extra, CAUTELAR)]
    for nombre, fila in (("Intereses netos", INTERESES), ("Resultado financiero", financiero),
                         ("Recursos extraordinarios", extra), ("Cumplimiento de medida cautelar", CAUTELAR),
                         ("Resultado según programa", programa)):
        s.append([nombre, *fila])
    if ajuste:
        ajuste(s)
    return w


def _por_regla(hs, regla):
    return [h for h in hs if h["evidencia"]["regla"] == regla]


def test_el_resultado_que_resta_una_fila_no_sale_como_diferencia():
    extra = [1039.9, 0, 0, 0, 0, 0, 0, 0]
    hs = analizar_libro(_libro(extra))
    assert not _por_regla(hs, "total_sin_rotulo_no_cierra")
    notas = _por_regla(hs, "total_cierra_restando_fila")
    assert [h["evidencia"]["celda"] for h in notas] == ["B7"]
    assert notas[0]["evidencia"]["naturaleza"] == "contexto"
    assert notas[0]["evidencia"]["fila_que_se_resta"] == "Recursos extraordinarios"


def test_una_diferencia_que_no_es_la_resta_se_sigue_senalando():
    extra = [1039.9, 0, 0, 0, 0, 0, 0, 0]
    hs = analizar_libro(_libro(extra, lambda s: s.__setitem__("D7", round(s["D7"].value + 120.0, 1))))
    senales = _por_regla(hs, "total_sin_rotulo_no_cierra")
    assert "D7" in [h["evidencia"]["celda"] for h in senales]


def test_si_la_fila_se_suma_en_otras_columnas_la_resta_no_se_acepta():
    def mal(s):
        # Columnas donde la fila se suma con importe y una sola donde quedó restada: es una diferencia.
        for k, col in enumerate("BCDEFGHI"):
            e = 500.0 + k
            s[f"{col}5"] = e
            signo = -1 if col == "D" else 1
            s[f"{col}7"] = round(s[f"{col}3"].value + s[f"{col}4"].value + signo * e + s[f"{col}6"].value, 1)

    hs = analizar_libro(_libro([0] * 8, mal))
    assert not _por_regla(hs, "total_cierra_restando_fila")
    assert "D7" in [h["evidencia"]["celda"] for h in _por_regla(hs, "total_sin_rotulo_no_cierra")]


def test_una_diferencia_en_otro_mes_no_reabre_la_columna_que_resta():
    extra = [1039.9, 0, 0, 0, 0, 0, 0, 0]
    hs = analizar_libro(_libro(extra, lambda s: s.__setitem__("D7", round(s["D7"].value + 120.0, 1))))
    assert [h["evidencia"]["celda"] for h in _por_regla(hs, "total_sin_rotulo_no_cierra")] == ["D7"]


def test_una_diferencia_chica_en_la_columna_que_resta_se_senala():
    extra = [1039.9, 0, 0, 0, 0, 0, 0, 0]
    hs = analizar_libro(_libro(extra, lambda s: s.__setitem__("B7", round(s["B7"].value + 3.0, 1))))
    assert not _por_regla(hs, "total_cierra_restando_fila")
    assert "B7" in [h["evidencia"]["celda"] for h in _por_regla(hs, "total_sin_rotulo_no_cierra")]


def test_la_nota_se_cuenta_en_lenguaje_llano():
    from services.reportes import lenguaje_llano

    nota = _por_regla(analizar_libro(_libro([1039.9, 0, 0, 0, 0, 0, 0, 0])), "total_cierra_restando_fila")[0]
    frase = lenguaje_llano.resumen_llano(nota)
    assert "B7" in frase and "Recursos extraordinarios" in frase and "se resta" in frase
