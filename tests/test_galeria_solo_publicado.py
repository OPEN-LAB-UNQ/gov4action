"""Las lecturas automáticas de la galería salen sólo de lo que el grupo puede ver."""
from types import SimpleNamespace

from routers import proyectos_ia


def _proyecto(mensajes):
    return SimpleNamespace(estado="en_proceso", titulo="Consultas", organismo_area="Área de ejemplo",
                           situacion="Las consultas llegan por correo y se responden a mano.", entrega_final="",
                           mensajes=mensajes)


def test_lo_privado_no_cambia_la_lectura_de_la_galeria():
    privado = [SimpleNamespace(remitente=r, contenido=(
        "Hay demora, error y riesgo; el indicador es el tiempo promedio; una persona responsable valida y supervisa "
        "el flujo en un piloto con prototipo.")) for r in ("participante", "consulta_docente")]
    sin = proyectos_ia._diagnostico_proyecto(_proyecto([]), solo_publicado=True)
    con = proyectos_ia._diagnostico_proyecto(_proyecto(privado), solo_publicado=True)
    assert con == sin
    # Para la persona y el docente la lectura sigue usando todo.
    assert proyectos_ia._diagnostico_proyecto(_proyecto(privado)) != sin


def test_la_galeria_pide_la_lectura_publica():
    from inspect import getsource

    assert "_diagnostico_proyecto(proyecto, solo_publicado=True)" in getsource(proyectos_ia.listar_casos_companeros)
