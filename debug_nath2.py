# -*- coding: utf-8 -*-
"""Prueba el adaptador sobre la ficha de Nath."""
import finder

deals, err = finder.buscar_iskaypet(
    {"nombre": "kiwoko", "paginas": ["https://www.kiwoko.com/promociones"]}, "")
for d in deals:
    if "Nath Adult Sterilised Pollo" in d["titulo"]:
        print("titulo:", d["titulo"][:60])
        print("precio:", d["precio"], "| formato:", d.get("formato"), "| promo:", d.get("promo"))
        print("variantes:")
        for v in d.get("variantes", []):
            print("   ", v)
