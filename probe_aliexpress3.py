# -*- coding: utf-8 -*-
"""Localiza el JSON de productos en el HTML de AliExpress."""
import re

import finder

r = finder.fetch("https://es.aliexpress.com/w/wholesale-comedero-gato.html", timeout=25)
html = r.text

for clave in ("_dida_config_", "__INIT_DATA__", "runParams", "window.__"):
    idx = html.find(clave)
    print(f"{clave}: pos {idx}")
    if idx >= 0:
        print("  contexto:", html[max(0, idx - 80):idx + 200].replace("\n", " ")[:280])

# busca arrays con productId
for pat in (r'"productId"\s*:', r'"itemId"\s*:', r'"title"\s*:'):
    n = len(re.findall(pat, html))
    print(f"{pat}: {n} veces")

m = re.search(r'"productId"\s*:\s*"?(\d+)', html)
if m:
    i = max(0, m.start() - 400)
    print("\nfragmento:", html[i:m.start() + 500].replace("\n", " ")[:900])
