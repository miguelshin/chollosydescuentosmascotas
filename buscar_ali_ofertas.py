# -*- coding: utf-8 -*-
"""Busca piensos y juegos de Switch en AliExpress."""
import finder

CONSULTAS = {
    "pienso perro": "pienso-perro",
    "dog food": "dog-food",
    "comida gato": "comida-gato",
    "nintendo switch game": "nintendo-switch-game",
    "juego switch": "juego-switch",
}

vistos = set()
for etiqueta, slug in CONSULTAS.items():
    deals, err = finder.buscar_aliexpress(
        {"busqueda": "https://es.aliexpress.com/w/wholesale-{q}.html"}, slug)
    print(f"\n== {etiqueta} ({len(deals)} resultados) err={err} ==")
    for d in deals:
        desc = d.get("descuento") or 0
        if desc < 30:
            continue
        clave = d["titulo"][:40].lower()
        if clave in vistos:
            continue
        vistos.add(clave)
        print(f"  -{desc}% {d['precio']:>7.2f} € | {d['titulo'][:70]}")
        print(f"     {d['url']}")
