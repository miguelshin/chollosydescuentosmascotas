# -*- coding: utf-8 -*-
"""Listado de ofertas de mascotas de la bandeja."""
import json
from pathlib import Path

pend = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
masc = [d for d in pend if d.get("categoria") == "mascotas"]
print(f"Ofertas de mascotas: {len(masc)}\n")
for d in sorted(masc, key=lambda x: -(x.get("descuento") or 0)):
    ant = f"(antes {d['precio_anterior']:.2f}€)" if d.get("precio_anterior") else ""
    print(f"  -{str(d.get('descuento') or '-')}% {d['precio']:>7.2f}€ {ant:<17} "
          f"[{d['tienda']:<11}] {d['titulo'][:60]}")
