"""Tablero de seguimiento de Monitoreo (cuenta administradora) y aplicación del proyecto piloto."""
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_calibracion_registro import entorno  # noqa: F401  (fixture reutilizada)
from test_ver_como_0174 import _cliente, app_real, motor  # noqa: F401  (fixtures reutilizadas)

import models
from routers import monitoreo
from services import prototipos_incubadora as pi

STATIC = Path(__file__).resolve().parent.parent / "static"
COM2 = "Grupo A · comisión 2"
APP = "https://aplicacion.ejemplo.org/"


def _registro(proyecto, tipo, titulo, etapa=None, estado="abierto", dia=1):
    import datetime as dt
    return models.RegistroMonitoreo(proyecto_id=proyecto, usuario_id=1, tipo=tipo, titulo=titulo, contenido="x",
                                    estado=estado, metadata_evento={"etapa": etapa} if etapa else None,
                                    creado_en=dt.datetime(2026, 11, dia, 10, 0))


@pytest.fixture
def datos(entorno, monkeypatch):  # noqa: F811
    db, _ = entorno
    db.add_all([
        models.Usuario(id=3, email="alumna@test", nombre="Alumna", password_hash="x", rol="analista", grupo=COM2),
        models.Usuario(id=4, email="grupo_b@test", nombre="Grupo B", password_hash="x", rol="analista", grupo="Grupo B"),
        models.Usuario(id=5, email="uno@test", nombre="Uno", password_hash="x", rol="analista"),
        models.Usuario(id=8, email="dos@test", nombre="Dos", password_hash="x", rol="analista"),
        models.Usuario(id=9, email="tres@test", nombre="Tres", password_hash="x", rol="analista"),
    ])
    db.flush()
    db.add_all([
        models.ProyectoIA(id=6, usuario_id=5, titulo="Piloto", estado="entregado"),
        models.ProyectoIA(id=7, usuario_id=8, titulo="Cartera con historial"),
        models.ProyectoIA(id=8, usuario_id=9, titulo="Cartera sin nada"),
        models.ProyectoIA(id=66, usuario_id=3, titulo="Boletín"),
        models.ProyectoIA(id=90, usuario_id=4, titulo="Relevamiento"),
    ])
    db.flush()
    db.add_all([
        _registro(7, "riesgo", "Viejo", dia=1),
        _registro(66, "avance", "Historial anterior", dia=2),
        _registro(66, "avance", "Probé el control", etapa="prueba", dia=3),
        _registro(66, "riesgo", "Falsas alarmas", etapa="prueba", estado="resuelto", dia=4),
    ])
    db.commit()
    monkeypatch.setattr(pi, "_fichas", lambda: {})
    monkeypatch.setattr(pi, "_fichas_grupo_b", lambda: {})
    monkeypatch.setattr(monitoreo.settings, "monitoreo_proyecto_id", 6)
    monkeypatch.setattr(monitoreo.settings, "monitoreo_proyectos_propios", "")
    monkeypatch.setattr(monitoreo.settings, "monitoreo_piloto_url", APP)
    monkeypatch.setattr(monitoreo.settings, "monitoreo_piloto_medicion", "Alertas confirmadas y desestimadas.")
    return db


def _tablero(db):
    return monitoreo.tablero_monitoreo(db, db.get(models.Usuario, 1))


def test_el_piloto_muestra_su_aplicacion_en_su_monitoreo_y_no_en_el_catalogo(datos):
    accion = monitoreo.listar_monitoreo(6, datos, datos.get(models.Usuario, 1))["en_accion"]
    assert accion["url"] == APP and accion["piloto"] is True and accion["medicion_url"] is None
    assert accion["medicion_texto"] == "Alertas confirmadas y desestimadas."
    assert pi.de(6) is None  # no entra en el catálogo público ni en Conexiones
    assert pi.aplicacion_piloto(7) is None and pi.aplicacion_piloto(None) is None


@pytest.mark.parametrize("url", ["", "http://sin.cifrado.org/", "javascript:alert(1)", "https://clave@sitio.org/",
                                 "https://sitio.org/a b", 'https://sitio.org/"x', "https://"])
def test_una_direccion_que_no_sirve_no_se_muestra(datos, monkeypatch, url):
    monkeypatch.setattr(monitoreo.settings, "monitoreo_piloto_url", url)
    assert pi.en_accion(6) is None


def test_el_tablero_junta_piloto_modo_prueba_e_historial_sin_los_vacios(datos):
    t = _tablero(datos)
    assert [f["proyecto_id"] for f in t["proyectos"]] == [6, 66, 90, 7]  # etapa, grupo y número; nunca actividad
    filas = {f["proyecto_id"]: f for f in t["proyectos"]}
    assert filas[6]["modo"] == "piloto" and filas[6]["entregado"] and filas[6]["en_accion"]["piloto"] is True
    assert filas[66]["registros"] == 2 and filas[66]["historial"] == 1 and filas[66]["abiertos"] == 1
    assert filas[66]["por_tipo"] == {"avance": 1, "riesgo": 1}
    assert filas[66]["ultimo"]["titulo"] == "Falsas alarmas"
    assert filas[66]["en_accion"]["url"].endswith("/boletin-oficial/") and filas[66]["en_accion"]["piloto"] is False
    assert filas[90]["registros"] == 0 and filas[90]["ultimo"] is None
    assert filas[7]["modo"] == "cartera" and filas[7]["registros"] == 0 and filas[7]["historial"] == 1
    assert filas[7]["en_accion"] is None
    assert t["resumen"] == {"proyectos": 3, "con_aplicacion": 3, "con_registros": 1, "registros": 2, "abiertos": 1,
                            "historial": 2}


def test_el_tablero_no_expone_cuentas_ni_el_contenido_de_los_registros(datos):
    texto = str(_tablero(datos))
    assert "@test" not in texto and "contenido" not in texto and "usuario" not in texto


def test_el_tablero_es_solo_de_la_cuenta_administradora_y_no_escribe(app_real, motor):  # noqa: F811
    with Session(motor) as db:
        antes = db.scalar(select(func.count()).select_from(models.RegistroMonitoreo))
    assert _cliente(app_real).get("/api/monitoreo/tablero").status_code == 401
    assert _cliente(app_real, sesion=2).get("/api/monitoreo/tablero").status_code == 403
    assert _cliente(app_real, sesion=1, vista=(1, 2)).get("/api/monitoreo/tablero").status_code == 403  # «ver como»
    r = _cliente(app_real, sesion=1).get("/api/monitoreo/tablero")
    assert r.status_code == 200 and set(r.json()) == {"proyectos", "resumen"}
    with Session(motor) as db:
        assert db.scalar(select(func.count()).select_from(models.RegistroMonitoreo)) == antes


def test_la_pantalla_tiene_el_tablero_oculto_hasta_saber_quien_entra():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'id="monitoreo-tablero"' in html and "no ordena ni califica proyectos" in html
    bloque = html[html.index('id="monitoreo-tablero"'):html.index('id="monitoreo-tablero-titulo">')]
    assert "hidden" in bloque
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "cargarTableroMonitoreo(); }" in app and 'apiFetch("/monitoreo/tablero")' in app
