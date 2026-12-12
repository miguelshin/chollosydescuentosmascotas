# -*- coding: utf-8 -*-
"""Lee precio de una ficha AliExpress renderizada con navegador."""
import re

import browser

URL = "https://es.aliexpress.com/item/1005013763411585.html"

html = browser.fetch_html(URL, esperar="body")
print("bytes:", len(html))

texto = re.sub(r"<[^>]+>", " ", html)
texto = re.sub(r"\s+", " ", texto)

# busca importes en euros cerca del principio
importes = re.findall(r"(\d{1,4}[.,]\d{2})\s*€|€\s*(\d{1,4}[.,]\d{2})", texto)
print("importes encontrados:", importes[:10])

for pat in ("precio", "Precio", "antes", "Descuento", "-%"):
    i = texto.find(pat)
    if i > 0:
        print(f"[{pat}]", texto[max(0, i - 60):i + 120])

m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html)
print("titulo:", m.group(1)[:100] if m else None)
