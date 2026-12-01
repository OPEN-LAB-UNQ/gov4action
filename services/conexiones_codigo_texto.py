"""Textos de Conexiones para las piezas de código que comparten los prototipos (1/12/2026).

Qué piezas usa cada prototipo lo detecta ``scripts/componentes_compartidos.py`` y queda en
``services/componentes_compartidos.json``. Acá están sólo las palabras: sin jerga, sin prometer de más.
«Comparten código» quiere decir que usan la misma pieza de programación del sitio de prototipos. No quiere decir que
compartan datos, y todos los datos de los prototipos son de ejemplo.

La pieza ``normativa`` no figura acá a propósito: ya la cuenta, a mano, el componente «Una sola base de normas».
"""
from __future__ import annotations

# clave de la pieza -> (nombre, texto). El orden es el del portal.
PIEZAS: dict[str, tuple[str, str]] = {
    "ia": (
        "Propuestas de la IA que las reglas verifican",
        "Piden la propuesta a la IA con el mismo código: antes de enviar un texto se ocultan documentos, CUIT, correos y "
        "teléfonos, hay un tope diario de pedidos, y la propuesta es sólo eso: las reglas de cada prototipo la "
        "comprueban y una persona decide. Cada prototipo manda a la IA sólo sus propios textos de ejemplo.",
    ),
    "trazas": (
        "Registro con fecha de cada decisión",
        "Anotan con el mismo código lo que propuso la IA, lo que comprobaron las reglas y lo que decidió la persona, "
        "con su fecha, y nada se borra. El registro está en una base común del sitio de prueba, pero cada prototipo "
        "y cada visitante ven sólo lo suyo.",
    ),
    "bases": (
        "Bases de ejemplo comunes",
        "Guardan sus datos de ejemplo con el mismo código. Cada prototipo tiene su propia base, separada de las demás: "
        "no pasan datos de un prototipo a otro.",
    ),
    "texto": (
        "Tratamiento de texto común",
        "Comparan nombres y textos sin importar acentos, mayúsculas ni puntuación, y se quedan con los dígitos de un "
        "número, con las mismas ayudas de texto.",
    ),
    "visitante": (
        "Acceso de visitantes",
        "Se abren sin cuenta ni datos personales: cada navegador tiene su propia mesa de prueba y los formularios "
        "llevan una verificación para que otro sitio no cargue nada en nombre de la persona.",
    ),
}

AVISO_CODIGO = (
    "«Comparten código» quiere decir que usan la misma pieza de programación del sitio de prototipos; no que "
    "compartan datos. Cada prototipo trabaja con sus propios datos de ejemplo."
)
