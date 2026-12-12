# -*- coding: utf-8 -*-
"""Prueba conjunta: MediaMarkt + PcComponentes con descuentos correctos."""
import finder

casos = [
    ("mediamarkt", {"busqueda": "https://www.mediamarkt.es/es/search.html?query={q}"},
     "robot aspirador", finder.buscar_mediamarkt),
    ("pccomponentes", {"busqueda": "https://www.pccomponentes.com/buscar/?query={q}"},
     "freidora aire", finder.buscar_pccomponentes),
]

for nombre, cfg, kw, fn in casos:
    deals, err = fn(cfg, kw)
    con = [d for d in deals if d.get("descuento")]
    print(f"\n== {nombre} '{kw}': {len(deals)} ofertas | con dto: {len(con)} | err={err} ==")
    for d in sorted(con, key=lambda x: -(x.get("descuento") or 0))[:10]:
        print(f"   -{d['descuento']:>2}% | {d['precio']:>7}€ (antes {d['precio_anterior']:>7}€) | "
              f"{d['titulo'][:58]}")
