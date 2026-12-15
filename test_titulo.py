# -*- coding: utf-8 -*-
"""Prueba de _titulo_coincide con los casos vistos en el log."""
from ofertas_tech import _titulo_coincide

CASOS = [
    ("MotoGP 26 Nintendo Switch", "Moto GP 26 para Switch", True),
    ("TCL C805", 'TV QLED MiniLED 75" TCL 75C805', True),
    ("Hisense U7Q", 'TV ULED 65" - HISENSE 65U7Q, HDR', True),
    ("Sony BRAVIA 6 A65", 'Tv Sony K55a65pb Google Tv 55"', True),
    ("ASUS ExpertBook B3405CAA", "Portátil - ASUS 90NX0A01-M009Y", True),
    ("EA SPORTS FC 27 Nintendo Switch 2", "EA SPORTS FC 27 Nintendo Switch 2", True),
    ("TCL C7K", "El resumen del producto presenta información clave del producto Método abreviado", False),
    ("Naty Toallitas húmedas para bebé 168 uds", "El resumen del producto presenta información clave del producto Método abreviado", False),
    ("Hogwarts Legacy (Switch 2, Game Key Card)", "Hogwarts Legacy Switch 2", True),
    ("Undisputed", "Undisputed Xbox Series X", True),
]
for nombre, tienda, esperado in CASOS:
    r = _titulo_coincide(nombre, tienda)
    print("OK " if r == esperado else "MAL", r, "|", nombre[:40], "|", tienda[:50])
