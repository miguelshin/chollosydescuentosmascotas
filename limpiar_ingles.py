# -*- coding: utf-8 -*-
"""Marca como descartadas las ofertas con título en inglés."""
import json
from pathlib import Path

import finder

p = Path("data/pending.json")
ofertas = json.loads(p.read_text(encoding="utf-8"))

marcadas = 0
ejemplos = []
for d in ofertas:
    if d.get("publicada") or d.get("estado") == "caducada":
        continue
    if finder.es_ingles(d["titulo"]):
        d["estado"] = "descartada"
        d["motivo"] = "titulo en ingles"
        marcadas += 1
        if len(ejemplos) < 8:
            ejemplos.append(d["titulo"][:70])

p.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"descartadas {marcadas} en inglés")
for e in ejemplos:
    print("  -", e)
print("quedan mascotas pendientes:",
      sum(1 for d in ofertas if d.get("categoria") == "mascotas"
          and d.get("estado") not in ("descartada", "caducada")
          and not d.get("publicada")))
