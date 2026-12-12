# -*- coding: utf-8 -*-
"""Prepara parámetros del flujo de prueba en Chollometro (Sony WH-CH720N)."""
import json
from pathlib import Path

import chollometro

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
x = next(o for o in d if o["id"] == "1730184c39cc")

titulo = "Sony WH-CH720N: cancelación de ruido y 35 h de batería por 64,90 €"
params = {
    "url": chollometro.url_limpia(x["url"]),
    "titulo": titulo[:140],
    "actual": chollometro.eur(x["precio"]),
    "habitual": chollometro.eur(x["precio_anterior"]),
    "oferta_id": x["id"],
}
Path("data/params.json").write_text(json.dumps(params, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
print(json.dumps(params, ensure_ascii=False, indent=1))
print("\ndescripción sugerida:\n", chollometro.descripcion(x)[:400])
