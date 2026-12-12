# -*- coding: utf-8 -*-
"""1) Probar el adaptador de Amazon tal cual lo usa finder.
   2) Buscar pistas de API de búsqueda en tiendanimal/kiwoko."""
import re

import finder

# --- Amazon tal cual finder lo llama ---
cfg = {"busqueda": "https://www.amazon.es/s?k={q}"}
for kw in ["auriculares inalámbricos", "pienso"]:
    deals, err = finder.buscar_amazon(cfg, kw)
    print(f"AMAZON '{kw}': {len(deals)} deals, err={err}")
    for d in deals[:3]:
        print("   ", d["titulo"][:60], "|", d["precio"], "| dto", d.get("descuento"))

# --- Pistas de API en tiendanimal / kiwoko ---
import requests
H = dict(finder.HEADERS)
for name, url in [("tiendanimal", "https://www.tiendanimal.es/?s=pienso"),
                  ("kiwoko", "https://www.kiwoko.com/?s=pienso")]:
    r = requests.get(url, headers=H, timeout=20)
    txt = r.text
    print(f"\n== {name} ({len(txt)} bytes) ==")
    for pat in ["algolia", "algolianet", "searchspring", "factfinder", "fact-finder",
                "__NEXT_DATA__", "__PRELOADED_STATE__", "window.__STATE__",
                "/api/", "graphql", "elasticsearch", "shopify", "vue-storefront",
                "prestashop", "magento"]:
        n = len(re.findall(re.escape(pat), txt, re.I))
        if n:
            print(f"   {pat}: {n}")
    # enlaces de producto visibles
    links = set(re.findall(r'href="(https?://www\.' + name + r'\.es/[^"]*?/p/[^"]*)"', txt)) or \
            set(re.findall(r'href="(/[^"]*?/p/[^"]*)"', txt))
    print("   links /p/:", len(links))
