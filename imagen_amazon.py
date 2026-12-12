# -*- coding: utf-8 -*-
"""Obtiene la imagen de un producto de Amazon con el navegador y la guarda."""
import json
import re
from pathlib import Path

import browser

URL = "https://www.amazon.es/dp/B0BTDX26B2"   # Sony WH-CH720N

html = browser.fetch_html(URL, esperar="#landingImage, og:image, #productTitle")
imagen = None
for pat in (r'property="og:image"[^>]*content="([^"]+)"',
            r'id="landingImage"[^>]*src="([^"]+)"',
            r'"hiRes":"([^"]+)"'):
    m = re.search(pat, html)
    if m:
        imagen = m.group(1)
        break

print("imagen:", imagen)

if imagen:
    datos = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
    for x in datos:
        if x["id"] == "1730184c39cc":
            x["imagen"] = imagen
    Path("data/pending.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("guardada en la oferta")
