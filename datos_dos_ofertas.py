# -*- coding: utf-8 -*-
"""Datos de dos fichas de AliExpress: pienso y juego de Switch."""
import re

import browser

FICHAS = {
    "Royal Canin Mini Puppy": "https://es.aliexpress.com/item/1005013794362730.html",
    "EA Sports FC 27": "https://es.aliexpress.com/item/1005013247603258.html",
}

for nombre, url in FICHAS.items():
    html = browser.fetch_html(url, esperar="body")
    texto = re.sub(r"<[^>]+>", " ", html)
    texto = re.sub(r"\s+", " ", texto)

    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html)
    print(f"\n===== {nombre} =====")
    print("título:", (m.group(1)[:110] if m else None))

    for clave in ("Nuevo", "Precio más bajo", "antes del descuento", "IVA"):
        i = texto.find(clave)
        if i > 0:
            print(f"  [{clave}]", texto[max(0, i - 90):i + 110])
