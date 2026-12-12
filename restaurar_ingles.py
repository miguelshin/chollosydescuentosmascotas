# -*- coding: utf-8 -*-
"""Restaura ofertas descartadas por el filtro de inglés demasiado agresivo."""
import json
from pathlib import Path

import finder

p = Path("data/pending.json")
ofertas = json.loads(p.read_text(encoding="utf-8"))

restauradas = 0
for d in ofertas:
    if d.get("motivo") == "titulo en ingles" and not finder.es_ingles(d["titulo"]):
        d["estado"] = "pendiente"
        d.pop("motivo", None)
        restauradas += 1

p.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print("restauradas:", restauradas)

# comprobar qué queda marcado como inglés
marcadas = [d["titulo"][:70] for d in ofertas
            if d.get("motivo") == "titulo en ingles"]
print("siguen como inglesas:", len(marcadas))
for m in marcadas[:5]:
    print("  -", m)
