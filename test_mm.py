# -*- coding: utf-8 -*-
"""Prueba el adaptador de MediaMarkt con el nuevo extractor de descuentos."""
import finder

cfg = {"busqueda": "https://www.mediamarkt.es/es/search.html?query={q}"}
for kw in ["robot aspirador", "freidora aire"]:
    deals, err = finder.buscar_mediamarkt(cfg, kw)
    print(f"\n== MediaMarkt '{kw}': {len(deals)} ofertas | err={err} ==")
    con_dto = [d for d in deals if d.get("descuento")]
    print(f"   con descuento: {len(con_dto)}/{len(deals)}")
    for d in deals[:8]:
        print(f"   {d['precio']:>8}€ (antes {d['precio_anterior']}) "
              f"dto={d.get('descuento')}% | {d['titulo'][:60]}")
