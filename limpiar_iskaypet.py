# -*- coding: utf-8 -*-
"""Elimina ofertas de Kiwoko/Tiendanimal que venían de promos condicionales
('-50% en 2ª ud', packs, etc.) para volver a rastrearlas bien."""
import json
from pathlib import Path

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
SEEN = BASE / "data" / "seen.json"

ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
antes = len(ofertas)

# conservamos las de estas tiendas solo si no tienen descuento (posible precio real)
quitar = [d for d in ofertas
          if d["tienda"] in ("kiwoko", "tiendanimal")
          and not d.get("publicada")]
ids_quitar = {d["id"] for d in quitar}
ofertas = [d for d in ofertas if d["id"] not in ids_quitar]
PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")

if SEEN.exists():
    seen = set(json.loads(SEEN.read_text(encoding="utf-8")))
    seen -= ids_quitar
    SEEN.write_text(json.dumps(sorted(seen)), encoding="utf-8")

print(f"Eliminadas {antes - len(ofertas)} ofertas de Kiwoko/Tiendanimal para re-rastrear")
print(f"Quedan {len(ofertas)} en la bandeja")
