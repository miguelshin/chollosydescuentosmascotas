# -*- coding: utf-8 -*-
"""Por qué pasó el filtro el Acer Aspire Lite 15."""
import json
from pathlib import Path

import precioreal

pend = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
for o in pend:
    if "aspire lite" in (o.get("titulo") or "").lower():
        print("pendiente:", {k: o.get(k) for k in ("titulo", "tienda", "precio",
                                                   "precio_habitual", "url")})
        break

for p in precioreal.buscar("Acer Aspire Lite 15", limite=4):
    print("\nficha:", p["nombre"][:60], "|", p["precio"], "|", p["url"])

p = precioreal.buscar("Acer Aspire Lite 15", limite=1)[0]
f = precioreal.ficha(p["url"])
print("\nhabitual 90d:", f["habitual_90d"], "| mínimo 2a:", f["minimo_2a"],
      f["fecha_minimo"], "| máximo:", f["maximo_2a"], "| días más barato:", f["dias_mas_barato"],
      "| pct:", f["pct_bajo_habitual"])
for o in f["ofertas"][:12]:
    print(f"  {o['precio']:>8.2f} € {o['tienda']:<14} {o['condicion']:<10} stock={o['stock']} mkt={o['marketplace']}")
v = precioreal.veredicto(p["url"], 371.07, "mediamarkt")
print("\nveredicto:", v["buena"], v["motivos"], v["notas"])
