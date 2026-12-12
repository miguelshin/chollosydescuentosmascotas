# -*- coding: utf-8 -*-
"""Busca videojuegos con descuento en Amazon y PcComponentes."""
import finder

CONSULTAS = ["juego ps5", "juego nintendo switch", "juego xbox"]

vistos = set()
for q in CONSULTAS:
    for nombre, cfg, fn in (
        ("amazon", {"busqueda": "https://www.amazon.es/s?k={q}"}, finder.buscar_amazon),
        ("pccomponentes", {"busqueda": "https://www.pccomponentes.com/buscar/?query={q}"},
         finder.buscar_pccomponentes),
    ):
        try:
            deals, err = fn(cfg, q)
        except Exception as e:
            print(f"{nombre}/{q}: {type(e).__name__}")
            continue
        for d in deals:
            if not d.get("descuento") or not d.get("precio_anterior"):
                continue
            clave = d["titulo"][:50].lower()
            if clave in vistos:
                continue
            vistos.add(clave)
            if 20 <= d["descuento"] <= 60:
                print(f"-{d['descuento']}% {d['precio']:>6.2f} (antes "
                      f"{d['precio_anterior']:>6.2f}) [{nombre}] {d['titulo'][:60]}")
