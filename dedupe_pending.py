# -*- coding: utf-8 -*-
"""Marca como descartadas las ofertas duplicadas (mismo producto, distinto id)."""
import json
import unicodedata
from pathlib import Path

p = Path("data/pending.json")
ofertas = json.loads(p.read_text(encoding="utf-8"))


def firma(t):
    s = unicodedata.normalize("NFD", (t or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join(w for w in s.split() if len(w) > 2)[:45]


grupos = {}
for d in ofertas:
    if d.get("publicada") or d.get("estado") == "caducada":
        continue
    grupos.setdefault(firma(d["titulo"]), []).append(d)

marcadas = 0
for clave, lista in grupos.items():
    if len(lista) < 2:
        continue
    lista.sort(key=lambda x: (-(x.get("descuento") or 0), x.get("precio") or 0))
    for d in lista[1:]:
        d["estado"] = "descartada"
        d["motivo"] = "duplicada"
        marcadas += 1

p.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"descartadas {marcadas} duplicadas")
print("pendientes de mascotas:",
      sum(1 for d in ofertas if d.get("categoria") == "mascotas"
          and d.get("estado") not in ("descartada", "caducada")
          and not d.get("publicada")))
