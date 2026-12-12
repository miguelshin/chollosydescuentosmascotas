# -*- coding: utf-8 -*-
"""Candidatos con descuento creíble (10-35%) y marca conocida."""
import json
from pathlib import Path

MARCAS = ("sony", "xiaomi", "anker", "soundcore", "logitech", "jbl", "samsung",
          "philips", "cecotec", "rowenta", "garmin", "huawei", "amazfit",
          "hyperx", "steelseries", "corsair", "apple", "tp-link", "sandisk")

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
c = [x for x in d
     if x.get("categoria") == "general" and x.get("tienda") == "amazon"
     and 10 <= (x.get("descuento") or 0) <= 35
     and x.get("precio_anterior")
     and any(m in x["titulo"].lower() for m in MARCAS)]

c.sort(key=lambda x: -(x.get("descuento") or 0))
for x in c[:10]:
    print(f"-{x['descuento']}% {x['precio']:.2f} EUR (antes {x['precio_anterior']:.2f}) "
          f"| {x['titulo'][:62]}")
    print("   id:", x["id"], "|", x["url"][:76])
