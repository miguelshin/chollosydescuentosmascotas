# -*- coding: utf-8 -*-
"""Lee una ficha de AliExpress: título, precio y precio anterior."""
import json
import re

import finder

URL = "https://es.aliexpress.com/item/1005013763411585.html"

r = finder.fetch(URL, timeout=25)
print("HTTP", r.status_code, "| bytes", len(r.content))

html = r.text
if len(r.content) < 50_000 or "captcha" in html.lower():
    print("posible bloqueo, probando navegador...")
    import browser
    html = browser.fetch_html(URL)
    print("bytes navegador:", len(html))

# título
m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html)
print("og:title:", m.group(1) if m else None)

# precios en JSON-LD
for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
    try:
        d = json.loads(bloque)
    except Exception:
        continue
    if isinstance(d, dict) and d.get("@type") == "Product":
        print("producto:", str(d.get("name"))[:90])
        print("offers:", json.dumps(d.get("offers"))[:300])

# precios visibles
for pat in ('"salePrice"', '"originalPrice"', '"minPrice"', '"formattedPrice"'):
    m = re.findall(pat + r'\s*:\s*"?([^",}]+)', html)
    if m:
        print(pat, "->", list(dict.fromkeys(m))[:6])
