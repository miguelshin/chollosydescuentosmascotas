# -*- coding: utf-8 -*-
"""Datos del juego libre: Mario & Luigi Brothership (AliExpress)."""
import re

import browser

URL = "https://es.aliexpress.com/item/1005007430101073.html"

html = browser.fetch_html(URL, esperar="body")
m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html)
print("TÍTULO:", m.group(1)[:120] if m else None)

texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
for clave in ("Precio más bajo", "Ahorra", "IVA", "vendido", "valoraciones"):
    i = texto.find(clave)
    if i > 0:
        print(f"[{clave}]", texto[max(0, i - 110):i + 110])
