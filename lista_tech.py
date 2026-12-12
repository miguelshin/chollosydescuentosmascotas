# -*- coding: utf-8 -*-
"""Lista ofertas de tecnología aptas para probar la publicación."""
import json
from pathlib import Path

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
c = [x for x in d
     if x.get("categoria") == "general" and x.get("tienda") == "amazon"
     and x.get("descuento") and x.get("precio_anterior") and not x.get("publicada")]
c.sort(key=lambda x: -(x.get("descuento") or 0))

for x in c[:8]:
    print(f"-{x['descuento']}% {x['precio']:.2f} EUR (antes {x['precio_anterior']:.2f}) "
          f"| {x['titulo'][:60]}")
    print("   id:", x["id"], "|", x["url"][:70])
