# -*- coding: utf-8 -*-
"""Juegos de Switch 2 / PS5 con descuento real en Amazon, GAME y PcComponentes."""
import finder

CONSULTAS = ["juego switch 2", "juego nintendo switch 2", "juego ps5"]

for q in CONSULTAS:
    deals, err = finder.buscar_amazon(
        {"busqueda": "https://www.amazon.es/s?k={q}"}, q)
    for d in deals:
        if not d.get("precio_anterior_real"):
            continue
        t = d["titulo"].lower()
        if "switch 2" not in t and "ps5" not in t:
            continue
        if (d.get("descuento") or 0) < 15:
            continue
        print(f"-{d['descuento']}% {d['precio']:>6.2f} (antes {d['precio_anterior']:>6.2f}) "
              f"| {d['titulo'][:60]}")
        print("   ", d["url"][:95])
