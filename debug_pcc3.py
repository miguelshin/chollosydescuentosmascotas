# -*- coding: utf-8 -*-
"""Inspecciona los elementos [data-product-name] de PcComponentes."""
import finder
from bs4 import BeautifulSoup

r = finder.fetch("https://www.pccomponentes.com/buscar/?query=freidora+aire",
                 referer="https://www.pccomponentes.com/")
soup = BeautifulSoup(r.text, "html.parser")

els = soup.select("[data-product-name]")
print("elementos:", len(els))
e = els[0]
print("tag:", e.name, "| attrs:", {k: (v[:60] if isinstance(v, str) else v) for k, v in list(e.attrs.items())[:8]})
print("\ntexto:", e.get_text(" ", strip=True)[:200])

# contenedor padre con precio
nodo = e
for nivel in range(8):
    nodo = nodo.parent
    if nodo is None:
        break
    precios = nodo.select('[class*="price"], [data-price], [class*="Price"]')
    nombres = nodo.select("[data-product-name]")
    print(f"nivel {nivel}: <{nodo.name}> precios={len(precios)} productos={len(nombres)}")
    if precios and len(nombres) == 1:
        for p in precios[:8]:
            print("   precio:", repr(p.get_text(" ", strip=True)[:45]),
                  "| class:", " ".join(p.get("class") or [])[:55])
        print("\nHTML del contenedor (2200):")
        print(str(nodo)[:2200])
        break
