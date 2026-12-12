# -*- coding: utf-8 -*-
"""Muestra cómo quedaría un borrador para el formulario de Chollometro."""
import json
from pathlib import Path

import chollometro

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
c = [x for x in d if x.get("categoria") == "mascotas"
     and x.get("descuento") and x.get("precio_anterior")
     and not x.get("chollometro")]
c.sort(key=lambda x: -(x.get("descuento") or 0))
x = c[0]

titulo = chollometro.titulo_chollo(x)
print(f"TÍTULO ({len(titulo)}/140): {titulo}")
print("PRECIO ACTUAL:", chollometro.eur(x["precio"]))
print("PRECIO HABITUAL:", chollometro.eur(x["precio_anterior"]),
      f"(-{x['descuento']}%)")
print("ENLACE:", chollometro.url_limpia(x["url"]))
print("DESCRIPCIÓN:", chollometro.descripcion(x))
