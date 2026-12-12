# -*- coding: utf-8 -*-
"""Busca piensos interesantes en Amazon y datos del juego de Switch en AliExpress."""
import finder

print("=== AMAZON: piensos con descuento real ===")
for q in ("royal canin mini puppy", "royal canin mini adult", "hill's pienso perro",
          "advance pienso perro"):
    deals, err = finder.buscar_amazon(
        {"busqueda": "https://www.amazon.es/s?k={q}"}, q)
    for d in deals:
        if not d.get("precio_anterior_real"):
            continue
        desc = d.get("descuento") or 0
        if not (15 <= desc <= 50):
            continue
        if not any(k in d["titulo"].lower() for k in ("royal canin", "hill", "advance")):
            continue
        print(f"  -{desc}% {d['precio']:>6.2f} (antes {d['precio_anterior']:>6.2f}) | "
              f"{d['titulo'][:62]}")
        print(f"     {d['url'][:95]}")

print("\n=== KIWOKO: piensos con promo ===")
deals, err = finder.buscar_iskaypet(
    {"nombre": "kiwoko", "paginas": ["https://www.kiwoko.com/promociones"]}, "")
for d in deals:
    if not (d.get("descuento") or d.get("promo")):
        continue
    if not any(k in d["titulo"].lower() for k in ("royal canin", "hill", "advance", "true origins")):
        continue
    etiqueta = f"-{d['descuento']}%" if d.get("descuento") else d.get("promo")
    print(f"  {etiqueta:<22} {d['precio']:>6.2f} € | {d['titulo'][:60]}")
