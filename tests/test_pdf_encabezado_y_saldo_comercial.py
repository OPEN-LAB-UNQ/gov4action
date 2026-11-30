"""Cuadros de PDF cuyo borde sólo encierra los datos, y control «Saldo = Exportaciones − Importaciones».

Origen: control del 28/11/2026 con un informe de comercio exterior. El lector tomaba una fila del medio
como encabezado y apartaba las anteriores como notas; y un saldo mal escrito no se detectaba.
"""
import io

import pytest

from services import ocr_local
from tests.test_cobertura_declarada import _planos

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre"]
EXPO = [5915, 6140, 6642, 6674, 7095, 7275, 7761, 7903, 8128, 7963]
IMPO = [5753, 5864, 6019, 6460, 6488, 6396, 6854, 6463, 7191, 7150]


def _miles(v):
    return f"{v:,}".replace(",", ".")


def _pdf_con_bordes(encabezado=True, columnas_con_lineas=True, subtitulo=True):
    from reportlab.pdfgen import canvas

    salida = io.BytesIO()
    c = canvas.Canvas(salida, pagesize=(595, 842))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(60, 800, "Cuadro 1. Intercambio comercial de bienes, en millones")
    if subtitulo:
        c.drawString(60, 787, "Enero-octubre 2026")
    x = [60, 150, 260, 370, 480]
    if encabezado:
        c.setFont("Helvetica", 9)
        for i, rotulo in enumerate(["Período", "Exportaciones", "Importaciones", "Saldo"]):
            c.drawString(x[i] + 8, 755, rotulo)
    arriba, alto = 745, 16
    c.setFont("Helvetica", 9)
    for k, mes in enumerate(MESES):
        y = arriba - (k + 1) * alto + 5
        for i, valor in enumerate([mes, _miles(EXPO[k]), _miles(IMPO[k]), _miles(EXPO[k] - IMPO[k])]):
            c.drawString(x[i] + 8, y, valor)
    for k in range(len(MESES) + 1):
        c.line(x[0], arriba - k * alto, x[-1], arriba - k * alto)
    for borde in (x if columnas_con_lineas else [x[0], x[-1]]):
        c.line(borde, arriba, borde, arriba - len(MESES) * alto)
    c.save()
    return salida.getvalue()


def _tabla(contenido):
    r = ocr_local.extraer("comercio.pdf", contenido)
    return r["paginas"][0]["tablas"][0] if "paginas" in r else r["pages"][0]["tablas"][0]


def test_cuadro_que_empieza_en_datos_conserva_todas_las_filas_y_toma_el_encabezado_de_arriba():
    t = _tabla(_pdf_con_bordes())
    assert [f[0] for f in t["filas"]] == MESES
    assert [n.split(" · ")[-1] for n in t["encabezado"]] == ["Período", "Exportaciones", "Importaciones", "Saldo"]
    assert not t["notas"]


def test_nombres_tomados_de_arriba_del_cuadro_sin_el_titulo():
    import pdfplumber

    with pdfplumber.open(io.BytesIO(_pdf_con_bordes())) as pdf:
        pagina = pdf.pages[0]
        cuadro = pagina.find_tables({"vertical_strategy": "lines", "horizontal_strategy": "lines"})[0]
        nombres = ocr_local._encabezado_sobre_el_cuadro(pagina, cuadro)
    assert nombres == ["Período", "Exportaciones", "Importaciones", "Saldo"]


def test_cuadro_sin_encabezado_no_usa_una_fila_de_datos_como_nombres():
    t = _tabla(_pdf_con_bordes(encabezado=False, subtitulo=False))
    assert [f[0] for f in t["filas"]] == MESES
    assert not any(ch.isdigit() for n in t["encabezado"] for ch in n)


