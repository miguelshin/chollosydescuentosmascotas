# -*- coding: utf-8 -*-
"""Prepara un juego poco común para probar el flujo con antiduplicados."""
import json
from pathlib import Path

import finder

deals, err = finder.buscar_amazon(
    {"busqueda": "https://www.amazon.es/s?k={q}"}, "cooking companions switch")
print("resultados:", len(deals), err)
cand = [d for d in deals
        if "cooking companions" in d["titulo"].lower()
        and d.get("precio_anterior") and d.get("descuento")]
for d in cand:
    print(f"-{d['descuento']}% {d['precio']} (antes {d['precio_anterior']}) | {d['titulo'][:60]}")
    print("  ", d["url"][:90])

if cand:
    x = cand[0]
    params = {"candidatos": [{
        "url": x["url"].split("/ref=")[0],
        "titulo": f"Cooking Companions Premium Edition Switch por "
                  f"{x['precio']:.2f} €".replace(".", ","),
        "actual": f"{x['precio']:.2f}".replace(".", ","),
        "habitual": f"{x['precio_anterior']:.2f}".replace(".", ","),
        "descripcion": (
            "Cooking Companions: Premium Edition para Nintendo Switch, una aventura "
            "de terror psicológico con toques de cocina y decisiones.\n\n"
            "• Por qué es buena oferta: "
            f"{x['precio']:.2f} € frente a {x['precio_anterior']:.2f} €, un "
            f"{x['descuento']}% menos.\n"
            "• Puntos fuertes: historia corta e intensa, estética cuidada y varios "
            "finales según lo que decidas.\n"
            "• Formato físico, en castellano."),
    }]}
    Path("data/params_cooking.json").write_text(
        json.dumps(params, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nguardado en data/params_cooking.json")
