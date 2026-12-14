# -*- coding: utf-8 -*-
"""Actualiza las ofertas guardadas de Kiwoko/Tiendanimal con variantes reales."""
import json
from pathlib import Path

import finder

p = Path("data/pending.json")
ofertas = json.loads(p.read_text(encoding="utf-8"))
por_url = {d["url"]: d for d in ofertas if d.get("tienda") in ("kiwoko", "tiendanimal")}

PAGINAS = {
    "kiwoko": ["https://www.kiwoko.com/promociones", "https://www.kiwoko.com/ofertas"],
    "tiendanimal": ["https://www.tiendanimal.es/ofertas"],
}

actualizadas = 0
for tienda, paginas in PAGINAS.items():
    deals, err = finder.buscar_iskaypet({"nombre": tienda, "paginas": paginas}, "")
    for d in deals:
        o = por_url.get(d["url"])
        if not o:
            continue
        o["precio"] = d["precio"]
        o["formato"] = d.get("formato")
        o["promo"] = d.get("promo")
        o["descuento"] = d.get("descuento")
        o["variantes"] = d.get("variantes")
        o["precio_anterior"] = d.get("precio_anterior")
        actualizadas += 1

p.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1), encoding="utf-8")
print("actualizadas:", actualizadas)

n = next((x for x in ofertas if x["tienda"] == "kiwoko" and "Nath Adult Sterilised Pollo" in x["titulo"]), None)
if n:
    print("Nath ->", n["precio"], "|", n.get("formato"), "|", n.get("promo"))
