# -*- coding: utf-8 -*-
"""Prepara la segunda prueba (JBL Tune Flex 2) con disponibilidad y lugar."""
import json
from pathlib import Path

import chollometro

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
x = next(o for o in d if o["id"] == "7542cb2b5766")

params = {
    "url": chollometro.url_limpia(x["url"]),
    "titulo": "JBL Tune Flex 2: auriculares inalámbricos con cancelación de ruido por 69,99 €",
    "actual": chollometro.eur(x["precio"]),
    "habitual": chollometro.eur(x["precio_anterior"]),
    "oferta_id": x["id"],
}
Path("data/params2.json").write_text(json.dumps(params, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
print(json.dumps(params, ensure_ascii=False, indent=1))
