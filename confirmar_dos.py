# -*- coding: utf-8 -*-
"""Confirma formato del pienso (Amazon) y datos del juego (AliExpress)."""
import re

import browser
import finder

# 1) Amazon: Advance Adult Medium Light
amz = "https://www.amazon.es/Affinity-Advance-Medium-Light-Pollo/dp/B008SANRAY"
html = browser.fetch_html(amz, esperar="#productTitle")
texto = re.sub(r"<[^>]+>", " ", html)
texto = re.sub(r"\s+", " ", texto)
m = re.search(r'id="productTitle"[^>]*>([^<]+)<', html)
print("AMAZON título:", (m.group(1).strip()[:100] if m else None))
for pat in (r"(\d+(?:[.,]\d+)?)\s*kg", r"Precio anterior", r"PVPR"):
    hallado = re.findall(pat, texto)[:3]
    if hallado:
        print(f"  {pat}: {hallado}")

# 2) AliExpress: EA Sports FC 27
ali = "https://es.aliexpress.com/item/1005013247603258.html"
html2 = browser.fetch_html(ali, esperar="body")
t2 = re.sub(r"<[^>]+>", " ", html2)
t2 = re.sub(r"\s+", " ", t2)
m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2)
print("\nALI título:", (m2.group(1)[:100] if m2 else None))
i = t2.find("Precio más bajo")
print("  precios:", t2[max(0, i - 120):i + 120] if i > 0 else "no encontrado")
