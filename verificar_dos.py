# -*- coding: utf-8 -*-
"""Comprueba el precio de 2 unidades y los datos del juego en AliExpress."""
import json
import re
from pathlib import Path

import browser
import chollometro

d = json.loads(Path("data/pending.json").read_text(encoding="utf-8"))
x = next(o for o in d if o["tienda"] == "kiwoko"
         and "True Origins Wild Adult Pacific" in o["titulo"] and o.get("promo"))
print("PAR (pienso):", chollometro.precio_par(x))

html = browser.fetch_html("https://es.aliexpress.com/item/1005013247603258.html",
                          esperar="body")
m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html)
print("\nTITULO ALI:", m.group(1)[:110] if m else None)

texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
i = texto.find("Precio más bajo")
print("PRECIOS:", texto[max(0, i - 130):i + 120] if i > 0 else "no encontrado")
