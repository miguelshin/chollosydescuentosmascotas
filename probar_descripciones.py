# -*- coding: utf-8 -*-
"""Ejemplos de descripción generada para varios tipos de producto."""
import proponer

CASOS = [
    ("PS5 Culdcept The First Saturn Tribute", 24.71, 29.99, 24.71),
    ("EA SPORTS Madden NFL 26 Nintendo Switch 2", 20.58, 34.99, 20.58),
    ("Assassin's Creed Shadows [PlayStation 5]", 27.99, 45.00, 27.26),
    ("ZTE Nubia Neo 5 GT 5G", 266.94, 329.00, 266.94),
    ("Honor 600 Smart 5G", 164.46, 199.00, 164.46),
    ("HP OmniBook 3 AI 14-ht0001nsx", 288.43, 491.00, 288.43),
    ("Sony BRAVIA 6 A65 televisor 65 pulgadas", 899.00, 1199.00, 899.00),
    ("Roborock Qrevo 2 Pro robot aspirador", 429.00, 599.00, 429.00),
    ("Hogwarts Legacy (Switch 2, Game Key Card)", 24.71, 29.90, 24.71),
    ("Mando DualSense PS5", 49.99, 74.99, 49.99),
]

for titulo, precio, habitual, minimo in CASOS:
    d = {"titulo": titulo, "precio": precio, "tienda": "mediamarkt",
         "envio_gratis": True}
    chk = {"precioreal": {"habitual_90d": habitual, "minimo_2a": minimo,
                          "fecha_minimo": "hoy"}}
    print("—", titulo)
    print("  ", proponer.descripcion_gaming(d, chk))
    print()
