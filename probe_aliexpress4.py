# -*- coding: utf-8 -*-
"""Extrae itemList de AliExpress con el decodificador incremental."""
import json
import re

import finder

r = finder.fetch("https://es.aliexpress.com/w/wholesale-comedero-gato.html", timeout=25)
html = r.text

m = re.search(r'"itemList"\s*:\s*', html)
print("pos itemList:", m.start() if m else None)
if not m:
    raise SystemExit

inicio = html.find("{", m.end())
dec = json.JSONDecoder()
try:
    datos, fin = dec.raw_decode(html[inicio:])
except Exception as e:
    print("error:", e)
    raise SystemExit

print("claves itemList:", list(datos.keys()))
items = datos.get("content", [])
print("items:", len(items))

if items:
    it = items[0]
    print("\nclaves item:", list(it.keys()))
    print("titulo:", it.get("title", {}).get("displayTitle", "")[:80])
    print("productId:", it.get("productId"))
    print("precios:", json.dumps(it.get("prices"), ensure_ascii=False)[:400])
    print("imagen:", json.dumps(it.get("image"), ensure_ascii=False)[:150])
    print("trade:", json.dumps(it.get("trade"), ensure_ascii=False)[:200])
