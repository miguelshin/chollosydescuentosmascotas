# -*- coding: utf-8 -*-
"""Resumen de la bandeja de pendientes."""
import json
from collections import Counter
from pathlib import Path

pend = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
print(f"Total pendientes: {len(pend)}")
print("Por tienda:", dict(Counter(d["tienda"] for d in pend)))
print("Por categoría:", dict(Counter(d.get("categoria") for d in pend)))

print("\nTOP 15 por descuento:")
for d in sorted(pend, key=lambda x: -(x.get("descuento") or 0))[:15]:
    ant = f" (antes {d['precio_anterior']:.2f}€)" if d.get("precio_anterior") else ""
    print(f"  -{d['descuento']:>2}% {d['precio']:>7.2f}€{ant:<18} [{d['tienda']}] "
          f"{d['titulo'][:62]}")
