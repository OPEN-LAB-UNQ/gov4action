"""Cada tipo de señal dice qué pasó y qué preguntar, sin frases genéricas.

Origen: control del 28/11/2026. Las señales de las relaciones leídas por la IA y varias reglas más caían en
la frase general de su lente («Esta señal se revisó contra la forma en que se cargaron los datos»).
"""
import pytest

from services.reportes import consultas
from services.reportes import lenguaje_llano as ll

CASOS = {
    "relacion_leida_no_cierra": ("conciliador", {"celda": "N9", "fundamento": "Tributarios es suma de sus rubros",
                                                 "calculado": 0.12, "declarado": 0.07,
                                                 "lectura_confirmada_por": "numeros"}),
    "plausibilidad_leida": ("conciliador", {"celda": "B4", "fundamento": "es el período base del índice",
                                            "declarado": 97.0, "lectura_confirmada_por": "persona"}),
    "valor_aislado_en_cuadro": ("ajedrecista", {"celda": "J26", "indicador": "Ingresos de capital", "periodo": "2026-04",
                                                "valor_observado": 81008.9, "valor_esperado_por_estructura": 18212.47}),
    "valor_identico_otra_fila": ("ajedrecista", {"celda": "D35", "indicador": "Otras", "celda_igual": "Hoja!D33",
                                                 "valor_observado": 125009.55}),
    "valor_identico_otro_ejercicio": ("ajedrecista", {"celda": "C5", "indicador": "Bienes", "celda_igual": "Hoja!B5",
                                                      "valor_observado": 1234567.8}),
    "signo_opuesto_columna": ("ajedrecista", {"celda": "D39", "columna": "Modificaciones", "valor_observado": -404.0,
                                              "valores_con_signo_comun": 14}),
    "fila_no_cierra_total": ("ajedrecista", {"celda": "C12", "indicador": "Fila", "valor_observado": 1423.0,
                                             "diferencia_con_signo": -63.0}),
    "escala_entre_hojas": ("orquesta", {"hoja": "Provincia A", "indicador": "Ayuda", "serie_referencia": "Total",
                                        "factor_desvio": 51.0, "hojas_comparadas": 23}),
    "movimiento_compensado": ("conciliador", {"celda": "V19", "indicador": "A", "periodo": 2021,
                                              "celda_compensada": "Hoja!V17"}),
    "cobertura_cruce_ediciones": ("cronista", {"filas_emparejadas": 4, "filas_totales": 5, "filas_con_diferencias": 1}),
}


@pytest.mark.parametrize("regla", sorted(CASOS))
def test_frase_propia_con_los_datos_de_la_senal(regla):
    lente, evidencia = CASOS[regla]
    frase = ll.resumen_llano({"lente": lente, "evidencia": {"regla": regla, **evidencia}})
    assert frase not in ll._GENERICAS
    assert str(evidencia.get("celda") or evidencia.get("indicador") or "edición anterior") in frase


def test_la_relacion_leida_dice_quien_la_confirmo_y_las_dos_cifras():
    lente, evidencia = CASOS["relacion_leida_no_cierra"]
    frase = ll.resumen_llano({"lente": lente, "evidencia": {"regla": "relacion_leida_no_cierra", **evidencia}})
    assert "0,12" in frase and "0,07" in frase and "la confirmaron los números del propio cuadro" in frase


def test_fila_que_no_cierra_muestra_la_suma_y_el_total():
    lente, evidencia = CASOS["fila_no_cierra_total"]
    frase = ll.resumen_llano({"lente": lente, "evidencia": {"regla": "fila_no_cierra_total", **evidencia}})
    assert "1.486" in frase and "1.423" in frase


@pytest.mark.parametrize("regla", sorted(consultas.PREGUNTA_POR_REGLA))
def test_pregunta_propia(regla):
    grupo = {"origen": {"primary_finding": {"lente": "ajedrecista", "descripcion": "Hoja!B2: dato a revisar.",
                                            "evidencia": {"regla": regla, "celda": "B2", "hoja": "Hoja"}}}}
    pregunta = consultas._general(grupo)[3]
    assert pregunta.startswith("¿") and "confirmar ese valor con la fuente" not in pregunta
