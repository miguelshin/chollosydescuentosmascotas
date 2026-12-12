# -*- coding: utf-8 -*-
"""Localiza Elden Ring en PcComponentes y prepara los parámetros."""
import json
from pathlib import Path

import finder

deals, err = finder.buscar_pccomponentes(
    {"busqueda": "https://www.pccomponentes.com/buscar/?query={q}"}, "elden ring")
print("resultados:", len(deals), "| err:", err)

cand = [d for d in deals if "elden ring" in d["titulo"].lower()]
for d in cand:
    print(f"-{d.get('descuento')}% {d['precio']} (antes {d.get('precio_anterior')})")
    print("  ", d["titulo"][:80])
    print("  ", d["url"])

if cand:
    x = cand[0]
    params = {
        "url": x["url"],
        "titulo": f"{x['titulo'][:90]} por {x['precio']:.2f} €",
        "actual": f"{x['precio']:.2f}".replace(".", ","),
        "habitual": f"{x['precio_anterior']:.2f}".replace(".", ",") if x.get("precio_anterior") else "",
    }
    Path("data/params3.json").write_text(json.dumps(params, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print("\nparams:", json.dumps(params, ensure_ascii=False, indent=1))