def test_armado_sin_encabezado_deja_todas_las_filas():
    filas = [["Enero", "5.915", "9,3"], ["Febrero", "6.140", "10,6"], ["Marzo", "6.642", "2,3"]]
    t = ocr_local._armar_tabla([list(f) for f in filas], "texto_pdf")
    assert t["sin_encabezado"] and t["filas"] == filas and t["encabezado"] == ["", "", ""] and not t["notas"]


def test_un_encabezado_de_anios_sigue_siendo_encabezado():
    filas = [["Rubro", "2024", "2025"], ["Bienes", "5.915", "6.140"], ["Servicios", "1.200", "1.300"]]
    t = ocr_local._armar_tabla([list(f) for f in filas], "texto_pdf")
    assert not t["sin_encabezado"] and t["encabezado"] == filas[0]


def test_cuadro_sin_lineas_entre_columnas_separa_cada_cifra():
    t = _tabla(_pdf_con_bordes(columnas_con_lineas=False))
    assert len(t["filas"]) == len(MESES)
    assert t["filas"][0][-3:] == ["5.915", "5.753", "162"]


def test_encabezados_repetidos_se_numeran():
    assert ocr_local._distinguir_repetidos(["Saldo", "", "Saldo", ""]) == ["Saldo", "", "Saldo (2)", ""]


def test_porcentaje_escrito_una_vez_alcanza_a_las_columnas_vecinas():
    filas = [["a", "100", "1,2", "3,4"], ["b", "200", "-2,0", "5,0"]]
    assert ocr_local._marcar_porcentajes(["", "Total", "PP", "MOA v.ia. %"], filas) == [
        "", "Total", "PP %", "MOA v.ia. %"]


def _csv(saldos, encabezado="Período;Exportaciones;Importaciones;Saldo", anio_y_mes=False):
    lineas = [("Año;" if anio_y_mes else "") + encabezado]
    for k, mes in enumerate(MESES):
        periodo = f"2026;{mes}" if anio_y_mes else f"{mes} 2026"
        lineas.append(f"{periodo};{EXPO[k]};{IMPO[k]};{saldos[k]}")
    return ("\n".join(lineas) + "\n").encode()


BIEN = [e - i for e, i in zip(EXPO, IMPO)]


def _saldo(contenido):
    return [h for h in _planos("comercio.csv", contenido) if h["evidencia"]["regla"] == "saldo_comercial_no_cierra"]


@pytest.mark.parametrize("anio_y_mes", [False, True])
def test_saldo_comercial_mal_escrito_se_detecta_en_su_celda(anio_y_mes):
    mal = list(BIEN)
    mal[2] += 270
    hs = _saldo(_csv(mal, anio_y_mes=anio_y_mes))
    assert len(hs) == 1 and hs[0]["severidad"] == "alta"
    assert hs[0]["evidencia"]["total_reconstruido"] == BIEN[2]
    assert hs[0]["evidencia"]["celda"] == ("E4" if anio_y_mes else "D4")


@pytest.mark.parametrize("anio_y_mes", [False, True])
def test_saldo_comercial_correcto_o_con_redondeo_no_avisa(anio_y_mes):
    redondeado = list(BIEN)
    redondeado[4] += 1
    assert not _saldo(_csv(BIEN, anio_y_mes=anio_y_mes))
    assert not _saldo(_csv(redondeado, anio_y_mes=anio_y_mes))


def test_columna_saldo_que_significa_otra_cosa_no_avisa():
    existencias = [1000 + 37 * k for k in range(len(MESES))]
    assert not _saldo(_csv(existencias))


def test_importaciones_en_negativo():
    mal = list(BIEN)
    mal[6] -= 500
    lineas = ["Período;Exportaciones;Importaciones;Saldo comercial"] + [
        f"{m} 2026;{EXPO[k]};-{IMPO[k]};{mal[k]}" for k, m in enumerate(MESES)]
    hs = _saldo(("\n".join(lineas) + "\n").encode())
    assert [h["evidencia"]["total_reconstruido"] for h in hs] == [BIEN[6]]
