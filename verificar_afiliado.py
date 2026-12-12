# -*- coding: utf-8 -*-
"""Comprueba que las páginas del blog llevan el enlace de afiliado con tu tag."""
import json
import re
from pathlib import Path

ofertas = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
amz = [d for d in ofertas if d["tienda"] == "amazon" and d.get("categoria") == "mascotas"]
print(f"ofertas de Amazon (mascotas): {len(amz)}")

con_tag = 0
for d in amz:
    p = Path(f"site/oferta/{d['id']}.html")
    if not p.exists():
        continue
    html = p.read_text(encoding="utf-8")
    if "chollosydes08-21" in html:
        con_tag += 1

print(f"páginas con el tag de afiliado: {con_tag}/{len(amz)}")

if amz:
    d = amz[0]
    html = Path(f"site/oferta/{d['id']}.html").read_text(encoding="utf-8")
    m = re.search(r'href="(https://www\.amazon[^"]+)"', html)
    print("ejemplo:", m.group(1) if m else "sin enlace de Amazon")
