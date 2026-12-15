# -*- coding: utf-8 -*-
"""Datos de la oferta de Culdcept para escribir la descripción."""
import json
from pathlib import Path

import precioreal

BASE = Path(__file__).parent
pend = json.loads((BASE / "data" / "pending.json").read_text(encoding="utf-8"))
for o in pend:
    if "uldcept" in (o.get("titulo") or ""):
        print(json.dumps({k: o.get(k) for k in
                          ("id", "titulo", "tienda", "url", "precio", "precio_anterior",
                           "precio_habitual", "imagen", "fecha")},
                         ensure_ascii=False, indent=1))
        break

print("\n== precioreal ==")
ps = precioreal.buscar("Culdcept The First Saturn Tribute", limite=3)
for p in ps:
    print(p["nombre"], "|", p["precio"], "|", p["url"])
if ps:
    f = precioreal.ficha(ps[0]["url"])
    print("habitual:", f["habitual_90d"], "| mínimo:", f["minimo_2a"], f["fecha_minimo"],
          "| días más barato:", f["dias_mas_barato"])
    for o in f["ofertas"][:6]:
        print(f"  {o['precio']:>7.2f} € {o['tienda']}")
