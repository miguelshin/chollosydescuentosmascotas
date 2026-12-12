# -*- coding: utf-8 -*-
"""
Rellena la imagen de las ofertas guardadas que no la tienen,
leyéndola de la página del producto.

Uso: python rellenar_imagenes.py [limite]
"""
import json
import sys
import time
from pathlib import Path

import finder

PENDING = Path(__file__).parent / "data" / "pending.json"
limite = int(sys.argv[1]) if len(sys.argv) > 1 else 60

ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
pendientes = [d for d in ofertas if not d.get("imagen")]
print(f"Sin imagen: {len(pendientes)} (se procesan {min(limite, len(pendientes))})")

rellenas = 0
for d in pendientes[:limite]:
    img = finder.imagen_og(d["url"])
    if img:
        d["imagen"] = img
        rellenas += 1
        print(f"  ok  {d['titulo'][:50]}")
    else:
        print(f"  --  {d['titulo'][:50]} (sin imagen)")
    time.sleep(0.4)

PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\nRellenadas {rellenas} de {min(limite, len(pendientes))}")
