# -*- coding: utf-8 -*-
"""Prueba evaluar() con el respaldo de varias ofertas por ficha."""
import ofertas_tech as ot
import precioreal

for nombre in ("Leyendas Pokémon: Arceus", "Super Mario Bros. Wonder - Nintendo Switch",
               "Pragmata Nintendo Switch 2"):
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
        print(nombre, "-> OK |", ev["tienda"], ev["tienda_precio"], "€ |", ev["nombre"][:55])
