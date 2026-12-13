# -*- coding: utf-8 -*-
"""Rellena el formato de las ofertas guardadas que no lo tienen."""
import json
import time
from pathlib import Path

import finder

p = Path("data/pending.json")
ofertas = json.loads(p.read_text(encoding="utf-8"))

rellenas = 0
for d in ofertas:
    if d.get("formato") or d.get("estado") in ("caducada", "descartada"):
        continue
    if d.get("tienda") not in ("kiwoko", "tiendanimal"):
        continue
    if not (d.get("promo") or d.get("descuento")):
        continue
    tam = finder.variante_iskaypet(d["url"], d["precio"])
    if tam:
        d["formato"] = tam
        rellenas += 1
        print(f"  {tam:<8} {d['titulo'][:55]}")
    time.sleep(0.4)

p.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\nformato añadido a {rellenas} ofertas")
