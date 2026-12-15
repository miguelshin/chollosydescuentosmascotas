# -*- coding: utf-8 -*-
"""¿La marca 'En Chollometro' de precioreal sale también con posts terminados?"""
import duplicados
import precioreal

for nombre in ("Darkest Dungeon II", "Tunic"):
    print("=" * 60)
    r = duplicados.revisar(nombre, 15.0)
    print("Chollometro:", [(o["precio"], o["activa"], o["estado"]) for o in r["ofertas"][:4]])
    p = precioreal.buscar(nombre, limite=1)
    if not p:
        print("  sin ficha en precioreal")
        continue
    f = precioreal.ficha(p[0]["url"])
    marcadas = [(o["tienda"], o["precio"], o["en_chollometro"]) for o in f["ofertas"][:4]]
    print("  ficha:", p[0]["nombre"][:40], "| ofertas:", marcadas)
