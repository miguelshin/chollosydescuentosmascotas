# -*- coding: utf-8 -*-
"""Quita ofertas sin descuento real ni promoción útil (etiquetas de marketing)."""
import json
from pathlib import Path

PENDING = Path(__file__).parent / "data" / "pending.json"
BASURA = {"novedad", "¡súper precio!", "súper precio", "super precio"}

ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
antes = len(ofertas)

limpias = []
for d in ofertas:
    promo = (d.get("promo") or "").strip().lower()
    if not d.get("descuento") and promo in BASURA:
        continue
    limpias.append(d)

PENDING.write_text(json.dumps(limpias, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Eliminadas {antes - len(limpias)} etiquetas de marketing · quedan {len(limpias)}")
