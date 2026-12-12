# -*- coding: utf-8 -*-
"""Busca Super Dragon Ball Heroes World Mission y muestra variantes."""
import finder

for q in ("super dragon ball heroes world mission", "dragon ball heroes switch"):
    deals, err = finder.buscar_amazon({"busqueda": "https://www.amazon.es/s?k={q}"}, q)
    print(f"\n== {q} ({len(deals)} resultados, err={err}) ==")
    for d in deals:
        if "dragon ball" not in d["titulo"].lower():
            continue
        print(f"-{d.get('descuento')}% {d['precio']:.2f} (antes {d.get('precio_anterior')})")
        print("  ", d["titulo"][:95])
        print("  ", d["url"][:90])
