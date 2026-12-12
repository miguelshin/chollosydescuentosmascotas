# -*- coding: utf-8 -*-
"""Vista previa de la nueva plantilla con ofertas reales de la bandeja."""
import json
from pathlib import Path

import yaml
import plantilla

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
af = cfg.get("afiliados") or {}
ofertas = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))

pend = [d for d in ofertas if not d.get("publicada")
        and d.get("categoria") == "mascotas"]
vistos = set()
muestras = []
for d in sorted(pend, key=lambda x: -(x.get("descuento") or 0)):
    # variar tipos de producto para que la muestra sea representativa
    if d["tienda"] in vistos and len(muestras) < 3:
        continue
    vistos.add(d["tienda"])
    muestras.append(d)
    if len(muestras) == 3:
        break

for d in muestras:
    print("=" * 70)
    print(plantilla.texto_publicacion(d, af))
