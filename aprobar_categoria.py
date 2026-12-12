# -*- coding: utf-8 -*-
"""Aprueba ofertas de una categoría (para publicar en bloque)."""
import json
import sys
from pathlib import Path

cat = sys.argv[1] if len(sys.argv) > 1 else "mascotas"
limite = int(sys.argv[2]) if len(sys.argv) > 2 else 0

p = Path("data/pending.json")
ofertas = json.loads(p.read_text(encoding="utf-8"))

sel = [d for d in ofertas if d.get("categoria") == cat and d.get("estado") == "pendiente"]
sel.sort(key=lambda d: -(d.get("descuento") or 0))
if limite:
    sel = sel[:limite]

for d in sel:
    d["estado"] = "aprobada"

p.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Aprobadas {len(sel)} de {cat}")
