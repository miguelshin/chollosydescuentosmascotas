# -*- coding: utf-8 -*-
"""Prueba la descripción generada por Gemini con productos reales."""
import proponer

CASOS = [
    ("PS5 Culdcept The First Saturn Tribute", 24.71, 29.99, 24.71, True),
    ("EA SPORTS Madden NFL 26 Nintendo Switch 2", 20.58, 34.99, 20.58, True),
    ("Honor 600 Smart 5G", 164.46, 199.00, 164.46, True),
    ("Hogwarts Legacy (Switch 2, Game Key Card)", 24.71, 29.90, 24.71, True),
]

for titulo, precio, habitual, minimo, envio in CASOS:
    d = {"titulo": titulo, "precio": precio, "tienda": "mediamarkt",
         "envio_gratis": envio}
    chk = {"precioreal": {"habitual_90d": habitual, "minimo_2a": minimo,
                          "fecha_minimo": "hoy"}}
    print("—", titulo)
    print("  ", proponer.descripcion_gaming(d, chk))
    print()
