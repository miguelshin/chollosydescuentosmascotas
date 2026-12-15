# -*- coding: utf-8 -*-
"""Prueba evaluar() con la nueva regla de precio en EA FC 27, Clair Obscur y TCL."""
import json

import ofertas_tech as ot
import precioreal

for nombre in ("EA SPORTS FC 27 Nintendo Switch 2", "Clair Obscur: Expedition 33",
               "TCL C7K"):
    p = precioreal.buscar(nombre, limite=1)
    if not p:
        print(nombre, "-> sin ficha")
        continue
    cand = {"nombre": p[0]["nombre"], "url": p[0]["url"], "precio": p[0]["precio"],
            "pct": 30, "en_chollometro": False}
    ev = ot.evaluar(cand)
    if not ev:
        print(nombre, "-> None")
    elif ev.get("error"):
        print(nombre, "-> ERROR:", ev["error"][:90])
    else:
        print(nombre, "-> OK |", ev["tienda"], ev["tienda_precio"], "€ |", ev["nombre"][:50])
