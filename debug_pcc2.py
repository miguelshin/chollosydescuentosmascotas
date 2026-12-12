# -*- coding: utf-8 -*-
"""Inspecciona una tarjeta real de PcComponentes."""
import re
import finder
from bs4 import BeautifulSoup

r = finder.fetch("https://www.pccomponentes.com/buscar/?query=freidora+aire",
                 referer="https://www.pccomponentes.com/")
soup = BeautifulSoup(r.text, "html.parser")

cards = soup.select('[class*="product-card"]')
print("tarjetas:", len(cards))

# la que tenga precio y enlace
for c in cards:
    if c.select_one('[class*="price"]') and c.select_one("a[href]"):
        print("\nclases:", " ".join(c.get("class") or [])[:120])
        html = str(c)
        print("len:", len(html))
        # datos relevantes
        for p in c.select('[class*="price"]')[:8]:
            print("  precio:", repr(p.get_text(" ", strip=True)[:40]),
                  "| clase:", " ".join(p.get("class") or [])[:60])
        a = c.select_one("a[href]")
        print("  enlace:", (a.get("href") or "")[:110])
        h3 = c.select_one("h3")
        print("  titulo:", (h3.get_text(" ", strip=True)[:80] if h3 else None))
        print("\n-- HTML recortado --")
        print(html[:1800])
        break
