# -*- coding: utf-8 -*-
"""Prueba la descripción generada por Gemini con el prompt nuevo."""
import proponer

CASOS = [
    ("ZTE Nubia Neo 5 GT 5G 12GB 256GB", 266.94, 329.00, 266.94, True),
    ("Honor 600 Smart 5G 8GB 256GB", 164.46, 199.00, 164.46, True),
    ("PS5 Culdcept The First Saturn Tribute", 24.71, 29.99, 24.71, True),
    ("Hogwarts Legacy (Switch 2, Game Key Card)", 24.71, 29.90, 24.71, True),
    ("Catan Plus Juego de Mesa", 19.99, 44.99, 19.99, True),
    ("Pañales Dodot Sensitivity 4 132 unidades", 29.90, 44.90, 29.90, True),
]

for titulo, precio, habitual, minimo, envio in CASOS:
    d = {"titulo": titulo, "precio": precio, "tienda": "mediamarkt",
         "envio_gratis": envio}
    chk = {"precioreal": {"habitual_90d": habitual, "minimo_2a": minimo,
                          "fecha_minimo": "hoy"}}
    print("—", titulo)
    print("  ", proponer.descripcion_gaming(d, chk))
    print()
