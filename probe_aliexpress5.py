# -*- coding: utf-8 -*-
"""Ver los campos de precio de AliExpress (salePrice / originalPrice)."""
import json
import re

import finder

r = finder.fetch("https://es.aliexpress.com/w/wholesale-comedero-gato.html", timeout=25)
m = re.search(r'"itemList"\s*:\s*', r.text)
inicio = r.text.find("{", m.end())
datos, _ = json.JSONDecoder().raw_decode(r.text[inicio:])

it = datos["content"][0]["prices"]
print("claves prices:", list(it.keys()))
for clave in ("salePrice", "originalPrice", "tradePrice", "discountPrice"):
    if clave in it:
        print(f"\n{clave}:", json.dumps(it[clave], ensure_ascii=False)[:300])
