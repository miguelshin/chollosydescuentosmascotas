# -*- coding: utf-8 -*-
"""Estructura de la tarjeta de producto de MediaMarkt."""
import re
from bs4 import BeautifulSoup
from pathlib import Path

soup = BeautifulSoup(Path("data/samples/mediamarkt.html").read_text(encoding="utf-8"),
                     "html.parser")
a = soup.select_one('a[href*="/es/product/"]')
print("enlace:", a["href"][:100])

# sube buscando un contenedor que tenga precios dentro
nodo = a
for nivel in range(8):
    nodo = nodo.parent
    if nodo is None:
        break
    precios = nodo.select('[data-test*="price"]')
    enlaces = nodo.select('a[href*="/es/product/"]')
    print(f"nivel {nivel}: <{nodo.name} class={str(nodo.get('class'))[:60]}> "
          f"precios={len(precios)} enlaces_producto={len(enlaces)}")
    if len(precios) >= 2 or (precios and len(enlaces) >= 3):
        print("\n== HTML del contenedor (3000 chars) ==")
        print(str(nodo)[:3000])
        break
