# -*- coding: utf-8 -*-
"""Inspecciona las tarjetas de producto de tiendanimal/kiwoko (plataforma Iskaypet)."""
import requests
from bs4 import BeautifulSoup
import finder

H = dict(finder.HEADERS)
PAGES = [
    ("tiendanimal busqueda", "https://www.tiendanimal.es/?s=pienso"),
    ("tiendanimal ofertas", "https://www.tiendanimal.es/ofertas"),
    ("kiwoko busqueda", "https://www.kiwoko.com/?s=pienso"),
    ("kiwoko promociones", "https://www.kiwoko.com/promociones"),
]

for name, url in PAGES:
    try:
        r = requests.get(url, headers=H, timeout=20)
    except Exception as e:
        print(f"== {name}: ERROR {e}")
        continue
    soup = BeautifulSoup(r.text, "html.parser")
    print(f"\n===== {name} (HTTP {r.status_code}) =====")
    for sel in [".isk-product-card", ".isk-card", "[class*=product-card]",
                "[class*=product-tile]", "article"]:
        els = soup.select(sel)
        if els:
            print(f"  {sel}: {len(els)}")
    # muestra la primera tarjeta con apariencia de producto
    card = (soup.select_one(".isk-product-card") or soup.select_one(".isk-card")
            or soup.select_one("[class*=product-card]"))
    if card:
        html = str(card)
        print("  -- primera tarjeta (1500 chars) --")
        print(html[:1500])
    else:
        # ¿dónde están los precios que vimos?
        import re
        for m in re.finditer(r"[\d.,]+\s?€", r.text):
            i = max(0, m.start() - 300)
            print("  -- contexto de precio --")
            print(r.text[i:m.end() + 100].replace("\n", " ")[:500])
            break
