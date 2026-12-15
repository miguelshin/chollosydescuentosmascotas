# -*- coding: utf-8 -*-
"""Ver por qué 'precio distinto': oferta precioreal vs precio real en tienda."""
import re

import ofertas_tech as ot
import precioreal
import tiendas

CASOS = ["EA SPORTS FC 27 Nintendo Switch 2", "Clair Obscur: Expedition 33",
         "TCL C7K"]

for nombre in CASOS:
    print("=" * 70)
    p = precioreal.buscar(nombre, limite=1)
    if not p:
        print("sin ficha para", nombre)
        continue
    f = precioreal.ficha(p[0]["url"])
    of = ot.mejor_oferta(f)
    print(nombre, "| ficha:", p[0]["precio"], "€")
    print("  mejor oferta precioreal:", of["tienda"], of["precio"], "€")
    final, html = tiendas.resolver(of["salida"])
    final = tiendas.limpiar(final)
    precio = tiendas.precio_html(final, html)
    titulo = tiendas.titulo_producto(html)
    print("  tienda:", final[:80])
    print("  precio tienda:", precio, "| titulo:", (titulo or "")[:80])
    print("  precio_anterior:", tiendas.precio_anterior(final, html))
